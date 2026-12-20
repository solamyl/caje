#!/usr/bin/env python3
# -*- coding: utf-8 -*-
#


# nastavení velikosti pytlíků a kolik se do nich vejde čaje
# už může být trochu obsolete, jak se mění čaje pod stejným kódem

"""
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
"""

# předchozí nastavení už je obsolete, dneska už všechno dávají
# do menších nebo větších pytlíků, které všechny stojí stejně

# kolik se vejde do maleho pytliku caje
# většinou to sekají po 1 kg
smallPackageMaxContent = {
    "default": 1000, # default mnozstvi, ostatni jsou vyjimky
}

# kolik caje se vejde maximalne do velkeho pytliku
# viděl jsem i 3-5 kg pytle, které jsou hodně velké
largePackageMaxContent = {
    "default": 5000, # default mnozstvi standardni hustota caje
}



# pri cenotvorbe je potreba rozlisovat dva instituty:
# (1) balne, ktere se bud plati (48 kc) nebo neplati na prvnim balicku caje a pak
# (2) cenu pytliku, ktera se plati u kazdeho dalsiho baleni stejneho caje

# balne Kc
#packingFeePrice = 48.0
#packingFeePrice = 15.0 #dnes nakupujeme levne bez plneho balneho.
packingFeePrice = 0.0 #UŽ ASI ZADARMO BEZ BALNEHO???

# cena pytliku
smallPackagePrice = 15.0
#largePackagePrice = packingFeePrice / 2
largePackagePrice = 15.0 #zlevnene od listopad 2018

# kody polozek balneho v ceniku cajovny (prices.packingPricesVO, buyprice)
packingFeeCode = "999 00443"   # balne < 1 kg (plne i polovicni)
packageCode = "999 000498"     # balne - sacek s polepkou (balicek caje, cca 100 g)


# slozka nakupu: symlink na slozku YYYYMMDD aktualniho nakupu (jiny nakup: parametr --nakup)
purchaseLink = "current"

# vstupni soubory ve slozce nakupu se hledaji podle prefixu, bez ohledu na diakritiku
# a velka/mala pismena (napr. "objednávka čajů - podzim 2026.txt"); musi byt prave jeden
# seznam vzoru = poradi priority: objednavka z xlsx, jen kdyz xlsx neni, tak txt export
inputFiles = {
    "vo": "vo-cenik*.txt",
    "mo": "mo-cenik*.txt",
    "objednavka": ["objednav*.xlsx", "objednav*.txt"],
}


# test
if __name__ == "__main__":

    print(f"Max obvyklý obsah malého pytlíku: {smallPackageMaxContent['default']}g")
    print(f"Max obvyklý obsah velkého pytlíku: {largePackageMaxContent['default']}g")
    print(f"Plné balné: {packingFeePrice} Kč")
    print(f"Malý pytlík: {smallPackagePrice} Kč")
    print(f"Velký pytlík: {largePackagePrice} Kč")
    print(f"Kódy balného: {packingFeeCode}, balíček {packageCode}")
    print(f"Symlink na složku nákupu: {purchaseLink}")
    print(f"Vstupní soubory: {inputFiles}")

# end.
