# Vyúčtování společného nákupu čajů

Skripty pro zpracování společné objednávky čajů z čajovny: z ceníků
a objednávky spočítají, co se nakoupí ve velkoobchodě (VO) a co
v maloobchodě (MO), rozdělí čaje do pytlíků, spočítají ceny
a vytvoří vyúčtování pro každého kupujícího včetně QR platby.

## Požadavky

- Python 3
- [Jinja2](https://pypi.org/project/Jinja2/) (`pip install jinja2`, v Ubuntu `apt install python3-jinja2`)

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
| standardní výstup | průběh zpracování, chyby a varování, celkové součty |

## Nastavení

- `config.py` – velikosti malých a velkých pytlíků pro jednotlivé čaje, cena pytlíků, balné
- `billing-template.html` – vzhled vyúčtování, číslo účtu a QR platba
- `itemkey.py` – normalizace kódů čajů (různé zápisy stejného kódu)
