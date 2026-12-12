#!/usr/bin/env python3
# -*- coding: utf-8 -*-
#


#
# udelej z kodu produktu pouzitelny klic do dict
# vraci string
#
def makeItemKey(item):

    # rozdel cislice podle mezer
    t = item.replace("-", " ").split(" ")

    # 9 191 099 261
    if len(t) == 4:
        t = [ t[0] + t[1], ] + t[2:]

    # 9191 099261
    elif len(t[0]) == 4:
        t = [ t[0], ] + t[1:]

    # 9191099261
    elif len(t[0]) == 10:
        t = [ t[0][:4], t[0][4:] ] + t[1:]
    
    # 707000342
    elif len(t[0]) > 3:
        t = [ t[0][:3], t[0][3:] ] + t[1:]

    #print t

    # udelej klic z prvniho cisla
    key = str(int(t[0]))

    if len(t) > 1:
        x = ""
        for i in t[1:]:
            x = x + i
        
        # dokud je na zacatku stringu nula (nebo Ocko), tak ji odrezavej
        while len(x) > 0 and (x[0] == "0" or x[0] == "O"):
            x = x[1:]

        # oprav kódy 9191-* a 9999-* vytvorene ze stringu "9 999xxxxxx"
        if len(x) > 1:
            pass #zatim neimpelemntovano

        # pokud ze stringu neco zbylo
        if len(x) > 0:
            key = key + "-" + x

    return key.upper()


# test
if __name__ == "__main__":

    for i in ("219", "219-0", "219 000000", "219000000", \
            "707 000 342", "707000342", "707 - 00 342", \
            "131 000024", "312 00118", "887 t338w1", "799 007113x", \
            "9191099261", "9191 099261", "9 191099261", "9 191 099 261", \
            "9999901100", "9 999904200", "9 999 904 300", "9999 903300"):
        print("'%s' => '%s'" % (i, makeItemKey(i)))

# end.

