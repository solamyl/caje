#!/usr/bin/env python3
# -*- coding: utf-8 -*-
#
# obecne pomocne funkce, ktere nesouvisi s caji
# (funkce pro ceniky, objednavky, kody caju apod. patri do prislusneho modulu)
#

import decimal
import unicodedata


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
# odstraneni diakritiky (á→a, ý→y, ř→r, …), velka/mala pismena zustanou
# pouziva se pro zpravu pro prijemce v QR platbe (paylibo diakritiku prevadi spatne, napr. ý)
# a pri hledani vstupnich souboru podle jmena ("objednáv*.txt" = "objednav*.txt")
#
def removeDiacritics(text):

    # NFKD rozlozi pismeno s diakritikou na zakladni pismeno + znamenko
    text = unicodedata.normalize("NFKD", text)
    # znamenka (carky, hacky, krouzky) zahodime
    return "".join(c for c in text if not unicodedata.combining(c))


# test
if __name__ == "__main__":

    for x in (178.5, 179.5, 3339.499999999999, 12.345):
        print("roundHalfUp(%r) = %r" % (x, roundHalfUp(x)))
    for t in ("Štěpán Škrob", "objednávka čajů - podzim 2026.txt"):
        print("removeDiacritics(%r) = %r" % (t, removeDiacritics(t)))

# end.
