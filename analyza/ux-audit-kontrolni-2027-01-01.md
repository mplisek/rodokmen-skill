# Kontrolní audit po opravách, hlavně Časová osa (1. 1. 2027, 0.13.1-fork.9)

Navazuje na `ux-audit-final-2026-12-31.md` (74/100 před opravami). Stejná stupnice a váhy. Měřeno na sestaveném webu skutečného projektu
(4 716 stránek, 960 řádků osy) v Chromiu; osa je porovnaná s `data/osoby.py`. V kódu ani v projektu se nic neměnilo.

## Výsledek

| Ukazatel | Hodnota |
|---|---|
| **Celý web** | **82 / 100** |
| **Samotná Časová osa** | **57 / 100** |
| Celý web po opravě osy (odhad, ne měření) | asi 88 |
| Nové nálezy | 1 × P0, 4 × P1, 6 × P2, 3 × P3 |

Minulý audit měl osu jako „Verified“ bez nálezu. Bylo to špatně: axe, přetečení a snímek neukážou, že popisky let nesedí na pruhy.
Původních 74 bodů proto bylo nadhodnocených.

| Oblast | Minule | Teď | Osa | Proč ne plný počet |
|---|---|---|---|---|
| A Navigace a struktura | 11 | 13 / 15 | 9 | na ose nejde nikoho najít; 15 dvojic stejných titulků |
| B Genealogická použitelnost | 16 | 15 / 20 | 9 | posunuté letopočty, cizí sňatky, hrubší datum místo přesného |
| C Vzhled a responzivita | 11 | 12 / 15 | 7 | osa na mobilu začíná prázdná, jména zakrývají kroužky |
| D Interakce | 11 | 13 / 15 | 7 | osa po návratu zapomene místo |
| E Přístupnost | 12 | 13 / 15 | 9 | osa má písmo 10 px a řádky 18 px; odkaz v Novinkách |
| F Spolehlivost a soukromí | 7 | 9 / 10 | 9 | 1,3 milionu odkazů bez vady; verze pro přístupy jen testy |
| G Výkon | 6 | 7 / 10 | 7 | Zápisy 1,7 MB a 25 066 prvků, deník na mobilu 941 530 px |
| **Celkem** | **74** | **82** | **57** | |

## Časová osa

| # | P | Nález a důkaz | Úprava | Kde |
|---|---|---|---|---|
| O01 | 0 | **Lišta letopočtů nesedí na pruhy.** Rok 1560 je o 33,8 px (8,5 roku) vpravo od své čáry, 1740 o 1,9 roku, 1980 o 6,8 roku a 2020 o 8,3 roku vlevo; přesně je jen kolem 1795. Osoba narozená 1975 vypadá na 1982. Spodní linka ubere z výšky, a SVG se proto zmenší na 95 %. V kódu od 18. 11. 2026. | `box-sizing: content-box` u `.osa-axis` (ověřeno v prohlížeči: odchylka 0) | `global.css` |
| O02 | 1 | Osa ukáže sňatek s jiným člověkem, než je druhý rodič: 3 řádky (2 lidé), sňatek pak leží až po narození dítěte. Skutečný sňatek je ve faktech, ale pod příjmením, které osa nepozná. | Nejdřív hledat číslo druhého rodiče „(517)“, potom jméno; bez shody datum jiného sňatku nebrat | `chronologie.udalosti` |
| O03 | 1 | U 37 z 412 párů má sňatek jen jeden z rodičů; 22 chybějících jde doplnit z faktů s číslem osoby. | Datum sňatku brát za pár, z kteréhokoli z obou | `chronologie.udalosti` |
| O04 | 1 | Hrubší datum přebije přesné, když je ve faktech první: 10 úmrtí („† před 1766“, dál přesný pohřeb 1745) a 4 narození. Popisek řádku přitom ukazuje jiný rok než pruh. Stejná data používá i kontrola návaznosti. | Z více údajů brát užší interval; „pravděpodobně“ nechat jako nejisté | `chronologie.udalosti` |
| O05 | 1 | Na mobilu osa začíná prázdná: při 390 px jsou vidět 2 jména, při 320 px žádné. Začíná rokem 1560, lidé jsou vpravo. | Otevřít na výchozí osobě (kód pro kotvu už to umí) | `osa.astro` |
| O06 | 2 | Kroužek sňatku mimo pruh: 33 lidí bez data narození. Pruh začne 10 let před úmrtím, i když sňatek byl o desítky let dřív. | Začátek pruhu počítat od nejstarší známé události | `geo()` v `osa.astro` |
| O07 | 2 | 331 ze 481 kroužků sňatku zakrývá jméno, u části vidíme jen „Ɔ“. | Jméno za pruh nebo nad něj, kroužek kreslit navrch | `osa.astro` |
| O08 | 2 | 214 z 960 řádků je „bez dat“, 19 z nich leží u roku 1560, ačkoli žili o 150–200 let později. 182 ze 196 těchto lidí má ve faktech nějaký rok. | Místo „bez dat“ „doložen“ podle zmínek; jinak umístit podle nejbližšího potomka | `chronologie.py`, `osa.astro` |
| O09 | 2 | 960 řádků (17 288 px) bez hledání, výběru rodu a legendy barev. Opakovaní předci (87 řádků) nejsou označení. | Hledání jako ve vějíři, filtr rodu, značka „podruhé“ | `osa.astro` |
| O10 | 2 | Po návratu z osoby je osa zase na začátku. | Uložit polohu do `history.state` | `osa.astro` |
| O11 | 2 | Písmo 10 px (984 popisků), řádek 18 px, klepnout jde jen na pruh nebo jméno. | Písmo 12 px, řádek 24 px, klikací celý řádek u jména | `osa.astro`, `global.css` |
| O12 | 3 | Svislá čára „narození dítěte“ se kreslí i u 102 lidí bez data narození, tedy v odhadnutém roce. | Čárkovaně, nebo vynechat | `osa.astro` |
| O13 | 3 | Vytiskne se jen 4 % osy. | Pro tisk zrušit výšku, nebo osu skrýt | `global.css` |
| O14 | 3 | „Kontrola nenašla nic“, přitom u 9 řádků je sňatek po narození dítěte. Část je chyba O02, část skutečná. | Po O02 přidat mírné upozornění | `chronologie.py` |

**Co na ose sedí:** všech 960 řádků odpovídá datům (873 předků, 87 opakování), nikdo nechybí ani nepřebývá. Kotva ze stránky osoby najde
správný řádek na všech šířkách. Fokus je vidět, stránka nepřetéká, axe je čistý.

## Opravy z minulého auditu

| Stav | Nálezy |
|---|---|
| Ověřeno na skutečném webu | N02, N04, N07, N09, N11, N13, N14, N19, N21; N16 jen na Předcích |
| Ověřeno jen testy | N01, N20 (správcův web značku v SVG nemá, verze pro přístupy se znovu neprocházely) |
| Opraveno zčásti | N03, N05, N12, N15, N22 |
| Znovu neověřeno | N06, N08, N10, N17, N18, N23 (u N23 ověřeno jen přesměrování) |

Co zbývá u částečných:

- **N03:** filtr zápisů i vějíř po kliknutí na osobu se vrátí správně. Po odchodu z vějíře jinudy (menu, hledání) se přiblížení ztratí.
- **N05:** 15 dvojic stejných titulků, hlavně lidé bez roků života; „Co je nového“ má každé vydání stejné.
- **N12:** tři stránky osob bez jména začínají malým písmenem.
- **N15:** v Novinkách je odkaz v otázce dál odlišený jen barvou (axe, 390 px).
- **N22:** Příběhy přeskakují z h1 na h3.

## Pořadí prací

1. **Hned:** O01 (jeden řádek CSS) a test, který porovná polohu letopočtů s čarami.
2. **Správnost:** O02, O03, O04 v jedné funkci, s testy na vymyšlených datech. Mění i výsledky kontroly návaznosti.
3. **Použitelnost osy:** O05, O06, O07, O10, O11, potom O08 a O09.
4. **Drobnosti:** O12–O14 a zbytky N03, N05, N12, N15, N22.

## Opraveno 1. 1. 2027 po auditu

O01–O06 v šabloně (skóre výše platí pro stav před opravou). Osa na datech projektu po opravě: odchylka letopočtů 0 px, všech 525 kroužků na
pruzích, sňatek se liší u jediného páru (v zápisu chybí jméno nevěsty), při 390 px je hned vidět 15 jmen a při 320 px 13. O05 je jinak, než
se navrhovalo: výchozí osoba má kolem sebe na mobilu prázdno, osa se proto posune do stran tam, kde je v prvních řádcích nejvíc jmen.
Po svislém posunu na mobilu je dál potřeba posouvat i do stran.

O07–O14 potom také. Jméno je nad pruhem (kroužek nezakrývá nikde), písmo 12 px, řádek 26 px, hledání, výběr rodu, návrat na místo.
Ze 173 řádků bez dat má 146 roky zmínek, u levého okraje neleží nikdo. Tisk: osa je větší než papír, místo ní se tiskne věta (O13).
Nové upozornění „sňatek po narození dítěte“ hlásí na datech projektu dva případy. Axe čistý na 1440 i 390 px.

Zbývají zbytky N03, N05, N12, N15, N22.

## Jak se měřilo

- Testy: 142 částí a 732 unittestů, selhalo 0. Žádný z nich nehlídá vykreslenou osu, proto O01 prošla.
- 24 stránek na 1440, 390 a 320 px bez přetečení a bez chyb skriptů, axe na 1440 a 390 px. Samotná osa i na 768 px.
- 404 z `/api/poznamky` v místním náhledu je v pořádku, služba připomínek tam neběží.
- Body jsou úsudek, ne výpočet. Auditoval stejný autor jako minule, nezávislé to není.

**Neověřeno:** stejné položky jako minule (přihlášení v prohlížeči, odečítač, skutečný telefon, Firefox, Safari, živé připomínky,
výpadek map, vysoký kontrast, pomalá síť) a osa ve verzích pro jednotlivé přístupy.
