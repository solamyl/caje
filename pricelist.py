#!/usr/bin/env python
# -*- coding: utf-8 -*-
#

import itemkey
import buyprice


#
# polozky balneho, pro pripad ze nejsou v ceniku
#
packingPriceList= { 
    itemkey.makeItemKey("999 00443"): {
        "item": "999 00443",
        "description": unicode("balné < 1 kg", "utf-8"),
        "unit": "ks",
        "price": buyprice.fullPackingPrice,
        "line": -1
    },
    itemkey.makeItemKey("999 000498"): {
        "item": "999 000498",
        "description": unicode("balné - sáček s polepkou", "utf-8"),
        "unit": "ks",
        "price": buyprice.smallBagPrice,
        "line": -1,
    }
}


#
# nacti cenik - pdfko ulozene jako txt
# vraci dict: { itemKey: {item, unit, price, description, line}, ... }
#
def readPriceList(fileName):

    priceList = {}

    fd = open(fileName, "r")
    text = fd.read()
    fd.close()

    ln = 0
    for line in text.splitlines():

        ln = ln + 1
        line = unicode(line, "windows-1250")
        if len(line) > 0 and line[0] == "#":
            continue #komentar - umele dodana syntax

        # rozdel radku po slovech a zkontroluj jestli na zacatku je cislo a na konci kc
        # 707 000342 Le Touareg (1 kg) kg 527.00 Kè
        # 887 T340W3 Èínská porcelánová konvièka 0.65 l ks 650.00 Kè
        t = line.strip().split(" ")
        #print t

        if t[-1] != unicode("Kč", "utf-8"): #test na "Kc" na konci
            continue #zda se ze to neni radka ceniku
        n = None
        try:
            n = int(t[0])
        except:
            pass
        if n == None:
            print "ERR: rozbita radka v ceniku: (%s, line %d) " \
                    ">>>%s<<<" % (fileName, ln, line.encode("utf-8"))
            continue # radka nezacina cislem

        # vyparsuj: kod vyrobku, popis, prodejni jednotka, cena
        idx = 0
        item = t[idx]
        idx = idx + 1

        # pokud nasledujici slovo obsahuje pouze cisla a max 3 velka pismena => pokracovani kodu vyrobku
        digit = 0
        uppercase = 0
        for i in t[idx]:
            if i.isdigit():
                digit = digit + 1
            elif i.isupper():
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
        if unit == "kg":
            unit = "g" #pouzivej jednotne gramy, ne kilogramy
        elif unit != "ks" and unit != "kg" and unit != "bal":
            print "ERR: podivna jednotka mnozstvi v ceniku (%s, line %d): " \
                    ">>>%s<<<" % (fileName, ln, line.encode("utf-8"))

        idx = idx + 1
        price = float(t[idx])
        idx = idx + 1
        #print ">>>\t%s\t%.2f\t%s\t%s" % (item, price, unit, desc)

        # pro zbozi na kusy a kod mensi < 800 zkus zjistit jednotkovou vahu kusu
        unitWeight = None
        if unit == "ks" and item[0] in ("1", "2", "3", "4", "5", "6", "7"):
            # najdi " XXXg "
            t = (desc + " ").split(" ")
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

        pl = {"item": item,
                "description": desc,
                "unit": unit,
                "price": price,
                "line": ln }
        if unitWeight != None:
            pl["unitWeight"] = unitWeight

        itemKey = itemkey.makeItemKey(item)

        if itemKey in priceList:
            # v ceniku stejna polozka uvedena vicekrat - zkontroluj detaily
            if priceList[itemKey]["description"] != desc \
                    or priceList[itemKey]["unit"] != unit \
                    or priceList[itemKey]["price"] != price:
                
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
                        t = t[-1].split(" ")
                        if len(t) > 1:
                            oldNum = int(t[0])
                newNum = None
                t = desc.strip()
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
                        print "INFO: pouzivam novou cenikovou polozku '%s' '%s' (%s, line %d) namisto predchozi '%s' (%s, line %d)" \
                                % (itemKey, newTxt, fileName, ln, oldtxt, fileName, priceList[itemKey]["line"])
                        priceList[itemKey] = pl #replacni prechozi zaznam
                    else:
                        # starsi hodnota je mensi - nech ji tam
                        print "INFO: pouzivam predchozi cenikovou polozku '%s' '%s' (%s, line %d), novou '%s' ignoruju (%s, line %d)" \
                                % (itemKey, oldTxt, fileName, priceList[itemKey]["line"], newTxt, fileName, ln)
                else:
                    # jsou prilis rozdilne - nedelej nic, bude tam ta prvni
                    print "ERR: duplicitni polozka '%s' v ceniku (%s, line %d):" \
                            "\nERR:    old: %s\nERR:    new: %s" \
                            % (itemKey, fileName, ln, str(priceList[itemKey]), str(pl))
        else:
            # zaloz novou polozku do ceniku
            priceList[itemKey] = pl

    return priceList



# test
if __name__ == "__main__":

    priceList = readPriceList("vo-cenik.txt")
    #priceList = readPriceList("mo-cenik.txt")

    print "=========================================="

    for ik in priceList:
        print priceList[ik]
        #print "%s: %s" % (ik, str(priceList[ik]))
        #print ("%s  price=%.2f  unit=%s  %s" \
        #        % (ik, priceList[ik]["price"], priceList[ik]["unit"], \
        #        priceList[ik]["description"]) ).encode("utf-8")


# end.

