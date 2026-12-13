#!/usr/bin/env python3
# -*- coding: utf-8 -*-
#

import math


import pricelist
import orders
import matchorders
import packages
import buyprice
import sellprice
import billing


# test
if __name__ == "__main__":

    print("\n============================== nacitani ceniku ====================================")
    priceListVO = pricelist.readPriceList("vo-cenik.txt")
    priceListVO.update(pricelist.packingPriceList)

    priceListMO = pricelist.readPriceList("mo-cenik.txt")
    pricelist.fillMissingItems(priceListVO, priceListMO)

    print("\n============================== nacitani objednavek ====================================")
    orders = orders.readOrders("objednavka.txt")

    print("\n============================== zpracovani objednavek ====================================")
    items = matchorders.matchOrders(orders, priceListVO, priceListMO)

    print("\n============================== estimate baleni ====================================")
    packages.estimatePackages(items)

    print("\n============================== vypocteni kupni ceny ====================================")
    buyprice.calculateBuyPrices(items)

    print("\n============================== vypocteni prodejni ceny ====================================")
    sellprice.calculateSellPrices(items)

    print("\n============================== secteni objednavek kazdeho cloveka ====================================")
    buyers = billing.sumOrders(orders)


    print("\n============================== vypis vysledku ====================================")


    itemkeys = list(items.keys())
    itemkeys.sort()

    for ws in (True, False):
        if ws:
            print("\n================= VELKOOBCHOD =================")
        else:
            print("\n================= MALOOBCHOD =================")
        print("(kód:  množství,  cena ceník,  cena sleva)")

        for ik in itemkeys:
            if items[ik]["wholesale"] == ws:
                #print items[ik]
                listPrice = 0.0
                buyPrice = 0.0
                for o in items[ik]["orders"]:
                    for p in o["packages"]:
                        listPrice = listPrice + p["buy"]["listPrice"]
                        buyPrice = buyPrice + p["buy"]["buyPrice"]
                print("%s:  %d%s,  %.2f Kč,  %.2f Kč" \
                        % (ik, items[ik]["quantity"], items[ik]["priceList"]["unit"],
                        listPrice, buyPrice))
                print()


    print("\n================= PLATBY =================")

    stats = {}
    for i in ("vo", "mo"):
        stats[i] = { "weight": 0, "orderCount": 0, "packageCount": 0, "listPrice": 0.0, "buyPrice": 0.0, "packingPrice": 0.0, "totalPrice": 0.0 }


    # projed vsechny lidi {jmeno: [{objednavka1}, ...], ...}
    buyerkeys = list(buyers.keys())
    buyerkeys.sort()
    for n in buyerkeys:

        b = buyers[n]

        # nezkracovat variabilni symbol
        # print("%s (%s):  %sg,  %d Kč" % (n, str(b["varSymbol"])[:6], str(b["total"]["weight"]), b["total"]["totalPriceRounded"]))
        print("%s (%s):  %sg,  %d Kč" % (n, str(b["varSymbol"]), str(b["total"]["weight"]), b["total"]["totalPriceRounded"]))
        print()

        # pricti do celkove statistiky
        for i in ("vo", "mo"):
            for j in ("weight", "orderCount", "packageCount", "listPrice", "buyPrice", "packingPrice", "totalPrice"):
                stats[i][j] = stats[i][j] + b[i][j]


    # do buyprice pricti jeste polozky balneho, ktere je uvedene v nakupnich cenach
    # toto balne je s nakupni slevou. balne ktere je rozpocitane u packages uz je BEZ nakupni slevy
    for ik in ("999-443", "999-498"):
        if ik in items:
            for o in items[ik]["orders"]:
                if items[ik]["wholesale"]:
                    s = stats["vo"]
                else:
                    s = stats["mo"]
                for p in o["packages"]:
                    s["buyPrice"] = s["buyPrice"] + p["buy"]["buyPrice"]



    print("\n================= DISTRIBUCNI UZLY =================")

    distribStats = {}
    for n in buyerkeys:
        node = n.split("-")[0].strip()
        distribStats[node] = distribStats.get(node, 0) + buyers[n]["total"]["weight"]

    nodekeys = list(distribStats.keys())
    nodekeys.sort()
    for n in nodekeys:
        print("%s:  %sg" % (n, str(distribStats[n])))
        print()


    print("\n=====================================================================")
    weight = 0
    listPrice = 0.0
    buyPrice = 0.0
    totalPrice = 0.0
    for i in ("vo", "mo"):
        print("%s: Celkova vaha caju: %s kg" % (i.upper(), str(stats[i]["weight"] / 1000.0)))
        weight = weight + stats[i]["weight"]
        print("%s: Pocet aktivnich radku v objednavkach: %d" % (i.upper(), stats[i]["orderCount"]))
        print("%s: Pocet kusu zbozi: %d" % (i.upper(), stats[i]["packageCount"]))
        # (v kupnich cenach chybi zapocitane balne - lze spocitat jen v sellprice.py)
        # balne uz je do kupnich cen dodatecne zapocitane
        # sellprice.py - statistika se agreguje podle jednotlivych caju, kde je videt co se
        #                kupovalo, jake bylo balne a pak jaka byla na to cele sleva
        # billing.py - statistika se agreguje podle kupujicich a tam uz je videt jen uctovane balne cloveku bez puvodni
        #              slevy na balne, takze nelze jednoduse touto agregaci spocitat kolik vse stalo v nakupu se slevou
        print("%s: Celkova kupni cena podle ceniku: %.2f Kc" % (i.upper(), stats[i]["listPrice"] + stats[i]["packingPrice"]))
        listPrice = listPrice + stats[i]["listPrice"] + stats[i]["packingPrice"]
        print("%s: Celkova kupni cena po sleve: %.2f Kc" % (i.upper(), stats[i]["buyPrice"]))
        buyPrice = buyPrice + stats[i]["buyPrice"]
        print("%s: Celkova prodejni cena: %.2f Kc" % (i.upper(), stats[i]["totalPrice"]))
        totalPrice = totalPrice + stats[i]["totalPrice"]
        print("-----")
    # soucet zaokrouhlenych cen jednotlivych lidi = kolik se skutecne vybere
    totalPriceRounded = 0.0
    for n in buyerkeys:
        totalPriceRounded = totalPriceRounded + buyers[n]["total"]["totalPriceRounded"]

    print("Pocet nakupujicich: %s" % (len(buyerkeys), ))
    print("Celkova vaha caju: %s kg" % (str(weight / 1000.0), ))
    print("Celkova hodnota v cenikovych cenach: %.2f Kc" % (listPrice, ))
    print("Sleva z cenikovych cen: %.2f Kc (%.1f%%)" % (listPrice - buyPrice, 100.0 * (listPrice - buyPrice) / listPrice, ))
    print("Celkova kupni cena po sleve: %.2f Kc" % (buyPrice, ))
    print("Celkova prodejni cena: %.2f Kc" % (totalPrice, ))
    print("Celkova prodejni cena po zaokrouhleni: %.2f Kc (zaokrouhleni %.2f Kc)" % (totalPriceRounded, totalPriceRounded - totalPrice, ))
    print("Rozdil nakup-prodej: %.2f Kc" % (totalPrice - buyPrice, ))
    print("Rozdil nakup-prodej po zaokrouhleni: %.2f Kc (zaokrouhleni %.2f Kc)" % (totalPriceRounded - buyPrice, totalPriceRounded - totalPrice))
    print("")

# end.

