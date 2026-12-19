#!/usr/bin/env python3
# -*- coding: utf-8 -*-
#
# obecne pomocne funkce, ktere nesouvisi s caji
# (funkce pro ceniky, objednavky, kody caju apod. patri do prislusneho modulu)
#

import decimal
import re
import unicodedata
import xml.etree.ElementTree
import zipfile


#
# zaokrouhleni na cele Kc postaru (0.5 nahoru), jako Python 2 a cajovna
# (python3 round() zaokrouhluje 0.5 k sudemu cislu: 178.5 => 178)
#
def roundHalfUp(x):

    # 1) nejdriv zaokrouhlit na halere
    # ceny jsou soucty float cisel (balne rozpocitane podle vahy, 10 Kc / n, ...)
    # a soucet, ktery ma byt presne na pulce, muze vyjit tesne pod ni,
    # napr. 3339.499999999999 misto 3339.5 => bez tohoto kroku by se zaokrouhlilo dolu
    x = round(x, 2)

    # 2) prevest na Decimal pres text (repr), aby se nepretahla nepresnost float cisla
    # (Decimal(0.1) primo z floatu je 0.1000000000000000055..., Decimal("0.1") je presne 0.1)
    d = decimal.Decimal(repr(x))

    # 3) zaokrouhlit na cele Kc, pulka vzdy nahoru
    d = d.quantize(decimal.Decimal("1"), rounding=decimal.ROUND_HALF_UP)

    return float(d)


#
# odstraneni diakritiky (á→a, ý→y, ř→r, …), velka/mala pismena zustanou
# pouziva se pro zpravu pro prijemce v QR platbe (paylibo diakritiku prevadi spatne, napr. ý)
# a pri hledani vstupnich souboru podle jmena ("objednáv*.txt" = "objednav*.txt")
#
def removeDiacritics(text):

    # NFKD rozlozi pismeno s diakritikou na zakladni pismeno + znamenko
    text = unicodedata.normalize("NFKD", text)
    # znamenka (carky, hacky, krouzky) zahodime
    return "".join(c for c in text if not unicodedata.combining(c))


#
# pevne mezery (\xa0, prijdou s textem zkopirovanym z e-mailu nebo PDF) na obycejne
# a vic mezer za sebou na jednu
#
def normalizeSpaces(text):

    return re.sub(" +", " ", text.replace("\xa0", " "))


#
# precti prvni list xlsx souboru jen standardni knihovnou (bez openpyxl)
# xlsx je zip archiv s XML soubory; nic se nerozbaluje na disk, cte se rovnou do pameti
# vraci tabulku jako export z Excelu do textu: seznam radku, radek = seznam stringu,
# rows[0] je 1. radek v Excelu, vsechny radky maji stejny pocet sloupcu (prazdna bunka = "")
# cisla jsou tak, jak jsou ulozena, bez formatu zobrazeni (707 000 341 => "707000341"),
# u vzorcu je posledni hodnota spocitana Excelem
#
def readXlsxRows(fileName):

    with zipfile.ZipFile(fileName) as z:

        # sdilene texty - bunka s textem obsahuje jen poradove cislo do tohoto seznamu
        sharedStrings = []
        if "xl/sharedStrings.xml" in z.namelist():
            for si in xml.etree.ElementTree.fromstring(z.read("xl/sharedStrings.xml")):
                sharedStrings.append(xlsxText(si))

        sheet = xml.etree.ElementTree.fromstring(z.read(xlsxFirstSheet(z)))

    rows = []
    for row in sheet.iter():
        if xmlName(row) != "row":
            continue

        # cislo radku (r="6"); prazdne radky v souboru chybi => doplnit
        rowNumber = int(row.get("r", len(rows) + 1))
        while len(rows) < rowNumber - 1:
            rows.append([])

        cells = []
        for c in row:
            if xmlName(c) != "c":
                continue
            # adresa bunky (r="C6"); prazdne bunky v souboru chybi => doplnit
            col = xlsxColumn(c.get("r")) if c.get("r") else len(cells)
            while len(cells) <= col:
                cells.append("")
            cells[col] = xlsxCellValue(c, sharedStrings)
        rows.append(cells)

    # vsechny radky na stejnou sirku, jako v textovem exportu z Excelu
    width = max([len(r) for r in rows] + [0])
    for r in rows:
        r.extend([""] * (width - len(r)))
    return rows


#
# pomocne funkce pro readXlsxRows
#

# jmeno XML znacky bez namespace: "{http://...}row" => "row"
def xmlName(element):
    return element.tag.rsplit("}", 1)[-1]


# text bunky: primo v <t> nebo po kouscich v <r><t> (ruzne formatovany text)
def xlsxText(element):
    parts = []
    for child in element:
        if xmlName(child) == "t":
            parts.append(child.text or "")
        elif xmlName(child) == "r":
            for t in child:
                if xmlName(t) == "t":
                    parts.append(t.text or "")
    return "".join(parts)


# poradi sloupce z adresy bunky: "A6" => 0, "C6" => 2, "AA6" => 26
def xlsxColumn(ref):
    n = 0
    for ch in ref:
        if not ch.isalpha():
            break
        n = n * 26 + ord(ch.upper()) - ord("A") + 1
    return n - 1


# hodnota bunky jako string podle typu (t="s" sdileny text, t="inlineStr" text primo v bunce,
# bez t cislo, jinak hodnota tak jak je)
def xlsxCellValue(c, sharedStrings):
    cellType = c.get("t", "n")
    value = None
    for child in c:
        if xmlName(child) == "v":
            value = child.text or ""
        elif xmlName(child) == "is":
            return xlsxText(child)
    if value is None or value == "":
        return ""
    if cellType == "s":
        return sharedStrings[int(value)]
    if cellType == "n":
        # cele cislo bez desetinne casti: "1000.0" => "1000"
        try:
            f = float(value)
            if f.is_integer() and abs(f) < 1e15:
                return str(int(f))
        except ValueError:
            pass
    return value


# cesta k prvnimu listu v zip archivu (poradi listu je ve workbook.xml, soubor v .rels)
def xlsxFirstSheet(z):
    relId = None
    for el in xml.etree.ElementTree.fromstring(z.read("xl/workbook.xml")).iter():
        if xmlName(el) == "sheet":
            for key in el.attrib:
                if key.endswith("}id"):
                    relId = el.get(key)
            break
    for el in xml.etree.ElementTree.fromstring(z.read("xl/_rels/workbook.xml.rels")):
        if el.get("Id") == relId:
            target = el.get("Target")
            if target.startswith("/"):
                return target[1:]
            return "xl/" + target
    raise ValueError("v %s nenalezen zadny list" % z.filename)


# test
if __name__ == "__main__":

    for x in (178.5, 179.5, 3339.499999999999, 12.345):
        print("roundHalfUp(%r) = %r" % (x, roundHalfUp(x)))
    for t in ("Štěpán Škrob", "objednávka čajů - podzim 2026.txt"):
        print("removeDiacritics(%r) = %r" % (t, removeDiacritics(t)))
    for t in ("9999 901701 ...\xa0\xa0 China PAI MU TAN", "707\xa0000341", "1  ks"):
        print("normalizeSpaces(%r) = %r" % (t, normalizeSpaces(t)))

    # ./util.py soubor.xlsx => vypise prvnich 5 radku prvniho listu
    import sys
    if len(sys.argv) < 2:
        print("Spusť: %s [soubor.xlsx ...] aby se otestovalo načítání .xlsx souboru" % sys.argv[0])
    for f in sys.argv[1:]:
        try:
            rows = readXlsxRows(f)
        except FileNotFoundError:
            print("ERR: soubor '%s' neexistuje" % f)
            continue
        print("readXlsxRows(%r): %d radku" % (f, len(rows)))
        for r in rows[:5]:
            print("   %r" % (r, ))

# end.
