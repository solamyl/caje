#!/usr/bin/env python
# -*- coding: utf-8 -*-
#


#
# nacti objednavku - export z excelu / tab separated values
# vraci dict: { name:[ {order1}, {order2}, ... ], ... }
#
def readOrders(fileName):

    orders = {}

    fd = open(fileName, "r")
    text = fd.read()
    fd.close()

    ln = 0
    for line in text.splitlines():

        ln = ln + 1
        line = unicode(line, "windows-1250")

        # 231     patrik.modesto  211     211 - Formosa Special MI XIANG Wild Black Tea - 120g    4 ks
        # 276     jan.sechovec    707 000 342     707 000342 - Le Touareg - 100g  100
        t = line.split("\t")
        #print t

        if len(t) <= 1:
            continue #empty line
        if t[0].startswith("#"):
            continue #comment
        if len(t) >= 3 and len(t[1]) == 0 and len(t[2]) == 0:
            continue #prazdny radek
        if len(t) < 5:
            print "ERR: podivny radek (%s, line %d): >>>%s<<<" % (fileName, ln, line)
            continue #podivna radka

        lineTxt = t[0]
        name = t[1]
        itemTxt = t[2]
        desc = t[3]
        quantityTxt = t[4]

        # parse item no.
        t = itemTxt.split(" ")
        item = t[0]
        try:
            int(t[0]) #zkus jestli je to cislo
        except:
            print "ERR: kod caje neni cislo (%s, line %d): >>>%s<<<" % (fileName, ln, itemTxt)
            continue #preskoc
        if len(t) > 1:
            item = item + " "
            for i in t[1:]:
                item = item + i

        # parse quantity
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
                    print "ERR: hodnota mnozstvi neni cislo: (%s, line %d) >>>%s<<<" \
                            % (fileName, ln, quantityTxt.encode("utf-8"))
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
                print "ERR: podivna hodnota mnozstvi: (%s, line %d) >>>%s<<<" \
                        % (fileName, ln, quantityTxt.encode("utf-8"))
         
        o = { #"fileName": fileName,
                "line": ln,
                "lineId": lineTxt,
                "name": name,
                "item": item,
                "description": desc,
                "quantity": quantity,
                "unit": unit }

        if name in orders:
            # uzivatel uz existuje, pridej mu dalsi caj
            orders[name].append(o)
        else:
            # uzivatel jeste neexistuje - zaloz ho
            orders[name] = [ o, ]

    return orders


# test
if __name__ == "__main__":

    orders = readOrders("objednavka.txt")
 
    for name in orders:
        print "== %s ==" % (name)
        for o in orders[name]:
            print "   %s" % (str(o))

# end.

