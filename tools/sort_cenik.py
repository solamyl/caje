#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Skript pro seřazení opravených ceníků
=====================================

Funkcionalita:
- Filtruje pouze ceníkové položky (řádky se číslem, jednotkou a cenou)
- Odstraňuje všechny ostatní řádky (nadpisy, poznámky, kategorie)
- Seřazuje položky podle číselného kódu
- Uloží do nového souboru se suffixem "-SORTED"

Použití:
    python sort_cenik.py <vstupní_soubor> <výstupní_soubor>

Příklady:
    python sort_cenik.py vo-cenik-20261023-FIXED.txt vo-cenik-20261023-SORTED.txt
    python sort_cenik.py vo-darjeeling-FIXED.txt vo-darjeeling-SORTED.txt
"""

import re
import sys
import os

def serazeni_cenik(input_file, output_file):
    """
    Seřadí ceník:
    - Filtruje pouze ceníkové položky
    - Odstraňuje ostatní řádky
    - Seřazuje podle kódu (numericky)
    """
    
    # Čtení souboru
    try:
        with open(input_file, 'r', encoding='utf-8') as f:
            lines = [line.rstrip('\n') for line in f.readlines()]
    except FileNotFoundError:
        print(f"Chyba: Soubor '{input_file}' nebyl nalezen!")
        sys.exit(1)
    except Exception as e:
        print(f"Chyba při čtení souboru: {e}")
        sys.exit(1)
    
    # Filtrování ceníkových položek
    cenik_items = []
    
    for line in lines:
        # Ceníková položka musí:
        # 1. Začínat číslem
        # 2. Obsahovat jednotku (kg, ks, g, l, ml, bal - i velkými písmeny, např. "Ks")
        # 3. Obsahovat cenu (s Kč na konci)
        if re.match(r'^\d+', line) and re.search(r'\b(kg|ks|g|l|ml|bal)\s+[\d.,]+\s*Kč\s*$', line, re.IGNORECASE):
            # Extrahujeme kód (první číslo na začátku řádky)
            match = re.match(r'^(\d+)', line)
            if match:
                code = int(match.group(1))
                cenik_items.append((code, line))
    
    # Seřazení podle kódu (numericky)
    cenik_items.sort(key=lambda x: x[0])
    
    # Zápis do výstupního souboru
    try:
        with open(output_file, 'w', encoding='utf-8') as f:
            for code, line in cenik_items:
                f.write(line + '\n')
    except Exception as e:
        print(f"Chyba při zápisu do souboru: {e}")
        sys.exit(1)
    
    # Statistika
    original_lines = len(lines)
    cenik_lines = len(cenik_items)
    removed_lines = original_lines - cenik_lines
    
    print(f"✓ Ceník úspěšně seřazen!")
    print(f"")
    print(f"  Původní řádky: {original_lines}")
    print(f"  Ceníkové položky: {cenik_lines}")
    print(f"  Odstraněné řádky: {removed_lines}")
    print(f"")
    print(f"  Výstupní soubor: {output_file}")
    
    return True

def main():
    """Hlavní funkce"""
    if len(sys.argv) != 3:
        print("Použití: python sort_cenik.py <vstupní_soubor> <výstupní_soubor>")
        print("")
        print("Příklady:")
        print("  python sort_cenik.py vo-cenik-20261023-FIXED.txt vo-cenik-20261023-SORTED.txt")
        print("  python sort_cenik.py vo-darjeeling-FIXED.txt vo-darjeeling-SORTED.txt")
        sys.exit(1)
    
    input_file = sys.argv[1]
    output_file = sys.argv[2]
    
    # Zkontroluj, zda vstupní soubor existuje
    if not os.path.exists(input_file):
        print(f"Chyba: Soubor '{input_file}' nebyl nalezen!")
        sys.exit(1)
    
    # Spustit seřazení
    success = serazeni_cenik(input_file, output_file)
    
    # Vrátit exit code
    sys.exit(0 if success else 1)

if __name__ == '__main__':
    main()
