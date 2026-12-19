#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Skript pro opravu ceníků čajů
==============================

Funkcionalita:
- Spojuje rozlomené ceníkové řádky do jednoho řádku
- Odstraňuje poznámky (NOVINKA, Čaj není skladem, apod.)
- Odstraňuje duplikáty
- Zajišťuje, že každá ceníková řádka má cenu

Použití:
    python fix_cenik.py <vstupní_soubor> <výstupní_soubor>

Příklady:
    python fix_cenik.py vo-cenik-20261023.txt vo-cenik-20261023-OPRAVENO.txt
    python fix_cenik.py mo-cenik-20261023.txt mo-cenik-20261023-OPRAVENO.txt
"""

import re
import sys
import os

def fix_cenik(input_file, output_file):
    """
    Opravuje ceník:
    - Spojuje rozlomené řádky
    - Odstraňuje poznámky
    - Odstraňuje duplikáty
    - Odstraňuje residua z rozlomených řádků (jako "002)", "003)" atd.)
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
    
    # Zpracování řádků
    result = []
    i = 0
    
    while i < len(lines):
        line = lines[i].strip()
        
        # Přeskočit prázdné řádky a poznámky na vlastní řádce
        if not line or re.match(r'^(Není skladem|Čaj není skladem|NOVINKA)', line, re.IGNORECASE):
            if not line:
                result.append('')
            i += 1
            continue
        
        # Přeskočit residua rozlomených řádků (např. "002)", "003)" atd.) - pozor: toto je residum z "(CZ-BIO-002)"
        if re.match(r'^\d{3}\)$', line):
            i += 1
            continue
        
        # Přeskočit header/kategorie řádky - ALE POUZE pokud jsou to čisté kategorie (bez jiného textu)
        # Například "Pu Erh" je kategorie, ale "pu erh)" je pokračování popisu a "pu erh raw..." je poznámka
        if re.match(r'^(lisované|sypané|černé|zelené|bílé|žluté|oolong|pu\s*erh|směsi|pueri|číslo\s+název|Indické|Nepálské|Čínské|Tchajwanské|Japonské|Korejské|Aromatisované|jiné|Herbal|Rooibos|Mate|Bylinky|Wellness)\s*$', line, re.IGNORECASE):
            i += 1
            continue
        
        # Přeskočit také poznámky obsahující "pu erh raw" nebo podobné (poznámky)
        if re.match(r'^pu\s*erh\s+(raw|ripe)', line, re.IGNORECASE):
            i += 1
            continue
        
        # Pokud je to řádka s číslem - ceníková položka (nebo číslo samo)
        if re.match(r'^\d+', line):
            # Kontrola: je-li řádka POUZE číslo (případně whitespace), musíme se podívat na další řádku
            if re.match(r'^\d+\s*$', line):
                # Číslo samo - conectujeme s následující řádkou
                code_only = line
                i += 1
                
                # Přeskočit prázdné řádky a poznámky
                while i < len(lines):
                    next_line = lines[i].strip()
                    if not next_line or re.match(r'^(NOVINKA|Není skladem|Čaj není skladem)', next_line, re.IGNORECASE):
                        i += 1
                        continue
                    break
                
                if i < len(lines):
                    # Conectujeme kód s dalším řádkem
                    line = code_only + ' ' + lines[i].strip()
                    i += 1
                else:
                    # Žádný další řádek, přeskočíme to
                    continue
            else:
                # Normální řádka se číslem a něčím dalším
                i += 1
            
            # Odebereme poznámky z prvního řádku
            line = re.sub(r'\s+(NOVINKA|Není skladem.*|Čaj není skladem.*)', '', line, flags=re.IGNORECASE).strip()
            
            entry = [line] if line else []
            
            # Kontrola: obsahuje-li řádka JIŽ cenu, nebudeme sbírat další řádky
            found_price = re.search(r'\b(kg|ks|g|l|ml)\s+[\d.,]+\s*Kč', line) is not None
            
            # Sbíráme následující řádky, dokud nefindeme jednu s cenou
            while i < len(lines) and not found_price:
                next_line = lines[i].strip()
                
                # Přeskočit prázdné řádky
                if not next_line:
                    i += 1
                    continue
                
                # Pokud je to poznámka sama, přeskočíme
                if re.match(r'^(Není skladem|Čaj není skladem|NOVINKA)', next_line, re.IGNORECASE):
                    i += 1
                    continue
                
                # Přeskočit residua rozlomených řádků - pozor: toto je residum z "(CZ-BIO-002)"
                if re.match(r'^\d{3}\)$', next_line):
                    i += 1
                    continue
                
                # Pokud je to header/kategorie řádka, přeskočíme - ALE POUZE pokud jsou to čisté kategorie
                if re.match(r'^(lisované|sypané|černé|zelené|bílé|žluté|oolong|pu\s*erh|směsi|pueri|číslo\s+název|Indické|Nepálské|Čínské|Tchajwanské|Japonské|Korejské|Aromatisované|jiné|Herbal|Rooibos|Mate|Bylinky|Wellness)\s*$', next_line, re.IGNORECASE):
                    i += 1
                    continue
                
                # Přeskočit také poznámky obsahující "pu erh raw" nebo podobné
                if re.match(r'^pu\s*erh\s+(raw|ripe)', next_line, re.IGNORECASE):
                    i += 1
                    continue
                
                # Pokud je to řádka obsahující "zboží MJ cena", přeskočíme
                if re.search(r'zboží\s+MJ\s+cena', next_line, re.IGNORECASE):
                    i += 1
                    continue
                
                # Pokud narazíme na nový ceníkový řádek se číslem a něčím dalším, zastavíme
                # (ne jen samotné číslo - to jsme už zpracovali výše)
                if re.match(r'^\d+\s+\S', next_line):
                    break
                
                # Pokud je to samotné číslo (bez popisu), zastavíme - to bude nová položka
                if re.match(r'^\d+\s*$', next_line):
                    break
                
                # Odebereme poznámky
                next_line_clean = re.sub(r'\s+(NOVINKA|Není skladem.*|Čaj není skladem.*)', '', next_line, flags=re.IGNORECASE).strip()
                
                if next_line_clean:
                    entry.append(next_line_clean)
                    
                    # Pokud řádka obsahuje cenu (jednotka + čísla + Kč), skončili jsme
                    if re.search(r'\b(kg|ks|g|l|ml)\s+[\d.,]+\s*Kč', next_line_clean):
                        found_price = True
                        i += 1
                        break
                
                i += 1
            
            # Spojíme do jednoho řádku
            if entry:
                merged = ' '.join(entry)
                # Vyčistíme více mezer
                merged = re.sub(r'\s+', ' ', merged).strip()
                
                # Odstraníme kategorie na konci řádky (např. " Vietnamské čaje", " Čína" atd.)
                # Hledáme: cena (s Kč) a pak něco, co nevypadá jako součást popisu
                merged = re.sub(r'(Kč)\s+([A-Z][a-zzáíěóú\s]*(?:čaje|čaj|čajové|léčebné|bylinky|herbal|mate|rooibos|obřad|příslušenství|bonbóny|dózy|knihy|bio|čína|indie|nepál|ceylon|vietnam|tajwan|japonsko|korea|aromatisované|turecké|arabe|ostatní|tea by amana))$', r'\1', merged, flags=re.IGNORECASE)
                
                # Odstraníme zkrácené výrazy bez zavření závorek (např. "(CZ-BIO-" nebo "(CZBIO-" bez čehokoliv po pomlčce)
                # To jsou zbytky rozlomené zpátky bez čísla - hledáme pattern "(LETTER..." zakončující pomlčkou
                merged = re.sub(r'\s*\([A-Z][A-Z0-9-]*-\s+', ' ', merged).strip()
                if merged:
                    result.append(merged)
        else:
            # Ostatní řádky (nadpisy apod.)
            result.append(line)
            i += 1
    
    # Odstraníme duplikáty
    seen = set()
    unique_result = []
    for line in result:
        if not line:  # Prázdné řádky necháme
            unique_result.append(line)
        elif line not in seen:
            unique_result.append(line)
            seen.add(line)
    
    # Zápis do výstupního souboru
    try:
        with open(output_file, 'w', encoding='utf-8') as f:
            f.write('\n'.join(unique_result))
    except Exception as e:
        print(f"Chyba při zápisu do souboru: {e}")
        sys.exit(1)
    
    # Statistika
    original_lines = len(lines)
    result_lines = len(result)
    unique_lines = len(unique_result)
    cenik_lines = len([l for l in unique_result if re.match(r'^\d+.*Kč$', l)])
    missing_price = len([l for l in unique_result if re.match(r'^\d+', l) and not re.search(r'Kč', l)])
    
    print(f"✓ Ceník úspěšně opravován!")
    print(f"")
    print(f"  Původní řádky: {original_lines}")
    print(f"  Po spojení:   {result_lines}")
    print(f"  Po deduplikaci: {unique_lines}")
    print(f"  Duplikáty odstraněny: {result_lines - unique_lines}")
    print(f"")
    print(f"  Ceníkových řádek: {cenik_lines}")
    print(f"  Řádky bez ceny: {missing_price}")
    print(f"")
    print(f"  Výstupní soubor: {output_file}")
    
    return missing_price == 0

def main():
    """Hlavní funkce"""
    if len(sys.argv) != 3:
        print("Použití: python fix_cenik.py <vstupní_soubor> <výstupní_soubor>")
        print("")
        print("Příklady:")
        print("  python fix_cenik.py vo-cenik-20261023.txt vo-cenik-20261023-OPRAVENO.txt")
        print("  python fix_cenik.py mo-cenik-20261023.txt mo-cenik-20261023-OPRAVENO.txt")
        sys.exit(1)
    
    input_file = sys.argv[1]
    output_file = sys.argv[2]
    
    # Zkontroluj, zda vstupní soubor existuje
    if not os.path.exists(input_file):
        print(f"Chyba: Soubor '{input_file}' nebyl nalezen!")
        sys.exit(1)
    
    # Spustit opravu
    success = fix_cenik(input_file, output_file)
    
    # Vrátit exit code
    sys.exit(0 if success else 1)

if __name__ == '__main__':
    main()
