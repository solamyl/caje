#!/usr/bin/env python3
# -*- coding: utf-8 -*-
#

import itemkey


#
# odstrani uzovky na zacatku a konci stringu - obcas je pridava excel
#
def stripQuotes(s):

    s = s.strip()
    while len(s) > 0 and s[0] == '"' and s[-1] == '"':
        s = s[1:-1]
    return s


#
# nacti objednavku - export z excelu / tab separated values
# vraci dict: { name:[ {order1}, {order2}, ... ], ... }
#
def readOrders(fileName):

    orders = {}

    fd = open(fileName, "r", encoding="windows-1250")
    text = fd.read()
    fd.close()

    columnIndex = {}
    ln = 0
    for line in text.splitlines():

        ln = ln + 1
        #line = str(line, "windows-1250") #konverze CP přesunutá do otevírání souboru
        #line = str(line)
        #line = unicode(line, "utf-8")

        # #       kdo     co      popis   pozn.   kolik
        # 231     patrik.modesto  211     211 - Formosa Special MI XIANG Wild Black Tea - 120g    4 ks
        # 276     jan.sechovec    707 000 342     707 000342 - Le Touareg - 100g  100
        t = line.split("\t")
        #print(t)

        # prvni radek je zahlavi - zkontroluj pozice sloupcu
        # znak '#' na zacatku neni komentar ale napis v zahlavi
        if ln == 1:
            # ze zahlavi jisti pozice dulezitych sloupcu - povinne jsou pouze kdo, co a kolik
            i = 0
            while i < len(t):
                t[i] = t[i].lower()
                if t[i] in ("#", "ř", "ř.", "radek", "řádek", "line", ):
                    columnIndex["line"] = i
                elif t[i] in ("kdo", "jmeno", "jméno", ):
                    columnIndex["name"] = i
                elif t[i] in ("co", "kod", "kód", ):
                    columnIndex["item"] = i
                elif t[i] in ("popis", "nazev", "název", ):
                    columnIndex["description"] = i
                elif t[i] in ("pozn", "pozn.", "poznámka", "comment", ):
                    columnIndex["comment"] = i
                elif t[i] in ("kolik", "mnozstvi", "množství", ):
                    columnIndex["quantity"] = i
                i = i + 1

            # zkontroluj pritomnost povinnych sloupcu - kdo, co, kolik
            if "name" not in columnIndex \
                    or "item" not in columnIndex \
                    or "quantity" not in columnIndex:
                print("ERR: v zahlavi nenalezene povinne sloupce 'kdo', 'co' a 'kolik' (%s, line %d): >>>%s<<<" % (fileName, ln, line))
                return orders
            # dalsi radek z objednavky
            continue


        if len(t) <= 1:
            continue #empty line
        if t[0].startswith("#"):
            continue #comment
        if len(t) >= 3 and len(t[1]) == 0 and len(t[2]) == 0:
            continue #prazdny radek
        if len(t) < 5:
            print("ERR: podivny radek (%s, line %d): >>>%s<<<" % (fileName, ln, line))
            continue #podivna radka

        # nacti povinne sloupce
        name = stripQuotes(t[columnIndex["name"]])
        itemTxt = stripQuotes(t[columnIndex["item"]])
        quantityTxt = stripQuotes(t[columnIndex["quantity"]])

        # nacti optional sloupce
        if "line" in columnIndex:
            lineTxt = stripQuotes(t[columnIndex["line"]])
        else:
            lineTxt = ""
        if "description" in columnIndex:
            desc = stripQuotes(t[columnIndex["description"]])
        else:
            desc = ""
        if "comment" in columnIndex:
            comment = stripQuotes(t[columnIndex["comment"]])
        else:
            comment = ""
	#print "itemTxt>>", itemTxt

        # preparsuj cislo produktu
        t = itemTxt.split(" ")
        item = t[0]
        try:
            int(t[0]) #zkus jestli je to cislo
        except:
            print("ERR: kod caje neni cislo (%s, line %d): >>>%s<<<" % (fileName, ln, itemTxt))
            continue #preskoc
        if len(t) > 1:
            #item = item + " "
            #for i in t[1:]:
            #    item = item + i
            item = itemkey.makeItemKey(itemTxt) #proč jsem nepoužil dřív?
	#print "itemKey>>", item

        # preparsuj pozadovane mnozstvi
        quantity = 0
        unit = ""
        t = quantityTxt.lower().strip().split(" ", 1)
        if len(t) == 1:
            if t[0] == "vzorek":
                quantity = 0
                unit = "vzorek"
            else:
                try:
                    quantity = int(t[0])
                    unit = "g"
                except:
                    print("ERR: hodnota mnozstvi neni cislo: (%s, line %d) >>>%s<<<" \
                            % (fileName, ln, quantityTxt))
        else:
            t[1] = t[1].strip()
            if t[1] == "ks":
                quantity = int(t[0])
                unit = "ks"
            elif t[1] == "bal":
                quantity = int(t[0])
                unit = "bal"
            elif t[1] == "kg":
                quantity = 1000 * int(t[0])
                unit = "g"
            elif t[1] == "g":
                quantity = int(t[0])
                unit = "g"
            else:
                print("ERR: podivna hodnota mnozstvi: (%s, line %d) >>>%s<<<" \
                        % (fileName, ln, quantityTxt))
         
        o = { #"fileName": fileName,
                "line": ln,
                "lineId": lineTxt,
                "name": name,
                "item": item,
                "description": desc,
                "comment": comment,
                "quantity": quantity,
                "unit": unit }

        if name in orders:
            # uzivatel uz existuje, pridej mu dalsi caj
            orders[name].append(o)
        else:
            # uzivatel jeste neexistuje - zaloz ho
            orders[name] = [o, ]

    return orders


# test
if __name__ == "__main__":

    import purchase  # az tady: purchase sam importuje tento modul
    d = purchase.getDirFromArgs("Načte objednávku nákupu a vypíše objednávky po lidech.")
    orders = purchase.loadOrders(d)
 
    for name in orders:
        print("== %s ==" % (name))
        for o in orders[name]:
            print("   %s" % (str(o)))

# end.

