#!/usr/bin/env python
# -*- coding: utf-8 -*-
#


#
# udelej z kodu produktu pouzitelny klic do dict
# vraci string
#
def makeItemKey(item):

    t = item.replace("-", " ").split(" ")

    # 707000342
    if len(t[0]) > 3:
        t = [ t[0][:3], t[0][3:] ] + t[1:]

    # udelej klic z prvniho cisla
    key = str(int(t[0]))

    if len(t) > 1:
        x = ""
        for i in t[1:]:
            x = x + i
        
        # dokud je na zacatku stringu nula, tak ji odrezavej
        while len(x) > 0 and x[0] == "0":
            x = x[1:]

        # pokud ze stringu neco zbylo
        if len(x) > 0:
            key = key + "-" + x

    return key


# test
if __name__ == "__main__":

    for i in ("219", "219-0", "219 000000", "219000000", \
            "707 000 342", "707000342", "707 - 00 342", \
            "131 000024", "312 00118", "887 T338W1", "799 007113x"):
        print "'%s' => '%s'" % (i, makeItemKey(i))

# end.

