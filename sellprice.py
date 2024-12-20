#!/usr/bin/env python
# -*- coding: utf-8 -*-
#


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
            #print "\n--", o
            for p in o["packages"]:
                #print p

                # ruzne stanoveni prodejni ceny pro VO a MO polozky
                if items[ik]["wholesale"]:
                    # velkoobchod
                    if o["unit"] == "vzorek":
                        sell = { "sellPrice": 0.0,
                                "unitPrice": 0.0 }
                    elif o["unit"] == "g":
                        # slevu 3% si necham pro sebe - pocitat z cenikove ceny
                        sell = { "sellPrice": p["buy"]["listPrice"],
                                "unitPrice": p["buy"]["listPrice"] * 100.0 / p["quantity"] }
                    else:
                        # VO prodej na kusy, slevu %3 schovat
                        sell = { "sellPrice": p["buy"]["listPrice"],
                                "unitPrice": p["buy"]["listPrice"] / p["quantity"] }
                else:
                    # maloobchod - prodava se trochu jako krabice (na kusy)
                    if o["unit"] == "vzorek":
                        sell = { "sellPrice": 0.0,
                                "unitPrice": 0.0 }
                    elif o["unit"] == "g":
                        # slevu 20% z MO listprice nechat kupujicimu - pocitat z buyprice
                        sell = { "sellPrice": p["buy"]["buyPrice"],
                                "unitPrice": p["buy"]["buyPrice"] * 100.0 / p["quantity"] }
                    else:
                        # MO prodej na kusy
                        sell = { "sellPrice": p["buy"]["buyPrice"],
                                "unitPrice": p["buy"]["buyPrice"] / p["quantity"] }

                # uloz k package
                p["sell"] = sell


        # rozpocitej balne podle toho kolik kdo objednal
        if items[ik]["wsLevel"] == 2:
            # vsem ve skupine sniz primerene balne o jedno zdarma
            # rozpocitavat se bude pouze mezi lidma s nejvyssim WS levelem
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
            # bylo balne 48 Kc - rozpoocitej to mezi vsechny lidi podle hmotnosti (jako kdyby to zvysilo cenu caje)
            # cena caje se zvysi o rozdil 48 - cena prvniho (nejvetsiho) pytliku
            # rozpocitavat se bude na vsechny protoze vsichni tezi z lepsi ceny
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
        oidx = 0
        for o in items[ik]["orders"]:
            # projed vsechny balicky caje v kazde objednavce
            total = { "sellPrice": 0.0, "packingPrice": 0.0, "unitPrice": 0.0, "extraPrice": 0.0, "totalPrice" : 0.0 }
            for p in o["packages"]:
                # pricti kazdou polozku do total
                total["sellPrice"] = total["sellPrice"] + p["sell"]["sellPrice"]
                total["packingPrice"] = total["packingPrice"] + p["sell"]["packingPrice"] #balne-bez slevy
                total["unitPrice"] = p["sell"]["unitPrice"] #toto se nescita, toto je idenpotentni

            # pridej extra 10 Kc pro kazdou polozku objednavky mimo vzorku
            if o["unit"] != "vzorek" and o["quantity"] > 0:
                # rozpocitat 10 kc mezi vsechny caje jednoho uzivatele
                # spocitej pocet objednavek stejneho caje stejneho kupujiciho
                n = 0
                for i in items[ik]["orders"]:
                    if i["unit"] != "vzorek" and i["quantity"] > 0 \
                            and i["item"] == o["item"] \
                            and i["name"] == o["name"]:
                        n = n + 1
                # rozpocitej desetikorunu mezi vsechny polozky
                total["extraPrice"] = 10.0 / n
                """ 
                # udelej slevu kupujicim - nepocitat 10 kc za kazdou polozku ale za kazdy caj, takze vice baliku stejneho caje bude jen za 10 kc
                # zkontroluj jestli aktualni polozka objednavky (o) ma kod ktery nebyl v predchozich polozkach + stejny kupujici
                i = 0
                while i < oidx:
                    if items[ik]["orders"][i]["item"] == o["item"] \
                            and items[ik]["orders"][i]["name"] == o["name"]:
                        # stejny caj stejneho kupujiciho uz byl v nektere drivejsi polozce objednavky, zastav hledani
                        break
                    i = i + 1
                # pokud nebyl nalezen stejny caj stejneho kupujiciho v drivejsi polozce, dej 10 Kc extra fee
                if i >= oidx:
                    total["extraPrice"] = 10.0
                """
            else:
                # objednavka je vzorek nebo nulovy objem
                # nastav pro info do unitPrice cenikovou cenu, aby bylo videt jak drahy je to caj
                # VO cena bude spravne, ale pokud pujde o MO, tak nebude aplikovana 20% sleva!!!
                if o["priceList"]["unit"] == "g":
                    total["unitPrice"] = o["priceList"]["price"] / 10.0 #cena za 100g
                else:
                    total["unitPrice"] = o["priceList"]["price"] #cena za 1 ks

            # sum
            total["totalPrice"] = total["sellPrice"] + total["packingPrice"] + total["extraPrice"]
            o["sellTotal"] = total

            # zvedni index objednavky
            oidx = oidx + 1

    return items



import pricelist
import orders
import matchorders
import packages
import buyprice


# test
if __name__ == "__main__":

    print "\n============================== nacitani ceniku ===================================="
    priceListVO = pricelist.readPriceList("vo-cenik.txt")
    priceListVO.update(pricelist.packingPriceList)

    priceListMO = pricelist.readPriceList("mo-cenik.txt")
    pricelist.fillMissingItems(priceListVO, priceListMO)

    print "\n============================== nacitani objednavek ===================================="
    orders = orders.readOrders("objednavka.txt")

    print "\n============================== zpracovani objednavek ===================================="
    items = matchorders.matchOrders(orders, priceListVO, priceListMO)

    print "\n============================== estimate baleni ===================================="
    packages.estimatePackages(items)

    print "\n============================== vypocteni kupni ceny ===================================="
    buyprice.calculateBuyPrices(items)

    print "\n============================== vypocteni prodejni ceny ===================================="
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
        if items[ik]["wsLevel"] == 0:
            vomo = "maloobchod"
        elif items[ik]["wsLevel"] == 1:
            vomo = "VELKOOBCHOD s BALNYM"
        elif items[ik]["wsLevel"] == 2:
            vomo = "VELKOOBCHOD"

        print ( "== %s - %s (%s, VOprice=%d, quantity=%d%s) ==" \
                % (ik, items[ik]["priceList"]["description"], \
                vomo, priceListVO[ik]["price"], \
                items[ik]["quantity"], priceListVO[ik]["unit"]) ).encode("utf-8")

        for o in items[ik]["orders"]:

            #print "   %s" % (str(o))

            # pocitani statistik
            if items[ik]["wholesale"]:
                s = stats["vo"]
            else:
                s = stats["mo"]

            if o["unit"] == "g":
                s["weight"] = s["weight"] + o["quantity"]
            elif o["unit"] == "ks" and "unitWeight" in priceListVO[ik]:
                s["weight"] = s["weight"] + o["quantity"] * priceListVO[ik]["unitWeight"]


            # napis pro VO level
            if o["wsLevel"] == 0:
                vo = ""
            elif o["wsLevel"] == 1:
                vo = " - (VO mnozstvi s BALNYM)"
            elif o["wsLevel"] == 2:
                vo = " - (VO mnozstvi)"

            if o["unit"] == "vzorek":
                # vzorek
                print ( "   %s - %s" % (o["unit"], o["name"]) ).encode("utf-8")
                for p in o["packages"]:
                    print "      [%s] - balne:%.2f - cenik:%.2f - unit:%.2f - nakup:%.2f - prodej:%.2f" \
                            % (p["quantity"], p["sell"]["packingPrice"], p["buy"]["listPrice"], p["sell"]["unitPrice"], \
                            p["buy"]["buyPrice"], p["sell"]["sellPrice"])
            else:
                # normalni polozka
                #print o
                print ("   %d%s - %s - totalPrice:%.2f, prodej:%d, balne:%d, extra:%d %s" % (o["quantity"], o["unit"], o["name"], \
                        o["sellTotal"]["totalPrice"], o["sellTotal"]["sellPrice"], o["sellTotal"]["packingPrice"], \
                        o["sellTotal"]["extraPrice"], vo) ).encode("utf-8")

                # vypis package
                for p in o["packages"]:
                    print "      [%d] - balne:%.2f - cenik:%.2f - unit:%.2f - nakup:%.2f - prodej:%.2f" \
                            % (p["quantity"], p["sell"]["packingPrice"], p["buy"]["listPrice"], p["sell"]["unitPrice"], \
                            p["buy"]["buyPrice"], p["sell"]["sellPrice"])

                    # secti hodnotu objednavek
                    s["listPrice"] = s["listPrice"] + p["buy"]["listPrice"]
                    s["buyPrice"] = s["buyPrice"] + p["buy"]["buyPrice"]

            # preskoc "balne" polozky - jsou jiz rozpocitane u prodejnich cen
            if ik not in ("999-443", "999-498"):
                # secti pocet objednavek
                s["orderCount"] = s["orderCount"] + 1
                s["packageCount"] = s["packageCount"] + len(o["packages"]) #vcetne vzorku
                s["totalPrice"] = s["totalPrice"] + o["sellTotal"]["totalPrice"]


    print "\n====================================================================="
    for i in ("vo", "mo"):
        print "%s: Celkova vaha caju: %s kg" % (i.upper(), str(stats[i]["weight"] / 1000.0))
        print "%s: Pocet aktivnich radku v objednavkach: %d" % (i.upper(), stats[i]["orderCount"])
        print "%s: Pocet kusu zbozi: %d" % (i.upper(), stats[i]["packageCount"])
        print "%s: Celkova kupni cena podle ceniku: %.2f Kc" % (i.upper(), stats[i]["listPrice"])
        print "%s: Celkova kupni cena po sleve: %.2f Kc" % (i.upper(), stats[i]["buyPrice"])
        print "%s: Celkova prodejni cena: %.2f Kc" % (i.upper(), stats[i]["totalPrice"])
        print "-----"
    print (stats["vo"]["totalPrice"] - stats["vo"]["buyPrice"]) + (stats["mo"]["totalPrice"] - stats["mo"]["buyPrice"])
    print ""

# end.

