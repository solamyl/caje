#!/usr/bin/env python3
# -*- coding: utf-8 -*-
#
# slozka nakupu a nacteni vstupnich souboru
#
# kazdy nakup ma vlastni slozku pojmenovanou YYYYMMDD (datum ceniku), ve ktere jsou
# VO a MO cenik a objednavka a kam se zapisuji vystupy (billing-output.html, ...)
#
# kterou slozku pouzit:
#   1) parametr --nakup YYYYMMDD (nebo cesta ke slozce)
#   2) jinak symlink current -> YYYYMMDD (config.purchaseLink)
#   3) jinak chyba
#
# vstupni soubory se ve slozce hledaji podle prefixu (config.inputFiles, napr. vo-cenik*.txt),
# bez ohledu na diakritiku a velka/mala pismena; zadny nebo vic vyhovujicich souboru = chyba
# objednavka: kdyz je ve slozce xlsx i txt, pouzije se xlsx
#

import argparse
import datetime
import fnmatch
import os
import re
import sys

import config
import orders
import pricelist
import util


# popisky vstupnich souboru pro vypis
fileLabels = {"vo": "VO cenik:", "mo": "MO cenik:", "objednavka": "Objednavka:"}


#
# pridej parametr --nakup do argparse parseru
#
def addArgument(parser):

    parser.add_argument("--nakup", metavar="YYYYMMDD",
            help="složka nákupu (výchozí: kam ukazuje symlink %s)" % config.purchaseLink)


#
# zpracuj parametry programu (jen --nakup) a vrat slozku nakupu
# description: popis programu pro --help
#
def getDirFromArgs(description=None):

    parser = argparse.ArgumentParser(description=description)
    addArgument(parser)
    args = parser.parse_args()
    return getDir(args.nakup)


#
# slozka nakupu: name = hodnota --nakup, None = podle symlinku current
# vraci absolutni cestu ke slozce, pri chybe ukonci program
#
def getDir(name=None):

    link = config.purchaseLink
    if name is None:
        if not os.path.lexists(link):
            sys.exit("ERR: neni zadana slozka nakupu - chybi symlink %s\n"
                    "     zadej --nakup YYYYMMDD, nebo vytvor symlink: ln -sfn YYYYMMDD %s" % (link, link))
        name = link
        source = "symlink %s" % link
    else:
        source = "parametr --nakup"

    path = os.path.realpath(name)
    if not os.path.isdir(path):
        sys.exit("ERR: slozka nakupu %s neexistuje (%s)" % (path, source))

    getDate(path, source)  # kontrola, ze se slozka jmenuje platnym datem
    print("Nakup: %s (%s)" % (os.path.basename(path), source))
    return path


#
# datum nakupu ze jmena slozky nakupu: 20261023 -> datetime.date(2026, 10, 23)
# jmeno slozky musi byt platne datum YYYYMMDD, jinak ukonci program
# source: odkud je slozka (jen pro chybovou hlasku)
#
def getDate(path, source=None):

    base = os.path.basename(os.path.normpath(path))
    m = re.fullmatch(r"(\d{4})(\d{2})(\d{2})", base)
    try:
        if m is None:
            raise ValueError(base)
        return datetime.date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
    except ValueError:
        sys.exit("ERR: slozka nakupu se musi jmenovat YYYYMMDD (platne datum), ne '%s'%s"
                % (base, " (%s)" % source if source else ""))


#
# najdi vstupni soubor ve slozce nakupu podle prefixu z config.inputFiles
# kind: "vo", "mo" nebo "objednavka"
# vzor je string nebo seznam vzoru podle priority - pouzije se prvni vzor, ktery neco najde
# required=False: kdyz soubor chybi, vrat None (vic vyhovujicich souboru je chyba vzdy)
# vraci cestu k souboru, pri chybe ukonci program
#
def findFile(path, kind, required=True):

    patterns = config.inputFiles[kind]
    if isinstance(patterns, str):
        patterns = [patterns]

    names = []
    for name in sorted(os.listdir(path)):
        if not os.path.isdir(os.path.join(path, name)):
            names.append(name)

    found = []
    ignored = [] # soubory podle vzoru s nizsi prioritou
    for p in patterns:
        match = [name for name in names
                if fnmatch.fnmatchcase(util.removeDiacritics(name).lower(), p.lower())]
        if len(found) > 0:
            ignored.extend(match)
        elif len(match) > 0:
            found = match
            pattern = p

    if len(found) == 0:
        if not required:
            return None
        sys.exit("ERR: ve slozce %s chybi %s" % (path, " i ".join(patterns)))
    if len(found) > 1:
        sys.exit("ERR: ve slozce %s je vic souboru %s:\n%s\n     nech tam jen jeden"
                % (path, pattern, "\n".join("     " + f for f in found)))

    fileName = os.path.join(path, found[0])
    if not os.path.isfile(fileName):
        sys.exit("ERR: soubor %s nejde otevrit (nefunkcni symlink?)" % fileName)

    # kratsi cesta do hlasek pri nacitani: 20261023/vo-cenik-20261023-FINAL.txt
    relName = os.path.relpath(fileName)
    if not relName.startswith(".."):
        fileName = relName

    #print("  %-12s %s" % (fileLabels[kind], found[0]))
    print("%s %s" % (fileLabels[kind], found[0]))
    for name in ignored:
        print("    (nepouzito: %s, prednost ma %s)" % (name, pattern))
    return fileName


#
# nacti VO a MO cenik ze slozky nakupu
# withPacking: do VO ceniku pridej polozky balneho (pricelist.packingPriceList) - pro vypocet cen
# polozky, ktere jsou jen v MO ceniku, se doplni do VO ceniku s nulovou cenou (pricelist.fillMissingItems)
# vraci (priceListVO, priceListMO)
#
def loadPriceLists(path, withPacking=False):

    print("\n============================== nacitani ceniku ====================================")
    voFile = findFile(path, "vo")
    moFile = findFile(path, "mo")
    print()

    priceListVO = pricelist.readPriceList(voFile)
    if withPacking:
        priceListVO.update(pricelist.packingPriceList)

    priceListMO = pricelist.readPriceList(moFile)
    pricelist.fillMissingItems(priceListVO, priceListMO)

    return priceListVO, priceListMO


#
# nacti objednavku ze slozky nakupu
# vraci dict: { name:[ {order1}, {order2}, ... ], ... }
#
def loadOrders(path):

    print("\n============================== nacitani objednavek ====================================")
    oFile = findFile(path, "objednavka")
    print()
    
    return orders.readOrders(oFile)


#
# nacti ceniky i objednavku (vse, co potrebuje matchorders a dalsi kroky)
# vraci (priceListVO, priceListMO, orders)
#
def loadInputs(path, withPacking=False):

    priceListVO, priceListMO = loadPriceLists(path, withPacking)
    return priceListVO, priceListMO, loadOrders(path)


# test
if __name__ == "__main__":

    d = getDirFromArgs("Najde složku nákupu a vstupní soubory v ní (nic nenačítá).")
    print("Datum nakupu: %s" % getDate(d))
    findFile(d, "vo")
    findFile(d, "mo")
    findFile(d, "objednavka")

# end.
