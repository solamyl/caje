#!/usr/bin/env python3
# -*- coding: utf-8 -*-
#

import config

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
        if ik in config.smallPackageMaxContent:
            smallPackageMax = config.smallPackageMaxContent[ik]
        else:
            smallPackageMax = config.smallPackageMaxContent["default"]

        # (pro VO) max objem velkeho pytliku
        if ik in config.largePackageMaxContent:
            largePackageMax = config.largePackageMaxContent[ik]
        else:
            largePackageMax = config.largePackageMaxContent["default"]

        # bude se caj prodavat za velkoobchodni nebo maloobchodni cenu?
        # nove v baleni mezi VO a MO uz neni rozdil!!

        # projed vsechny objednavky jednoho caje
        for o in items[ik]["orders"]:
            # zaloz struktury
            o["packages"] = []
            
            if o["unit"] == "g":
                ### VO: caje prodavane na vahu
                q = o["quantity"]
                while q > 0:
                    if q >= largePackageMax:
                        pack = {"quantity": largePackageMax, "size": "large", "maxLoad": True }
                        o["packages"].append(pack)
                        q = q - largePackageMax
                    else:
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

    return items



import purchase
import matchorders


# test
if __name__ == "__main__":

    d = purchase.getDirFromArgs("Rozdělení čajů nákupu do pytlíků.")
    pricesVO, pricesMO, orders = purchase.loadInputs(d)

    print("\n============================== zpracovani objednavek ====================================")
    items = matchorders.matchOrders(orders, pricesVO, pricesMO)

    print("\n============================== estimate baleni ====================================")
    estimatePackages(items)


    #print items

    print("\n============================== vypis vysledku ====================================")
    weight = 0
    orderCount = 0
    packageCount = 0

    itemkeys = list(items.keys())
    itemkeys.sort()
    for ik in itemkeys:

        print()
        #print str(items[ik])

        # napis pro VO/MO
        if items[ik]["wholesale"]:
            vomo = "VELKOOBCHOD"
        else:
            vomo = "maloobchod"

        print("== %s - %s (%s, VOprice=%d, quantity=%d%s) ==" \
                % (ik, items[ik]["priceEntry"]["description"], \
                vomo, pricesVO[ik]["price"], \
                items[ik]["quantity"], pricesVO[ik]["unit"]))

        for o in items[ik]["orders"]:
            #print "   %s" % (str(o))

            orderCount = orderCount + 1
            packageCount = packageCount + len(o["packages"])

            if o["unit"] == "g":
                weight = weight + o["quantity"]
            elif o["unit"] == "ks" and "unitWeight" in pricesVO[ik]:
                weight = weight + o["quantity"] * pricesVO[ik]["unitWeight"]

               
            if o["unit"] == "vzorek":
                print("   %s - balicky: %s - %s" \
                        % (o["unit"], str(o["packages"]), o["name"]))
            else:
                print("   %d%s - balicky: %s - %s" \
                        % (o["quantity"], o["unit"], str(o["packages"]), \
                        o["name"]))

    print("")
    print("=================================================================")
    print("Celkova vaha caju: %s kg" % str(weight / 1000.0))
    print("Pocet aktivnich radku v odjednavkach: %d" % (orderCount))
    print("Pocet kusu zbozi: %d" % (packageCount))
    print("")
 
# end.

