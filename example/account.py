#!/usr/bin/env python3
# -*- coding: utf-8 -*-
#
# číslo účtu pro platby, dosazuje se do vyúčtování (text i QR kód)
#
# skutečný account.py v hlavní složce se necommituje (je v .gitignore),
# vzor je v example/account.py

# číslo účtu a kód banky
accountNumber = "1000000000"
bankCode = "0100"

# konstantní symbol pro QR platbu (prázdný "" = QR bez konstantního symbolu)
constSymbol = "558"


# test
if __name__ == "__main__":

    print(f"Číslo účtu: {accountNumber}/{bankCode}")
    print(f"Konstantní symbol: {constSymbol or '(žádný)'}")

# end.
