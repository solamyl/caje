#!/usr/bin/env python3
# -*- coding: utf-8 -*-
#

import os
import sys
import math
import binascii

import util


#
# RRMM do variabilniho symbolu z data nakupu (purchase.getDate): 2026-10-23 -> "2610"
#
def vsSuffix(purchaseDate):

    return purchaseDate.strftime("%y%m")


#
# vytvoreni variabilniho symbolu pro kazdeho cloveka
# nejdriv 6 cislic z CRC32 jmena (cast kupujiciho je dulezitejsi), pak RRMM nakupu
# cast ze jmena je 100000-999999, aby VS nezacinal nulou (banka by ji mohla zahodit)
# purchaseDate: datum nakupu ze jmena slozky nakupu (purchase.getDate)
#
def varSymbol(name, purchaseDate):

    crc = binascii.crc32(name.encode("utf-8")) & 0xffffffff
    vs = "%06d%s" % (100000 + crc % 900000, vsSuffix(purchaseDate))
    return vs


#
# jmeno bez distribucniho uzlu, aby se VS nemenil pri presunu do jineho uzlu
# "1PK2 - Jan Novak" -> "Jan Novak"
# doplnek za jmenem zustava: "1PK2 - Jan Novak - bratr 1" -> "Jan Novak - bratr 1"
# deli se podle " - " (s mezerami), takze "Eva Novakova-Svobodova" zustane cele
#
def personName(name):

    if " - " in name:
        return name.split(" - ", 1)[1].strip()
    return name.strip()


#
# spocitani objednavek
# vraci: dict kupujicich + info + jejich objednavky
# { jmeno: {name, weight, totalPrice, listPrice, buyPrice, sellPrice, packingPrice, extraPrice, orders:[{}, ...]}, ... }
# purchaseDate: datum nakupu pro variabilni symbol (purchase.getDate)
#
def calculateBuyerBills(orders, purchaseDate):

    print("VS konci %s (RRMM z data nakupu %s)" % (vsSuffix(purchaseDate), purchaseDate.strftime("%d.%m.%Y")))
    result = {}

    # projed vsechny lidi {jmeno: [{objednavka1}, ...], ...}
    for n in list(orders.keys()):

        res = { "name": n,
                "nameAscii": util.removeDiacritics(n),
                "orders": orders[n],
                "varSymbol": varSymbol(personName(n), purchaseDate), }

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
            elif o["unit"] == "ks" and "unitWeight" in o["priceEntry"]:
                res["total"]["weight"] = res["total"]["weight"] + o["quantity"] * o["priceEntry"]["unitWeight"]
                res[vomo]["weight"] = res[vomo]["weight"] + o["quantity"] * o["priceEntry"]["unitWeight"]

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
            # klasicke zaokrouhleni na cele koruny
            #res[x]["totalPriceRounded"] = buyprice.roundHalfUp(res[x]["totalPrice"])
            # na cele koruny dolu
            #res[x]["totalPriceRounded"] = math.floor(round(res[x]["totalPrice"], 2))
            # na cele desetikoruny dolu (round(x,2) nejdriv na 2 desetinna mista až a pak na cele koruny - obrana proti číslům na zlomu)
            res[x]["totalPriceRounded"] = math.floor(round(res[x]["totalPrice"], 2) / 10.0) * 10
        
        result[n] = res

    return result


import jinja2


#
# vytiskni formatovany text pres jinja sablonu
# vstup: buyers=dict {jmeno: {}...}, template=nazev souboru se sablonou
#
def renderOutput(buyers, template):
    
    output = ""

    # číslo účtu je v samostatném souboru account.py, který se necommituje
    try:
        import account
    except ModuleNotFoundError:
        sys.exit("FATAL: chybí soubor account.py s číslem účtu. "
                "Zkopíruj example/account.py do hlavní složky a vyplň v něm svůj účet.")

    fd = open(template, "r")
    #templ = jinja2.Template(str(fd.read(), "utf-8"))
    templ = jinja2.Template(fd.read())
    fd.close()

    # hodnoty spolecne pro vsechny kupujici
    # konstantni symbol pro QR platbu (prazdny = v QR nebude)
    constSymbol = getattr(account, "constSymbol", "")
    if not constSymbol:
        print("VAROVÁNÍ: v account.py chybí constSymbol, QR platba bude bez konstantního symbolu.", file=sys.stderr)
    templ.globals.update(accountNumber=account.accountNumber, bankCode=account.bankCode,
                         constSymbol=constSymbol)

    # projed vsechny lidi {jmeno: [{objednavka1}, ...], ...}
    buyerkeys = list(buyers.keys())
    buyerkeys.sort()
    for n in buyerkeys:

        b = buyers[n]
        #print(b.keys())
        #print(b)
        #print()

        # vytvor nice polozky pro baleni a balne
        for o in b["orders"]:
            packageCounts = {}
            packingPriceCounts = {}
            #print ""
            #print "ORDER:", o
            if not "packages" in o:
                print("\nERR: item '%s' nenalezen v ceniku:\n" \
                        "ERR: %s" % (o["item"], o))

                o["comment"] = o["comment"] + "*** ČAJ NENALEZEN V CENÍKU ***"
                o["priceEntry"] = { "item": o["item"],
                         "price": 0.0,
                         "line": o["line"],
                         "description": o["description"],
                         "unit": o["unit"]}
                o["sellTotal"] = { "unitPrice": 0.0,
                         "sellPrice": 0.0,
                         "totalPrice": 0.0,
                         "packingPrice": 0.0,
                         "extraPrice": 0.0 }
            else:
                for p in o["packages"]:
                    packageCounts[p["quantity"]] = packageCounts.get(p["quantity"], 0) + 1
                    packingPriceCounts[p["sell"]["packingPrice"]] = packingPriceCounts.get(p["sell"]["packingPrice"], 0) + 1

                if o["sellTotal"]["extraPrice"] > 0.0:
                    packingPriceCounts[o["sellTotal"]["extraPrice"]] = packingPriceCounts.get(o["sellTotal"]["extraPrice"], 0) + 1

            # nice pack
            t = ""
            keys = list(packageCounts.keys())
            keys.sort(reverse = True)
            for i in keys:
                if len(t) > 0:
                    t = t + ", "
                if i == "vzorek":
                    t = t + "%dx%s" % (packageCounts[i], i)
                else:
                    t = t + "%dx%d%s" % (packageCounts[i], i, o["unit"])
            o["nicePackages"] = t

            # nice packingprice
            t = ""
            keys = list(packingPriceCounts.keys())
            keys.sort(reverse = True)
            for i in keys:
                if i == 0.0:
                    continue #preskoc nulove polozky
                if len(t) > 0:
                    t = t + ", "
                if packingPriceCounts[i] == 1:
                    t = t + "%.2f" % (i) #zjednodusene
                else: 
                    t = t + "%dx%.2f" % (packingPriceCounts[i], i)
            o["nicePackingPrice"] = t

            # sort key
            #print str(o)
            # VO, MO, vzorky - každé podle čísla čaje s vynecháním prázných
            sk = ""
            if "wholesale" in o and o["wholesale"] and o["unit"] != "vzorek" and o["quantity"] > 0:
                sk = "1_" + o["item"] + str(999999 - o["quantity"])
            elif "wholesale" in o and not o["wholesale"] and o["unit"] != "vzorek" and o["quantity"] > 0:
                sk = "2_" + o["item"] + str(999999 - o["quantity"])
            elif o["unit"] == "vzorek":
                sk = "3_" + o["item"]
            else:
                sk = "4_" + o["item"]
            # alternativa - jen podle čísla čaje včetně prázdných,
            # u stejného čaje větší množství první (kód ASC, množství DESC)
            sk = (o["item"], -o["quantity"])

            o["sortKey"] = sk

        # vyrendruj jednoho cloveka
        #xxx= templ.render(b)
        #output=output+xxx
        #print(xxx)
        #print()
        output = output + templ.render(b)

    return output


import purchase
import matchorders
import packages
import buyprice
import sellprice


# test
if __name__ == "__main__":

    d = purchase.getDirFromArgs("Vyúčtování nákupu: billing-output.html a mo-labels-output.txt zapíše do složky nákupu, průběh a součty vypíše na standardní výstup.")
    pricesVO, pricesMO, orders = purchase.loadInputs(d, withPackingPrices=True)

    print("\n============================== zpracovani objednavek ====================================")
    items = matchorders.matchOrders(orders, pricesVO, pricesMO)

    print("\n============================== estimate baleni ====================================")
    packages.estimatePackages(items)

    print("\n============================== vypocteni kupni ceny ====================================")
    buyprice.calculateBuyPrices(items)

    print("\n============================== vypocteni prodejni ceny ====================================")
    sellprice.calculateSellPrices(items)

    print("\n============================== secteni objednavek kazdeho cloveka ====================================")
    # orders a items sdili stejne dicty objednavek (matchOrders je do items nekopiruje),
    # takze vysledky predchozich kroku nad items (packages, buy, sell, sellTotal) jsou i v orders
    buyers = calculateBuyerBills(orders, purchase.getDate(d))


    print("\n============================== vypis vysledku ====================================")

    ## vytiskni MD text
    #output = renderOutput(buyers, "billing-template.md")
    #fd = open("billing-output.md", "w")
    #fd.write(output.encode("utf-8"))
    #fd.close()

    # vytiskni HTML text
    output = renderOutput(buyers, "billing-template.html")
    fd = open(os.path.join(d, "billing-output.html"), "w")
    #fd.write(output.encode("utf-8"))
    fd.write(output)
    fd.close()

    # vygeneruj texty pro MO nalepky
    output = renderOutput(buyers, "mo-labels-template.txt")
    fd = open(os.path.join(d, "mo-labels-output.txt"), "w")
    #fd.write(output.encode("utf-8"))
    fd.write(output)
    fd.close()


    print("Vystupy zapsany do %s: billing-output.html, mo-labels-output.txt" % d)
    print()

    stats = {}
    for i in ("vo", "mo"):
        stats[i] = { "weight": 0, "orderCount": 0, "packageCount": 0, "listPrice": 0.0, "buyPrice": 0.0, "packingPrice": 0.0, "totalPrice": 0.0 }


    # projed vsechny lidi {jmeno: [{objednavka1}, ...], ...}
    buyerkeys = list(buyers.keys())
    buyerkeys.sort()
    for n in buyerkeys:

        b = buyers[n]

        print("== %s (vaha=%s kg, cena=%.2f Kc) ==" % (n, str(b["total"]["weight"] / 1000.0), b["total"]["totalPrice"]))
        for o in b["orders"]:

            if "packages" not in o:
                # pravdepodobne vynechana polozka z objednavky
                continue #preskoc

            if o["wholesale"]:
                vomo = "VO"
            else:
                vomo = "MO"

            print("    %s - %d%s - %s - cena:%.2f - caj:%.2f, balne:%.2f, extra:%.2f - %s" \
                    % (o["item"], o["quantity"], o["unit"], vomo, o["sellTotal"]["totalPrice"], \
                    o["sellTotal"]["sellPrice"], o["sellTotal"]["packingPrice"], o["sellTotal"]["extraPrice"], \
                    o["priceEntry"]["description"]))

        # pricti do celkove statistiky 
        for i in ("vo", "mo"):
            for j in ("weight", "orderCount", "packageCount", "listPrice", "buyPrice", "packingPrice", "totalPrice"):
                stats[i][j] = stats[i][j] + b[i][j]

        print("")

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
    # neni v predeslych souctech, protoze se agreguje podle jednotlivych lidi a jejich zaokrouhlenych cen. nesouvisi s balicky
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

