#!/usr/bin/env python
# -*- coding: utf-8 -*-
#

import itemkey
import buyprice


#
# zpracuj objednavky a matchni je s cenikama
# orders: { name:[{order1}, ...], name2:[...] }
# priceListVO/MO: VO a MO ceniky
#
# vraci dict: { itemKey:{ wholesale, quantity, priceList:{...}, orders:[{order1}, ...] }, ...}
#
def matchOrders(orders, priceListVO, priceListMO):

    items = {}

    # invertuj strukturu uzivatel->caj - pretrid to podle caju
    # projed vsechny kupujici
    for name in orders:
       # projed objednavky kupujiciho
       for o in orders[name]:
           #print o["name"], o["item"], o["quantity"], o["unit"]
           #print str(o)
           ik = itemkey.makeItemKey(o["item"])

           # zkontroluj, jestli caj je v ceniku, kdyz ne, tak preskoc
           if not (ik in priceListVO):
               if o["quantity"] == 0:
                   print "\nWARN: item '%s' nenalezen ve VO ceniku, ale ma nulove mnozstvi:\n" \
                           "WARN: %s" % (ik, o)
               else:
                   print "\nERR: item '%s' nenalezen ve VO ceniku:\n" \
                           "ERR: %s" % (ik, o)
               continue
           elif not (ik in priceListMO):
               if o["quantity"] == 0:
                   print "\nWARN: item '%s' nenalezen v MO ceniku, ale ve VO je, zaroven nulove mnozstvi:\n" \
                           "WARN: %s" % (ik, o)
               else:
                   print "\nERR: item '%s' nenalezen v MO ceniku, ale ve VO je:\n" \
                           "ERR: %s" % (ik, o)
               continue
           # otestuj jestli souhlasi jednotky
           elif o["unit"] == "vzorek":
               if priceListVO[ik]["unit"] != "g":
                   print "\nWARN: vzorek pro caj prodavany na kusy:\n" \
                           "WARN: objednavka: %s\nWARN: cenik: %s" \
                           % (o, priceListVO[ik])
           elif o["unit"] != priceListVO[ik]["unit"]:
               # rozchazi se jednotky cenik vs. objednavka
               # zkus jestli neni zadane mnozstvi misto kusu
               if o["unit"] == "g" and priceListVO[ik]["unit"] == "ks" \
                       and "unitWeight" in priceListVO[ik]:
                   # zkus gramy prepocitat na ks
                   if (o["quantity"] % priceListVO[ik]["unitWeight"]) == 0:
                       # povedlo se
                       o["quantity"] = o["quantity"] / priceListVO[ik]["unitWeight"]
                       o["unit"] = priceListVO[ik]["unit"]
                   else:
                       print "\nWARN: nedokazu zkonvertovat mnozstvi gramy => kusy\n" \
                               "WARN: objednavka: %s\nWARN: cenik: %s" \
                               % (o, priceListVO[ik])

               # zkontroluj jestli je vubec nejaky objem
               elif o["quantity"] == 0:
                   # pozadovane mnozstvi je nula => ignoruj
                   o["unit"] = priceListVO[ik]["unit"]
 
               # znovu otestuj    
               if o["unit"] != priceListVO[ik]["unit"]:
                   print "\nERR: rozchazi se jednotky v objednavce a VO ceniku:\n" \
                           "ERR: objednavka: %s\nERR: cenik: %s" \
                           % (o, priceListVO[ik])
                   continue

           if ik in items:
               # nejaka objednavka pro caj uz existuje
               items[ik]["orders"].append(o)
           else:
               # neexistuje - zalozit prazdny list s jednim zaznamem
               items[ik] = { "orders": [o, ] }

    # u kazdeho caje serad objednavky od nejvetsiho objemu po nejmensi
    def sortFn(rec):
        return rec["quantity"]
    for ik in items.keys():
        items[ik]["orders"].sort(key = sortFn, reverse = True)


    """# zkontroluj jestli caje jsou v ceniku. kdyz ne, tak vyhod
    # projed vsechny caje z objednavek a zkus je matchnout do ceniku(VO)
    for ik in items.keys():
        if not ik in priceListVO:
            print "ERR: item '%s' nenalezen ve VO ceniku:" % (ik)
            for o in items[ik]["orders"]:
                print "ERR:    %s" % (o)
            # vyrad objednavku caje z dalsiho zpracovani
            del items[ik]
        elif not ik in priceListMO:
            print "ERR: item '%s' nalezen ve VO ceniku ale nenalezen v MO ceniku:" % (ik)
            for o in items[ik]["orders"]:
                print "ERR:    %s" % (o)
            # vyrad objednavku caje z dalsiho zpracovani
            del items[ik]"""


    # pokud vyjde - spocti objem objednavek a zjisti jestli je to VO nebo MO
    for ik in items.keys():

        # secti objem
        quantity = 0
        for o in items[ik]["orders"]:
            quantity = quantity + o["quantity"]
        items[ik]["quantity"] = quantity

        # rozhodnuti jestli se bude prodavat velkoobchodne nebo maloobchodne
        vo = buyprice.isWholesale(ik, quantity, priceListVO)
        items[ik]["wholesale"] = vo

        # nastav cenik podle VO/MO
        if vo:
            items[ik]["priceList"] = priceListVO[ik]
        else:
            items[ik]["priceList"] = priceListMO[ik]

        # zkopiruj rozhodnuti o velkoobchodu a ceniku do objednavkovych polozek
        for o in items[ik]["orders"]:
            o["wholesale"] = vo
            o["priceList"] = items[ik]["priceList"]

    return items



import pricelist
import orders


# test
if __name__ == "__main__":

    print "\n============================== nacitani ceniku ===================================="
    priceListVO = pricelist.readPriceList("vo-cenik.txt")
    priceListMO = pricelist.readPriceList("mo-cenik.txt")
    pricelist.fillMissingItems(priceListVO, priceListMO)

    print "\n============================== nacitani objednavek ===================================="
    orders = orders.readOrders("objednavka.txt")

    print "\n============================== zpracovani ===================================="
    items = matchOrders(orders, priceListVO, priceListMO)

    #print items

    print "\n============================== vypis vysledku ===================================="
    weight = 0
    orderCount = 0

    itemkeys = items.keys()
    itemkeys.sort()
    for ik in itemkeys:

        print
        #print str(items[ik])

        print ( "== %s - %s (VO=%s, VOprice=%d, quantity=%d%s) ==" \
                % (ik, items[ik]["priceList"]["description"], \
                str(items[ik]["wholesale"]), priceListVO[ik]["price"], \
                items[ik]["quantity"], priceListVO[ik]["unit"]) ).encode("utf-8")

        for o in items[ik]["orders"]:
            print "   %s" % (str(o))

            orderCount = orderCount + 1

            if o["unit"] == "g":
                weight = weight + o["quantity"]
            elif o["unit"] == "ks" and "unitWeight" in priceListVO[ik]:
                weight = weight + o["quantity"] * priceListVO[ik]["unitWeight"]


 
    print "\n============================== statistiky ===================================="
    # roztrid vo/mo
    voItems = []
    moItems = []
    for ik in itemkeys:
        if items[ik]["quantity"] > 0:
            if items[ik]["wholesale"]:
                voItems.append(items[ik])
            else:
                #kolik chybi na VO
                items[ik]["missingQuantityForVO"] = 99999 #kvuli MO-only polozkam ceniku
                for x in (3, 300, 500, 1000):
                    if buyprice.isWholesale(ik, x, priceListVO):
                        # x obsahuje mnozstvi na VO
                        items[ik]["missingQuantityForVO"] = x - items[ik]["quantity"]
                        break
                moItems.append(items[ik])
    
    # serad podle objemu
    def sortFnVO(rec):
        q = rec["quantity"]
        pl = rec["priceList"]
        if "unitWeight" in pl:
            q = q * pl["unitWeight"]
        return q
    voItems.sort(key = sortFnVO, reverse = True)

    def sortFnMO(rec):
        q = rec["missingQuantityForVO"]
        pl = rec["priceList"]
        if "unitWeight" in pl:
            q = q * pl["unitWeight"]
        elif pl["unit"] in ("ks", ):
            q = q + 100000  # something very big
        return q
    #moItems.sort(key = sortFnMO, reverse = False)

    def sortFnMORelative(rec):
        q = rec["quantity"]
        mq = rec["missingQuantityForVO"]
        return float(mq) / (q + mq)
    moItems.sort(key = sortFnMORelative, reverse = False)


    print ""
    print "VELKOOBCHOD:"
    for i in voItems:
        itm = i["priceList"]["item"]
        if "unitWeight" in i["priceList"]:
            print ("%s: mnozstvi=%d%s (%dg), VOcena=%d Kc - %s" % (itm, i["quantity"], i["priceList"]["unit"],
                    i["quantity"] * i["priceList"]["unitWeight"],
                    i["priceList"]["price"], i["priceList"]["description"])).encode("utf-8")
        else:
            print ("%s: mnozstvi=%d%s, VOcena=%d Kc - %s" % (itm, i["quantity"], i["priceList"]["unit"],
                    i["priceList"]["price"], i["priceList"]["description"])).encode("utf-8")

    print ""
    print "MALOOBCHOD:"
    for i in moItems:
        #print i
        itm = i["priceList"]["item"]
        if "unitWeight" in i["priceList"]:
            print ("%s: mnozstvi=%d%s (%dg), chybi na VO=%d%s (%d%%=%dg), VOcena=%d Kc, MOcena=%d Kc - %s" \
                    % (itm, i["quantity"], i["priceList"]["unit"],
                    i["quantity"] * i["priceList"]["unitWeight"],
                    i["missingQuantityForVO"], i["priceList"]["unit"],
                    100.0 * i["missingQuantityForVO"] / (i["missingQuantityForVO"] + i["quantity"]),
                    i["missingQuantityForVO"] * i["priceList"]["unitWeight"],
                    priceListVO[itemkey.makeItemKey(itm)]["price"], i["priceList"]["price"],
                    i["priceList"]["description"])).encode("utf-8")
        else:
            print ("%s: mnozstvi=%d%s, chybi na VO=%d%s (%d%%), VOcena=%d Kc, MOcena=%d Kc - %s" \
                    % (itm, i["quantity"], i["priceList"]["unit"],
                    i["missingQuantityForVO"], i["priceList"]["unit"],
                    100.0 * i["missingQuantityForVO"] / (i["missingQuantityForVO"] + i["quantity"]),
                    priceListVO[itemkey.makeItemKey(itm)]["price"], i["priceList"]["price"],
                    i["priceList"]["description"])).encode("utf-8")


    print "\n====================================================================="
    print "Celkova vaha caju: %s kg" % str(weight / 1000.0)
    print "Pocet aktivnich radku v objednavkach: %d" % (orderCount)
    print "Pocet druhu zbozi: %d" % (len(itemkeys))
    print ""

# end.

