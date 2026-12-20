#!/usr/bin/env python3
# -*- coding: utf-8 -*-
#

import itemkey
import buyprice


#
# zpracuj objednavky a matchni je s cenikama
# orders: { name:[{order1}, ...], name2:[...] }
# pricesVO/MO: VO a MO ceniky
#
# vraci dict: { itemKey:{ wholesale, quantity, priceEntry:{...}, orders:[{order1}, ...] }, ...}
#
def matchOrders(orders, pricesVO, pricesMO):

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
           if not (ik in pricesVO):
               if o["quantity"] == 0:
                   print("\nWARN: item '%s' nenalezen ve VO ceniku, ale ma nulove mnozstvi:\n" \
                           "WARN: %s" % (ik, o))
               else:
                   print("\nERR: item '%s' nenalezen ve VO ceniku:\n" \
                           "ERR: %s" % (ik, o))
               continue
           elif not (ik in pricesMO):
               if o["quantity"] == 0:
                   print("\nWARN: item '%s' nenalezen v MO ceniku, ale ve VO je, zaroven nulove mnozstvi:\n" \
                           "WARN: %s" % (ik, o))
               else:
                   print("\nERR: item '%s' nenalezen v MO ceniku, ale ve VO je:\n" \
                           "ERR: %s" % (ik, o))
               continue
           # otestuj jestli souhlasi jednotky
           elif o["unit"] == "vzorek":
               if pricesVO[ik]["unit"] != "g":
                   print("\nWARN: vzorek pro caj prodavany na kusy:\n" \
                           "WARN: objednavka: %s\nWARN: cenik: %s" \
                           % (o, pricesVO[ik]))
           elif o["unit"] != pricesVO[ik]["unit"]:
               # rozchazi se jednotky cenik vs. objednavka
               # zkus jestli neni zadane mnozstvi misto kusu
               if o["unit"] == "g" and pricesVO[ik]["unit"] == "ks" \
                       and "unitWeight" in pricesVO[ik]:
                   # zkus gramy prepocitat na ks
                   if (o["quantity"] % pricesVO[ik]["unitWeight"]) == 0:
                       # povedlo se
                       o["quantity"] = o["quantity"] // pricesVO[ik]["unitWeight"] # cele cislo: // (v pythonu 3 da / vzdy float, 50 / 50 = 1.0)
                       o["unit"] = pricesVO[ik]["unit"]
                   else:
                       print("\nWARN: nedokazu zkonvertovat mnozstvi gramy => kusy\n" \
                               "WARN: objednavka: %s\nWARN: cenik: %s" \
                               % (o, pricesVO[ik]))

               # zkontroluj jestli je vubec nejaky objem
               elif o["quantity"] == 0:
                   # pozadovane mnozstvi je nula => ignoruj
                   o["unit"] = pricesVO[ik]["unit"]
 
               # znovu otestuj    
               if o["unit"] != pricesVO[ik]["unit"]:
                   print("\nERR: rozchazi se jednotky v objednavce a VO ceniku:\n" \
                           "ERR: objednavka: %s\nERR: cenik: %s" \
                           % (o, pricesVO[ik]))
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
    for ik in list(items.keys()):
        items[ik]["orders"].sort(key = sortFn, reverse = True)


    """# zkontroluj jestli caje jsou v ceniku. kdyz ne, tak vyhod
    # projed vsechny caje z objednavek a zkus je matchnout do ceniku(VO)
    for ik in items.keys():
        if not ik in pricesVO:
            print "ERR: item '%s' nenalezen ve VO ceniku:" % (ik)
            for o in items[ik]["orders"]:
                print "ERR:    %s" % (o)
            # vyrad objednavku caje z dalsiho zpracovani
            del items[ik]
        elif not ik in pricesMO:
            print "ERR: item '%s' nalezen ve VO ceniku ale nenalezen v MO ceniku:" % (ik)
            for o in items[ik]["orders"]:
                print "ERR:    %s" % (o)
            # vyrad objednavku caje z dalsiho zpracovani
            del items[ik]"""


    # pokud vyjde - spocti objem objednavek a zjisti jestli je to VO nebo MO
    for ik in list(items.keys()):

        # secti objem
        quantity = 0
        for o in items[ik]["orders"]:
            quantity = quantity + o["quantity"]
        items[ik]["quantity"] = quantity

        # rozhodnuti jestli se bude prodavat velkoobchodne nebo maloobchodne
        vo = buyprice.isWholesale(ik, quantity, pricesVO)
        items[ik]["wholesale"] = vo

        # nastav cenik podle VO/MO
        if vo:
            items[ik]["priceEntry"] = pricesVO[ik]
        else:
            items[ik]["priceEntry"] = pricesMO[ik]

        # zkopiruj rozhodnuti o velkoobchodu a ceniku do objednavkovych polozek
        for o in items[ik]["orders"]:
            o["wholesale"] = vo
            o["priceEntry"] = items[ik]["priceEntry"]

    return items



import purchase


# test
if __name__ == "__main__":

    d = purchase.getDirFromArgs("Přehled čajů nákupu: co jde do VO, co do MO a kolik chybí do VO.")
    pricesVO, pricesMO, orders = purchase.loadInputs(d)

    print("\n============================== zpracovani ====================================")
    items = matchOrders(orders, pricesVO, pricesMO)

    #print items

    print("\n============================== vypis vysledku ====================================")
    weight = 0
    orderCount = 0

    itemkeys = list(items.keys())
    itemkeys.sort()
    for ik in itemkeys:

        print()
        #print str(items[ik])

        print("== %s - %s (VO=%s, VOprice=%d, quantity=%d%s) ==" \
                % (ik, items[ik]["priceEntry"]["description"], \
                str(items[ik]["wholesale"]), pricesVO[ik]["price"], \
                items[ik]["quantity"], pricesVO[ik]["unit"]))

        for o in items[ik]["orders"]:
            print("   %s" % (str(o)))

            orderCount = orderCount + 1

            if o["unit"] == "g":
                weight = weight + o["quantity"]
            elif o["unit"] == "ks" and "unitWeight" in pricesVO[ik]:
                weight = weight + o["quantity"] * pricesVO[ik]["unitWeight"]


 
    print("\n============================== statistiky ====================================")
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
                    if buyprice.isWholesale(ik, x, pricesVO):
                        # x obsahuje mnozstvi na VO
                        items[ik]["missingQuantityForVO"] = x - items[ik]["quantity"]
                        break
                moItems.append(items[ik])
    
    # serad podle objemu
    def sortFnVO(rec):
        q = rec["quantity"]
        pe = rec["priceEntry"]
        if "unitWeight" in pe:
            q = q * pe["unitWeight"]
        return q
    voItems.sort(key = sortFnVO, reverse = True)

    def sortFnMO(rec):
        q = rec["missingQuantityForVO"]
        pe = rec["priceEntry"]
        if "unitWeight" in pe:
            q = q * pe["unitWeight"]
        elif pe["unit"] in ("ks", ):
            q = q + 100000  # something very big
        return q
    #moItems.sort(key = sortFnMO, reverse = False)

    def sortFnMORelative(rec):
        q = rec["quantity"]
        mq = rec["missingQuantityForVO"]
        return float(mq) / (q + mq)
    moItems.sort(key = sortFnMORelative, reverse = False)


    print("")
    print("VELKOOBCHOD:")
    for i in voItems:
        itm = i["priceEntry"]["item"]
        if "unitWeight" in i["priceEntry"]:
            print("%s: mnozstvi=%d%s (%dg), VOcena=%d Kc - %s" % (itm, i["quantity"], i["priceEntry"]["unit"],
                    i["quantity"] * i["priceEntry"]["unitWeight"],
                    i["priceEntry"]["price"], i["priceEntry"]["description"]))
        else:
            print("%s: mnozstvi=%d%s, VOcena=%d Kc - %s" % (itm, i["quantity"], i["priceEntry"]["unit"],
                    i["priceEntry"]["price"], i["priceEntry"]["description"]))

    print("")
    print("MALOOBCHOD:")
    for i in moItems:
        #print i
        itm = i["priceEntry"]["item"]
        if "unitWeight" in i["priceEntry"]:
            print("%s: mnozstvi=%d%s (%dg), chybi na VO=%d%s (%d%%=%dg), VOcena=%d Kc, MOcena=%d Kc - %s" \
                    % (itm, i["quantity"], i["priceEntry"]["unit"],
                    i["quantity"] * i["priceEntry"]["unitWeight"],
                    i["missingQuantityForVO"], i["priceEntry"]["unit"],
                    100.0 * i["missingQuantityForVO"] / (i["missingQuantityForVO"] + i["quantity"]),
                    i["missingQuantityForVO"] * i["priceEntry"]["unitWeight"],
                    pricesVO[itemkey.makeItemKey(itm)]["price"], i["priceEntry"]["price"],
                    i["priceEntry"]["description"]))
        else:
            print("%s: mnozstvi=%d%s, chybi na VO=%d%s (%d%%), VOcena=%d Kc, MOcena=%d Kc - %s" \
                    % (itm, i["quantity"], i["priceEntry"]["unit"],
                    i["missingQuantityForVO"], i["priceEntry"]["unit"],
                    100.0 * i["missingQuantityForVO"] / (i["missingQuantityForVO"] + i["quantity"]),
                    pricesVO[itemkey.makeItemKey(itm)]["price"], i["priceEntry"]["price"],
                    i["priceEntry"]["description"]))


    print("\n=====================================================================")
    print("Celkova vaha caju: %s kg" % str(weight / 1000.0))
    print("Pocet aktivnich radku v objednavkach: %d" % (orderCount))
    print("Pocet druhu zbozi: %d" % (len(itemkeys)))
    print("")

# end.

