# Kontrolní audit: skóre po opravách, „Co hledáme“ a Příběhy (1. 1. 2027)

Navazuje na `ux-audit-kontrolni-2027-01-01.md` (web 82, osa 57). Stejná stupnice a váhy, body jsou úsudek téhož autora, ne výpočet.
Stránky „Co hledáme“ a Příběhy jsou měřené na sestaveném webu skutečného projektu (fork.9), osa, zbytky N a kronika v dočasné kopii
s novou šablonou a stejnými daty.

## Skóre

| | Kontrolní audit | Teď | S kronikou | Po návrzích níže (odhad) |
|---|---|---|---|---|
| **Celý web** | 82 | **88** | 89 | asi 93 |
| Časová osa | 57 | **88** | 88 | 88 |
| Příběhy | neměřeno zvlášť | **78** | 85 | asi 91 |
| Co hledáme | neměřeno zvlášť | **72** | 72 | asi 88 |

| Oblast | Celý web dřív | Teď | Osa | Příběhy | S kronikou | Co hledáme |
|---|---|---|---|---|---|---|
| A Navigace a struktura (15) | 13 | 14 | 13 | 10 | 13 | 8 |
| B Genealogická použitelnost (20) | 15 | 18 | 18 | 15 | 18 | 15 |
| C Vzhled a responzivita (15) | 12 | 13 | 13 | 10 | 10 | 11 |
| D Interakce (15) | 13 | 13 | 13 | 10 | 11 | 6 |
| E Přístupnost (15) | 13 | 14 | 14 | 14 | 14 | 14 |
| F Spolehlivost a soukromí (10) | 9 | 9 | 9 | 10 | 10 | 9 |
| G Výkon (10) | 7 | 7 | 8 | 9 | 9 | 9 |
| **Celkem** | **82** | **88** | **88** | **78** | **85** | **72** |

Zbytky N03, N05, N12, N15 a N22 jsou opravené a ověřené: vějíř drží přiblížení i po odchodu přes menu, titulky stejnojmenných lidí,
rodin a vydání se liší, osoba beze jména má velké písmeno, odkaz v Novinkách je podtržený a Příběhy nepřeskakují úroveň nadpisu.

## Co hledáme

46 karet pod sebou v jednom sloupci: 1 otázka pro rodinu, 23 pramenů v 7 archivech, 22 otevřených otázek.
Stránka má 9 979 px na počítači a 14 436 px na mobilu.

| # | P | Nález | Návrh | Kde |
|---|---|---|---|---|
| H01 | 2 | Odkaz „otevřená otázka“ na stránce osoby vede na začátek stránky, ne na tu otázku. Žádná z 46 karet nemá kotvu. | Kotva u každé karty, odkaz přímo na ni | `hledame.astro`, `zminky.js` |
| H02 | 2 | Nejde vybrat rod ani hledat. Kdo zná jen jednu větev, projde všech 46 karet. | Filtr textu a rodu (`Filtr.astro` už existuje) a nahoře odkazy na tři části s počtem | `hledame.astro` |
| H03 | 2 | U žádného z 23 pramenů nevede jméno na osobu, je jen tučné. | Odkaz na osobu, kde ji data určují | `otazky.py`, export |
| H04 | 2 | Odpovědět jde jen jedním e-mailem v úvodu, u otázky nic není. | U každé karty „Vím k tomu něco“: e-mail s předvyplněným předmětem a odkazem na otázku | `hledame.astro` |
| H05 | 2 | Deset karet jednoho archivu opakuje, že knihy nejsou na internetu. Pro cestu do archivu není seznam. | V archivu řádky místo karet, společná věta jednou, tisk po archivech | `hledame.astro` |
| H06 | 3 | V menu „Co hledáme“, v nadpisu „Co ještě hledáme“ a vedle stojí „Co ještě najít“. Plete se to. | Všude „Co hledáme“ | `hledame.astro` |
| H07 | 3 | Nejdelší otázka má přes 100 slov, text má 14 px a asi 118 znaků na řádek. | Užší text, dlouhé otázky sbalit za první větu | `hledame.astro` |
| H08 | 3 | Otázka pro rodinu se ptá, jestli ještě žijí konkrétní lidé. Vidí ji každý, kdo má přístup k té větvi. | Posoudí uživatel, kód není chybný | data |

**V pořádku:** axe bez nálezu na obou šířkách, nic nepřetéká, barva karty odpovídá rodu, otázka pro rodinu stojí první.

## Příběhy

Sedm příběhů, 414 až 2 287 slov na stránce, 24 až 92 odkazovaných lidí v každém.

| # | P | Nález | Návrh | Stav |
|---|---|---|---|---|
| P01 | 2 | Dlouhý příběh (na mobilu až 10 430 px) nemá přehled kapitol. | Kapitoly jako odkazy nahoře | hotové s kronikou |
| P02 | 2 | Zápisy jsou jen v seznamu na konci (24 až 73 položek). Nepozná se, ke které kapitole patří. | Kronika po kapitolách s odkazem na zápis | hotové s kronikou |
| P03 | 2 | Řádek má na počítači 116 až 135 znaků, dobře se čte asi 65 až 80. | Text příběhu užší (asi 44 rem) | návrh |
| P04 | 2 | V textu není žádný obrázek, všechny jsou až na konci (u jednoho příběhu 29). | Výřez nebo fotografie ke kapitole, kde se o ní píše | návrh |
| P05 | 3 | Na konci vede jediný odkaz do Zajímavostí, ne na další příběh. | Předchozí a další příběh | návrh |
| P06 | 3 | Přehled neukazuje období ani délku a osmý rod bez příběhu na něm chybí. | Na kartu roky a minuty čtení, rod bez příběhu jako odkaz na rod | návrh |
| P07 | 3 | Značka rodu uvnitř věty sedí o 6 px níž než okolní text a rozhodí řádkování. | Zarovnat na účaří, dotykovou plochu nechat jen mimo text | návrh |

**V pořádku:** axe bez nálezu (až na opravené N22), žádný vadný odkaz, nic nepřetéká.

## Kronika rodu v příběhu

**Jde to a bez ručního psaní.** U forku mosladil je kronika samostatná stránka z ručně psaného `data/kronika.md` a stojí na jeho
stránkách dob, ikonách a šabloně osy. Převzatý je nápad, ne kód: vlastní soubor by opakoval příběhy a časem by se s daty rozešel.

Prototyp je ve větvi `navrh-kronika` (místní, nepushnutá):

- Pod textem příběhu je oddíl „Kronika rodu“, rozdělený na stejné kapitoly jako příběh, sbalený. U kapitoly je počet událostí a odkaz zpět.
- Událost = narození, sňatek nebo úmrtí člověka, o kterém kapitola píše, pokud spadá do let v jejím nadpisu. Má odkaz na osobu a na zápis.
- Mezi událostmi jsou šedě velké události doby z existujícího seznamu webu.
- Data se berou z verze webu pro daný přístup. Skryté osoby se vynechají.
- Kapitola bez letopočtu v nadpisu se v kronice neukáže. Týká se to i kapitoly, do které nespadá žádná událost.

| Příběh (pořadí na webu) | 1 | 2 | 3 | 4 | 5 | 6 | 7 |
|---|---|---|---|---|---|---|---|
| Událostí | 92 | 77 | 90 | 46 | 35 | 33 | 39 |
| S odkazem na zápis | 62 | 46 | 76 | 36 | 31 | 26 | 31 |

Axe i přetečení jsou čisté u všech sedmi příběhů na 1440, 390 a 320 px. Ve verzích pro jednotlivé přístupy kronika v prohlížeči
vyzkoušená není.

Společná kronika všech rodů s filtrem (jako u mosladila) by byla další stránka vedle Časové osy. Nedoporučuji ji: osa už hledání a výběr
rodu má.

## Opraveno po auditu (1. 1. 2027)

Kronika je sloučená v `main`. Opravené jsou H01–H04, H06, z H07 šířka textu a z příběhů P03, P05 a P07.

| | Při auditu | Po opravách | A | B | C | D | E | F | G |
|---|---|---|---|---|---|---|---|---|---|
| Celý web | 88 | **90** | 14 | 18 | 14 | 14 | 14 | 9 | 7 |
| Příběhy | 78 | **90** | 14 | 18 | 13 | 12 | 14 | 10 | 9 |
| Co hledáme | 72 | **88** | 13 | 18 | 12 | 13 | 14 | 9 | 9 |

- **Co hledáme:** všech 46 karet má kotvu, odkaz z osoby vede na její otázku, filtr textu a rodu, u 14 z 23 pramenů odkaz na osobu (zbytek
  jsou domy, obce a knihy nebo nejednoznačné jméno, tam se odkaz schválně nedává), „Vím k tomu něco“ u 23 otázek.
- **Příběhy:** 80 až 85 znaků na řádek (bylo 116 až 135), kapitoly na počítači vedle textu, na konci další a předchozí příběh, značka rodu
  ve větě na účaří.
- Axe a přetečení bez nálezu na 1440, 1024, 390 a 320 px.
- **H05 se nedělá:** karta pro každou otázku a pramen je rozhodnutí uživatele z 20. 11. 2026. Stránka proto zůstává dlouhá (15 719 px na
  mobilu, o něco víc než dřív kvůli odkazům), zkrátí ji filtr.
- **H08 zůstává:** uživatel 1. 1. 2027 rozhodl otázku na webu nechat.
- Zbývá: H07 sbalení dlouhých otázek, P04 obrázky v textu, P06 období a délka na přehledu.

## Pořadí podle přínosu pro skóre

1. **Kronika a přehled kapitol** (P01, P02): hotové, stačí sloučit větev.
2. **Co hledáme** (H01–H06): největší rezerva, 72 → asi 88.
3. **Čtení příběhů** (P03, P05, P06, P07), potom obrázky v textu (P04), které chtějí rozhodnutí ke každému příběhu.
4. Výkon celého webu: deník má na mobilu přes 940 000 px a stránka Zápisy 25 000 prvků. Bez toho web nad 93 nepůjde.

## Neověřeno

Přihlášení v prohlížeči, verze pro jednotlivé přístupy na obou stránkách, odečítač, skutečný telefon, Firefox a Safari.
