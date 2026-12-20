# Vyúčtování společného nákupu čajů

Skripty pro zpracování společné objednávky čajů z čajovny: z ceníků
a objednávky spočítají, co se nakoupí ve velkoobchodě (VO) a co
v maloobchodě (MO), rozdělí čaje do pytlíků, spočítají ceny
a vytvoří vyúčtování pro každého kupujícího včetně QR platby.

## Požadavky

- Python 3
- [Jinja2](https://pypi.org/project/Jinja2/) (`pip install jinja2`, v Ubuntu `apt install python3-jinja2`)

## Číslo účtu

Číslo účtu pro platby (text ve vyúčtování i QR kód) je v samostatném
souboru `account.py`, který je v `.gitignore`, aby se necommitoval.
Vzor je v `example/account.py`:

```sh
cp example/account.py .
# v account.py vyplnit accountNumber, bankCode a případně constSymbol (konstantní symbol pro QR)
```

Bez `account.py` skončí `billing.py` chybou.

## Složka nákupu a vstupní soubory

Každý nákup má vlastní složku `YYYYMMDD/` (datum ceníku) s ceníky
a objednávkou; zapisují se do ní i výstupy. Aktuální nákup určuje
relativní symlink `current`, jiný nákup jde zadat parametrem `--nakup`
(mají ho všechny programy a má přednost před symlinkem):

```sh
ln -sfn 20261023 current        # přepnutí na jiný nákup
./billing.py --nakup 20260415   # jednorázově jiný nákup
```

Vstupní soubory se ve složce hledají podle začátku jména, bez ohledu na
diakritiku a velikost písmen (vzory jsou v `config.py`). Když vzoru
neodpovídá žádný soubor nebo jich je víc, program skončí s chybou.
Soubor může být i symlink, např. na export objednávky v `/mnt/c/Temp/`.

| Soubor | Obsah | Formát |
|---|---|---|
| `vo-cenik*.txt` | velkoobchodní ceník | UTF-8 text převedený z PDF, řádek = `kód popis jednotka cena Kč`, jednotka `ks`, `kg` nebo `bal` |
| `mo-cenik*.txt` | maloobchodní ceník | stejný formát jako VO ceník |
| `objednav*.xlsx` | objednávka všech kupujících | soubor z Excelu, čte se první list; první řádek je záhlaví se sloupci `#`, `kdo`, `co`, `popis`, `pozn.`, `kolik` (povinné jsou `kdo`, `co` a `kolik`) |
| `objednav*.txt` | objednávka, když chybí xlsx | export z Excelu jako text oddělený tabulátory, kódování windows-1250, stejné sloupce; když je ve složce i xlsx, použije se xlsx |

Složky nákupů (`YYYYMMDD/`), symlink `current` a vygenerované výstupy
jsou v `.gitignore`, protože obsahují jména a platby kupujících.

## Spuštění

```sh
./billing.py > current/billing.txt   # celé zpracování a vyúčtování
./reports.py > current/reports.txt   # přehledy pro objednávku v čajovně
./matchorders.py                     # co jde do VO, co do MO a kolik chybí do VO
tools/check_cenik.py                 # kontrola MO ceníku podle webu čajovny (viz níže)
tools/check_objednavka.py            # sedí popis čaje v objednávce s kódem? (viz níže)
```

`billing.py` postupně spustí celý řetězec (složku nákupu a vstupní
soubory najde `purchase.py`):

1. `prices.py` – načtení VO a MO ceníků
2. `orders.py` – načtení objednávek
3. `matchorders.py` – spárování s ceníky, rozhodnutí VO/MO podle celkového množství čaje
4. `packages.py` – rozdělení do pytlíků
5. `buyprice.py` – nákupní cena (slevy, balné, zaokrouhlení)
6. `sellprice.py` – prodejní cena pro kupující
7. `billing.py` – součet po kupujících, variabilní symbol, výstup přes šablony

`reports.py` vypíše přehled čajů ve VO a MO, platby a distribuční uzly.

## Výstupy

`billing.py` zapisuje výstupy do složky nákupu:

| Soubor | Obsah |
|---|---|
| `billing-output.html` | vyúčtování pro každého kupujícího (šablona `billing-template.html`), sekce oddělené `-----` |
| `mo-labels-output.txt` | štítky na MO balíčky (šablona `mo-labels-template.txt`) |
| standardní výstup | průběh zpracování, chyby a varování, celkové součty (i po zaokrouhlení) |

## Zaokrouhlení

- Výsledná cena za kupujícího se zaokrouhluje na **celé desetikoruny
  dolů** (`billing.py`, funkce `calculateBuyerBills`, klíč `totalPriceRounded`).
  Zakomentované jsou tam i varianty „na koruny postaru“ a „na koruny
  dolů“. Zaokrouhlená cena má smysl jen za celého kupujícího, ne zvlášť
  za jeho VO a MO část.
- Celkové součty na konci výpisu `billing.py` a `reports.py` uvádějí
  i prodejní cenu po zaokrouhlení, tj. kolik se od kupujících skutečně
  vybere.
- MO ceníková cena malých balíčků (pod 100 g) se zaokrouhluje na celé
  Kč postaru, půlka nahoru, stejně jako v čajovně (`util.roundHalfUp`;
  Python 3 `round()` zaokrouhluje půlku k sudému číslu).

## Variabilní symbol a QR platba

Variabilní symbol má 10 číslic: 6 číslic z kontrolního součtu CRC32 jména
kupujícího (`100000 + crc % 900000`, tedy 100000–999999, aby VS nikdy
nezačínal nulou – banka by ji ve výpisu mohla vynechat) + `RRMM` z názvu
složky nákupu (`20261023` → `2610`). Část kupujícího je první, protože je
důležitější (podle ní se platba pozná).
Jméno se bere bez distribučního uzlu (část před první ` - `), takže
přesun kupujícího do jiného uzlu VS nezmění:
`1PK2 - Jan Novák` i `Brno - Jan Novák` → VS ze `Jan Novák`.
Stejné jméno má v jednom nákupu vždy stejný VS, i v dodatcích a při
přegenerování v jiném měsíci.

QR kód pro platbu generuje služba [paylibo](https://qr-platba.cz/pro-vyvojare/restful-api/)
(odkaz na obrázek v `billing-template.html`). Zpráva pro příjemce je
jméno kupujícího **bez diakritiky** (`nameAscii`, velikost písmen
zůstává) a v odkazu je zakódované filtrem `urlencode`. Používá se
`compress=false`, protože kompaktní formát paylibo převádí na velká
písmena a chybně mění `ý` na `U`.

## Pomocné nástroje (`tools/`)

Samostatné skripty mimo řetězec vyúčtování. `check_cenik.py`
a `check_objednavka.py` se spouští z rootu repa (moduly repa načítá o složku výš).

### Převod ceníku z PDF

Text ceníku převedený z PDF (`vo-cenik-YYYYMMDD.txt`, `mo-…`) opraví
`fix_cenik.py` (spojí rozlomené řádky, odstraní poznámky a duplicity)
a `sort_cenik.py` z něj nechá jen položky ceníku seřazené podle kódu.
Výsledek se ručně zkontroluje a uloží jako ceník nákupu.

```sh
tools/fix_cenik.py vo-cenik-20261023.txt vo-cenik-20261023-FIXED.txt
tools/sort_cenik.py vo-cenik-20261023-FIXED.txt vo-cenik-20261023-SORTED.txt
```

### Kontrola MO ceníku podle webu

`tools/check_cenik.py` stáhne aktuální MO ceník z webu čajovny
(`https://www.caj.cz/pricelist-export/csv`) a vypíše rozdíly proti
MO ceníku nákupu: změny cen, jiný název pod stejným kódem (možná jiný čaj),
jinou cenu 50 g a 10 g balení při stejné ceně 100 g (změna pravidla pro malá balení)
a položky, které jsou jen na webu nebo jen v uloženém ceníku. U změněné
ceny a u položek jen na webu odhadne VO cenu podle jiných položek
se stejnou MO cenou ve VO ceníku. Ceníky nemění.

```sh
tools/check_cenik.py --jen-ceny  # jen změny cen a názvů
tools/check_cenik.py --uloz      # stažené csv navíc uloží do složky nákupu
```

### Kontrola objednávky proti ceníku

`tools/check_objednavka.py` porovná popis čaje v objednávce s názvem
v MO a VO ceníku nákupu a vypíše řádky, kde nesedí (kód jiného čaje,
překlep v kódu, jiná sklizeň), u každého i kód, na který popis sedí líp.
Toleruje překlepy, hmotnosti a ceny v popisu. Vzácná slova (název
zahrady, číslo sklizně) váží víc než obecná (tea, China). Řádky
„náhrada“, „dorovnání“ a kódy mimo ceník vypíše zvlášť. Nic nemění.

```sh
tools/check_objednavka.py --nakup 20260512   # jiný nákup
tools/check_objednavka.py -v                 # vypíše i řádky, které sedí
tools/check_objednavka.py --prah 0.6         # přísnější (výchozí 0.5)
```

## Nastavení

- `config.py` – velikosti malých a velkých pytlíků pro jednotlivé čaje, cena pytlíků, balné,
  kódy položek balného v ceníku, jméno symlinku na složku nákupu (`current`)
  a vzory jmen vstupních souborů
- `account.py` – číslo účtu, kód banky a konstantní symbol pro QR (necommituje se, vzor v `example/account.py`)
- `billing-template.html` – vzhled vyúčtování a QR platba (číslo účtu dosazuje z `account.py`)
- `itemkey.py` – normalizace kódů čajů (různé zápisy stejného kódu)

## TODO

- **Vyúčtování po kupujících** – `billing-output.html` je teď víc HTML
  dokumentů slepených za sebou; lépe jeden soubor na kupujícího a přehled
  `index.html`, nebo aspoň jeden platný dokument se sekcemi.
- **Vzory v `example/`** – přidat ukázkový ceník a objednávku (zatím je tam jen `account.py`).
- **Přidat do repa i další pomocné skripty z Windows** – skripty
  k rozesílání a kontrole (`vyuctovani_mail.py`, `kontrola_dokladu.py`,
  `vyprodano_docx.py`, `reports_na_kopii.sh`, sestavení adresáře
  kupujících). Repo je veřejné:
  předtím z nich odstranit osobní údaje (adresy, jména, číslo účtu)
  a cesty specifické pro Windows.
- **Změnit rozpočítávání sáčků (999-498) a `packagePrice`** – podle
  faktury 20261023 čajovna účtuje 1 sáček za každý VO řádek
  čaj × kupující pod 1 kg (bez ohledu na počet pytlíků, první sáček druhu
  není zdarma). `buyprice.py` počítá sáček za každý pytlík
  z `packages.estimatePackages` kromě prvního u každého druhu.
  Celkový rozdíl je malý (-335 Kč), ale jinak se rozdělí mezi lidi
  (62 řádků bez sáčku, 47 s více sáčky).

  | varianta (VO, 116 druhů, nákup 20261023) | sáčků | faktura |
  |---|---|---|
  | staré pravidlo na řádky faktury (řádky − 1 za druh) | 185–218 | 294 |
  | **současná metoda** `buyprice.py` (po pytlících, 1. pytlík druhu zdarma) | 317 | 294 |
  | **pravděpodobně správná:** 1 sáček na řádek čaj × kupující pod 1 kg | 293 | 294 |
  | 1 sáček na řádek se zbytkem pod celé kg (i nad 1 kg) | 302 | 294 |

  Rozdíly současné metody proti „1 sáček na řádek pod 1 kg“ (114 řádků čaj × kupující):
  - **více pytlíků téhož čaje** (38 řádků, +): čaj ve více řádcích objednávky
    nebo rozdělený do více pytlíků → sáček za každý pytlík, čajovna jen 1;
  - **1 kg a více** (15 řádků, +): u celých kil a velkých množství účtuje sáček
    za další pytlíky, čajovna nic (nejisté: nad 1 kg se zbytkem, např. 1,5 kg);
  - **první pytlík druhu zdarma** (61 řádků, −): jediný pytlík do 600 g,
    který vyšel jako první u daného čaje → 0 sáčků, čajovna 1.

  Celkem +92 − 61 = +31 sáčků.
- **Rozlišovat velká balení v ceníku** – u extra velkých množství
  (např. někdo kupuje 10 kg maté) rozlišovat položky ceníku podle
  balení (1 kg), (5 kg) apod.
- Po úpravách aktualizovat README.
