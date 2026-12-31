# Finální UX/UI audit šablony (31. 12. 2026, po variantě B)

Audit podle zadání uživatele; jeho text končil uprostřed kapitoly 6, proto jsou váhy a výpočet pokrytí vlastní návrh.
Skóre platí pro stav před opravami. **Potom bylo opraveno všech 23 nálezů** a dvě chyby nalezené při opravách: hledání řadilo dějiny domů
špatně kvůli nové adrese a značkování rodů se na stránce vypnulo, když sestavené styly obsahovaly „(width<=760px)“.
Na skutečném objemu: Zápisy 3,3 → 1,8 MB (0,26 MB po zabalení), 32 805 → 25 032 prvků, úvod 1,4 → 0,7 MB, posun obsahu 0. U N21 zůstal
úvod záměrně přes celé okno.

## Výsledek

| Ukazatel | Hodnota |
|---|---|
| **UX Quality Score** | **74 / 100** |
| **Coverage Score** | **89 %** (76 z 85 položek ověřeno, 9 neověřeno) |
| Stránky a komponenty | 32 z 32 a 28 z 28 ověřeno |
| Nálezy | 1 × P0, 2 × P1, 9 × P2, 11 × P3 |

Předchozí běhy měly jinou stupnici (12/20 pro fork.6 i fork.8, 15/20 po variantě B), číslo 74 z nich proto nejde odečíst jako posun.
Tento běh poprvé prošel verze webu pro jednotlivé přístupy a našel v nich nejvážnější chybu.

| Oblast | Body | Proč ne plný počet |
|---|---|---|
| A Navigace a struktura | 11 / 15 | stejné titulky stejnojmenných lidí, štítky vypadají jako odkazy, šířka stránek se mění |
| B Genealogická použitelnost | 16 / 20 | vztahy, dvojí předek i nevlastní sourozenci sedí; cizí termín, krátký vějíř nečitelný |
| C Vzhled a responzivita | 11 / 15 | bez přetečení i na 320 px; rozbitý úvod přístupů, deník na mobilu |
| D Interakce | 11 / 15 | vše vyzkoušené funguje; po návratu zpět zmizí přiblížení a filtr |
| E Přístupnost | 12 / 15 | axe čistý až na N01 a N15, klávesnice a zvětšení v pořádku; odečítač neověřen |
| F Spolehlivost a soukromí | 7 / 10 | žádný vadný odkaz, cizí větev neunikla; N01 a odkaz na přihlašovací stránce |
| G Výkon | 6 / 10 | hledání 15–64 ms; seznam zápisů má 3,3 MB a 32 805 prvků |

## Nálezy a úpravy

P0 = rozbité, opravit hned. P1 = vadí při běžném použití. P2 = zhoršuje orientaci. P3 = drobnost.

| # | P | Nález a důkaz | Úprava | Kde |
|---|---|---|---|---|
| N01 | 0 | Přístup s jinou výchozí osobou: značka rodu se vloží do SVG, vějíř na úvodu ztratí jména a pod ním je shluk textu (39 a 120 odkazů beze jména). Značka je i uprostřed jména („Jan ● Novák“) na 17 a 10 stránkách. Stane se, když se rod jmenuje v jednotném čísle, tedy bez vlastních názvů `rody` u přístupu. Chyba je i ve fork.8. | Přeskočit `<svg>`, neznačkovat název po křestním jméně, `kontrola_webu.py` má značku v SVG hlásit | `tools/rody_html.py`, `znackuj_rody.py` |
| N02 | 1 | Zápisy na skutečném objemu: 3,3 MB HTML, 32 805 prvků, 6 177 odkazů, posun obsahu 0,21 (cíl 0,1), filtr 198 ms. Úvod má 1,4 MB kvůli vloženému vějíři. | Přepisy načítat až po rozbalení, skupiny vykreslovat postupně (`content-visibility`), vějíř na úvodu jako obrázek | `zapisy.astro`, `index.astro` |
| N03 | 1 | Po otevření osoby a návratu zpět zmizí přiblížení vějíře i filtr zápisů (9 → 136). Měřeno bez mezipaměti návratu; kde ji prohlížeč použije, stav zůstane. | Filtr do adresy jako už řazení, polohu vějíře do `history.state` | `Filtr.astro`, `FanView.astro` |
| N04 | 2 | Osoba, která je předkem dvakrát, má na stránce anglické „pedigree collapse“. | „V rodokmenu je dvakrát: …“ | `osoba/[slug].astro` |
| N05 | 2 | Stejnojmenní lidé, rodiny i vějíře mají shodný titulek stránky (až 3 ×). | Přidat roky života | `osoba`, `rodina`, `vejir` |
| N06 | 2 | Zvolená možnost je jednou tmavá, jednou hnědá a v deníku je z ní tlačítko. | Jeden styl přepínače | `PrepinacDat.astro`, `prijmeni.astro`, `denik.astro` |
| N07 | 2 | Hledání vypíše každou stranu vícestránkového dokumentu zvlášť se stejným názvem. | Jedna položka na dokument | `hledat.json.js` |
| N08 | 2 | Na osobě vypadají údaje (roky, vztah) stejně jako odkazy na oddíly stránky. | Údaje bez podkladu, podklad nechat odkazům | `osoba/[slug].astro`, `global.css` |
| N14 | 2 | Deník: na mobilu se tabulka posouvá do strany, datum je „2026-01-01“, citace je holý klíč zápisu bez odkazu. | Na mobilu řádky jako u Předků, české datum, odkaz na zápis | `denik.astro`, export deníku |
| N18 | 2 | Krátký vějíř (2–3 generace) zabere na mobilu třetinu šířky, písmo od 3 px. | Přizpůsobit měřítko skutečným generacím | `FanView.astro` |
| N20 | 2 | V přihlašovací otázce je název rodu odkazem za přihlášení. | Přihlašovací stránku neznačkovat | `znackuj_rody.py` |
| N23 | 2 | Připomínky uložené na `/dum/…` se po změně adresy na stránce domu neukážou. | Při čtení brát i starou adresu | `Poznamky.astro`, služba poznámek |
| N09 | 3 | „sestra osoby Jan Novák“ | „sestra: Jan Novák“ nebo druhý pád | `export_web.py` |
| N10 | 3 | Odkazy rodů a zaškrtávátka legendy jsou nižší než 24 px (odstupy axe přijal). | Zvětšit dotykovou plochu | `global.css` |
| N11 | 3 | Nadpis stránky rodu je odkaz sám na sebe. | Nadpis bez odkazu | `znackuj_rody.py`, `rod/[slug].astro` |
| N12 | 3 | Nadpis rodiny začíná malým písmenem („neznámý otec a …“). | Velké písmeno | `rodina/[id].astro` |
| N13 | 3 | Statistiky mají 20 popisků menších než 12 px. | Nejméně 12 px | `statistiky.astro` |
| N15 | 3 | Novinky: odkaz v textu odlišený jen barvou. | Podtrhnout | `novinky/[...vydani].astro` |
| N16 | 3 | Tisknou se i tlačítka (přepínač, „Rozbalit vše“, odkazy na oddíly). | Skrýt při tisku | `global.css`, `PrepinacDat.astro` |
| N17 | 3 | Prázdný web: „Žádný rod“ s prázdnými oddíly, „v průměru – let“, prázdný příběh. V menu nejsou, vede na ně jen odkaz. | Jedna věta místo prázdných oddílů | `rody`, `statistiky`, `pribehy` |
| N19 | 3 | Bez JavaScriptu nejde otevřít menu (v hlavičce zbudou 3 odkazy). | Bez skriptu ukázat seznam | `Menu.astro` |
| N21 | 3 | Úvod, mapa, zápis, deník a místo jsou širší než ostatní, nadpis při přechodu poskočí. | Společný levý okraj nadpisu | `global.css` |
| N22 | 3 | Osoba a Zápisy přeskakují úroveň nadpisu. | Srovnat úrovně | `Record.astro`, `zapisy.astro` |

## Co je v pořádku

- 67 627 odkazů ukázky a asi 171 000 ve čtyřech přístupech: žádný vadný odkaz ani kotva. Obrázky přístupů dodává brána.
- Žádná stránka nepřetéká do strany na 1440, 768, 390 ani 320 px, ani s textem na 200 % a s extrémně dlouhým jménem.
- Klávesnice: fokus je vidět všude, menu a okna se zavírají Esc a vracejí fokus. Dva prsty přibližují vějíř i dokument, ne stránku.
- Osoba z druhé větve ani místa narození žijících v cizích verzích nejsou. Při chybě uložení připomínky text zůstane.

## Pořadí prací

1. **Hned, před vydáním:** N01 a N20 (stejné místo v kódu), test s přístupem bez vlastních názvů rodů.
2. **Malý balík:** N04, N05, N07, N08, N09, N11, N12, N13, N15, N16, N22, N23.
3. **Práce se stavem a výkonem:** N03, N18, potom N02.
4. **Sjednocení:** N06, N10, N14, N17, N19, N21.

Cílový stav: každá stránka má stejný okraj a titulek s roky, údaj se od odkazu pozná na pohled, návrat vrátí člověka tam, kde byl,
a každý přístup vidí stejně dobrý web jako správce. Vzhled, menu ani adresy se nemění.

## Druhá kontrola

- Matice se skládá ze stromu zdrojů a skončí chybou, chybí-li v ní stránka nebo komponenta. Prošla.
- Podezřelé výsledky se měřily znovu: „hlavička se tiskne“ byla chyba měření, naopak „odkazy bez jména“ odhalily N01.
- Kontrolu dělal týž autor jako úpravy a audit, nezávislá není.

## Neověřeno

Přihlášení přes bránu v prohlížeči (jen jednotkové testy), odečítač, skutečný telefon, Firefox, Safari, živá služba připomínek,
výpadek mapových podkladů, vysoký kontrast systému a pomalé připojení. Časy jsou z místního počítače, ne ze sítě.
