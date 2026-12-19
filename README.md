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

## Vstupní soubory

Program čte z aktuálního adresáře tři soubory (obvykle symlinky do
adresáře s daty konkrétního nákupu, např. `20261023/`):

| Soubor | Obsah | Formát |
|---|---|---|
| `vo-cenik.txt` | velkoobchodní ceník | UTF-8 text převedený z PDF, řádek = `kód popis jednotka cena Kč`, jednotka `ks`, `kg` nebo `bal` |
| `mo-cenik.txt` | maloobchodní ceník | stejný formát jako VO ceník |
| `objednavka.txt` | objednávka všech kupujících | export z Excelu jako text oddělený tabulátory, kódování windows-1250; první řádek je záhlaví se sloupci `#`, `kdo`, `co`, `popis`, `pozn.`, `kolik` (povinné jsou `kdo`, `co` a `kolik`) |

Adresáře nákupů (`YYYYMMDD/`) a vygenerované výstupy jsou v `.gitignore`,
protože obsahují jména a platby kupujících.

## Spuštění

```sh
./billing.py > billing.txt     # celé zpracování a vyúčtování
./reports.py > reports.txt     # přehledy pro objednávku v čajovně
./pricecheck.py                # kontrola MO ceníku podle webu čajovny (viz níže)
```

`billing.py` postupně spustí celý řetězec:

1. `pricelist.py` – načtení VO a MO ceníků
2. `orders.py` – načtení objednávek
3. `matchorders.py` – spárování s ceníky, rozhodnutí VO/MO podle celkového množství čaje
4. `packages.py` – rozdělení do pytlíků
5. `buyprice.py` – nákupní cena (slevy, balné, zaokrouhlení)
6. `sellprice.py` – prodejní cena pro kupující
7. `billing.py` – součet po kupujících, variabilní symbol, výstup přes šablony

`reports.py` vypíše přehled čajů ve VO a MO, platby a distribuční uzly.

## Výstupy

| Soubor | Obsah |
|---|---|
| `billing-output.html` | vyúčtování pro každého kupujícího (šablona `billing-template.html`), sekce oddělené `-----` |
| `mo-labels-output.txt` | štítky na MO balíčky (šablona `mo-labels-template.txt`) |
| standardní výstup | průběh zpracování, chyby a varování, celkové součty (i po zaokrouhlení) |

## Zaokrouhlení

- Výsledná cena za kupujícího se zaokrouhluje na **celé desetikoruny
  dolů** (`billing.py`, funkce `sumOrders`, klíč `totalPriceRounded`).
  Zakomentované jsou tam i varianty „na koruny postaru“ a „na koruny
  dolů“. Zaokrouhlená cena má smysl jen za celého kupujícího, ne zvlášť
  za jeho VO a MO část.
- Celkové součty na konci výpisu `billing.py` a `reports.py` uvádějí
  i prodejní cenu po zaokrouhlení, tj. kolik se od kupujících skutečně
  vybere.
- MO ceníková cena malých balíčků (pod 100 g) se zaokrouhluje na celé
  Kč postaru, půlka nahoru, stejně jako v čajovně (`buyprice.roundHalfUp`;
  Python 3 `round()` zaokrouhluje půlku k sudému číslu).

## Variabilní symbol a QR platba

Variabilní symbol má 10 číslic: 6 číslic z kontrolního součtu CRC32 jména
kupujícího (`100000 + crc % 900000`, tedy 100000–999999, aby VS nikdy
nezačínal nulou – banka by ji ve výpisu mohla vynechat) + `RRMM` (rok a měsíc
**spuštění** `billing.py`). Část kupujícího je první, protože je důležitější
(podle ní se platba pozná).
Jméno se bere bez distribučního uzlu (část před první ` - `), takže
přesun kupujícího do jiného uzlu VS nezmění:
`1PK2 - Jan Novák` i `Brno - Jan Novák` → VS ze `Jan Novák`.
Stejné jméno má v jednom měsíci vždy stejný VS.

QR kód pro platbu generuje služba [paylibo](https://qr-platba.cz/pro-vyvojare/restful-api/)
(odkaz na obrázek v `billing-template.html`). Zpráva pro příjemce je
jméno kupujícího **bez diakritiky** (`nameAscii`, velikost písmen
zůstává) a v odkazu je zakódované filtrem `urlencode`. Používá se
`compress=false`, protože kompaktní formát paylibo převádí na velká
písmena a chybně mění `ý` na `U`.

## Kontrola MO ceníku podle webu

`pricecheck.py` stáhne aktuální MO ceník z webu čajovny
(`https://www.caj.cz/pricelist-export/csv`) a vypíše rozdíly proti
`mo-cenik.txt`: změny cen, jiný název pod stejným kódem (možná jiný čaj)
a položky, které jsou jen na webu nebo jen v uloženém ceníku. U změněné
ceny odhadne novou VO cenu podle jiných položek se stejnou MO cenou
ve `vo-cenik.txt`. Ceníky nemění.

```sh
./pricecheck.py --jen-ceny       # jen změny cen a názvů
./pricecheck.py --uloz 20261023  # stažené csv navíc uloží do adresáře nákupu
```

## Nastavení

- `config.py` – velikosti malých a velkých pytlíků pro jednotlivé čaje, cena pytlíků, balné
- `account.py` – číslo účtu, kód banky a konstantní symbol pro QR (necommituje se, vzor v `example/account.py`)
- `billing-template.html` – vzhled vyúčtování a QR platba (číslo účtu dosazuje z `account.py`)
- `itemkey.py` – normalizace kódů čajů (různé zápisy stejného kódu)
