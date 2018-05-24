#!/usr/bin/env python
# -*- coding: utf-8 -*-
#


# kolik se vejde do maleho pytliku caje
smallPackageMaxContent = {
    "default": 100, # default mnozstvi, ostatni jsou vyjimky
    "150": 200, # assam khongea
    "213": 200, # dung ti
    "243-611": 50, # mao feng black tea
    "264": 200, # dragon bean
    "270": 50, # pai mu tan
    "271": 50, # silver needle
    "272": 50, # pai mu tany
    "273": 50,
    "274": 50,
    "275": 50, # da hong pao
    "281": 50,
    "282": 50, # bai cha
    "286": 200, # qing shuan king tie guanyin
    "288": 50, # phoenix dan cong
    "290": 200, # gunpowder
    "293": 200,
    "301": 150, # lung ching
    "302": 150,
    "303": 150,
    "304": 150, # lung ching shi feng
    "309": 150,
    "312": 200, # mini tuo cha
    "312-118": 200,
    "321": 200, # bancha
    "323": 250, # genmaicha
    "325": 250, # sencha kkh5
    "326": 300, # sencha
    "327": 200, # sencha hco
    "329": 250, # gyokuro
    "330": 250, # kukicha
    "334": 250,
    "335": 200, # sencha kagoshima
    "336": 250, # genmaicha
    "354": 50, # white monkey
    "363": 200, # green snail
    "366": 200, # black snail
    "374": 200, # green mist
    "379": 150, # puerh small leaf
    "380": 200, # king of puerh
    "383": 50, # huang shan mao feng
    "385": 200, # green mist
    "396": 50, # bai cha
    "398": 50, # snow buds
    "600": 200, # sun da capo
    "614": 250, # granny's garden
    "703": 200, # rooibos
    "709-734": 300, # yogi
    "707-342": 200, # le touareg
    "711": 200, # mate carnival
    "754": 50, # shui hsien
    "768": 50, # chiye dan cong
    "769": 50, # xi yang dan cong
}

# kolik caje se vejde maximalne do velkeho pytliku
largePackageMaxContent = {
    "default": 1000, # default mnozstvi standardni hustota caje
    "270": 500, # pai mu tan
    "323": 1500, # genmaicha
    "325": 1500, # sencha kkh5
    "326": 1500, # sencha ?
    "329": 1500, # gyokuro
    "330": 1500, # kukicha
    "334": 1500,
    "335": 1500, # sencha kagoshima
    "705": 500, # lemon grass
    "706": 500, # nana
}

# jake musi byt minimal mnozstvi aby se dalo dat do velkeho pytliku
largePackageMinContent = 200 #pro default hustotu caje


#
# podle vo/mo a jednotlivych objednavek odhadni rozbalickovani caju
# items: { itemKey:{ wholesale, quantity, orders:[{order1}, ...] }, ...}
#
# vraci stejny dict jako je na vstupu, akorat kazdy {order} je rozsireny o balickovani
#
def estimatePackages(items):

    # projdi vsechny caje v objednavkach
    for ik in items:

        ### setup pro konkretni typ caje
        # (pro VO) max objem maleho pytliku
        if ik in smallPackageMaxContent:
            smallPackMax = smallPackageMaxContent[ik]
        else:
            smallPackMax = smallPackageMaxContent["default"]

        # (pro VO) min objem velkeho pytliku
        largePackMin = largePackageMinContent
        # pokud objem maleho je vetsi nez hranice pro velky pytlik - tak posun hranici
        if smallPackMax >= largePackMin:
            # posun hranici velkeho pytliku aby zacinalo az za malym pytlikem
            largePackMin = smallPackMax + 1 #1g rozdil, neni hezke
        else:
            # pokud by byly 3 pytliky tak dat uz velky
            if 2 * smallPackMax < largePackMin:
                largePackMin = 2 * smallPackMax + 1

            """
            # pro ridke caje uprav primerene min hranici velkeho pytliku
            density = float(smallPackMax) / smallPackageMaxContent["default"]
            if density < 1:
                # v obchode to delaji pocitove - neni to 100% podle hustoty, ale spis tak 75% vliv hustoty
                # uvidime jak to vyjde, kdyztak je potreba hybat prostrednim cislem 0.75
                largePackMin = largePackMin * (((density - 1.0) * 0.75) + 1.0)
            """

        # (pro VO) max objem velkeho pytliku
        #density = float(smallPackMax) / smallPackageMaxContent["default"]
        #largePackMax = density * largePackageMaxContent
        # preforcuj pripadne vypoctenou hodnotu
        if ik in largePackageMaxContent:
            largePackMax = largePackageMaxContent[ik]
        else:
            largePackMax = largePackageMaxContent["default"]

        # (pro MO) pouzij pouze default velikost a polovicni velikost pytliku
        smallPackDefault = smallPackageMaxContent["default"]
        smallPackHalf = smallPackDefault / 2
        if smallPackDefault > smallPackMax:
            smallPackDefault = smallPackMax

        # bude se caj prodavat za velkoobchodni nebo maloobchodni cenu?
        if items[ik]["wholesale"]:
            # === VELKOOBCHOD - urci baliky a balne

            # projed vsechny objednavky jednoho caje
            for o in items[ik]["orders"]:
                # zaloz struktury
                o["packages"] = []
            
                if o["unit"] == "g":
                    ### VO: caje prodavane na vahu
                    if o["quantity"] >= largePackMin:
                        # uz je dostatecne mnozstvi, dej velky pytlik
                        q = o["quantity"]
                        while q > 0:
                            if q >= largePackMax:
                                pack = {"quantity": largePackMax, "size": "large", "maxLoad": True }
                                o["packages"].append(pack)
                                q = q - largePackMax
                            else:
                                pack = {"quantity": q, "size": "large", "maxLoad": False }
                                o["packages"].append(pack)
                                q = 0

                    else:
                        # nasekat do malych pytliku
                        q = o["quantity"]

                        # preference 100+100 pred 150+50
                        smallPackMax2 = smallPackMax
                        # resit pouze pokud se nevejde cele mnozstvi rovnou do pytliku
                        if smallPackMax2 < q:
                            pomer = float(q) / smallPackMax
                            if pomer - int(pomer) > 0.0001:
                                # neni dobre delitelne - zkus delitelnost 100g
                                pomer = float(q) / smallPackageMaxContent["default"]
                                if pomer - int(pomer) < 0.0001:
                                    # lepsi pouzit default velikost nez max moznou
                                    smallPackMax2 = smallPackageMaxContent["default"]
                            
                        while q > 0:
                            if q >= smallPackMax2:
                                # pridej plny maly pytlik
                                pack = {"quantity": smallPackMax2, "size": "small", "maxLoad": False }
                                o["packages"].append(pack)
                                q = q - smallPackMax2
                            else:
                                # pridej zbytek
                                pack = {"quantity": q, "size": "small", "maxLoad": False }
                                o["packages"].append(pack)
                                q = 0

                elif o["unit"] == "vzorek":
                    ### VO: vzorek
                    pack = {"quantity": "vzorek", "size": ""}
                    o["packages"].append(pack)

                else:
                    ### VO: caje prodavane na kusy
                    q = o["quantity"]
                    while q > 0:
                        # pridej 1 ks
                        pack = {"quantity": 1, "size": ""}
                        o["packages"].append(pack)
                        q = q - 1

        else:
            # === MALOOBCHOD - poskladej mnozstvi z 100g, 50g a 10g pytliku nebo jednotlivych ks, balne se nepocita
            for o in items[ik]["orders"]:
                # zaloz struktury
                o["packages"] = []

                if o["unit"] == "g":
                    ### MO: caje prodavane na vahu
                    q = o["quantity"]
                    while q > 0:
                        if q >= smallPackDefault:
                            # pridej 100g pytlik (nebo mensi pokud nejsou vetsi)
                            pack = {"quantity": smallPackDefault, "size": "small", "maxLoad": False }
                            o["packages"].append(pack)
                            q = q - smallPackDefault
                        elif q >= smallPackHalf:
                            # pridej 50g pytlik
                            pack = {"quantity": smallPackHalf, "size": "small", "maxLoad": False }
                            o["packages"].append(pack)
                            q = q - smallPackHalf
                        #elif q >= 10:
                        #    # nouzovka - pridej 10g pytlik
                        #    print "WARN: pouzivam 10g pytlik ???\nWARN:    %s" % (o) 
                        #    pack = {"quantity": smallPackHalf, "size": "small", "maxLoad": False }
                        #    o["packages"].append(pack)
                        #    q = q - 10
                        else:
                            # neco zbylo / nebylo delitelne 50g ??
                            print "ERR: mnozstvi caje nebylo delitelne %dg:\nERR:    %s" \
                                    % (smallPackHalf, o)
                            q = 0
 
                elif o["unit"] == "vzorek":
                    ### MO: vzorek caje
                    pack = {"quantity": "vzorek", "size": ""}
                    o["packages"].append(pack)

                else:
                    ### MO: caje prodavane na kusy
                    q = o["quantity"]
                    while q > 0:
                        # pridej 1 ks
                        pack = {"quantity": 1, "size": ""}
                        o["packages"].append(pack)
                        q = q - 1

    return items



import pricelist
import orders
import matchorders


# test
if __name__ == "__main__":

    print "\n============================== nacitani ceniku ===================================="
    priceListVO = pricelist.readPriceList("vo-cenik.txt")
    priceListMO = pricelist.readPriceList("mo-cenik.txt")

    print "\n============================== nacitani objednavek ===================================="
    orders = orders.readOrders("objednavka.txt")

    print "\n============================== zpracovani objednavek ===================================="
    items = matchorders.matchOrders(orders, priceListVO, priceListMO)

    print "\n============================== estimate baleni ===================================="
    estimatePackages(items)


    #print items

    print "\n============================== vypis vysledku ===================================="
    weight = 0
    orderCount = 0
    packageCount = 0

    itemkeys = items.keys()
    itemkeys.sort()
    for ik in itemkeys:

        print
        #print str(items[ik])

        # napis pro VO/MO
        if items[ik]["wholesale"]:
            vomo = "VELKOOBCHOD"
        else:
            vomo = "maloobchod"

        print ( "== %s - %s (%s, VOprice=%d, quantity=%d%s) ==" \
                % (ik, items[ik]["priceList"]["description"], \
                vomo, priceListVO[ik]["price"], \
                items[ik]["quantity"], priceListVO[ik]["unit"]) ).encode("utf-8")

        for o in items[ik]["orders"]:
            #print "   %s" % (str(o))

            orderCount = orderCount + 1
            packageCount = packageCount + len(o["packages"])

            if o["unit"] == "g":
                weight = weight + o["quantity"]
            elif o["unit"] == "ks" and "unitWeight" in priceListVO[ik]:
                weight = weight + o["quantity"] * priceListVO[ik]["unitWeight"]

               
            if o["unit"] == "vzorek":
                print "   %s - balicky: %s - %s" \
                        % (o["unit"], str(o["packages"]), o["name"])
            else:
                print "   %d%s - balicky: %s - %s" \
                        % (o["quantity"], o["unit"], str(o["packages"]), \
                        o["name"])

    print ""
    print "================================================================="
    print "Celkova vaha caju: %s kg" % str(weight / 1000.0)
    print "Pocet aktivnich radku v odjednavkach: %d" % (orderCount)
    print "Pocet kusu zbozi: %d" % (packageCount)
    print ""
 
# end.

