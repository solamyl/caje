#!/usr/bin/env python3
# -*- coding: utf-8 -*-
#

import config
import itemkey
import packages
import decimal


#
# zaokrouhleni na cele Kc postaru (0.5 nahoru), jako Python 2 a cajovna
# (python3 round() zaokrouhluje 0.5 k sudemu cislu: 178.5 => 178)
#
def roundHalfUp(x):

    # 1) nejdriv zaokrouhlit na halere
    # ceny jsou soucty float cisel (balne rozpocitane podle vahy, 10 Kc / n, ...)
    # a soucet, ktery ma byt presne na pulce, muze vyjit tesne pod ni,
    # napr. 3339.499999999999 misto 3339.5 => bez tohoto kroku by se zaokrouhlilo dolu
    x = round(x, 2)

    # 2) prevest na Decimal pres text (repr), aby se nepretahla nepresnost float cisla
    # (Decimal(0.1) primo z floatu je 0.1000000000000000055..., Decimal("0.1") je presne 0.1)
    d = decimal.Decimal(repr(x))

    # 3) zaokrouhlit na cele Kc, pulka vzdy nahoru
    d = d.quantize(decimal.Decimal("1"), rounding=decimal.ROUND_HALF_UP)

    return float(d)


#
# rozhodnuti o jestli se bude prodavat za VO ceny
# quantity: mnozstvi caje <int>
# priceListVOEntry: cenikova polozka caje z VO CENIKU!! <dict>
# vraci: 0=MO, 1=VO s balnym, 2=VO bez balneho
#
def getWholesaleLevel(quantity, priceListVOEntry):

    #
    # Čaje v cenách do 370 Kč/kg lze objednat v minimálním množství 1 kg.
    # Čaje v cenách od 370 Kč do 1.000 Kč/kg lze objednat 0,5 kg, přičemž balné činí 48,- Kč za každé balení.
    # Čaje v cenách od 1.000 Kč do 1.500 Kč/kg lze objednat 0,5 kg,
    # nad 1.500,- Kč/kg pak 300 g (případně originální balení), přičemž v těchto případech naše společnost neúčtuje žádné balné.
    # Pro čajové bonbony, kandovaný cukr a směsi koření platí stejné obchodní podmínky.
    # Minimální množství balených čajů a dóz určené k prodeji je stanoveno na 3 kusy od jednotlivého druhu
    # a velikosti bez ohledu na to, zda jsou dózy prázdné, či zda je v nich zabalen čaj.
    # U ostatních druhů volně sypaného zboží (ovocné a rostlinné čaje) je minimální množství jednoho druhu určené k odběru 1 kg.
    #

    vo = 0 #false by default

    # pokud je VO cena nula a MO je nenula => je to pouze MO prodej (porcovane puehry)
    if priceListVOEntry["price"] == 0.0:
        pass #pouze maloobchod

    # caje "teas by amana" (kod 9999-*)  se prodavaji pouze na kusy v MO a maji pouze MO cenu
    # do VO ceniku pro ne byla doplnena nula
    

    # prodej na kusy
    elif priceListVOEntry["unit"] in ("ks", "bal"):
        if quantity >= 3:
            vo = 2

    # prodej na vahu
    elif priceListVOEntry["unit"] == "g":

        # pokud je rostliny caj - kod 600-749
        if priceListVOEntry["item"][:2] in ("60", "61", "62", "63", "64", "65", "66", "67", "68", "69", "70", "71", "72", "73", "74"):
            # rostliny caj - VO pouze od 1 kg
            if quantity >= 1000:
                vo = 2

        else:
            # opravdovy caj
            # podle posledni objednavky to empiricky vypada ze VO zacina tolerantne uz od ceny 1497 Kc
            if priceListVOEntry["price"] >= 1497.0: #1500.0:
                if quantity >= 300:
                    vo = 2

            # jsou k nam tolerantni :-)
            elif priceListVOEntry["price"] >= 997.0: #1000.0:
                if quantity >= 500:
                    vo = 2

            elif priceListVOEntry["price"] >= 370.0:
                # <1kg je balne 48, >=1kg bez balneho
                # jsou k nam velmi tolerantni i na vaze
                if quantity >= 900: #1000:
                    vo = 2 #bez balneho
                elif quantity >= 500:
                    vo = 1 #balne 48 Kc

            else: #price < 370
                if quantity >= 1000:
                    vo = 2

    return vo


#
# rozhodnuti jestli se caj bude prodavat za velkoobchodni nebo maloobchodni cenu
# itemKey: cislo caje <string>
# quantity: mnozstvi caje <int>
# priceListVO: velkoobchodni cenik <dict>
#
# vraci: True=velkoobchod, False=maloobchod
#
def isWholesale(itemKey, quantity, priceListVO):

    if getWholesaleLevel(quantity, priceListVO[itemKey]) > 0:
        return True
    return False


#
# zjisteni jestli se bude platit balne 48 kc
# itemKey: cislo caje <string>
# quantity: mnozstvi caje <int>
# priceListVO: velkoobchodni cenik <dict>
#
# vraci: velikost balneho <float>
# 
def getPackingPrice(itemKey, quantity, priceListVO):

    # plati se jen pro VO caje v cenách od 370 Kč do 1.000 Kč/kg a hmotnost mensi nez 1kg
    if getWholesaleLevel(quantity, priceListVO[itemKey]) == 1:
        return config.packingPrice
    return 0.0


#
# vypocitej cenu ke vsem polozkam
# vstup: items dict s rozbalickovanim "packages", "packingPrice".
#
# vystup: stejny items dict, ale s nastavenou buyPrice u kazde polozky
#
def calculateBuyPrices(items):

    # nastav kazdemu baleni cenu podle ceniku, zaroven pocitej balne
    packingCount = {}

    # projed vsechny caje
    for ik in list(items.keys()):

        # zjisti jestli se bude platit balne 48 kc
        # wsLevel: 0=MO, 1=ano balne 48 Kc (VO), 2=cisty VO bez balneho
        # plati se jen pro VO caje v cenách od 370 Kč do 1.000 Kč/kg a hmotnost mensi nez 1kg
        if items[ik]["wholesale"]:
            items[ik]["wsLevel"] = getWholesaleLevel(items[ik]["quantity"], items[ik]["priceList"])
            if items[ik]["priceList"]["unit"] == "g":
                if items[ik]["wsLevel"] == 1:
                    firstPackingPrice = config.packingPrice
                else:
                    firstPackingPrice = 0.0
                #print "FPP", firstPackingPrice
        else:
            items[ik]["wsLevel"] = 0 #neni k dispozici VO cenik

        if ik == "601":
            print(ik, items[ik])
            print()

        # projed vsechny objednavky caje
        for o in items[ik]["orders"]:

            # spocti objem vsech objednavek stejneho caje od jednoho kupujiciho
            buyerQuantity = 0
            for i in items[ik]["orders"]:
                if i["name"] == o["name"]:
                    buyerQuantity = buyerQuantity + i["quantity"]

            # nastav wholesaleLevel pro pozdejsi rozuctovani balneho
            if items[ik]["wholesale"]:
                # nastav wholesale level ne podle baliku, ale podle toho kolik kupujici dohromady objednava
                #o["wsLevel"] = getWholesaleLevel(o["quantity"], items[ik]["priceList"])
                o["wsLevel"] = getWholesaleLevel(buyerQuantity, items[ik]["priceList"])
            else:
                o["wsLevel"] = 0 #neni k dispozici VO cenik
            #print "O, buyerQuantity, wsLevel:", o, buyerQuantity, wsLevel
            if ik == "601":
                print(f"O: {o}, buyerQuantity: {buyerQuantity}, wsLevel: {o['wsLevel']}")

            # projed vsechny balicky caje v kazde objednavce
            for p in o["packages"]:
                if o["unit"] == "vzorek":
                    buy = { "listPrice": 0.0,
                            "bagPrice": 0.0,
                            "packingPrice": 0.0 }
                    
                else:
                    # normalni zbozi
                    q = int(p["quantity"])

                    if o["unit"] == "g":
                        # prodej na vahu
                        # cenotvorba se lisi VO/MO
                        if items[ik]["wholesale"]:
                            # velkoobchod
                            buy = { "listPrice": items[ik]["priceList"]["price"] * q / 1000.0 } #cenik je v kg
                            if p["size"] == "large":
                                buy["bagPrice"] = config.largeBagPrice
                            elif p["size"] == "small":
                                buy["bagPrice"] = config.smallBagPrice

                            # nastav balne
                            if firstPackingPrice != None:
                                # prvni balne - budto 48 nebo nic
                                buy["packingPrice"] = firstPackingPrice
                                firstPackingPrice = None
                            else:
                                # druhy a dalsi balicek - cena podle pytliku
                                # UPDATE PODLE VYUCTOVANI Z OBCHODU: pokud clovek objednava vetsi mnozstvi nez se vejde do pytliku
                                # a pytliky jsou vytizene naplno, tak nepocitat kupujicimu balne
                                # (tezko rict jestli obchodu vydrzi tato zasada do budoucna - neodpovida totiz velkoobchodnim podminkam)
                                #
                                #if q < buyerQuantity and "maxLoad" in p and p["maxLoad"]:
                                #    buy["packingPrice"] = 0.0
                                #else:
                                #    buy["packingPrice"] = buy["bagPrice"]
                                #
                                # NEVYDRZELO
                                buy["packingPrice"] = buy["bagPrice"]

                        else:
                            # maloobchod, MO cenik plati od 100g vyse. pokud se kupuje 50g, pripocitava se 12 kc navic
                            # tvorba ceny plati pro celkovy objem caje, ne podle toho jak je nasekane do pytliku
                            if ik == "601":
                                print(f"cenik: {items[ik]['priceList']}")
                                print(f"q: {q}")
                                print(f"cena: {items[ik]['priceList']['price'] * q / 1000.0}")
                                print()
                            buy = { "listPrice": items[ik]["priceList"]["price"] * q / 1000.0, #cenik je v kg
                                    "bagPrice": 0.0,
                                    "packingPrice": 0.0 }
                            if ik == "601":
                                print(f"buy struct: {buy}")
                                print(f"config: {config}")
                                print()
                            
                            ### @@@@ POZOR OBSOLETE KÓD S RŮZNOU CENOU PRO RŮZNÉ PYTLÍKY !!!!!
                            """
                            if o["quantity"] < config.smallBagMaxContent["default"] / 2:
                                # (test<50g) 10g baleni ma 20 Kc fee, ale to nepouzivame
                                # listprice zaokrouhlit na cele kc
                                buy["listPrice"] = round(buy["listPrice"]) + 20.0
                            elif o["quantity"] < config.smallBagMaxContent["default"]:
                                # (test<100g) 50g baleni ma navic 12 Kc fee a listprice zaokrouhlena na cele Kc
                                buy["listPrice"] = round(buy["listPrice"]) + 12.0
                            """

                            if o["quantity"] < 50: #jsme v modu units="g"
                                # (test<50g) 10g baleni ma 20 Kc fee, ale to nepouzivame
                                # listprice zaokrouhlit na cele kc
                                buy["listPrice"] = roundHalfUp(buy["listPrice"]) + 20.0
                            elif o["quantity"] < 100:
                                # (test<100g) 50g baleni ma navic 12 Kc fee a listprice zaokrouhlena na cele Kc
                                buy["listPrice"] = roundHalfUp(buy["listPrice"]) + 12.0

                    else:
                        # prodej na kusy
                        buy = { "listPrice": items[ik]["priceList"]["price"] * q,
                                "bagPrice": 0.0,
                                "packingPrice": 0.0 }

                # pridej info o nakupnich cenach k package
                #print "P", p
                #print "buy", buy
                #print ""
                if ik == "601":
                    print(f"P: {p}, buy: {buy}")
                    print()
                p["buy"] = buy

                # zaeviduj balne statistiku balnych
                # pricti +1 k pocetu balnych v dictu
                packingCount[buy["packingPrice"]] = packingCount.get(buy["packingPrice"], 0) + 1


    # balne pridej jako tri extra polozky
    # 999 00443 - plne balne < 1kg - 48 kc
    # 999 00443 - polovicni balne - 24 kc
    # 999 000498 - balne - sacek s polepkou - 15 kc
    print("packingCount{(cena: počet),}:", packingCount)

    q1 = packingCount.get(config.packingPrice, 0)
    q2 = packingCount.get(config.packingPrice / 2.0, 0) / 2.0 #prepocti na cela balna
    if q1 > 0 and config.packingPrice == config.smallBagPrice:
        q1 = 0
    if q2 > 0 and config.packingPrice / 2.0 == config.smallBagPrice:
        q2 = 0
    if q1 > 0 or q2 > 0:
        ik = itemkey.makeItemKey("999 00443")
        pl = pricelist.packingPriceList[ik]
        items[ik] = {
                "wholesale": True,
                "wsLevel": 2,
                "quantity": q1 + q2,
                "priceList": pl,
                "orders": [],
            }
    # "package" pro cele balne
    if q1 > 0:
        items[ik]["orders"].append( {
                "line": -1,
                "lineId": "",
                "name": pl["description"],
                "item": pl["item"],
                "description": pl["description"],
                "quantity": q1,
                "unit": pl["unit"],
                "wholesale": True,
                "wsLevel": 2,
                "priceList": pl,
                "packages": [ {
                    "quantity": q1,
                    "size": "",
                    "buy": {
                        "listPrice": q1 * pl["price"],
                        "bagPrice": 0.0,
                        "packingPrice": 0.0,
                    },
                }, ],
            } )
    # "package" pro polovicni balne
    if q2 > 0:
        desc2 = "poloviční %s (%dx)" % (pl["description"], packingCount[config.largeBagPrice])
        items[ik]["orders"].append( {
                "line": -1,
                "lineId": "",
                "name": desc2,
                "item": pl["item"],
                "description": desc2,
                "quantity": q2,
                "unit": pl["unit"],
                "wholesale": True,
                "wsLevel": 2,
                "priceList": pl,
                "packages": [ {
                    "quantity": q2,
                    "size": "",
                    "buy": {
                        "listPrice": q2 * pl["price"],
                        "bagPrice": 0.0,
                        "packingPrice": 0.0,
                    },
                }, ],
            } )

    q1 = packingCount.get(config.smallBagPrice, 0)
    if q1 > 0:
        ik = itemkey.makeItemKey("999 000498")
        pl = pricelist.packingPriceList[ik]
        items[ik] = {
                "wholesale": True,
                "wsLevel": 2,
                "quantity": q1,
                "priceList": pl,
                "orders": [ {
                    "line": -1,
                    "lineId": "",
                    "name": pl["description"],
                    "item": pl["item"],
                    "description": pl["description"],
                    "quantity": q1,
                    "unit": pl["unit"],
                    "wholesale": True,
                    "wsLevel": 2,
                    "priceList": pl,
                    "packages": [ {
                        "quantity": q1,
                        "size": "",
                        "buy": {
                            "listPrice": q1 * pl["price"],
                            "bagPrice": 0.0,
                            "packingPrice": 0.0,
                        },
                    }, ],
                }, ],
            }

    # aplikuj slevy
    # pokud je VO cena >= 7000 dej 3% slevu na vsechny VO polozky
    # fixni sleva 20% na vsechny MO polozky

    # spocti celkovou sumu VO objednavek
    voTotal = 0.0
    for ik in list(items.keys()):
        # kdyz je VO item
        if items[ik]["wholesale"]:
            # projed vsechny objednavky caje
            for o in items[ik]["orders"]:
                # projed vsechny nakupni ceny kazde objednavky
                # packingPrice uz je zapocitane jako samostatna polozka objednavky
                for p in o["packages"]:
                    voTotal = voTotal + p["buy"]["listPrice"]

    if voTotal >= 7000:
        print("INFO: celkova suma VO polozek %.2f Kc, pocitam slevu 3%%" % voTotal)
        vo3pctSale = True
    else:
        print("INFO: celkova suma VO polozek %.2f Kc, BEZ slevy 3%%" % voTotal)
        vo3pctSale = False

    if voTotal < 2000:
        print("ERR: nedostatecna velikost objednavky %.2f Kc (< 2000 Kc) pro velkoobchodni prodej!!" % voTotal)

    # projed vsechny caje
    for ik in list(items.keys()):
        # projed vsechny objednavky caje
        for o in items[ik]["orders"]:
            # projed vsechny nakupni ceny kazde objednavky
            for p in o["packages"]:
                if items[ik]["wholesale"]:
                    # velkoobchod
                    if vo3pctSale:
                        p["buy"]["buyPrice"] = p["buy"]["listPrice"] * 0.97 #sleva 3%
                    else:
                        p["buy"]["buyPrice"] = p["buy"]["listPrice"]
                else:
                    # maloobchod - sleva 20%
                    p["buy"]["buyPrice"] = p["buy"]["listPrice"] * 0.8

    return items



import pricelist
import orders
import matchorders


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
    calculateBuyPrices(items)


    #print items

    print("\n============================== vypis vysledku ====================================")
    stats = {}
    for i in ("vo", "mo"):
        stats[i] = { "weight": 0, "orderCount": 0, "packageCount": 0, "listPrice": 0.0, "buyPrice": 0.0 }

    itemkeys = list(items.keys())
    itemkeys.sort()
    for ik in itemkeys:

        print()
        #print str(items[ik])

        # napis pro VO level
        if items[ik]["wsLevel"] == 0:
            vomo = "maloobchod"
        elif items[ik]["wsLevel"] == 1:
            vomo = "VELKOOBCHOD s BALNYM"
        elif items[ik]["wsLevel"] == 2:
            vomo = "VELKOOBCHOD"


        print("== %s - %s (%s, VOprice=%d, quantity=%d%s) ==" \
                % (ik, items[ik]["priceList"]["description"], \
                vomo, priceListVO[ik]["price"], \
                items[ik]["quantity"], priceListVO[ik]["unit"]))

        for o in items[ik]["orders"]:

            #print "   %s" % (str(o))

            # pocitani statistik
            if items[ik]["wholesale"]:
                s = stats["vo"]
            else:
                s = stats["mo"]

            if o["unit"] == "g":
                s["weight"] = s["weight"] + o["quantity"]
            elif o["unit"] == "ks" and "unitWeight" in o["priceList"]:
                s["weight"] = s["weight"] + o["quantity"] * o["priceList"]["unitWeight"]

            # napis pro VO level
            if o["wsLevel"] == 0:
                vo = ""
            elif o["wsLevel"] == 1:
                vo = " - (VO mnozstvi s BALNYM)"
            elif o["wsLevel"] == 2:
                vo = " - (VO mnozstvi)"


            if o["unit"] == "vzorek":
                print("   %s - %s" % (o["unit"], o["name"]))
                for p in o["packages"]:
                    print("      [%s] - balne:%.2f - cenik:%.2f - nakup:%.2f" \
                            % (p["quantity"], p["buy"]["packingPrice"], p["buy"]["listPrice"], p["buy"]["buyPrice"]))
            else:
                #print o
                print("   %d%s - %s%s" % (o["quantity"], o["unit"], o["name"], vo))
                # vypis package
                for p in o["packages"]:
                    print("      [%d] - balne:%.2f - cenik:%.2f - nakup:%.2f" \
                            % (p["quantity"], p["buy"]["packingPrice"], p["buy"]["listPrice"], p["buy"]["buyPrice"]))

                    # secti hodnotu objednavek
                    s["listPrice"] = s["listPrice"] + p["buy"]["listPrice"]
                    s["buyPrice"] = s["buyPrice"] + p["buy"]["buyPrice"]

            # preskoc "balne" polozky - nejsou samostatna objednana polozka
            if ik not in ("999-443", "999-498"):
                # secti pocet objednavek
                s["orderCount"] = s["orderCount"] + 1
                s["packageCount"] = s["packageCount"] + len(o["packages"]) #vcetne vzorku
            

    print("\n=====================================================================")
    for i in ("vo", "mo"):
        print("%s: Celkova vaha caju: %s kg" % (i.upper(), str(stats[i]["weight"] / 1000.0)))
        print("%s: Pocet aktivnich radku v objednavkach: %d" % (i.upper(), stats[i]["orderCount"]))
        print("%s: Pocet kusu zbozi: %d" % (i.upper(), stats[i]["packageCount"]))
        print("%s: Celkova cena podle ceniku: %.2f Kc" % (i.upper(), stats[i]["listPrice"]))
        print("%s: Celkova cena po sleve: %.2f Kc" % (i.upper(), stats[i]["buyPrice"]))
        print("-----")
    print("")

# end.

