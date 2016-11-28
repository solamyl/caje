#!/usr/bin/env python
# -*- coding: utf-8 -*-
#

import math


#
# vypocitej prodejni cenu ke vsem polozkam (stary manual model)
# vstup: items dict s rozbalickovanim "packages", "packingPrice", "buyPrice".
#
# vystup: stejny items dict, ale s nastavenou sellPrice u kazde polozky
#
def calculateSellPrices(items):

    # projed vsechny caje
    for ik in items.keys():

        # projed vsechny objednavky caje
        for o in items[ik]["orders"]:
            # projed vsechny balicky caje v kazde objednavce
            for p in o["packages"]:
                #print p

                # ruzne stanoveni prodejni ceny pro VO a MO polozky
                if items[ik]["wholesale"]:
                    # velkoobchod
                    if o["unit"] == "vzorek":
                        sell = { "sellPrice": 0.0,
                                "unitPrice": 0.0 }
                    elif o["unit"] == "g":
                        # slevu 3% si necham pro sebe
                        sell = { "sellPrice": p["buy"]["listPrice"],
                                "unitPrice": p["buy"]["listPrice"] * 100 / p["quantity"] }
                    else:
                        # VO prodej na kusy, slevu %3 schovat
                        sell = { "sellPrice": p["buy"]["listPrice"],
                                "unitPrice": p["buy"]["listPrice"] / p["quantity"] }
                else:
                    # maloobchod - prodava se jako krabice (na kusy), 20% slevu nechat kupujicimu
                    sell = { "sellPrice": p["buy"]["buyPrice"],
                            "unitPrice": p["buy"]["buyPrice"] }

                # uloz k package
                p["sell"] = sell


        # rozpocitej balne podle toho kolik kdo objednal
        if items[ik]["wsLevel"] == 2:
            # rozpocitavat se bude pouze mezi lidma s nejvyssim vo levelem
            # vsem ve skupine sniz primerene balne o jedno zdarma
            packing = 0.0
            bags = 0.0
            maxlevel = 0
            for o in items[ik]["orders"]:
                if o["wsLevel"] > maxlevel:
                    packing = 0.0
                    bags = 0.0
                    maxlevel = o["wsLevel"]
                if o["wsLevel"] == maxlevel:
                    for p in o["packages"]:
                        packing = packing + p["buy"]["packingPrice"]
                        bags = bags + p["buy"]["bagPrice"]
            # prepocitej
            for o in items[ik]["orders"]:
                for p in o["packages"]:
                    if o["wsLevel"] == maxlevel and bags > 0.0:
                        p["sell"]["packingPrice"] = p["buy"]["bagPrice"] * packing / bags
                    else:
                        p["sell"]["packingPrice"] = p["buy"]["packingPrice"]

        elif items[ik]["wsLevel"] == 1:
            # rozpocitavat se bude na vsechny protoze vsichni tezi z lepsi ceny
            # uctovane balne - ceny sacku rozpocitej jako do ceny caje (deleni podle hmotnosti)
            packing = 0.0
            bags = 0.0
            quantity = 0
            for o in items[ik]["orders"]:
                for p in o["packages"]:
                    packing = packing + p["buy"]["packingPrice"]
                    bags = bags + p["buy"]["bagPrice"]
                    if p["quantity"] != "vzorek":
                        quantity = quantity + p["quantity"]
            # prepocitej
            for o in items[ik]["orders"]:
                for p in o["packages"]:
                    if p["quantity"] != "vzorek":
                        p["sell"]["packingPrice"] = p["buy"]["bagPrice"] + (packing - bags) * p["quantity"] / quantity
                    else:
                        p["sell"]["packingPrice"] = p["buy"]["packingPrice"]

        else:
            # balne by melo byt nula
            for o in items[ik]["orders"]:
                for p in o["packages"]:
                    p["sell"]["packingPrice"] = 0.0


    # projed vsechny caje
    for ik in items.keys():
        # projed vsechny objednavky caje
        for o in items[ik]["orders"]:
            # projed vsechny balicky caje v kazde objednavce
            total = { "sellPrice": 0.0, "packingPrice": 0.0, "extraFee": 0.0, "totalPrice" : 0.0 }
            for p in o["packages"]:
                # pricti kazdou polozku do total
                total["sellPrice"] = total["sellPrice"] + p["sell"]["sellPrice"]
                total["packingPrice"] = total["packingPrice"] + p["sell"]["packingPrice"] #balne-bez slevy

            # pridej extra 10 Kc pro kazdou polozku objednavky mimo vzorku
            if o["unit"] != "vzorek" and o["quantity"] > 0:
                total["extraFee"] = 10.0

            # sum
            total["totalPrice"] = total["sellPrice"] + total["packingPrice"] + total["extraFee"]
            o["sellTotal"] = total

    return items



import pricelist
import orders
import matchorders
import packages
import buyprice
import itemkey


# test
if __name__ == "__main__":

    print "\n============================== nacitani ceniku ===================================="
    priceListVO = pricelist.readPriceList("vo-cenik.txt")
    priceListVO.update(pricelist.packingPriceList)

    priceListMO = pricelist.readPriceList("mo-cenik.txt")

    print "\n============================== nacitani objednavek ===================================="
    orders = orders.readOrders("objednavka.txt")

    print "\n============================== zpracovani objednavek ===================================="
    items = matchorders.matchOrders(orders, priceListVO, priceListMO)

    print "\n============================== estimate baleni  ===================================="
    packages.estimatePackages(items)

    print "\n============================== vypocteni kupni ceny  ===================================="
    buyprice.calculateBuyPrices(items)

    print "\n============================== vypocteni prodejni ceny  ===================================="
    calculateSellPrices(items)

    #print items

    print "\n============================== vypis vysledku ===================================="
    stats = {}
    for i in ("vo", "mo"):
        stats[i] = { "weight": 0, "orderCount": 0, "packageCount": 0, "listPrice": 0.0, "buyPrice": 0.0, "totalPrice": 0.0 }

    itemkeys = items.keys()
    itemkeys.sort()
    for ik in itemkeys:

        print
        #print str(items[ik])

        # napis pro VO level
        if items[ik]["wholesale"]:
            if buyprice.getPackingPrice(ik, items[ik]["quantity"], priceListVO) > 0:
                vomo = "VELKOOBCHOD s BALNYM"
            else:
                vomo = "VELKOOBCHOD"
        else:
            vomo = "maloobchod"

        print ( "== %s - %s (%s, VOprice=%d, quantity=%d%s) ==" \
                % (ik, items[ik]["priceList"]["description"], \
                vomo, priceListVO[ik]["price"], \
                items[ik]["quantity"], priceListVO[ik]["unit"]) ).encode("utf-8")

        for o in items[ik]["orders"]:

            #print "   %s" % (str(o))

            # napis pro VO level
            if buyprice.isWholesale(ik, o["quantity"], priceListVO):
                if buyprice.getPackingPrice(ik, o["quantity"], priceListVO) > 0:
                    vo = " - (VO mnozstvi s BALNYM)"
                else:
                    vo = " - (VO mnozstvi)"
            else:
                vo = ""

            # pocitani statistik
            if items[ik]["wholesale"]:
                s = stats["vo"]
            else:
                s = stats["mo"]
            if o["unit"] == "g":
                s["weight"] = s["weight"] + o["quantity"]
            elif o["unit"] == "ks" and "unitWeight" in priceListVO[ik]:
                s["weight"] = s["weight"] + o["quantity"] * priceListVO[ik]["unitWeight"]


            if o["unit"] == "vzorek":
                # vzorek
                print "   %s - %s" % (o["unit"], o["name"])
                for p in o["packages"]:
                    print "      [%s] - balne:%.2f - cenik:%.2f - nakup:%.2f - prodej:%.2f" \
                            % (p["quantity"], p["sell"]["packingPrice"], p["buy"]["listPrice"], \
                            p["buy"]["buyPrice"], p["sell"]["sellPrice"])
            else:
                # normalni polozka
                #print o
                print ("   %d%s - %s - totalPrice:%.2f, prodej:%d, balne:%d, extra:%d %s" % (o["quantity"], o["unit"], o["name"], \
                        o["sellTotal"]["totalPrice"], o["sellTotal"]["sellPrice"], o["sellTotal"]["packingPrice"], \
                        o["sellTotal"]["extraFee"], vo) ).encode("utf-8")

                # vypis package
                for p in o["packages"]:
                    print "      [%d] - balne:%.2f - cenik:%.2f - unit:%.2f - nakup:%.2f - prodej:%.2f" \
                            % (p["quantity"], p["sell"]["packingPrice"], p["buy"]["listPrice"], p["sell"]["unitPrice"], \
                            p["buy"]["buyPrice"], p["sell"]["sellPrice"])

                    # secti hodnotu objednavek
                    s["listPrice"] = s["listPrice"] + p["buy"]["listPrice"]
                    s["buyPrice"] = s["buyPrice"] + p["buy"]["buyPrice"]

            # preskoc "balne" polozky
            if ik not in ("999-443", "999-498"):
                # secti pocet objednavek
                s["orderCount"] = s["orderCount"] + 1
                s["packageCount"] = s["packageCount"] + len(o["packages"]) #vcetne vzorku
                s["totalPrice"] = s["totalPrice"] + o["sellTotal"]["totalPrice"]


    print "\n====================================================================="
    for i in ("vo", "mo"):
        print "%s: Celkova vaha caju: %s kg" % (i.upper(), str(stats[i]["weight"] / 1000.0))
        print "%s: Pocet polozek objednavky: %d" % (i.upper(), stats[i]["orderCount"])
        print "%s: Pocet kusu zbozi: %d" % (i.upper(), stats[i]["packageCount"])
        print "%s: Celkova kupni cena podle ceniku: %.2f Kc" % (i.upper(), stats[i]["listPrice"])
        print "%s: Celkova kupni cena po sleve: %.2f Kc" % (i.upper(), stats[i]["buyPrice"])
        print "%s: Celkova prodejni cena: %.2f Kc" % (i.upper(), stats[i]["totalPrice"])
        print "-----"
    print ""

# end.

