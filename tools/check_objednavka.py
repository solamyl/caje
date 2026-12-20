#!/usr/bin/env python3
# -*- coding: utf-8 -*-
#
# kontrola objednavky: sedi popis caje (sloupec "popis") s kodem caje (sloupec "co")?
#
# pouziti (z rootu repa, slozka nakupu se hleda relativne k aktualni slozce):
#   tools/check_objednavka.py                      objednavka a ceniky ze slozky nakupu (symlink current)
#   tools/check_objednavka.py --nakup 20261023     ... z jine slozky nakupu
#   tools/check_objednavka.py --objednavka X.xlsx  jina objednavka (xlsx nebo txt export z excelu)
#   tools/check_objednavka.py --prah 0.6           prisnejsi kontrola (vychozi 0.5)
#   tools/check_objednavka.py -v                   vypis i radky, ktere sedi
#
# popis se porovnava s nazvem caje v MO a VO ceniku nakupu (VO je navic, kdyz kod v MO neni):
# - z popisu se vyhodi kod na zacatku, hmotnost (1 kg, 200g, 3 x 100g), diakritika a velikost pismen
# - zbyla slova se hledaji v nazvu z ceniku, tolerantne k preklepum (podobnost slov, zacatek slova)
# - slova maji vahu podle vzacnosti v ceniku: "sungma", "touareg" nebo "67" (cislo sklizne) vazi hodne,
#   "tea", "china", "darjeeling" malo
# - skore = vazeny podil slov popisu nalezenych v nazvu (0 = nic nesedi, 1 = vse sedi)
# hlasi se:
# - NESEDI: skore pod prahem, nebo popis vyrazne lip sedi na jiny kod (nejspis spatny kod nebo preklep)
# - NELZE OVERIT: radek "nahrada"/"dorovnani", kod neni v ceniku, nebo popis neobsahuje zadne slovo k porovnani ("nahrada", prazdny)
#

import argparse
import difflib
import io
import math
import os
import re
import sys

# moduly repa (config, prices, ...) jsou o slozku vys, v rootu repa
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))

import orders
import prices
import purchase
import util


# slova, ktera nic nerikaji o tom, ktery caj to je (pro porovnani se zahodi)
# vaha slova, ktere v ceniku neni (pro srovnani: slovo v 1 z 900 polozek ma vahu ~6.8, ve 100 polozkach ~2.2)
UNKNOWN_WORD_WEIGHT = 1.0

# o kolik musi popis lip sedet na jiny kod, aby se hlasil (napr. SUNGMA DJ 79 pod kodem SUNGMA DJ 67: 0.72 vs 1.00)
BETTER_MATCH_DIFF = 0.2

IGNORED_WORDS = {"kg", "g", "x", "ks", "bal", "bio", "cz", "002", "czbio", "the", "and", "of", "a", "s", "z"}


#
# rozdel text na normalizovana slova (bez diakritiky, mala pismena, jen pismena a cislice)
#
def words(text):

    text = util.removeDiacritics(text).lower()
    return [w for w in re.split(r"[^a-z0-9]+", text) if w and w not in IGNORED_WORDS]


#
# slova nazvu caje z ceniku (bez "(1 kg)" apod.)
#
def nameWords(description):

    description = re.sub(r"\(\s*\d+\s*kg\s*\)", " ", description)
    return words(description)


#
# slova popisu z objednavky - bez kodu na zacatku a bez hmotnosti
#   "707 000341 Le Touareg 1kg" => ["le", "touareg"]
#   "449 - Japan ... TAMARYOKUCHA PREMIUM (...) - 3 x 100g" => ["japan", ..., "premium", ...]
#
def descriptionWords(desc):

    t = util.removeDiacritics(desc).lower()
    # kod na zacatku: "707 000341", "707-341", "106 -", "243 000 601"
    t = re.sub(r"^\s*[0-9][0-9 \-]*", " ", t)
    # hmotnost a pocty baleni: "1 kg", "1,5kg", "200g", "3 x 100g", "2x"
    t = re.sub(r"\b\d+\s*x\s*\d+\s*(g|kg)\b", " ", t)
    t = re.sub(r"\b\d+([.,]\d+)?\s*(g|kg|ks|bal|sak|saky|sacek)\b", " ", t)
    t = re.sub(r"\b\d+\s*x\b", " ", t)
    # cena okopirovana z ceniku: "997.00 Kc", "kg 870.00 Kc", "(1 kg)"
    t = re.sub(r"\b\d+([.,]\d+)?\s*kc\b", " ", t)
    t = re.sub(r"\(\s*\d+\s*kg\s*\)", " ", t)
    # oznaceni bio certifikace: "CZ-BIO-002", "CZ-Bio", "CZBIO-004"
    t = re.sub(r"\bcz\s*-?\s*bio(\s*-?\s*\d+)?\b", " ", t)
    return words(t)


#
# vahy slov podle vzacnosti v ceniku (idf): slovo v 1 polozce vazi hodne, slovo ve vsech skoro nic
# slovo, ktere v ceniku neni vubec, ma malou vahu (cesky preklad "noc", poznamka ...),
# cislo, ktere v ceniku neni, vahu 0 (cena, pocet)
# vraci dict: { slovo: vaha }
#
def wordWeights(names):

    counts = {}
    for ws in names.values():
        for w in set(ws):
            counts[w] = counts.get(w, 0) + 1
    n = len(names) + 1
    weights = {w: math.log(n / c) for w, c in counts.items()}
    return weights


#
# vaha slova z popisu
#
def wordWeight(w, weights):

    if w in weights:
        return weights[w]
    if w.isdigit():
        return 0.0
    return UNKNOWN_WORD_WEIGHT


#
# slova z ceniku, kterym odpovida slovo z popisu - presne, jako zacatek slova (min. 4 znaky)
# nebo podobne (preklep); cisla musi sedet presne (67 neni 79)
# vysledek se pamatuje v similarWordsCache (porovnani s celym slovnikem ceniku je pomale)
#
similarWordsCache = {}

def similarWords(w, vocabulary):

    if w in similarWordsCache:
        return similarWordsCache[w]
    result = {w}
    if not w.isdigit() and len(w) >= 4:
        for n in vocabulary:
            if n.isdigit() or len(n) < 4:
                continue
            if n.startswith(w) or w.startswith(n) \
                    or difflib.SequenceMatcher(None, w, n).ratio() >= 0.8:
                result.add(n)
    similarWordsCache[w] = result
    return result


#
# skore shody popisu s nazvem: vazeny podil slov popisu nalezenych v nazvu (0..1)
#
def matchScore(descWords, name, weights):

    total = 0.0
    found = 0.0
    for w in set(descWords):
        weight = wordWeight(w, weights)
        total = total + weight
        if not similarWords(w, weights).isdisjoint(name):
            found = found + weight
    if total == 0:
        return None
    return found / total


#
# nacti ceniky nakupu (bez INFO hlasek o duplicitach) - nazvy z MO, kody jen z VO doplnit z VO
# vraci dict: { itemKey: description }
#
def loadNames(voFile, moFile):

    result = {}
    for fileName in (voFile, moFile):
        if fileName is None:
            continue
        out = io.StringIO()
        stdout = sys.stdout
        sys.stdout = out
        try:
            priceList = prices.readPrices(fileName)
        finally:
            sys.stdout = stdout
        for line in out.getvalue().splitlines():
            if line.startswith("ERR"):
                print(line)
        for key, pe in priceList.items():
            result[key] = pe["description"] # MO prepise VO (MO nazvy jsou bez "(1 kg)")
    return result


# main
if __name__ == "__main__":

    parser = argparse.ArgumentParser(description="Zkontroluje, jestli popis čaje v objednávce sedí s kódem čaje (proti ceníkům nákupu).")
    purchase.addArgument(parser)
    parser.add_argument("--objednavka", help="soubor objednávky .xlsx nebo .txt (výchozí objednávka ve složce nákupu)")
    parser.add_argument("--prah", type=float, default=0.5, help="minimální skóre shody 0..1 (výchozí 0.5)")
    parser.add_argument("-v", "--vse", action="store_true", help="vypiš i řádky, které sedí")
    args = parser.parse_args()

    if args.objednavka is not None and not os.path.isfile(args.objednavka):
        sys.exit("ERR: soubor %s (--objednavka) neexistuje" % args.objednavka)

    d = purchase.getDir(args.nakup)
    voFile = purchase.findFile(d, "vo", required=False)
    moFile = purchase.findFile(d, "mo")
    oFile = args.objednavka if args.objednavka is not None else purchase.findFile(d, "objednavka")
    print()

    names = loadNames(voFile, moFile)
    #print(names)
    #print()
    nameWordsByKey = {key: nameWords(desc) for key, desc in names.items()}
    #print(nameWordsByKey)
    #print()
    weights = wordWeights(nameWordsByKey)
    #print(weights)
    #print()

    allOrders = orders.readOrders(oFile)

    # stejny kod + popis staci zkontrolovat jednou, radky se vypisou spolu
    checks = {}
    for name in allOrders:
        for o in allOrders[name]:
            k = (o["item"], o["description"])
            if k not in checks:
                checks[k] = []
            checks[k].append(o)

    bad = []
    unknown = []
    good = []
    for (key, desc), rows in sorted(checks.items(), key=lambda x: x[1][0]["line"]):
        lines = ", ".join(str(o["line"]) for o in rows)
        descWords = descriptionWords(desc)
        #print(descWords)

        plain = util.removeDiacritics(desc).lower()
        if "nahrada" in plain or "dorovnani" in plain:
            unknown.append("ř. %s: kód %s, náhrada/dorovnání: '%s' (ceník: %s)" % (lines, key, desc, names.get(key, "-")))
            continue
        if key not in names:
            unknown.append("ř. %s: kód %s není v ceníku, popis: %s" % (lines, key, desc))
            continue
        score = matchScore(descWords, nameWordsByKey[key], weights)
        if score is None:
            unknown.append("ř. %s: kód %s, popis bez názvu k porovnání: '%s'" % (lines, key, desc))
            continue

        # na ktery kod popis sedi nejlip?
        bestKey, bestScore = key, score
        for other, ws in nameWordsByKey.items():
            s = matchScore(descWords, ws, weights)
            if s is not None and s > bestScore:
                bestKey, bestScore = other, s

        text = "ř. %s: kód %s (skóre %.2f)\n    objednávka: %s\n    ceník:      %s" \
                % (lines, key, score, desc, names[key])
        if score < args.prah or bestScore - score >= BETTER_MATCH_DIFF:
            if bestKey != key:
                text = text + "\n    lépe sedí:  %s %s (skóre %.2f)" % (bestKey, names[bestKey], bestScore)
            bad.append(text)
        else:
            good.append(text)

    print("objednávka: %s, ceník: %d položek, kontrolováno %d různých kód+popis" % (oFile, len(names), len(checks)))

    if args.vse:
        print("\n=== SEDÍ (%d) ===" % len(good))
        for t in good:
            print(t)
    print("\n=== NESEDÍ (%d) ===" % len(bad))
    for t in bad:
        print(t)
    print("\n=== NELZE OVĚŘIT (%d) ===" % len(unknown))
    for t in unknown:
        print(t)
    print()

# end.
