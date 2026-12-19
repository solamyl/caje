#!/usr/bin/env python3
# -*- coding: utf-8 -*-
#
# porovnani ulozeneho MO ceniku (mo-cenik*.txt ve slozce nakupu) s aktualnim MO cenikem z webu caj.cz
#
# pouziti (z rootu repa, slozka nakupu se hleda relativne k aktualni slozce):
#   tools/check_cenik.py                     stahne cenik z webu a vypise rozdily proti cenikum nakupu (symlink current)
#   tools/check_cenik.py --nakup 20261023    porovna s ceniky jineho nakupu
#   tools/check_cenik.py --csv cenik.csv     porovna s drive stazenym csv (nic nestahuje)
#   tools/check_cenik.py --uloz              stazene csv navic ulozi do slozky nakupu
#   tools/check_cenik.py --uloz CESTA        ... nebo do zadane slozky ci souboru
#   tools/check_cenik.py --cenik jiny.txt    porovna s jinym ulozenym MO cenikem
#   tools/check_cenik.py --jen-ceny          vypise jen zmeny cen a nazvu (bez novych a chybejicich polozek)
#   tools/check_cenik.py --vo-cenik jiny.txt pro odhad VO ceny pouzij jiny ulozeny VO cenik
#
# u kazde polozky se porovnava i nazev: jiny nazev pod stejnym kodem muze znamenat jiny caj
# (jina sklizen, oblast, BIO ...) - vypise se v samostatne sekci, i kdyz cena zustala stejna
#
# u zmenenych cen a u polozek, ktere jsou jen na webu, se odhadne VO cena: VO ceny jinych polozek stejneho druhu
# (caj na vahu / caj na kusy / ostatni zbozi), ktere maji v ulozenych cenicich stejnou MO cenu
# (VO a MO ceny tvori pevnou tabulku, napr. MO 2970 Kc/kg <=> VO 1970 Kc/kg)
#
# csv z webu (https://www.caj.cz/pricelist-export/csv), polozka ma radku pro kazde baleni:
#   100;370,00;Kč;"100 g";"Darjeeling ff FTGFOP 1 CASTLETON DJ 22/2026"
#   212;297,00;Kč;"30 g";"Formosa Spring Special SHAN LIN XI Superior Oolong 30g"   <= cena za 1 ks (30g balicek)
#   "893 F00012";7970,00;Kč;ks;"Japonská keramická konvice (kyusu) 0.25 l"
#
# ulozeny MO cenik: caje na vahu maji cenu za 1 kg (jednotka "kg"), ostatni za 1 ks
# web ceny baleni pocita z ceny za kg a zaokrouhluje na cele Kc (pulka nahoru):
#   100 g = kg / 10
#   50 g  = kg / 20 + 12 Kc
#   10 g  = kg / 100 + 20 Kc
# => porovnava se cena baleni vypoctena z ulozeneho ceniku s cenou baleni na webu
#    (cena za kg se z webu neda zjistit presne, napr. 997 Kc/kg => 100 g za 100 Kc)
# kdyz cena 100 g sedi, kontroluji se i baleni 50 g a 10 g: rozdil znamena, ze se nejspis
# zmenilo pravidlo pro male baleni (priplatek, zaokrouhleni)
#

import argparse
import collections
import csv
import io
import os
import re
import sys
import urllib.request

# moduly repa (config, pricelist, ...) jsou o slozku vys, v rootu repa
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))

import config
import itemkey
import pricelist
import purchase
import util


CSV_URL = "https://www.caj.cz/pricelist-export/csv"


#
# stahni csv cenik z webu
# vraci (data <bytes>, jmeno souboru podle serveru)
#
def downloadCsv(url):

    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=60) as resp:
        data = resp.read()
        disposition = resp.headers.get("Content-Disposition", "")

    # attachment; filename=cenik-MO-2026-12-18.csv
    m = re.search(r'filename="?([^";]+)"?', disposition)
    if m:
        fileName = os.path.basename(m.group(1).strip())
    else:
        fileName = "cenik-MO.csv"

    return data, fileName


#
# naparsuj baleni z csv: "100 g" => ("g", 100), "ks" => ("ks", 1)
#
def parseVariant(text):

    t = text.strip().lower()
    m = re.match(r"^(\d+)\s*g$", t)
    if m:
        return ("g", int(m.group(1)))
    return (t, 1)


#
# vypis baleni pro cloveka: ("g", 100) => "100 g", ("ks", 1) => "ks"
#
def variantText(variant):

    if variant[0] == "g":
        return "%d g" % variant[1]
    return variant[0]


#
# nacti csv cenik z webu
# vraci dict: { itemKey: {item, description, order, variants: {(jednotka, mnozstvi): cena}} }
#
def readWebCsv(text):

    webList = {}
    order = 0

    for t in csv.reader(io.StringIO(text), delimiter=";"):

        if len(t) < 5 or t[2].strip() != "Kč":
            continue # hlavicka ("Ceník MO";"Vygenerováno: ...") nebo neco jineho

        item = t[0].strip()
        try:
            price = float(t[1].replace(" ", "").replace(",", "."))
            key = itemkey.makeItemKey(item)
        except ValueError:
            print("ERR: rozbita radka v csv z webu: >>>%s<<<" % ";".join(t))
            continue

        if key not in webList:
            order = order + 1
            webList[key] = {"item": item,
                            "description": t[4].strip(),
                            "order": order,
                            "variants": {}}
        entry = webList[key]

        variant = parseVariant(t[3])
        old = entry["variants"].get(variant)
        if old is not None and old != price:
            # na webu je stejny kod (po normalizaci) vickrat s ruznou cenou
            print("VAROVÁNÍ: %s (%s) má na webu pro balení %s dvě ceny: %s a %s, beru první" \
                    % (item, entry["item"], variantText(variant), formatPrice(old), formatPrice(price)))
            continue
        entry["variants"][variant] = price

    return webList


#
# nacti ulozeny cenik pres pricelist.py (stejne jako billing)
# INFO hlasky o duplicitach (1 kg)/(5 kg) nevypisuj, ERR ano
#
def readSavedPriceList(fileName):

    out = io.StringIO()
    stdout = sys.stdout
    sys.stdout = out
    try:
        priceList = pricelist.readPriceList(fileName)
    finally:
        sys.stdout = stdout

    for line in out.getvalue().splitlines():
        if line.startswith("ERR"):
            print(line)

    return priceList


#
# cena baleni caje na vahu tak, jak ji pocita web: 100 g = kg / 10, 50 g = kg / 20 + 12 Kc, 10 g = kg / 100 + 20 Kc
#
def packPrice(pricePerKg, variant):

    if variant == ("g", 100):
        return util.roundHalfUp(pricePerKg / 10.0)
    if variant == ("g", 50):
        return util.roundHalfUp(pricePerKg / 20.0) + 12.0
    if variant == ("g", 10):
        return util.roundHalfUp(pricePerKg / 100.0) + 20.0
    raise ValueError("neznamy prepocet ceny za kg na baleni %s" % str(variant))


#
# porovnej jednu polozku
# saved: polozka ulozeneho ceniku {item, unit ("g" = cena za kg, "ks", "bal"), price, ...}
# web: polozka z readWebCsv()
# vraci (baleni, ocekavana cena podle ulozeneho ceniku, cena na webu)
#   nebo None, kdyz web nema odpovidajici baleni (napr. kusove zbozi bez ceny za kus)
#
def comparePrice(saved, web):

    variants = web["variants"]
    price = saved["price"]

    if saved["unit"] == "g":
        # caj na vahu, ulozena cena je za kg
        for variant in (("g", 100), ("g", 50)):
            if variant in variants:
                return (variant, packPrice(price, variant), variants[variant])
        return None

    # zbozi na kusy (i caje v balicku 30g, 70 g ...) - porovnava se jen s cenou za kus:
    # radek "ks", nebo baleni o vaze kusu podle nazvu (212 ... 30g => "30 g")
    if ("ks", 1) in variants:
        return (("ks", 1), price, variants[("ks", 1)])
    unitWeight = saved.get("unitWeight")
    if unitWeight and ("g", unitWeight) in variants:
        return (("g", unitWeight), price, variants[("g", unitWeight)])
    other = [v for v in variants if v != ("g", 10)] # 10 g = vzorek
    if len(other) == 1:
        return (other[0], price, variants[other[0]])
    return None


#
# cena z webu pro odhad VO u polozky, ktera v ulozenem ceniku neni (stejna pravidla jako comparePrice)
# vraci (jednotka jako v ulozenem ceniku: "g" = caj na vahu / "ks", baleni, cena na webu), nebo None
#
def webPriceForEstimate(web):

    variants = web["variants"]
    for variant in (("g", 100), ("g", 50)):
        if variant in variants:
            return ("g", variant, variants[variant])
    if ("ks", 1) in variants:
        return ("ks", ("ks", 1), variants[("ks", 1)])
    other = [v for v in variants if v != ("g", 10)] # 10 g = vzorek; jinak balicek 30 g, 70 g ... = cena za kus
    if len(other) == 1:
        return ("ks", other[0], variants[other[0]])
    return None


#
# cena pro vypis: 370 nebo 99.50
#
def formatPrice(price):

    if price == int(price):
        return "%d" % price
    return "%.2f" % price


#
# zjednodus nazev pro porovnani (bez "(1 kg)", velikosti pismen a mezer)
#
def normName(name):

    name = re.sub(r"\(\d+ kg\)", "", name)
    return re.sub(r"\s+", " ", name).strip().lower()


#
# druh zbozi pro odhad VO ceny: "kg" caj na vahu, "caj-ks" caj na kusy (balicky, kolace),
# "ostatni" prislusenstvi (ma jine prirazky nez caje)
#
def priceGroup(itemKey, unit):

    if unit == "g":
        return "kg"
    try:
        code = int(itemKey.split("-")[0])
    except ValueError:
        return "ostatni" # neobvykly kod (jen na webu)
    if code < 800 or code == 9999:
        return "caj-ks"
    return "ostatni"


#
# pary MO -> VO z ulozenych ceniku
# vraci dict: { (druh, MO cena): [(itemKey, VO cena), ...] }
#
def buildMoToVo(moList, voList):

    moToVo = {}
    for key, mo in moList.items():
        vo = voList.get(key)
        if vo is None or mo["line"] < 0 or vo["line"] < 0 \
                or vo["unit"] != mo["unit"] or vo["price"] <= 0:
            continue
        group = priceGroup(key, mo["unit"])
        moToVo.setdefault((group, mo["price"]), []).append((key, vo["price"]))
    return moToVo


#
# odhad nove VO ceny podle jinych polozek stejneho druhu se stejnou (novou) MO cenou
# u caje na vahu web uvadi jen cenu baleni => hledaji se MO ceny za kg, ze kterych vychazi stejna cena baleni
# vraci (seznam odpovidajicich MO cen, Counter {VO cena: pocet polozek}), prazdne kdyz nic nenalezeno
#
def estimateVO(key, saved, variant, webPrice, moToVo):

    group = priceGroup(key, saved["unit"])
    moPrices = []
    voCounter = collections.Counter()

    for (g, moPrice), pairs in moToVo.items():
        if g != group:
            continue
        if saved["unit"] == "g":
            samePrice = abs(packPrice(moPrice, variant) - webPrice) < 0.005
        else:
            samePrice = abs(moPrice - webPrice) < 0.005
        if not samePrice:
            continue
        others = [vo for k, vo in pairs if k != key] # sama sebe nepocitej
        if others:
            moPrices.append(moPrice)
            voCounter.update(others)

    return sorted(moPrices), voCounter


#
# vypis odhadu nove VO ceny pod zmenenou MO cenu
#
def printVOEstimate(key, saved, variant, webPrice, voList, moToVo):

    unitText = "- VO kg" if saved["unit"] == "g" else "- VO ks"
    savedVO = voList.get(key)
    savedText = formatPrice(savedVO["price"]) if savedVO else "-"

    moPrices, voCounter = estimateVO(key, saved, variant, webPrice, moToVo)
    if not voCounter:
        print("%-14s %-7s %12s %12s           ODHAD NELZE - žádná jiná položka nemá stejnou MO cenu" \
                % ("", unitText, savedText, "?"))
        return

    best = voCounter.most_common(1)[0][0]
    estimate = "~" + formatPrice(best)
    if len(voCounter) > 1:
        estimate = estimate + "?" # nejednoznacne - vic VO cen pro stejnou MO cenu
    change = ""
    if savedVO and savedVO["price"] > 0:
        change = "%+7.1f%%" % ((best - savedVO["price"]) / savedVO["price"] * 100.0)
    detail = ", ".join("%s %d×" % (formatPrice(vo), n) for vo, n in voCounter.most_common())
    print("%-14s %-7s %12s %12s %8s  (stejnou MO %s mají položky s VO %s)" \
            % ("", unitText, savedText, estimate, change, \
            "/".join(formatPrice(m) for m in moPrices), detail))


#
# porovnej ceniky a vypis rozdily
# voList: ulozeny VO cenik pro odhad novych VO cen (None = bez odhadu)
#
def printDifferences(savedList, webList, onlyPrices, voList):

    moToVo = buildMoToVo(savedList, voList) if voList is not None else None

    changed = []
    unknown = []
    onlySaved = []
    renamed = []
    smallPacks = [] # caje na vahu: 100 g sedi, 50 g nebo 10 g ne
    sameCount = 0

    for key in sorted(savedList, key=lambda k: savedList[k]["line"]):
        saved = savedList[key]
        if saved["line"] < 0:
            continue # umele polozky (balne)
        web = webList.get(key)
        if web is None:
            onlySaved.append(saved)
            continue

        # jiny nazev pod stejnym kodem => mozna uz je to jiny caj (jina sklizen, oblast, ...)
        nameChanged = normName(saved["description"]) != normName(web["description"])

        result = comparePrice(saved, web)
        if result is None:
            unknown.append((saved, web))
            if nameChanged:
                renamed.append((saved, web, "jiná balení"))
            continue
        variant, expected, webPrice = result
        if abs(expected - webPrice) < 0.005:
            sameCount = sameCount + 1
            if saved["unit"] == "g" and variant == ("g", 100):
                for small in (("g", 50), ("g", 10)):
                    if small in web["variants"]:
                        expectedSmall = packPrice(saved["price"], small)
                        webSmall = web["variants"][small]
                        if abs(expectedSmall - webSmall) >= 0.005:
                            smallPacks.append((saved, web, small, expectedSmall, webSmall))
            if nameChanged:
                renamed.append((saved, web, "cena stejná"))
        else:
            changed.append((key, saved, web, variant, expected, webPrice))
            if nameChanged:
                renamed.append((saved, web, "cena změněna"))

    onlyWeb = sorted([(k, w) for k, w in webList.items() if k not in savedList], key=lambda kw: kw[1]["order"])

    # zmeny cen
    print("\n=== ZMĚNY CEN (%d) ===" % len(changed))
    if changed:
        print("%-14s %-7s %12s %12s %8s  %s" % ("kód", "balení", "uloženo TXT", "web CSV", "změna", "název na webu"))
    for key, saved, web, variant, expected, webPrice in changed:
        change = (webPrice - expected) / expected * 100.0 if expected else 0.0
        print("%-14s %-7s %12s %12s %+7.1f%%  %s" \
                % (saved["item"], variantText(variant), formatPrice(expected), formatPrice(webPrice), \
                change, web["description"]))
        if saved["unit"] == "g":
            # caje na vahu: pridej cenu za kg (z webu jen priblizne, ceny baleni jsou zaokrouhlene)
            if variant == ("g", 100):
                webKg = webPrice * 10.0
            else:
                webKg = (webPrice - 12.0) * 20.0
            print("%-14s %-7s %12s %12s" % ("", "- MO kg", formatPrice(saved["price"]), "~" + formatPrice(webKg)))
        if moToVo is not None:
            # odhadni VO kg
            printVOEstimate(key, saved, variant, webPrice, voList, moToVo)
        if normName(saved["description"]) != normName(web["description"]):
            print("%-14s !!! JINÝ NÁZEV - možná jiný čaj, uloženo: %s" % ("", saved["description"]))

    # jina baleni: web nema cenu v jednotce ulozeneho ceniku (za kus, za kg) => taky rozdil
    if unknown:
        print("\n=== JINÁ BALENÍ - web nemá cenu za kus / za kg (%d) ===" % len(unknown))
        for saved, web in unknown:
            unitText = "kg" if saved["unit"] == "g" else saved["unit"]
            webText = ", ".join("%s: %s" % (variantText(v), formatPrice(p)) for v, p in web["variants"].items())
            print("%-14s uloženo %s/%s, web %s  %s" \
                    % (saved["item"], formatPrice(saved["price"]), unitText, webText, saved["description"]))

    # male balicky: cena 100 g sedi, ale 50 g / 10 g podle pravidla (packPrice) ne => zmena pravidla?
    print("\n=== JINÁ CENA 50 g / 10 g PŘI STEJNÉ CENĚ 100 g - změnilo se pravidlo pro malá balení? (%d) ===" % len(smallPacks))
    if smallPacks:
        print("%-14s %-7s %12s %12s %8s  %s" % ("kód", "balení", "pravidlo", "web CSV", "změna", "název na webu"))
    for saved, web, small, expectedSmall, webSmall in smallPacks:
        print("%-14s %-7s %12s %12s %+7.1f%%  %s" \
                % (saved["item"], variantText(small), formatPrice(expectedSmall), formatPrice(webSmall), \
                (webSmall - expectedSmall) / expectedSmall * 100.0, web["description"]))

    # jiny nazev pod stejnym kodem (i kdyz cena zustala) - novy caj, nova sklizen, BIO, ...
    print("\n=== JINÝ NÁZEV POD STEJNÝM KÓDEM (%d) ===" % len(renamed))
    for saved, web, priceText in renamed:
        print("%-14s (%s)" % (saved["item"], priceText))
        print("%-14s  - uloženo: %s" % ("", saved["description"]))
        print("%-14s  - web CSV: %s" % ("", web["description"]))

    if not onlyPrices:
        # polozky jen v ulozenem ceniku
        print("\n=== JEN V ULOŽENÉM CENÍKU - na webu nejsou (%d) ===" % len(onlySaved))
        for saved in onlySaved:
            unitText = "kg" if saved["unit"] == "g" else saved["unit"]
            print("%-14s %8s/%-3s  %s" % (saved["item"], formatPrice(saved["price"]), unitText, saved["description"]))

        # polozky jen na webu
        print("\n=== JEN NA WEBU - v uloženém ceníku nejsou (%d) ===" % len(onlyWeb))
        for key, web in onlyWeb:
            webText = ", ".join("%s: %s" % (variantText(v), formatPrice(p)) for v, p in web["variants"].items())
            print("%-14s %s  [%s]" % (web["item"], web["description"], webText))
            if moToVo is not None:
                # odhad VO ceny i pro novou polozku (podle jinych polozek se stejnou MO cenou)
                result = webPriceForEstimate(web)
                if result is None:
                    print("%-14s %-7s %12s %12s           ODHAD NELZE - neznámé balení" % ("", "- VO", "-", "?"))
                else:
                    unit, variant, webPrice = result
                    printVOEstimate(key, {"unit": unit}, variant, webPrice, voList, moToVo)

    print("\nSouhrn: stejná cena %d, změna ceny %d, jiná balení %d, jiná cena 50/10 g %d, jiný název %d, jen v uloženém %d, jen na webu %d" \
            % (sameCount, len(changed), len(unknown), len(smallPacks), len(renamed), len(onlySaved), len(onlyWeb)))
    print()


# main
if __name__ == "__main__":

    parser = argparse.ArgumentParser(description="Porovná uložený MO ceník s aktuálním MO ceníkem z webu caj.cz.")
    purchase.addArgument(parser)
    parser.add_argument("--cenik", help="uložený MO ceník (výchozí mo-cenik*.txt ve složce nákupu)")
    parser.add_argument("--vo-cenik", help="uložený VO ceník pro odhad nových VO cen (výchozí vo-cenik*.txt ve složce nákupu)")
    parser.add_argument("--csv", help="místo stahování použij tento csv soubor z webu")
    parser.add_argument("--uloz", metavar="CESTA", nargs="?", const="",
            help="stažené csv ulož do složky nákupu, nebo do zadané složky či souboru")
    parser.add_argument("--jen-ceny", action="store_true", help="vypiš jen změny cen a názvů (bez nových a chybějících položek)")
    args = parser.parse_args()

    if args.csv is not None and args.uloz is not None:
        parser.error("--uloz uklada csv stazene z webu, s --csv se nic nestahuje")
    # soubory zadane parametrem musi existovat (preklep nema projit jen s varovanim)
    for option, fileName in (("--cenik", args.cenik), ("--vo-cenik", args.vo_cenik), ("--csv", args.csv)):
        if fileName is not None and not os.path.isfile(fileName):
            sys.exit("ERR: soubor %s (%s) neexistuje" % (fileName, option))

    # ceniky: zadane parametrem, jinak ze slozky nakupu (--nakup, jinak symlink current)
    # slozka nakupu je nutna pro vychozi MO cenik a pro --uloz bez cesty;
    # kdyz je zadany jen MO cenik, VO cenik se vezme ze slozky nakupu, jen kdyz nejaka je
    d = None
    needDir = args.cenik is None or args.uloz == "" or args.nakup is not None
    if needDir or (args.vo_cenik is None and os.path.lexists(config.purchaseLink)):
        d = purchase.getDir(args.nakup)
    moFile = args.cenik if args.cenik is not None else purchase.findFile(d, "mo")
    voFile = args.vo_cenik
    if voFile is None and d is not None:
        voFile = purchase.findFile(d, "vo", required=False)

    if args.csv:
        fd = open(args.csv, "rb")
        data = fd.read()
        fd.close()
        source = args.csv
    else:
        print("stahuji: %s ..." % CSV_URL)
        try:
            data, fileName = downloadCsv(CSV_URL)
        except OSError as e: # i chyby site a timeout
            sys.exit("ERR: cenik z webu se nepodarilo stahnout (%s): %s" % (CSV_URL, e))
        source = fileName
        if args.uloz is not None:
            path = args.uloz if args.uloz else d
            if os.path.isdir(path):
                path = os.path.join(path, fileName)
            try:
                fd = open(path, "wb")
                fd.write(data)
                fd.close()
            except OSError as e:
                sys.exit("ERR: csv nejde ulozit do %s: %s" % (path, e))
            print("CSV uloženo do %s" % path)

    text = data.decode("utf-8-sig")
    webList = readWebCsv(text)
    savedList = readSavedPriceList(moFile)

    # prvni radka csv: "Ceník MO";"Vygenerováno: 18.12.2026";...
    header = text.splitlines()[0] if text else ""
    m = re.search(r"Vygenerováno:\s*([0-9.]+)", header)
    generated = (" (vygenerováno %s)" % m.group(1)) if m else ""

    print("web CSV: %s%s, %d položek" % (source, generated, len(webList)))
    print("uložený MO ceník TXT: %s, %d položek" % (os.path.realpath(moFile), len(savedList)))

    # VO cenik pro odhad novych VO cen (kdyz neni, porovnani probehne bez odhadu)
    voList = None
    if voFile is not None and os.path.exists(voFile):
        voList = readSavedPriceList(voFile)
        print("uložený VO ceník TXT: %s, %d položek" % (os.path.realpath(voFile), len(voList)))
    else:
        print("VAROVÁNÍ: VO ceník %s nenalezen, nová VO cena se nebude odhadovat"
                % (voFile if voFile is not None else config.inputFiles["vo"]))

    printDifferences(savedList, webList, args.jen_ceny, voList)


# end.
