#!/usr/bin/env python3
# -*- coding: utf-8 -*-
#

import config
import itemkey


#
# polozky balneho, pro pripad ze nejsou v ceniku
#
packingPriceList= { 
    itemkey.makeItemKey(config.packingFeeCode): {
        "item": config.packingFeeCode,
        "description": "balné < 1 kg",
        "unit": "ks",
        "price": config.packingPrice,
        "line": -1
    },
    itemkey.makeItemKey(config.packageCode): {
        "item": config.packageCode,
        "description": "balné - sáček s polepkou",
        "unit": "ks",
        "price": config.smallBagPrice,
        "line": -1,
    }
}


#
# naparsuj radek z TXT ceniku konvertovaneho z pdf
# 887 T340W3 Èínská porcelánová konvièka 0.65 l ks 650.00 Kè
# vraci dict: {item, unit, price, description, line}
#
def parseLineTxt(fileName, ln, line):

    # shlukni sekvence white chars na jednu mezeru, trim zleva zprava
    t = line.replace("\t", " ").replace("\r", " ")
    t = t.replace("  ", " ")
    t = t.strip()

    # splitni radku po mezerach
    t = t.split(" ")
    idx = 0
    
    # vyparsuj: kod vyrobku, popis, prodejni jednotka, cena
    item = t[idx]
    idx = idx + 1

    # pokud nasledujici slovo obsahuje pouze cisla a max 3 velka pismena => pokracovani kodu vyrobku
    # nebo pokud je to male 'x'
    digit = 0
    uppercase = 0
    for i in t[idx]:
        if i.isdigit():
            digit = digit + 1
        elif i.isupper():
            uppercase = uppercase + 1
        elif i == 'x':
            uppercase = uppercase + 1
    if len(t[idx]) >= 4 \
            and len(t[idx]) == (digit + uppercase) \
            and uppercase <= 3:
        item = item + " " + t[idx] #slovo je jeste kod
        idx = idx + 1 #popis zacina az dal

    # slep popisek ze slov
    desc = ""
    while idx < len(t) - 3:
        if len(desc) > 0:
            desc = desc + " "
        desc = desc + t[idx]
        idx = idx + 1

    unit = t[idx].lower() #ks, kg nebo bal
    idx = idx + 1
    if unit == "kg":
        unit = "g" #pouzivej jednotne gramy, ne kilogramy
    elif unit != "ks" and unit != "kg" and unit != "bal":
        print("ERR: podivna jednotka mnozstvi v ceniku (%s, line %d): " \
                ">>>%s<<<" % (fileName, ln, line))

    price = float(t[idx])
    idx = idx + 1
    #print ">>>\t%s\t%.2f\t%s\t%s" % (item, price, unit, desc)
    
    return {"item": item,
            "description": desc,
            "unit": unit,
            "price": price,
            "line": ln }


#
# naparsuj radek z CSV ceniku (nekonvertovany)
# 101;777.00;K�;kg;Darjeeling ff FTGFOP 1 POOBONG;Blah blah blah ....
# vraci dict: {item, unit, price, description, line}
#
def parseLineCsv(fileName, ln, line):

    t = line.strip().split(";")
    idx = 0

    # vyparsuj: kod vyrobku, popis, prodejni jednotka, cena
    item = t[idx]
    idx = idx + 1

    price = float(t[idx])
    idx = idx + 1
    idx = idx + 1 #preskoc Kc

    unit = t[idx].lower() #ks, kg nebo bal
    idx = idx + 1
    if unit == "kg":
        unit = "g" #pouzivej jednotne gramy, ne kilogramy
    elif unit != "ks" and unit != "kg" and unit != "bal":
        print("ERR: podivna jednotka mnozstvi v ceniku (%s, line %d): " \
                ">>>%s<<<" % (fileName, ln, line))

    desc = t[idx]
    idx = idx + 1
    #print ">>>\t%s\t%.2f\t%s\t%s" % (item, price, unit, desc)
    
    return {"item": item,
            "description": desc,
            "unit": unit,
            "price": price,
            "line": ln }


#
# nacti cenik - pdfko ulozene jako txt
# vraci dict: { itemKey: {item, unit, price, description, line}, ... }
#
def readPriceList(fileName):

    priceList = {}

    fd = open(fileName, "r", encoding="utf-8")
    text = fd.read()
    fd.close()

    ln = 0
    for line in text.splitlines():

        #print ">>>", line
        ln = ln + 1
        #line = unicode(line, "windows-1250") #konverze CP přesunutá do otevírání souboru
        #line = str(line, "utf-8")
        #line = str(line) #už není potřeba
        if len(line) > 0 and line[0] == "#":
            continue #komentar - umele dodana syntax

        # format 1 - pdf cenik zkonvertovany do txt (kc na konci)
        #   707 000342 Le Touareg (1 kg) kg 527.00 Kè
        #   887 T340W3 Èínská porcelánová konvièka 0.65 l ks 650.00 Kè
        # format 2 - cenik primo vyexportovany do csv (kc jak treti polozka) 
        #   101;777.00;K�;kg;Darjeeling ff FTGFOP 1 POOBONG;Blah blah blah ....

        lineNoTab = line.replace("\t", " ")
        t = lineNoTab.strip().split(" ")
        if len(t) >= 5 and t[-1] == "Kč":
            # mozny format 1 - cisty text ceniku oddeleny mezerami
            # over jestli je na zacatku cislo
            n = None
            try:
                n = int(t[0]) #test na cislo
            except:
                pass
            if n == None:
                print("ERR: rozbita radka v TXT ceniku: (%s, line %d) " \
                        ">>>%s<<<" % (fileName, ln, line))
                continue # radka nezacina cislem

            # ok, je to format 1
            pl = parseLineTxt(fileName, ln, lineNoTab)

        else:
            t = line.strip().split(";")
            if len(t) >= 5 and t[2] == "Kč":
                # mozny format 2 - csv cenik oddeleny stredniky
                # over jestli prvni slovo z prvni polozky je cislo
                n = None
                try:
                    n = int(t[0].split(" ")[0]) #test na cislo
                except:
                    pass
                if n == None:
                    print("ERR: rozbita radka v CSV ceniku: (%s, line %d) " \
                            ">>>%s<<<" % (fileName, ln, line))
                    continue # radka nezacina cislem

                # ok, je to format 2
                pl = parseLineCsv(fileName, ln, line)

            else: 
                continue #zda se ze to neni radka ceniku
        #print "parsed line:", pl

        # pro zbozi na kusy a kod mensi < 800 zkus zjistit jednotkovou vahu kusu
        unitWeight = None
        if pl["unit"] == "ks" and \
                (pl["item"][0] in ("1", "2", "3", "4", "5", "6", "7") or \
                pl["item"][:4] in ("9999")):
            # najdi " XXXg "
            t = (pl["description"] + " ").split(" ")
            t.reverse() #hledej odzadu
            for w in t:
                if len(w) > 1 and w[-1] == "g":
                    try:
                        # over ze je to spravne int cislo
                        unitWeight = int(w[:-1])
                        break #muze byt zde? (nalezeno)
                    except:
                        # neni - tak nic
                        pass
            # pokud nenalezeno zkus " XXX g "
            if not unitWeight:
                t = (pl["description"]).split(" ")
                t.reverse() #hledej odzadu
                while len(t) > 1:
                    if t[0] == "g":
                        try:
                            # over ze nasleduje int cislo
                            unitWeight = int(t[1])
                            break # nalezeno
                        except:
                            # tak nic, hledej dal
                            pass
                    t = t[1:]


        if unitWeight != None:
            pl["unitWeight"] = unitWeight

        itemKey = itemkey.makeItemKey(pl["item"])
        #print "IK:", itemKey

        if itemKey in priceList:
            # v ceniku stejna polozka uvedena vicekrat - zkontroluj detaily
            if priceList[itemKey]["description"] != pl["description"] \
                    or priceList[itemKey]["unit"] != pl["unit"] \
                    or priceList[itemKey]["price"] != pl["price"]:
                
                # zkontroluj tuto duplicitu - v ceniku nech jen jednotkove mnozstvi
                # ERR: duplicitni polozka '523' v ceniku (vo-160616.txt, line 396):
                # ERR:    old: {'item': u'523', 'price': 437.0, 'line': 395, 'description': u'Earl Grey (1 kg)', 'unit': 'g'}
                # ERR:    new: {'item': u'523', 'price': 2076.0, 'line': 396, 'description': u'Earl Grey (5 kg)', 'unit': 'g'}
                #print str(priceList[itemKey])
                #print str(pl)

                # zkus rozparsovat zavorky na konci msg
                oldNum = None
                t = priceList[itemKey]["description"].strip()
                if t[-1] == ")":
                    t = t.split("(")
                    if len(t) > 1:
                        oldTxt = t[-1].split(")")[0] #melo by obsahovat "1 kg"
                        #print "oldTxt:", oldTxt
                        t = t[-1].split(" ")
                        if len(t) > 1:
                            oldNum = int(t[0])
                newNum = None
                t = pl["description"].strip()
                if t[-1] == ")":
                    t = t.split("(")
                    if len(t) > 1:
                        newTxt = t[-1].split(")")[0] #melo by obsahovat "5 kg"
                        t = t[-1].split(" ")
                        if len(t) > 1:
                            newNum = int(t[0])
                # podarilo se?
                if oldNum != None and newNum != None:
                    # podarilo se rozparsovat, zvol novejsi nebo starsi zaznam
                    if newNum < oldNum:
                        # novejsi hodnota je nizsi - dej ji do ceniku misto predchozi
                        print("INFO: pouzivam novou cenikovou polozku '%s' '%s' (%s, line %d) namisto predchozi '%s' (%s, line %d)" \
                                % (itemKey, newTxt, fileName, ln, oldTxt, fileName, priceList[itemKey]["line"]))
                        priceList[itemKey] = pl #replacni prechozi zaznam
                    else:
                        # starsi hodnota je mensi - nech ji tam
                        print("INFO: pouzivam predchozi cenikovou polozku '%s' '%s' (%s, line %d), novou '%s' ignoruju (%s, line %d)" \
                                % (itemKey, oldTxt, fileName, priceList[itemKey]["line"], newTxt, fileName, ln))
                else:
                    # jsou prilis rozdilne - nedelej nic, bude tam ta prvni
                    print("ERR: duplicitni polozka '%s' v ceniku (%s, line %d):" \
                            "\nERR:    old: %s\nERR:    new: %s" \
                            % (itemKey, fileName, ln, str(priceList[itemKey]), str(pl)))
        else:
            # zaloz novou polozku do ceniku
            priceList[itemKey] = pl

    return priceList


#
# dopln chybejici ceny (na nula) podle jineho ceniku
# "teas by amana 9999-*" jsou pouze v MO ceniku
#
def fillMissingItems(primaryPriceList, secondaryPriceList):

    # projdi sekundarni cenik a pokud nenajdes zaznam v primarnim ceniku tak dopln s nulovou cenu
    for ik in secondaryPriceList:
        if ik not in primaryPriceList:
            print("INFO: '%s' pouze v sekundarnim ceniku" % ik)
            primaryPriceList[ik] = dict(secondaryPriceList[ik]) #independent copy
            primaryPriceList[ik]["price"] = 0.0
            primaryPriceList[ik]["line"] = -1



# test
if __name__ == "__main__":

    import purchase  # az tady: purchase sam importuje tento modul
    d = purchase.getDirFromArgs("Načte VO a MO ceník nákupu a vypíše položky VO ceníku.")
    priceList, priceListMO = purchase.loadPriceLists(d)

    print("==========================================")

    for ik in priceList:
        print("%s: %s" % (ik, str(priceList[ik])))
        #print "%s: %s" % (ik, str(priceList[ik]))
        #print ("%s  price=%.2f  unit=%s  %s" \
        #        % (ik, priceList[ik]["price"], priceList[ik]["unit"], \
        #        priceList[ik]["description"]) ).encode("utf-8")


# end.

