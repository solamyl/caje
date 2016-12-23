#!/usr/bin/env python
# -*- coding: utf-8 -*-
#

import math


#
# spocitani objednavek
# vraci: dict kupujicich + info + jejich objednavky
# { jmeno: {name, weight, totalPrice, listPrice, buyPrice, sellPrice, packingPrice, extraPrice, orders:[{}, ...]}, ... }
#
def sumOrders(orders):

    result = {}

    # projed vsechny lidi {jmeno: [{objednavka1}, ...], ...}
    for n in orders.keys():

        res = { "name": n,
                "orders": orders[n], }

        for x in ("vo", "mo", "total"):
           res[x] = { "weight": 0, #v gramech
                    "totalPrice": 0.0,
                    "listPrice": 0.0,
                    "buyPrice": 0.0,
                    "sellPrice": 0.0,
                    "packingPrice": 0.0,
                    "extraPrice": 0.0,
                    "orderCount": 0,
                    "packageCount": 0 }

        # secti cenu a vahu pro kazdeho cloveka
        for o in orders[n]:

            if "packages" not in o:
                # pravdepodobne nerealizovana polozka z objednavky
                continue #preskoc

            if o["wholesale"]:
                vomo = "vo"
            else:
                vomo = "mo"

            # secti hmotnost
            if o["unit"] == "g":
                res["total"]["weight"] = res["total"]["weight"] + o["quantity"]
                res[vomo]["weight"] = res[vomo]["weight"] + o["quantity"]
            elif o["unit"] == "ks" and "unitWeight" in o["priceList"]:
                res["total"]["weight"] = res["total"]["weight"] + o["quantity"] * o["priceList"]["unitWeight"]
                res[vomo]["weight"] = res[vomo]["weight"] + o["quantity"] * o["priceList"]["unitWeight"]

            # secti polozky ze sellTotal
            for x in ("totalPrice", "sellPrice", "packingPrice", "extraPrice"):
                res["total"][x] = res["total"][x] + o["sellTotal"][x]
                res[vomo][x] = res[vomo][x] + o["sellTotal"][x]

            # secti hodnotu objednavek
            for p in o["packages"]:
                for x in ("listPrice", "buyPrice"):
                    res["total"][x] = res["total"][x] + p["buy"][x]
                    res[vomo][x] = res[vomo][x] + p["buy"][x]

            # polozky objednavky majici vyznam (vynechane nerealizovane)
            res["total"]["orderCount"] = res["total"]["orderCount"] + 1
            res[vomo]["orderCount"] = res[vomo]["orderCount"] + 1
            res["total"]["packageCount"] = res["total"]["packageCount"] + len(o["packages"]) #vcetne vzorku
            res[vomo]["packageCount"] = res[vomo]["packageCount"] + len(o["packages"]) #vcetne vzorku

        # zaokrouhleni
        for x in ("vo", "mo", "total"):
            #res[x]["totalPriceRounded"] = round(res[x]["totalPrice"], 0)
            res[x]["totalPriceRounded"] = math.floor(res[x]["totalPrice"])
        
        result[n] = res

    return result


import jinja2


#
# vytiskni formatovany text pres jinja sablonu
# vstup: buyers=dict {jmeno: {}...}, template=nazev souboru se sablonou
#
def renderOutput(buyers, template):
    
    output = ""

    fd = open(template, "r")
    templ = jinja2.Template(unicode(fd.read(), "utf-8"))
    fd.close()

    # projed vsechny lidi {jmeno: [{objednavka1}, ...], ...}
    buyerkeys = buyers.keys()
    buyerkeys.sort()
    for n in buyerkeys:

        b = buyers[n]
        #print b.keys()
        #print b
        #print ""

        # vytvor nice polozky pro baleni a balne
        for o in b["orders"]:
            pack = {}
            packing = {}
            for p in o["packages"]:
                pack[p["quantity"]] = pack.get(p["quantity"], 0) + 1
                packing[p["sell"]["packingPrice"]] = packing.get(p["sell"]["packingPrice"], 0) + 1

            if o["sellTotal"]["extraPrice"] > 0.0:
                packing[o["sellTotal"]["extraPrice"]] = packing.get(o["sellTotal"]["extraPrice"], 0) + 1

            # nice pack
            t = ""
            keys = pack.keys()
            keys.sort(reverse = True)
            for i in keys:
                if len(t) > 0:
                    t = t + ", "
                if i == "vzorek":
                    t = t + "%dx%s" % (pack[i], i)
                else:
                    t = t + "%dx%d%s" % (pack[i], i, o["unit"])
            o["nicePackages"] = t

            # nice packingprice
            t = ""
            keys = packing.keys()
            keys.sort(reverse = True)
            for i in keys:
                if i == 0.0:
                    continue #preskoc nulove polozky
                if len(t) > 0:
                    t = t + ", "
                if packing[i] == 1:
                    t = t + "%.2f" % (i) #zjednodusene
                else: 
                    t = t + "%dx%.2f" % (packing[i], i)
            o["nicePackingPrice"] = t


        # vyrendruj jednoho cloveka
        output = output + templ.render(b)

    return output


import pricelist
import orders
import matchorders
import packages
import buyprice
import sellprice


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

    print "\n============================== estimate baleni ===================================="
    packages.estimatePackages(items)

    print "\n============================== vypocteni kupni ceny ===================================="
    buyprice.calculateBuyPrices(items)

    print "\n============================== vypocteni prodejni ceny ===================================="
    sellprice.calculateSellPrices(items)

    print "\n============================== secteni objednavek kazdeho cloveka ===================================="
    buyers = sumOrders(orders)


    print "\n============================== vypis vysledku ===================================="

    # vytiskni MD text
    output = renderOutput(buyers, "billing-template.md")
    fd = open("billing-output.md", "w")
    fd.write(output.encode("utf-8"))
    fd.close()

    # vytiskni HTML text
    output = renderOutput(buyers, "billing-template.html")
    fd = open("billing-output.html", "w")
    fd.write(output.encode("utf-8"))
    fd.close()



    stats = {}
    for i in ("vo", "mo"):
        stats[i] = { "weight": 0, "orderCount": 0, "packageCount": 0, "listPrice": 0.0, "buyPrice": 0.0, "packingPrice": 0.0, "totalPrice": 0.0 }


    # projed vsechny lidi {jmeno: [{objednavka1}, ...], ...}
    buyerkeys = buyers.keys()
    buyerkeys.sort()
    for n in buyerkeys:

        b = buyers[n]

        print "== %s (vaha=%s kg, cena=%.2f Kc) ==" % (n, str(b["total"]["weight"] / 1000.0), b["total"]["totalPrice"])
        for o in b["orders"]:

            if "packages" not in o:
                # pravdepodobne vynechana polozka z objednavky
                continue #preskoc

            if o["wholesale"]:
                vomo = "VO"
            else:
                vomo = "MO"

            print ("    %s - %d%s - %s - cena:%.2f - caj:%.2f, balne:%.2f, extra:%.2f - %s" \
                    % (o["item"], o["quantity"], o["unit"], vomo, o["sellTotal"]["totalPrice"], \
                    o["sellTotal"]["sellPrice"], o["sellTotal"]["packingPrice"], o["sellTotal"]["extraPrice"], \
                    o["priceList"]["description"])).encode("utf-8")

        # pricti do celkove statistiky
        for i in ("vo", "mo"):
            for j in ("weight", "orderCount", "packageCount", "listPrice", "buyPrice", "packingPrice", "totalPrice"):
                stats[i][j] = stats[i][j] + b[i][j]

        print ""

    print "\n====================================================================="
    for i in ("vo", "mo"):
        print "%s: Celkova vaha caju: %s kg" % (i.upper(), str(stats[i]["weight"] / 1000.0))
        print "%s: Pocet polozek objednavky: %d" % (i.upper(), stats[i]["orderCount"])
        print "%s: Pocet kusu zbozi: %d" % (i.upper(), stats[i]["packageCount"])
        # v kupnich cenach chybi zapocitane balne
        print "%s: Celkova kupni cena podle ceniku: %.2f Kc" % (i.upper(), stats[i]["listPrice"] + stats[i]["packingPrice"])
        #print "%s: Celkova kupni cena po sleve: %.2f Kc" % (i.upper(), stats[i]["buyPrice"] + stats[i]["packingPrice"])
        print "%s: Celkova prodejni cena: %.2f Kc" % (i.upper(), stats[i]["totalPrice"])
        print "-----"
    print ""

# end.

