# Matice pokrytí UX auditu (31. 12. 2026)

Vzniklo ze stromu `template/web/src`; skript skončí chybou, když v kódu přibude stránka nebo komponenta, kterou matice nezná.
Verified = ověřeno bez nálezu, Failed = ověřeno a má nález, Not tested = neověřeno. Nálezy N.. jsou v `ux-audit-final-2026-12-31.md`.

| ID | Šablona / stav | Zdroj | Varianty | Role | Šířky | Scénář | Stav | Důkaz |
|---|---|---|---|---|---|---|---|---|
| S01 | `404` | pages/404.astro | neexistující adresa | správce, větve | 1440, 768, 390, 320 | vrátit se na úvod nebo hledat | Verified | axe, přetečení, snímek |
| S02 | `co-najit` | pages/co-najit.astro | běžná, bez dat | správce, větve | 1440, 768, 390, 320 | najít zápis, který chybí | Verified | axe, přetečení, snímek |
| S03 | `denik` | pages/denik.astro | 3 záznamy, bez dat, hledání bez výsledku, obrácené řazení | správce, větve | 1440, 768, 390, 320 | dohledat, kde se už hledalo | Failed | axe, přetečení, snímek → N14 |
| S04 | `dokumenty` | pages/dokumenty.astro | po druzích, čas, rod, vícestránkový, bez dat, 37 karet | správce, větve | 1440, 768, 390, 320 | prohlížet, listovat, poslat odkaz | Failed | axe, přetečení, snímek → N07 |
| S05 | `domy` | pages/domy.astro | mapa, letecký snímek, filtr, bez dat | správce, větve | 1440, 768, 390, 320 | najít dům a ukázat ho na mapě | Verified | axe, přetečení, snímek |
| S06 | `domy/[id]` | pages/domy/[id].astro | s hospodáři, lidé mimo rodokmen, přesměrování z /dum/ | správce, větve | 1440, 768, 390, 320 | projít dějiny domu | Failed | axe, přetečení, snímek → N16, N23 |
| S07 | `hledame` | pages/hledame.astro | otázky, bez otázek | správce, větve | 1440, 768, 390, 320 | zjistit, s čím pomoct | Verified | axe, přetečení, snímek |
| S08 | `hledat` | pages/hledat.astro | dotaz v adrese, bez výsledku | správce, větve | 1440, 768, 390, 320 | najít osobu, obec, dokument | Verified | axe, přetečení, snímek |
| S09 | `hledat.json.js` | pages/hledat.json.js | 1 628 položek | správce, větve | – | zdroj pro hledání | Failed | obsah souboru → N07 |
| S10 | `index` | pages/index.astro | s úvodem, bez úvodu, jedna osoba, přístup s jiným kořenem | správce, větve | 1440, 768, 390, 320 | začít | Failed | axe, přetečení, snímek → N01, N02, N21 |
| S11 | `jmena` | pages/jmena.astro | rozbalené jméno, jedno jméno | správce, větve | 1440, 768, 390, 320 | najít nositele jména | Verified | axe, přetečení, snímek |
| S12 | `mapa` | pages/mapa.astro | filtr rodů, okno místa z klávesnice, bez míst | správce, větve | 1440, 768, 390, 320 | kde kdo žil | Failed | axe, přetečení, snímek → N10 |
| S13 | `misto/[slug]` | pages/misto/[slug].astro | 32 lidí | správce, větve | 1440, 768, 390, 320 | kdo tu žil | Verified | axe, přetečení, snímek |
| S14 | `novinky/[...vydani]` | pages/novinky/[...vydani].astro | bez vydání, dvě vydání, skutečná data | správce, větve | 1440, 768, 390, 320 | co přibylo | Failed | axe, přetečení, snímek → N15 |
| S15 | `osa` | pages/osa.astro | 262 lidí, kotva osoby, jedna osoba | správce, větve | 1440, 768, 390, 320 | srovnat životy v čase | Verified | axe, přetečení, snímek |
| S16 | `osoba/[slug]` | pages/osoba/[slug].astro | úplná, minimální, žijící, neznámý otec, dvě manželky, nevlastní sourozenec, dvojí předek, dlouhé jméno, mimo linii | správce, větve | 1440, 768, 390, 320 | poznat člověka a přejít na příbuzné | Failed | axe, přetečení, snímek → N04, N05, N08, N09, N22 |
| S17 | `osobnosti` | pages/osobnosti.astro | ruční výběr, automatický, prázdno | správce, větve | 1440, 768, 390, 320 | kdo vyčníval | Verified | axe, přetečení, snímek |
| S18 | `poznamky` | pages/poznamky.astro | vypnuté, zapnuté bez služby | správce, větve | 1440, 768, 390, 320 | přečíst připomínky | Verified | axe, přetečení, snímek |
| S19 | `predci` | pages/predci.astro | roky, celá data, sbalené generace, 1 osoba | správce, větve | 1440, 768, 390, 320 | najít předka v generaci | Failed | axe, přetečení, snímek → N06 |
| S20 | `pribehy/[slug]` | pages/pribehy/[slug].astro | dva příběhy ze skutečných dat | správce | 1440, 768, 390, 320 | číst příběh | Verified | axe, přetečení, snímek |
| S21 | `pribehy/index` | pages/pribehy/index.astro | jeden příběh, seznam 7, bez textu | správce, větve | 1440, 768, 390, 320 | vybrat příběh | Failed | axe, přetečení, snímek → N17 |
| S22 | `prijmeni` | pages/prijmeni.astro | tři řazení, rozbalené příjmení | správce, větve | 1440, 768, 390, 320 | najít příjmení | Failed | axe, přetečení, snímek → N06 |
| S23 | `rod/[slug]` | pages/rod/[slug].astro | roky, celá data | správce, větve | 1440, 768, 390, 320 | projít rod | Failed | axe, přetečení, snímek → N11 |
| S24 | `rodina/[id]` | pages/rodina/[id].astro | oba rodiče, neznámý otec, dvě manželství, dlouhé jméno | správce, větve | 1440, 768, 390, 320 | projít rodinu | Failed | axe, přetečení, snímek → N12 |
| S25 | `rody` | pages/rody.astro | 8 rodů, 6 rodů, žádný | správce, větve | 1440, 768, 390, 320 | vybrat rod | Failed | axe, přetečení, snímek → N17 |
| S26 | `statistiky` | pages/statistiky.astro | běžná, jedna osoba | správce, větve | 1440, 768, 390, 320 | zajímavá čísla | Failed | axe, přetečení, snímek → N13, N17 |
| S27 | `vejir` | pages/vejir.astro | 267 lidí, velký strom, přístup | správce, větve | 1440, 768, 390, 320 | přiblížit, najít, otevřít osobu | Failed | axe, přetečení, snímek → N03 |
| S28 | `vejir/[slug]` | pages/vejir/[slug].astro | Jan, krátký vějíř s dlouhým jménem | správce, větve | 1440, 768, 390, 320 | vějíř jiné osoby | Failed | axe, přetečení, snímek → N03, N18 |
| S29 | `zajimavosti` | pages/zajimavosti.astro | s tématy, po rodech, filtr, 70 položek, bez dat | správce, větve | 1440, 768, 390, 320 | číst podle tématu, času, rodu | Verified | axe, přetečení, snímek |
| S30 | `zapisy` | pages/zapisy.astro | 136 a 1 555 zápisů, filtr, od > do, bez výsledku, bez dat | správce, větve | 1440, 768, 390, 320 | najít zápis | Failed | axe, přetečení, snímek → N02, N03, N22 |
| S31 | `zdroj/[key]` | pages/zdroj/[key].astro | se snímkem, bez snímku | správce, větve | 1440, 768, 390, 320 | ověřit pramen | Verified | axe, přetečení, snímek |
| K01 | `Cause` | components/Cause.astro | příčina úmrtí v zápisu | správce | 1440, 390 | součást stránek | Verified | průchod a snímky |
| K02 | `Doba` | components/Doba.astro | události doby u osoby | správce | 1440, 390 | součást stránek | Verified | průchod a snímky |
| K03 | `Doklady` | components/Doklady.astro | značky doložení | správce | 1440, 390 | součást stránek | Verified | průchod a snímky |
| K04 | `Dokumenty` | components/Dokumenty.astro | karty, strany, podrobnosti | správce | 1440, 390 | součást stránek | Verified | průchod a snímky |
| K05 | `DumKarta` | components/DumKarta.astro | karta domu, ukázat na mapě | správce | 1440, 390 | součást stránek | Verified | průchod a snímky |
| K06 | `FamilyMap` | components/FamilyMap.astro | filtr rodů, shluk, okno | správce | 1440, 390 | součást stránek | Verified | průchod a snímky |
| K07 | `FanView` | components/FanView.astro | přiblížení, hledání, dva prsty, výběr osoby | správce | 1440, 390 | součást stránek | Failed | průchod a snímky → N03, N18 |
| K08 | `Filtr` | components/Filtr.astro | text, rod, roky, zrušení | správce | 1440, 390 | součást stránek | Failed | průchod a snímky → N03 |
| K09 | `Hledani` | components/Hledani.astro | výsledky, prázdno, Enter, Tab | správce | 1440, 390 | součást stránek | Verified | průchod a snímky |
| K10 | `Ikona` | components/Ikona.astro | ikony menu | správce | 1440, 390 | součást stránek | Verified | průchod a snímky |
| K11 | `LiniePoOtci` | components/LiniePoOtci.astro | rozbalení na mobilu | správce | 1440, 390 | součást stránek | Verified | průchod a snímky |
| K12 | `Menu` | components/Menu.astro | klávesnice, Esc, mobilní panel | správce | 1440, 390 | součást stránek | Failed | průchod a snímky → N19 |
| K13 | `MobileTree` | components/MobileTree.astro | strom na mobilu | správce | 1440, 390 | součást stránek | Verified | průchod a snímky |
| K14 | `Pedigree` | components/Pedigree.astro | strom na počítači | správce | 1440, 390 | součást stránek | Verified | průchod a snímky |
| K15 | `PersonLink` | components/PersonLink.astro | odkaz se stavem | správce | 1440, 390 | součást stránek | Verified | průchod a snímky |
| K16 | `PersonMap` | components/PersonMap.astro | mapka osoby | správce | 1440, 390 | součást stránek | Verified | průchod a snímky |
| K17 | `Poznamky` | components/Poznamky.astro | prázdný text, chyba serveru, zachovaný text | správce | 1440, 390 | součást stránek | Verified | průchod a snímky |
| K18 | `Prameny` | components/Prameny.astro | prameny domu | správce | 1440, 390 | součást stránek | Verified | průchod a snímky |
| K19 | `PrepinacDat` | components/PrepinacDat.astro | přepnutí a zapamatování | správce | 1440, 390 | součást stránek | Failed | průchod a snímky → N06, N16 |
| K20 | `PribehZdroje` | components/PribehZdroje.astro | rozbalené zdroje | správce | 1440, 390 | součást stránek | Verified | průchod a snímky |
| K21 | `ProhlizecZapisu` | components/ProhlizecZapisu.astro | šipky, Esc, dva prsty, adresa | správce | 1440, 390 | součást stránek | Verified | průchod a snímky |
| K22 | `Razeni` | components/Razeni.astro | přeskupení, adresa | správce | 1440, 390 | součást stránek | Verified | průchod a snímky |
| K23 | `Record` | components/Record.astro | karta zápisu | správce | 1440, 390 | součást stránek | Verified | průchod a snímky |
| K24 | `Rod` | components/Rod.astro | značka rodu | správce | 1440, 390 | součást stránek | Failed | průchod a snímky → N01, N10 |
| K25 | `RodBox` | components/RodBox.astro | box rodu | správce | 1440, 390 | součást stránek | Verified | průchod a snímky |
| K26 | `RodinnyBlok` | components/RodinnyBlok.astro | rodiče, partneři, děti | správce | 1440, 390 | součást stránek | Failed | průchod a snímky → N12 |
| K27 | `ZnackyLegenda` | components/ZnackyLegenda.astro | legenda | správce | 1440, 390 | součást stránek | Verified | průchod a snímky |
| K28 | `Base` | layouts/Base.astro | přeskočit na obsah, patička | všechny | 1440, 768, 390, 320 | rám stránky | Failed | klávesnice, axe → N05 |
| S32 | `prihlaseni` | netlify/, tools/export_web.py | s otázkou, bez nastavení | nepřihlášený | 1440, 768, 390, 320 | přihlásit se | Failed | axe, odeslání prázdné → N20 |
| X01 | `role správce` | – | vse | dle řádku | – | průřezový stav | Verified | měření skriptem |
| X02 | `role větev matky` | – | matcina-rodina | dle řádku | – | průřezový stav | Failed | měření skriptem → N01 |
| X03 | `role příbuzná mimo linii` | – | marie | dle řádku | – | průřezový stav | Failed | měření skriptem → N01 |
| X04 | `role s právem soukromé` | – | novakovi: jen obsah a odkazy | dle řádku | – | průřezový stav | Verified | měření skriptem |
| X05 | `žijící bez podrobností` | – | místo narození žijících v cizích větvích 0× | dle řádku | – | průřezový stav | Verified | měření skriptem |
| X06 | `cizí větev` | – | osoba z druhé větve ve verzi matky 0× | dle řádku | – | průřezový stav | Verified | měření skriptem |
| X07 | `odkazy a kotvy` | – | ukázka 67 627, čtyři přístupy asi 171 000, vadné 0 (obrázky dodává brána) | dle řádku | – | průřezový stav | Verified | měření skriptem |
| X08 | `zvětšený text 200 %` | – | 12 stránek bez přetečení | dle řádku | – | průřezový stav | Verified | měření skriptem |
| X09 | `odstupy textu WCAG 1.4.12` | – | 6 stránek bez přetečení | dle řádku | – | průřezový stav | Verified | měření skriptem |
| X10 | `omezený pohyb` | – | 0 prvků s animací | dle řádku | – | průřezový stav | Verified | měření skriptem |
| X11 | `viditelný fokus` | – | 30 zastávek na úvodu, 0 bez fokusu | dle řádku | – | průřezový stav | Verified | měření skriptem |
| X12 | `bez JavaScriptu` | – | 9 stránek, obsah je | dle řádku | – | průřezový stav | Failed | měření skriptem → N19 |
| X13 | `tisk` | – | 3 stránky, hlavička skrytá | dle řádku | – | průřezový stav | Failed | měření skriptem → N16 |
| X14 | `výkon na skutečném objemu` | – | 14 stránek změřeno | dle řádku | – | průřezový stav | Failed | měření skriptem → N02 |
| X15 | `návrat Zpět` | – | vějíř a filtr zápisů | dle řádku | – | průřezový stav | Failed | měření skriptem → N03 |
| X16 | `stará adresa /dum/` | – | přesměruje | dle řádku | – | průřezový stav | Verified | měření skriptem |
| X17 | `brána při přihlášení v prohlížeči` | – | jen jednotkové testy brány | – | – | průřezový stav | Not tested | – |
| X18 | `odečítač obrazovky` | – | NVDA, VoiceOver | – | – | průřezový stav | Not tested | – |
| X19 | `skutečný telefon` | – | dotyk jen simulovaný | – | – | průřezový stav | Not tested | – |
| X20 | `Firefox` | – | rozbalený výběr, vějíř, tisk | – | – | průřezový stav | Not tested | – |
| X21 | `Safari` | – | rozbalený výběr, dva prsty | – | – | průřezový stav | Not tested | – |
| X22 | `uložení připomínky na živé službě` | – | jen simulovaná chyba | – | – | průřezový stav | Not tested | – |
| X23 | `výpadek mapových podkladů` | – | bez sítě | – | – | průřezový stav | Not tested | – |
| X24 | `vysoký kontrast systému` | – | forced-colors | – | – | průřezový stav | Not tested | – |
| X25 | `pomalé připojení` | – | škrcená síť | – | – | průřezový stav | Not tested | – |
