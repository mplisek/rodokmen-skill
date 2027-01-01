# Co je nového

Změny ve skillu rodokmen, nejnovější verze nahoře. Každá verze má na GitHubu i
[vydání (Releases)](https://github.com/mplisek/rodokmen-skill/releases) – kdo chce dostávat upozornění,
dá v repozitáři **Watch → Custom → Releases**.

Projekt založený starší verzí Claude sám nabídne aktualizovat (pozná to podle souboru `VERZE`).

Tohle je fork ([mplisek/rodokmen-skill](https://github.com/mplisek/rodokmen-skill)). Verze `X.Y.Z-fork.N` stojí
na verzi X.Y.Z originálu a popisuje jen to, co fork přidává; níže jsou změny originálu. Čísla PR (`PR #19`)
odkazují na pull requesty v originálu (sarsonj/rodokmen-skill).

## 0.13.1-fork.10 – 1. 1. 2027

Hlavně Časová osa, Příběhy a stránka „Co hledáme“. Formát dat projektu se nemění.

### Nové

- Časová osa: hledání osoby a zvýraznění rodu (tlačítka jsou zároveň legenda barev). Po návratu z osoby je osa tam, kde byla.
- Časová osa: jméno je nad pruhem a větší, klepnout jde na celé jméno i pruh. Předek na víc místech je označený.
- Osoby bez dat mají na ose roky, ze kterých jsou zmínky, a leží u svých potomků, ne na začátku osy.
- Časová osa a `kontrola.py` mírně upozorní, když se dítě narodilo před sňatkem rodičů (`overeno`: `snatek-po-diteti`).
- Příběhy: přehled kapitol, který na počítači drží vedle textu, a pod příběhem „Kronika rodu“ – narození, sňatky a úmrtí lidí z každé
  kapitoly s odkazem na zápis. Skládá se sama z dat; kapitola potřebuje letopočet v nadpisu („Chalupa (1801–1850)“).
- Příběhy mají řádky v délce na čtení a na konci odkaz na další příběh.
- Co hledáme: filtr textu a rodu, u pramenů odkaz na osobu a u otázek „Vím k tomu něco“ s připraveným e-mailem (`web.json` → `kontakt`).
  Odkaz ze stránky osoby vede přímo na její otázku.

### Opravy

- Časová osa: letopočty nahoře sedí na pruhy (dřív byly posunuté až o 8 let).
- Časová osa ukazuje u obou rodičů stejný sňatek, ten, ze kterého dítě pochází; stačí ho mít ve faktech jednoho z nich.
- Z více údajů o narození nebo úmrtí platí nejpřesnější, který neodporuje prvnímu. Totéž používá kontrola časové návaznosti.
- Vějíř si pamatuje přiblížení, i když odejdete přes menu. Stejnojmenní lidé bez roků mají různé titulky stránek.
- Pořadí sňatku jde psát i římsky („× II. 18. 2. 1862“).
- Časová osa se na mobilu neotvírá prázdná a kroužek sňatku leží vždy na pruhu. Místo výřezu osy se tiskne jen věta, kde ji najít.

## 0.13.1-fork.9 – 1. 1. 2027

Formát dat projektu se nemění, přibyly jen nepovinné údaje u dokumentů a zajímavostí. **Stránky domů mají novou adresu** `/domy/…`, staré
odkazy `/dum/…` přesměrují. Upravili jste si stránku domu? Aktualizace vaši úpravu přesune na nové místo.

### Nové

- Dokumenty jsou karty s malým náhledem, seřazené podle druhu, času nebo rodu, s filtrem. Otevřou se v prohlížeči s listováním šipkami
  a přiblížením dvěma prsty; na každý jde poslat odkaz. Strany jednoho dokumentu jsou jedna karta. Dokumenty najde i hledání.
- V `dokumenty.json` jde vyplnit `druh`, `datum`, `nazev`, `skupina` a `strana`; bez nich rozhoduje první letopočet v popisu.
- Zajímavosti jsou vždy na webu všechny: po tématech, bez témat po rodech, uvnitř od nejstarší. Jdou přepnout na čas nebo rod
  a filtrovat; rok jde upřesnit řádkem `Rok:`.
- Osobnosti berou jen povolání samotného předka, od nejstaršího. Mistři a sedláci tam už nejsou, ukazují je Statistiky.
- Stránka osoby začíná rodinou, fakta jsou v oddílu Život.
- Filtr zůstává v adrese a po návratu zpět je vějíř tam, kde byl. Krátký vějíř vyplní plochu.
- Deník má česká data, odkazy na zápisy a na mobilu záznamy pod sebou.
- Výběrová pole a přepínače mají jeden vzhled. Menu funguje i bez JavaScriptu.
- Ukázková rodina má dokumenty.

### Opravy

- V přístupu, který nemá vlastní názvy rodů, se vějíř na úvodu rozpadl a značka rodu se vkládala doprostřed jmen lidí.
- Značka rodu se neplete do ženských příjmení („bratr Anny Novákové“) a na některých stránkách už nechybí.
- Zápisy a úvod jsou na velkém rodokmenu zhruba poloviční a při načítání neposkakují.
- Titulky stránek osob mají roky života, tlačítko Připomínka nezakrývá text a tlačítka se netisknou.

### Návody

- ZA Opava a AHMP Praha se čtou v prohlížeči přes doplněk Playwright, Claude in Chrome už není potřeba. Ověření a CAPTCHU řeší
  uživatel; když ochrana nepustí ani jeho, pošle snímky obrazovky sám.
- `cache.py z-chromu` hledá snímky i v profilu Playwrightu.

## 0.13.1-fork.8 – 31. 12. 2026

Formát dat projektu se nemění. Mění se knihovny webu, po aktualizaci projektu proto spusťte ve `web/` `npm ci`.

### Nové

- Domy jsou karty: na kartě je adresa, popis a odkaz na dějiny a mapu; lidé a zápisy z matrik se rozbalí na klepnutí.
  U domu bez dějin karta ukáže rovnou nejvýš čtyři předky. Okénko v mapě je kratší.
- Na úvodu je „Po otci až k dnešku“ vpravo vedle úvodního textu a statistik, na mobilu pod nimi.

### Opravy

- Nadpis úvodu se neopakuje, když je stejný jako název webu.
- Knihovny webu: vite 8.4, Pagefind 1.6 a `@netlify/blobs` 11. Nasazení na Netlify bere verzi `@netlify/blobs` z `web/package.json`.

## 0.13.1-fork.7 – 30. 12. 2026

Formát dat projektu se nemění. **Máte-li web s více přístupy a dějiny domů (`data/stavby.py`), aktualizujte a web znovu nasaďte:**
opravuje se únik textů mezi větvemi (viz Opravy).

### Nové

- Dům s dějinami má vlastní stránku: hospodáři jako kapitoly s lety, pramenem a událostmi své doby, další lidé a co zatím nevíme.
  Události se k hospodářům řadí podle roku; bez známých hospodářů se dělí po stoletích.
- Stránka osoby ukazuje rodinu jako malý strom, linii předků a dobu, ve které člověk žil. Místní události doplníte do `data/web.json`
  (`udalosti`).
- Výřez zápisu se otevře v prohlížeči s přepisem vedle.
- Menu má pět skupin s ikonami, hledání se otevře v okně. Vějíř má výběr osoby a přibližuje se Ctrl + kolečkem.
- Zajímavosti jde vybrat a seřadit po tématech (řádky `Téma:` a `Řada:`), ostatní web sbalí. `vzorce.py` najde, co se v rodině opakuje.
- Zápisy a domy jdou filtrovat. Zápisy, Co ještě najít a na mobilu i Předci ukážou nejdřív část, zbytek se rozbalí.
- Mapa rodu spojí obce, které by se překrývaly, do jedné kuličky; po přiblížení se rozdělí.
- Ukázková rodina má sedm domů, tři i s dějinami.

### Opravy

- Soukromí: web s více přístupy měl ve zdroji stránky Domy dějiny všech domů, i z cizí větve. Přístup teď dostane jen své domy;
  kdo nezná všechny lidi domu, uvidí jen své lidi, události ze zápisů, které vidí, čísla domu a památkovou ochranu.
- Přístupnost: ovládání mapy klávesnicí, kontrast, větší plochy pro klepnutí, nic nepřetéká do stran ani na úzkém mobilu.
- U hospodáře domu je vidět i pramen zapsaný textem.
- Přihlašovací stránka přebírá barvy projektu; úvod a Statistiky uvádějí stejný počet předků.
- Vydání nezastaví pomocný soubor `data/domy/chybi.txt`.

## 0.13.1-fork.6 – 30. 12. 2026

Formát dat projektu se nemění. Kontrola může v dosavadních datech ukázat nová upozornění. Export GEDCOM vynechá víc textů než dřív
(viz Opravy); kolik, vypíše v souhrnu.

### Nové

- Stránka osoby má mapku míst života (narození, sňatek, bydliště, úmrtí, hrob) s nápadem na „výlet po stopách“ a pod jménem odkazy
  na příběhy, zajímavosti a otevřené otázky, které o osobě píšou. Obce a domy jdou otevřít v Google Maps a Mapy.com.
- Hledání ukazuje osoby, rody, obce, domy a příběhy hned při psaní, pod nimi nálezy v textu stránek; otevře ho i klávesa `/`.
- Pod příběhem je seznam zdrojů: zápisy, na které text odkazuje, a řádky `Zápisy:` a `Zdroj:`. Příběh bez zdroje export připomene.
- Stránka „Co ještě najít“ a `co_najit.py`: události předků bez zápisu od nejsnazší, s odhadem let a knihou. Na webu jen s právem `denik`.
- `data/k_navratu.md` a `rejstrik.py navrat`: co teď nejde prověřit a kdy to zkusit znovu.
- `index_matrik.py`: zápisy, které už přečetli jiní badatelé, podle obce.
- `kontrola.py` hlásí křest s jinou matkou než ve stromu, rodiče ze zápisu, kteří ve stromu chybí, a obec přes 40 km od zbytku rodiny.
- `mista.py` u nové obce vypíše okres a kraj.

### Opravy

- Soukromí v GEDCOM: texty, které říkají, kdo údaj poskytl nebo zápis přepsal, a jména lidí, kteří mohou žít, se vynechají ze všech polí
  včetně přepisů, odkazů, popisů svazků a jmen obrázků. Jména ve starých zápisech zůstanou.
- Soukromí: kdo má v údajích jen „křest 1966“ bez data narození, je chráněný jako žijící. „Doložen 1724–1728“ není narození a úmrtí.
- Šetrnost k archivům: posun hodin počítače dopředu nezkrátí pauzu, kterou si archiv vynutil.
- „Hradec Králové“ a „Dvůr Králové“ se na webu neoznačí jako rod Králové.
- Časová osa obce neztrácí úmrtí u zápisu „* 1710 † 1741“.

Část nápadů a kódu je z forků mosladil, Psi-Hotel-Chyne, ochaloup, mpeterka a miloslavPansky – děkujeme.

## 0.13.1-fork.5 – 30. 12. 2026

Formát dat projektu se nemění. Kontrola může v dosavadních datech ukázat nová upozornění a na mapě může ubýt bodů (viz Opravy).

### Nové

- Stránka Příjmení: která příjmení se v rodokmenu vyskytují, od kdy do kdy, ve kterých obcích a u koho. Mužský a ženský tvar se
  počítají dohromady; tvary, které web nespojí sám, spojí `prijmeni_spojit` v `data/web.json`. Statistiky počítají příjmení stejně.
- `kontrola.py` hlásí osoby, kterým v přehledech chybí rok úmrtí nebo jiný letopočet.
- Druhé sestavení nebo náhled webu se ve stejném projektu nespustí, dokud první běží; dřív si navzájem přepsaly soubory.

### Opravy

- Roky života: „* 1754 (?), † 1835“ (bez pomlčky) neztratí úmrtí na webu, ve vějíři ani v GEDCOM; rozmezí „† 1822–1825“ se
  neukazuje jako jistý rok 1825.
- Soukromí: u „* 1920–1925, † 1990“ export GEDCOM bral jako rok úmrtí 1925, takže ochrana údajů mohla skončit příliš brzy.
- Značka × nezmizí lidem, kteří mají v údajích slovo „svobodný“ (třeba ze sčítání před svatbou).
- GEDCOM: svědek nebo první muž stejného příjmení nepřitáhne sňatek k cizímu páru (originál #351).
- Mapa: obec z názvu panství, matriky nebo domovské obce se nepočítá jako bydliště (originál #357).
- Sestavení webu se zastaví hned u verze, které chybí stránky; značkování a kontrola stránek jsou na Windows 2–3× rychlejší.
- `domy_export.py` píše seznam nenalezených adres jen z celého rodokmenu, ne z verze jednoho přístupu.

### Návody

- Hledání půlením v knihách bez rejstříku (originál #354), knihy filiálních kostelů a vlepené listy.

## 0.13.1-fork.4 – 29. 12. 2026

Formát dat se nemění. Některé značky * × † po aktualizaci změní barvu a kontrola může v dosavadních datech ukázat nová upozornění.

### Nové

- „Co je nového“: odkaz vede přímo na konkrétní zajímavost (i z úvodní stránky) a zajímavosti jsou u svého rodu. Přímí předci jsou
  seřazení podle čísla, příbuzní podle narození, zápisy podle data, příběhy a otázky podle české abecedy.
- Vysvětlivky ke značkám * × † jsou i na stránkách rodů.
- `kontrola.py` hlásí nefunkční odkazy na osoby v textech pro web i se správnou adresou, osobu „TÁŽ OSOBA jako …“ bez propojení
  v `SAME`, roli „jiné“ u vlastního křtu, sňatku nebo úmrtí a křtěnce, který je podle data nejspíš rodič.
- `prohlizec.py otevri --cekani` pro pomalé archivy; dvakrát za sebou bez odpovědi archiv na čas zastaví.

### Opravy

- Slovo „žijící“ v poznámce o někom jiném už neskryje dávno zemřelou osobu; sporné případy vypíše `kontrola.py`.
- Značka „hledat“ nesvítí tam, kde poznámka osoby nebo rejstřík říká, že kniha není online nebo se nedochovala.
- Kontrola čísel předků má méně planých poplachů.
- `mista.py pridej` neuloží bez potvrzení místo, které není obec, u vsi dá bod do vsi místo do středu katastru a vypíše, která slova
  výraz zachytí.

## 0.13.1-fork.3 – 28. 12. 2026

Formát dat se nemění. **Po aktualizaci projektu se na webu změní dvě věci:**

- **Výzkumný deník** vidí jen správce a přístupy s novým právem `denik`. Dřív stačilo právo `texty`; komu má deník zůstat, tomu
  doplňte v `data/web.json` do `prava` `"denik": true`.
- **Stránka Strom je zrušená.** Aktualizace nic nemaže, soubor `web/src/pages/strom.astro` v projektu smažte sami.

### Nové

- Stránka „Co je nového“: co na webu přibylo od posledního ostrého nasazení, a dvě předchozí vydání. Každý přístup vidí jen své,
  nové žijící jen správce. Ostré nasazení teď vyžaduje data uložená v gitu a samo je označí štítkem `web-RRRR-MM-DD`. Už
  zveřejněný web se označí zpětně (`vydani.py stitek`), jinak se novinky počítají až od příštího nasazení.
- Značky * × † u osob ukazují, co je doložené zápisem a co zbývá dohledat (originál #349).
- Ze stránky výchozí osoby a přímých předků vede odkaz na jejich řádek na časové ose.
- Část příběhu může být jen pro některé rody (`<!-- rody: N -->`).
- `ucastnici.py navrh` odvodí v zápisu rodiče a prarodiče; `rejstrik.py ukoly XS,S` vybere úkoly podle velikosti;
  `zapis.py prepisy --nahrad` opraví slovo v přepisu i překladu; `mapa.py hledej` bez filtru ukáže přehled knihy.

### Opravy

- Soukromí: žijící osobu v GEDCOM ani na webu neprozradí poznámka, sňatek ani nepřesný rok (originál #343, #348).
- Brzda dotazů na archivy snese poškozený stav a vrácené hodiny (originál #346).
- Založení a aktualizace projektu snesou přerušení a nechají cizí hooky (originál #344).
- Zápis dat počká na soubor krátce zamčený OneDrivem; když změna selže, vrátí se celá.
- Po nepovedeném otevření se neuloží předchozí snímek pod novým číslem; přerušené stahování z ARON se zopakuje.
- `matricula.py knihy` projde všechny stránky výpisu; snímky s barevným profilem skeneru jdou číst.
- `mista.py pridej` odmítne prázdný název, `portafontium.py` upozorní na posunuté číslo domu (originál #333, #329).
- Nalezené jméno ve vějíři je po přiblížení čitelné (originál #338). Export webu kreslí vějíře rychleji.
- Nápovědy na Windows radí příkaz, který tam funguje.

### Návody

- Postup pro prohlížeč filmů FamilySearch (na živém portálu zatím neověřený) a doplňky z praxe k dalším portálům.

## 0.13.1-fork.2 – 24. 12. 2026

Formát dat se nemění, přibyl jen nepovinný údaj `"dum"` v `mista.json`. **Web teď potřebuje Node.js 22.23.4 nebo novější**
(dřív 22.19.0); starší verzi před aktualizací projektu povyšte, jinak se web nesestaví.

### Nové

- Export GEDCOM zapisuje křest, pohřeb a kremaci jako samostatné události, přidá povolání a označí jako zemřelé i dávné
  předky bez data úmrtí. Chybějící obec si nedomýšlí a na konci vypíše, kolik čeho vyvezl (originál #324).
- Konkrétní dům na mapě: s `"dum": true` v `mista.json` má malou značku přímo na adrese a nepočítá se za obec (PR #169).
- Export webu upozorní, když po změně údajů osoby odkaz v textu vede na jejího jmenovce. Porovnává s předchozím
  exportem, takže poprvé si jen zapamatuje stav (originál #326, #283).
- Kontrola dat upozorní na „roz.“ ve jméně osoby; patří tam jen rodné příjmení.

### Opravy

- Údaje o osobě jsou na webu chronologicky: narození první, úmrtí poslední (PR #226).
- Šablona webu používá Astro 7.5.3 a novější závislosti.
- Souhlas s podmínkami holocaust.cz a Arolsen: návod radil příkaz s `!`, který v Claude Code nejde potvrdit. Nástroj teď
  vypíše celý příkaz pro samostatný terminál.

### Návody

- U ZA Opava a Archivu hl. m. Prahy Claude předem řekne, že čtení může odmítnout i uprostřed práce (originál #320).

## 0.13.1-fork.1 – 24. 12. 2026

Fork stojí na verzi 0.13.1 originálu: přebírá vše z verzí 0.12.2 až 0.13.1 (popis níže) a tři zatím nesloučené opravy.
Formát dat se nemění. **Aktualizujte projekt i kvůli bezpečnosti:** starší šablona webu používala Vite s kritickou chybou.

### Nové

- Z originálu mimo jiné: společný přehled far a knih (`fary.py`, `knihy.py`), židovské matriky na zayt.org (`zayt.py`), hroby
  na Slovensku (`cintoriny.py`), gruntovní knihy na Porta fontium, nové odkazy AHMP (`ahmp_odkaz.py`), zkušebně Codex.
- Kontrola dat upozorní na předka, který je sám doložený, ale k výchozí osobě vede přes nejistý článek, a s `--vse` vypíše
  dlouhé výčty celé (PR #319).
- `mista.py` hledá u rodokmenu s většinou míst na Slovensku nejdřív tam (PR #319).

### Opravy

- Šablona webu zamyká Vite 8.3.8 kvůli kritické zranitelnosti vývojového serveru (PR #296).
- Export GEDCOM pozná římský měsíc, pohřeb za čárkou, doplněk za středníkem a partnera se jménem v závorce (PR #318).
- Rok smrti nebo rok, kdy osoba žila, už na webu nevypadá jako narození; obec kmotra nebo svědka se na mapě osobě
  nepočítá (PR #315).
- Sňatek bez obce kontrola už nehlásí jako neznámé místo; pozná deník vedený po nadpisech, který jinak nikdo nečte (PR #319).
- Odkaz na snímek ARON najde dlaždice i v jiném digitálním objektu téhož svazku (i `aron_img.py odkazy --opravit`).
- Chybně zapsaná položka `ISSUES` kontrolu neshodí, jen se ohlásí. Osoba se chybným `SAME` nestane v GEDCOM vlastním rodičem.

### Jinak než v originálu

- Souhlas s podmínkami holocaust.cz a Arolsen potvrzujete dál sami příkazem v terminálu, Claude ho za vás nezapíše.
- Kramerius dál hledá jen ve veřejných dílech, všechna ukáže `--vse`. Mezipaměť snímků má výchozí velikost 25 GB.

## 0.12.1-fork.2 – 6. 12. 2026

Opravy z poznámek z bádání; formát dat se nemění, projekt stačí aktualizovat.

### Opravy

- Kontrolní čtení (`cteni.py`): tvary křestních jmen a pořadí slov nejsou spor, popis v `necitelne` porovnání
  nesloží, rozpor v poli mimo výřez je spor, čísla formulářů se neopakují; `porovnej-davku` zapíše výsledek do deníku,
  dávka se čte v plném rozlišení a shoda jen v háčcích je nejistá.
- Náhled nálezu (`nalez.py nahled`) zapisuje jen do `pracovni/`, první čtení jde z `nalez.py`.
- `kontrola.py`: jméno bez místa není chybějící obec, návrh čárky u sňatku, nový přepínač `--carky`;
  `mista.py smaz` a nenalezené místo se neukládá.
- Web s přístupy: zastaralá adresa viditelné osoby je jen varování s návrhem opravy (`export_web.py`).
- `prohlizec.py`: FamilySearch po jedné stránce a přihlášení dělá uživatel; `vyrez.py` ukládá záhlaví stránky.
- Windows: `aron_img.py` (neúplné `apu`) a `build.mjs`; `rejstrik.py` (`denik --help`, číslo svazku).

### Návody

- Pomocníci: model se uvádí vždy, úkoly jsou krátké; záporný výsledek hledání se dokládá v `matriky.md`.
- Nejasné datum nejdřív srovnat s písařem.

## 0.12.1-fork.1 – 4. 12. 2026

Fork sloučený s originálem 0.12.1 (export do GEDCOM a jednotný tvar faktů s čárkou – podrobně v sekci 0.12.1 níže)
a opravy z poznámek z bádání. **Kdo má web s přístupy**, po aktualizaci ho sestaví a nasadí znovu i s novou bránou.
Starší fakta bez čárky vypíše `kontrola.py` s navrženou opravou; vložená čárka může zrušit shodu s úryvkem
v `citlive_schvaleno`, kontrola ho pak ohlásí znovu.
Vydání obsahuje i změny verzí 0.11.1-fork.2 a 0.12.0-fork.1 (níže), které na GitHubu samostatně nevyšly.

### Nové

- Web s přístupy má obrázky na serveru jen jednou a brána pustí každému přístupu jen ty jeho; zdroje na webu mají
  nejvýš 3000 px.
- Úvod webu: značky `{pocet_rodu}`, `{rody}` a `{koren}` se doplní podle přístupu; kontrola upozorní na ručně psaný
  počet rodů.
- `oprava.py` povýší a smaže osobu, `nalez.py --dum`, `cteni.py` s dávkou kontrolního čtení a přehledem sporů.
- `prohlizec.py`: práce s kartami a stažení klikem (`klik --stahni`).

### Opravy

- Kontrola nehlásí jako citlivé příčiny úmrtí z 19. století jen proto, že poznámka nese datum zápisu (originál #267).
- Data, výřezy (barevný profil, díly i na výšku), náhled nálezu bez zásahu do dat, `mista.py` (malé osady, nápověda
  místo založení místa „--help“), `aron_img.py` se zkráceným id svazku.
- Povolání „pomocník“ v přepisu už není údaj o procesu; SOA Litoměřice má v návodech pauzu 10 s.

### Návody

- Rejstříky, knihy po vsích, starší prameny a mrtvé body; před aktualizací projektu ukončit běžící náhled.

## 0.12.0-fork.1 – 1. 12. 2026

Fork sloučený s originálem 0.12.0 (web na hostingu s Apache, tempo v prohlížeči, MZA, SOA Třeboň – podrobně v sekci
0.12.0 níže) a dva příspěvky otevřené v originále.

### Nové

- **Sčítání lidu 1857–1921** (PR #255): návod `reference/scitani.md`, hledání domů na Porta fontium
  (`portafontium.py scitani`, `domy`, `svazek`) a ukázkový zápis ze sčítání 1921.

### Opravy

- Kontrola dat odhalí víc chyb a strom i vějíř na webu jdou dál do minulosti (PR #256).
- Povolání „pomocník“ v přepisu (např. ze sčítání lidu) už kontrola dat ani kontrola webu nehlásí jako údaj o procesu;
  hlásí se jen ve spojení s bádáním („pomocník zapsal“, „čte pomocník“).
- SOA Litoměřice: v návodech pauza 10 s mezi dotazy i snímky.
- `tools/prohlizec.py` drží nové tempo: aspoň 10 s mezi stránkami, u MZA 15 s. V prohlížeči nepracují pomocníci.
- Brána pro Apache nevznikne u webu s přístupy nebo osobními odkazy (neuměla by je) – tam zůstává Netlify.

## 0.11.1-fork.2 – 27. 11. 2026

Opravy z používání a tři příspěvky otevřené v originále.

### Nové

- `oprava.py` zakládá a mění i poznámky o bočních příbuzných (`SIDE`) a novou osobu z jedné dávky lze hned uvést jako
  rodiče nebo partnera další.
- Návody: FamilySearch ve vestavěném prohlížeči, sčítání lidu Moravy a Slezska, práce v cloudu, jednotný zápis faktů
  (PR #249); rejstříky a civilní matriky AHMP, stažení snímku v eBadatelně, křty sourozenců a čtení rejstříků.

### Opravy

- `kontrola.py` hlásí jako chybu klíč, který je v `P`, `RODINA`, `SAME` nebo `LINES` dvakrát (dřív tiše platil poslední);
  `oprava.py` mění platný, tedy poslední výskyt.
- `kontrola.py` počítá řádky deníku z `denik.jsonl` (dřív hlásila 0).
- Povolání jako „pomocník slévačský“ už se nehlásí jako údaj o procesu.
- Windows: brzda nespadne na `PermissionError` při ukládání stavu; `npm run overit` nespadne na nečekané odpovědi webu
  a brzda s vlastním `curl -w` pozná odmítnutí (PR #254).
- Export do GEDCOM nespadne na aliasu v `SAME` bez vlastní položky v `P` (PR #251).
- `prohlizec.py` hlásí vypršený čas nebo nenačtenou stránku jednou větou; `denik.py`, `nalez.py` a `zapis.py` mají
  srozumitelnější nápovědu a hlášky.

## 0.11.1-fork.1 – 25. 11. 2026

Fork sloučený s originálem 0.11.1: export do GEDCOM (i do MyHeritage), `folio.py`, ZA Opava a AHMP jen v Claude in Chrome
(starý katalog AHMP končí 30. 11. 2026), opravy `mista.py`, `vyrez.py` a dalších nástrojů – podrobně v sekcích 0.11.1
a 0.11.0 níže. Nástroje forku (`nalez.py`, rejstřík, web, přístupy) zůstávají beze změny.

## 0.10.2-fork.2 – 23. 11. 2026

Fork znovu postavený na originálu 0.10.2: **bádání vede jedno sezení s uživatelem** jako v originále. Dřívější metodika
s agenty, frontami úkolů a kontrakty mezi agenty skončila (je ve značce `fork-metodika-2026-11`). Web, přístupy, archivy,
kontroly a rejstřík z forku zůstávají. Projekt založený dřívější verzí převede jednorázový skript (postup níže).

### Nové

- **Zápis nálezu jedním příkazem** `tools/nalez.py nahled|zapis` (podle návrhu z originálu, PR #187): snímek v plném
  rozlišení, výřez, rámeček, zápis s účastníky (i osoby z RODINA), přepis, odkazy u osob a řádek deníku – všechno, nebo nic.
- **Kontrolní čtení po pevných polích** `tools/cteni.py`: první i kontrolní čtení vyplní tatáž pole podle druhu zápisu
  (křest, sňatek, úmrtí); shoda = ověřeno, neshoda = spor pro uživatele v `pracovni/sporna_cteni.json`. Žádné třetí čtení.
- **Kontrola dodržování postupu** `tools/dodrzovani.py` ze záznamů sezení: zápis do dat mimo nástroje, síť na archiv mimo
  brzdu, pomocník zapisující do dat, nasazení bez brány.
- Plán bádání `data/ukoly.md` (prostý seznam) a `data/archivni_dotazy.md` místo šesti front; `STAV.md` s oddíly Pravidla od
  uživatele, Rozpracováno a Čeká na rozhodnutí, vede se ručně.
- `otazky.py ze-souboru`: otázky pro Co hledáme z `otazky_pro_rodinu.md` a `archivni_dotazy.md`.
- Agenti jen pro údržbu skillu: `metodik` a `upstream-sync`.
- **Kratší sezení, nižší spotřeba:** po bloku práce Claude zapíše předání do `STAV.md` a doporučí nové sezení (`/clear`);
  `tools/spotreba.py kontext` upozorní, když kontext sezení přeroste 200 tisíc tokenů (dlouhé sezení platí celý kontext
  v každém tahu znovu).

### Opravy

- `SKILL.md` z originálu bez rozporů forku (dva deníky, postup, který hlídač zakazoval); mapa knihy (`mapa.py`) a náhled knihy
  (`mapa_knihy.py`) rozlišené; nejvýš o desetinu delší než originál.
- Založení projektu nezastíní starý deník `research_log.md` prázdným `denik.jsonl` (poradí `denik.py migruj`).
- Test brzdy pro ZA Opava odpovídá zákazu skriptů od 0.10.1.
- Kontrolní čtení (`cteni.py`): pole, které zápis nevede (prázdné v obou čteních), a hodnota lišící se jen „(?)“ už nejsou
  spor; po shodě nástroj vypíše, kam výsledek zapsat (`overeno: "kontrolni-cteni"` u zápisu přes `oprava.py`, deník `--overeno`).
- Co hledáme: prameny a otevřené otázky pod sebou, každá otázka ve vlastním kontejneru; rod se v textu pramene neopakuje.
- `otazky.py ze-souboru`: stejný text ve dvou archivech nebo rodech nejsou duplicita.
- Brána a sestavení webu poznají neúplnou verzi (chybí úvodní nebo přihlašovací stránka, např. kvůli zámku OneDrive).
- Aktualizace projektu upozorní na odkazy na `research_log.md` ve vlastním `CLAUDE.md` a `STAV.md`.
- Web neukazuje interní čísla osob z rodokmenu v textech („syn Josefa (33)“ → „syn Josefa“); data pro bádání je mají dál.
- Kontrola dat upozorní, když rody přístupu (`web.json` → `pristupy[].rody`) nesedí s příjmením předka na daném čísle
  (např. přístup zkopírovaný z jiného kořene), a poradí správné číslo.
- `oprava.py` mění i popisek vztahu `rel` u osoby z RODINA (prázdný popisek dopočítá export).
- Dokumenty dětí a sourozenců kořene už nepatří do všech rodů: blízký předek jako rodič dává jen svůj rod po meči
  a dokument, jehož rody pokrývají celý web, je bez rodu (ukáže se u všech příběhů). Na stránce Dokumenty se dokument
  bez rodu zařadí do oddílu rodu stejného jména, ne do druhého oddílu na konci.

### Přechod projektu z 0.10.2-fork.1

1. Aktualizujte skill a v projektu spusťte `novy_projekt.py`; nástroje zrušené vrstvy ohlásí jako „šablona už nemá“ – smažte
   je a potvrďte `--vyreseno`.
2. Fronty převede `scripts/migrace_a.py <projekt>` z repozitáře skillu (nanečisto přehled k projití, pak `--zapsat`);
   převedené dotazy na archivy přepište do tvaru pro Co hledáme (`## archiv`, `- **Rod – osoba:** co a proč`).
3. `STAV.md` do nové šablony, archivace front, `rezim.json` a starého deníku (`denik.py overit-migraci` nejdřív).
4. `npm ci`, `npm run data`, `npm run build`, `tools/brana.py`.

## 0.10.2-fork.1 – 17. 11. 2026

Fork na originálu 0.10.2 (sloučeno) a navíc:

### Nové

- Záporný výsledek čtenáře jen s dokladem (z originálu 0.10.2, pravidlo R-HELP-006): nález „nenalezeno“ musí mít u každého
  snímku prošlého úseku první a poslední jméno a rozsah dat (`prohledano[].doklad`), jinak ho `vysledek.py over` odmítne. Čtení
  knihy bez rejstříku jde silnějšímu modelu (R-HELP-005).
- Osoby ze skupiny RODINA jsou vidět v nástrojích: `kontext.py --osoba <zkratka>` a `rejstrik.py osoba <zkratka nebo jméno>` ukážou
  fakta, poznámku, rodiče, zápisy a otevřené otázky; `rejstrik.py hledej` najde i jejich fakta. Starší rejstřík se sám přestaví.
- `commit.py --soubory` commitne i snímky rodinného dokumentu (`zdroje/<img>.jpg`, `vyrezy/<img>.jpg`), je-li dokument
  v `data/dokumenty.json`; jiné obrázky dál odmítne.
- Předání do další session (E7): `data/STAV.md` je předání rozpracované práce, úkoly zůstávají ve frontách. Oddíl Rozpracováno
  zapisuje `tools/stav.py predani pracovni/predani.json` celý, nebo vůbec (úkoly jen odkazem a jen otevřené, podklady z `pracovni/`
  přesune do `data/predani/`, pak commit); pravidla od uživatele mají vlastní oddíl (`stav.py pravidlo "…"`). `stav.py` obojí vypíše
  na začátku sezení; `stav.py kontrola` a `vyrad` převedou starší STAV.md. Badatel už STAV.md ručně neupravuje (hlídač).
  Pracovní soubory, které už nejsou potřeba, smaže badatel `stav.py uklid pracovni/<soubor>` (dřív mazání hlídač zamítl a `rm` nemá);
  zadání a výsledky úkolů, které jsou ještě ve frontě, ani přerušené zápisy nesmaže.
- Badatel má nástroj Edit: texty, které vede sám (`udaje_od_rodiny.md`, příběhy, zajímavosti, žádosti), doplní po částech; dřív je
  uměl jen celé přepsat a zápis z rodinných dokumentů odkládal. Hlídač dál pouští úpravy jen u těchto textů, v `pracovni/` a `mereni/`.
- Dva hlavní agenti (E6): `badatel` řídí bádání v projektu (dřívější `orchestrator`, jméno zůstává jednu verzi), `metodik` mění pravidla, kontrakty, nástroje a testy v repozitáři skillu z technických podnětů a rodinná data nečte. Pomocníci jsou rozděleni: badatel má čtenáře a ověřovatele, metodik testy, opravy a slučování z originálu.
- Web a brána (E5): `tools/kontrola_webu.py` ověří na sestaveném webu, že každý vztah (rodič a dítě, partneři) a každá účast v zápisu je vidět z obou stran; očekávání bere z dat projektu, ne z exportu (`--data`, `--bez-vazeb`). Brána (`tools/brana.py`) ukládá otisk dat, šablon a sestaveného webu a hlídač nasazení ho před nasazením přepočítá: změna po zelené bráně znamená bránu pustit znovu.
- Účastníci zápisu a tvrzení (E4): pole `ucastnici` u zápisu v `zaznamy.json` (osoba a role, nebo jméno a role) se píše jednou a zápis se z něj ukáže na stránce každého účastníka s jeho rolí; stránka zápisu ukáže i účastníky mimo rodokmen. `tools/ucastnici.py` (`stav`, `navrh`, `zapis`) doplní účastníky starším zápisům z dnešních seznamů `r`, nejisté role nechá k ruční kontrole. Nový zápis přes `zapis_vysledku.py` účastníky vyžaduje; přijatá tvrzení se ukládají do `data/tvrzeni.jsonl` (jen přibývá, oprava přes `nahrazuje`), kontrola hlídá osoby a odkazy.
- Pokračování a výřezy (E3): `tools/vysledek.py pripoj` připojí další část nálezu k témuž úkolu (první část zůstává, čerpání se sčítá), `zadani.py rozsir` vypíše zprávu pro pokračujícího čtenáře; `vyrez.py --out` odmítne výřez delší než 2000 px a `--dily` rozdělí široký řádek na díly s překryvem.
- Zápis bez pomocných agentů (E2): `tools/zapis_vysledku.py` zapíše přijatý výsledek jedním voláním (deník, zápis a přepis, mapa knihy, uzavření úkolu, navazující úkoly; vše, nebo nic; opakování nic nezdvojí), `tools/commit.py` commitne přesně soubory toho zápisu na aktivní větvi, `tools/stav.py` vypíše stav bádání bez historie rozhovoru, `tools/podnet.py` zapíše technický podnět pro skill (bez jmen z rodokmenu). Orchestrátor tyto nástroje a `fronta.py` spouští sám, soubory smí psát jen do `pracovni/`; agenti `fixer` a `committer` se v bádání nepoužívají.
  `stav.py` výsledek ve starém tvaru (z doby před kontraktem) neukazuje jako nález, ale radí ho přečíst, nebo zadat čtení znovu.
  Badatel smí zapsat role účastníků (`ucastnici.py zapis pracovni/…`), opravný řádek deníku (`denik.py pridej --opravuje`) a soubory
  měření v `mereni/`; `commit.py --soubory` bere i `mereni/`.
- Nový nástroj `tools/svazky.py`: svazek do katalogu `data/svazky.json` ze souboru v `pracovni/`, bez sítě – pro portály, kam skript nesmí
  (eBadatelna, SOA Třeboň, MZA). Údaje o svazku opíše čtenář v prohlížeči, zapíše badatel; kontroluje povinná pole, adresu a role v `pokryva`.
- `vysledek.py porovnej` porovná první čtení se všemi ověřeními naslepo téhož čtení (i třetí čtení `_overeni_c1_v2.json`); ověřené je jen
  pole je ověřené, když hodnotu prvního čtení potvrdí většina všech čtení, aspoň dvě (2 ze 3; při 2 : 2 ne); `zapis_vysledku.py` hlídá totéž.
- `commit.py` soubor ignorovaný gitem odmítne nahlas (dřív ho tiše vynechal).
- Web: u rodu na stránkách Jména, Domy a Mapa jeden barevný kruh místo dvou (`znackuj_rody.py` nepřidá kruh, když ho šablona už dala).
- Nový nástroj `tools/oprava.py`: badatel sám opraví chybná pole existujících zápisů (druh, datum, název, shrnutí, snímek, svazek) a míst
  (poloha, dotaz) ze souboru v `pracovni/` – s důvodem a dokladem, všechno nebo nic, po změně kontrola dat (nová chyba = vrácení),
  historie oprav v `data/opravy.jsonl` (chráněná před ručním zápisem).
  Tvar vstupu vypíše `oprava.py vzor`; nápověda `--help` povolených nástrojů už není blokovaná.
- Badatel má cestu ke všem datům, která bádání mění (dřív narážel na jednu chybějící cestu za druhou): `tools/oprava.py` umí
  i osoby (pole, fakta včetně bydliště, nová osoba v P i RODINA), rodinné dokumenty, nová místa a otevřené otázky – vždy s důvodem
  a dokladem, vše nebo nic, s kontrolou dat a historií; u `osoby.py` mění jen text dotčené položky (`tools/osoby_upravy.py`).
  Texty, které vede sám (`STAV.md`, historie, údaje od rodiny, zajímavosti, příběhy, žádosti), smí upravovat přímo; snímky rodinných
  dokumentů ukládá a začerňuje `vyrez.py`. `stav.py` vypíše, co badatel smí zapisovat podle platného hooku (dlouhé sezení má definici
  agenta z doby startu).
- Nový `tools/audit_dat.py`: kontrola historických dat bez čtení snímků (druh zápisu, svazek v katalogu, rok zápisu proti faktu osoby,
  osoby u řádku deníku proti účastníkům zápisu, doc bez zápisu, negativ bez rozsahu) s návrhem opravy; jen čte.
- `zapis_vysledku.py`: nanečisto kontroluje i řádek deníku (délka polí); audit už zapsaného zápisu (`"audit": {"zaznam", "vysledek"}`)
  potvrdí nebo zpochybní přepis bez nového zápisu. Porovnání čtení bere měsíc jako měsíc u každé hodnoty s rokem a „č.“ = „čp.“.
- Z originálu (#203) s úpravami pro fork: `tools/rejstrik.py` – rejstřík dat jen pro čtení (osoba, svazek, hledání, zápis, deník,
  podklady) za stovky tokenů místo čtení celých souborů. Deník čte z `denik.jsonl`, osoby u řádku deníku a účastníci zápisu jsou
  jisté vazby (odhad podle jména jen tam, kde vazba chybí), platí jen pro přesný obsah dat, `sql` jen čte, u svazku ukáže i mapu
  knihy. Zdrojem pravdy zůstávají soubory v gitu; badatel smí jen čtecí příkazy.
- Z originálu: lhůta pro předání svazků úmrtí do archivu je 75 let (#200), kolečko myši přibližuje vějíř kolem středu (#197), kontroly
  rodiny čtou data jednotně přes `datumy.py` – rozsahy jako „asi 1760–64“ nebo „* asi 1620–1630“ už nedávají falešné poplachy;
  nový `rodiny.py` pro rekonstrukci rodiny a výběr mezi kandidáty stejného jména (#201).
- Web, stránka Co hledáme (ADR 0009): otázky pro rodinu a otevřené otázky v kontejnerech po rodech (Obecné první, jeden kontejner na
  rod v barvě rodu), prameny v archivech podle archivů s barvou rodu u každé položky, i dotazy čekající na odeslání. Vrací se sekce,
  které po převodu front na úkoly zmizely: `otazky.py z-fronty` převede veřejnou část front na nepotvrzené koncepty, `potvrd --rod`
  je potvrdí po rodech; rod jde zadat i názvem.
- Web: kontejner vázaný na rod má barvu rodu na celém webu (komponenta `RodBox`, zajímavosti v kontejneru svého rodu); kontrola webu
  hlásí kontejner bez barvy rodu, obecný s barvou, víc kontejnerů téhož rodu na stránce Co hledáme a nepotvrzenou otázku na webu.
- Porovnání čtení: kopie téhož ověření pod jiným názvem se nepočítá jako další čtení (upozorní na ni); u polí s datem se měsíc
  porovnává jako měsíc (`Februar` = `Febrr.`, `9ber` = `Novembris`), ne jako text.
- Kontrakt čtení (E1, `analyza/navrh-optimalizace.md`): `tools/vysledek.py` (kontrola zadání, nálezu a ověření; souhrn nálezu; porovnání dvou čtení po polích) a `tools/zadani.py` (zadání pro čtenáře jako soubor, rozšíření rozsahu jako pokračování téhož úkolu). Odmítne osobu jménem, signaturu místo klíče svazku, čtení mimo rozsah, hledání v prameni, který roli nevede (`svazky.json → pokryva`), a „nenalezeno“ bez dočtení; dosažený strop, nedostupný portál a nečitelný snímek jsou vlastní stavy. Ověřovatel vrací jen vlastní přepis. `mapa.py zapis` zapíše buď všechny stránky, nebo žádnou, a signaturu převede na klíč svazku. `fronta.py rozdel` s vlastními osobami, typem a cenou části, `uprav --dod`.
- Zmírnění škod z prvního běhu orchestrátoru (E0, `analyza/navrh-optimalizace.md`): úkoly se slučují jen ve stejné frontě a jen při shodném cíli nebo stejném typu a stejných osobách (ne při pouhém překryvu osob), `--nove` sloučení zakáže; `denik.py pridej` odmítne osobu, která není v `data/osoby.py` (jméno místo klíče); `aron_img.py` bez zadaného výstupu ukládá do `pracovni/snimky/`, ne do aktuální složky; `data/.rozpocet.json` je v `.gitignore`; hook pluginu volá nejdřív `python`; `browser-reader` má výčet nástrojů; orchestrátor smí číst `fronta.py cekajici | plan | historie | kalibrace` a drží jeden model po celé sezení.
- `tools/spotreba.py`: skutečná spotřeba sezení podle rolí a úkolů ze záznamů Claude Code (jen čte); výchozí měření v `analyza/baseline-2026-11-15.md`.
- `tools/pracovni_prehled.py`: soupis stažených svazků ARONu a ostatních snímků v `pracovni/` s vazbou na deník; `--hledej` před stažením, `--json`. Jen čte, bez sítě.
- Deník: zakázaný vzor „mnou“ (první osoba); nahrazený záznam (`--opravuje`) se na zakázané vzory nekontroluje a oprava projde i při starším záznamu, který nový vzor porušuje.
- Hook `committer`a: `<`, `>`, `;`, `&`, `|` a víc řádků jsou povolené uvnitř uvozovek zprávy (řádek `Co-Authored-By: Jméno <e-mail>`); mimo uvozovky a `$` či zpětné apostrofy dál ne.
- Fronta úkolů: přehled čekajících (`fronta.py cekajici`, `seznam` je jen počítá), `fronta.py odeslano --uzivatel` pro dotazy archivu a otázky pro rodinu (odesílá vždy člověk, výchozí lhůta odpovědi 30 dnů v `rezim.json → odpoved_dnu`), typy `skill`, `test` a `údržba` se ve frontách nevedou (poznámky pro skill, `analyza/ukoly_na_skill.md`).
- Mapa knihy `tools/mapa.py` (S-011, S-007): `hledej` odhadne snímek pro písmeno, rok nebo číslo z už popsaných stránek (jen rada, hledání neuzavře), `zapis` přidá údaje o stránkách z výsledku čtenáře, identita snímků z `aron_img.py`, `pracovni/aron` a mezipaměti eBadatelny; mapa je v `rodokmen_mapy/` vedle mezipaměti (mimo úklid). `cache.py stav` ukáže stažené snímky na nalezený záznam. Před každým čtením se orchestrátor i čtenáři ptají mapy, mezipaměti a historie.
- `tools/prohlizec.py`: vlastní Edge pro agenta `browser-reader` na portály, kam skript nesmí (start/stop/stav, otevri, klik, pis, text, snimek); pauza 5 s (10 s při listování), strop 120 otevření za hodinu, jeden archiv na relaci, stop při 403/429/CAPTCHA se zapisuje do brzdy; hook zamítá ruční spuštění prohlížeče s adresou takového portálu nebo s ladicím portem. Uživatel prohlížeč nespouští ani nenastavuje.
- Rozpočet na noc: pásma ceny S až XL, řazení priorita a cena, práh XL (jen po schválení člověkem), rozpočet okna v `rezim.json`, `fronta.py plan` a `kalibrace`; `dalsi` přidělený úkol označí `probíhá`; číslo úkolu se po smazání znovu nepřidělí.
- Historie úkolů `data/ukoly_historie.jsonl` (`fronta.py historie`, `hotovo --denik --soubory --spotreba`), metadata čtení v deníku (`--ukol`, `--nastroj`, `--model`, `--snimky`; na web nejdou) a `fronta.py znovu --starsi-nez <verze> --zaloz` pro opakované čtení jen těch neúspěšných čtení, která dělal starší nástroj.
- Router úkolů: vstupní fronta `ukoly_vstup.md` (v šabloně), `fronta.py smeruj | rozdel | zaparkuj` s povinnou definicí hotového, ceny S až XL, stav `čeká` s datem; `fronta.py selhani` a `rezim.json → opakovani` (po přechodné chybě portálu nejdřív za dvě noci, pak víkend, pak pracovní doba, pak jedno rozhodnutí za portál; po zákazu rovnou). Starší projekty bez `ukoly_vstup.md` fungují jako dřív.
- Fronta úkolů k rozhodnutí: rozhodovací postup směrování v `reference/nocni_rezim.md`; `fronta.py pridej rozhodnuti` vyžaduje otázku, možnosti a výchozí postup, `fronta.py kontrola` varuje u úkolů bez nich i u úkolů, které vypadají jako práce; orchestrátor frontu rozhodnutí auditoval a zakládá jen skutečná rozhodnutí.
- Návody (`reference/matriky.md`, `portaly.md`): křest hledat v celém roce, názvy obcí z hlavičky archivu bez domýšlení diakritiky, rejstřík sňatků v AHMP jen u některých farností.
- Noční fronta jen pro úkoly bez člověka (`reference/nocni_rezim.md`, orchestrátor, researcher): úkoly na prohlížeč, archiv, rodinu nebo lhůtu rovnou do své fronty s důvodem.
- Agenti: výřez pro `verifier` je narovnaný, v plném rozlišení a nejvýš 2000 px na delší straně; `verifier` při zmenšeném snímku hlásí „crop too large“ místo hádání.
- Mezipaměť snímků: výchozí limit 25 GB (dřív 5 GB); `RODOKMEN_SNIMKY_GB` ho dál přepíše.
- Agent `committer` a krok 6 orchestrátora: commit po každém dokončeném ověření, jen vyjmenované soubory na zadané větvi (výchozí `main`, jinak větev, na které se pracuje); hook `committer`u povolí jen bezpečné git příkazy a orchestrátoru čtení větve a stavu.
- Agenti: SessionStart hook `hooks/zapis_koren.py` zapíše cestu pluginu do `pracovni/.plugin_root`, `kontext.py` podle ní najde pravidla i v Bash nástroji (ten `CLAUDE_PLUGIN_ROOT` nemá).
- `vyrez.py --out SLOŽKA`: výřez jen do zadané složky (agent nezapisuje do veřejných `zdroje/` a `vyrezy/`).
- Agenti `researcher` a `orchestrator`: skripty k archivu přes `slusne.py`, výřezy do `pracovni/vysledky/`, jeden řádek na výřez a řádek jmenovaný v kartě.

- **Brána po aktualizaci verze a kontrola pokrytí (Fáze D).** `tools/brana.py` v projektu spustí bez sítě kontroly dat, front, deníku,
  veřejných otázek a `kontrola_webu.py` nad každou sestavenou verzí webu a vyhlásí zelená / červená / nepokryto (výsledek v
  `pracovni/brana.json`). `novy_projekt.py` při změně verze starý výsledek smaže a `hlidac_site.py` nepustí nasazení (ani testovací),
  dokud brána není zelená pro aktuální verzi projektu. `scripts/pokryti.py` hlídá, že každý nástroj a každá trasa webu má test
  (registry `tests/e2e/stranky.json` a `vyjimky.json`), anglická vrstva je anglicky a pravidla mají platné otisky; běží i v CI.
- **Sada agentů a jejich nástroje (Fáze C).** `agents/` v pluginu (anglicky): `orchestrator` (spouští se jako hlavní vlákno,
  `claude --agent rodokmen:orchestrator`), `researcher`, `browser-reader`, `verifier`, `upstream-sync`, `test-runner`,
  `failure-analyst`, `fixer`, `test-author`; každý má kritérium dokončení. `tools/kontext.py` sestaví kontextový balíček osoby
  a pravidel vybraných podle témat (jen čtení, nikdy neořezává mlčky). `scripts/sync_report.py` ukáže, co je nového v originále
  (commity, verze, dotčené soubory, překryv s forkem, pravidla k přezkoumání; jen lokální git). Hook pluginu
  `hooks/hlidac_orchestratora.py` dovolí orchestrátorovi v Bashi jen výpis z `fronta.py` a `kontext.py`.
- **Vynucovaná forma výzkumného deníku a veřejných otázek (Fáze A).** Deník je strukturovaný soubor `data/denik.jsonl` (jen
  přidávání) a tabulku na webu z něj generuje skript: `tools/denik.py` (`pridej`, `vykresli`, `over`, `migruj`, `overit-migraci`).
  Chybný záznam se odmítne (datum, výčet výsledku, rozsah u negativního výsledku, délky, zakázané údaje o procesu: čísla úkolů,
  jména agentů a modelů, cesty, opravy uvnitř textu). Převod starého `research_log.md` nic neztratí: původní řádek se uchová
  v poli `puvodni`, procesní údaje v `proces`, řádky k ruční kontrole se na web nedostanou a jsou v protokolu.
- **Veřejné otázky odděleně od vnitřní fronty:** `tools/otazky.py` a `data/verejne_otazky.json` (otázky pro rodinu a prameny
  mimo online matriky), na web jde jen ručně potvrzený záznam; koncept z úkolu `otazky.py z-ukolu`. Opravuje únik hlaviček
  úkolů (`U-0013 | P2 | …`) na stránku Co hledáme.
- **Fronty se jmenují `ukoly_*`** (`ukoly_na_rodinu.md`, `ukoly_dotazy_na_archivy.md`) a nikdy se nečtou při sestavení webu;
  `fronta.py prejmenuj` převede staré názvy (`otazky_pro_rodinu.md`, `archivni_dotazy.md`), do přejmenování fungují oba.
  Úkoly mají pole `zavisi` a `fronta.py frontier` vypíše ty, jejichž závislosti jsou hotové; `dalsi` blokovaný úkol nepřidělí.
- **Jednotná značka rodu na celém webu (Fáze B):** po `astro build` (před `pagefind`) nahradí `tools/znackuj_rody.py` holý název
  rodu v textech všech stránek značkou (barevný kruh a název s odkazem); autor textu nic neznačkuje. `tools/kontrola_webu.py`
  hlídá holé názvy, barvu a pořadí značek a procesní text na stránkách a běží i v CI nad ukázkovým webem.
- **Pravidla pro agenty v angličtině** (`skills/rodokmen-agents/rules/`, 30 pravidel v osmi tématech: jistota údajů, ztotožnění, „nenalezeno“,
  knihy a stránky, pomocníci, zápis dat, procesní údaje, archivy) a tenký anglický skill `rodokmen-agents` pro agenty. Každé pravidlo
  odkazuje na zdrojový oddíl českých návodů a `scripts/pravidla.py` hlídá otisk oddílu: změní-li se oddíl (třeba po sloučení z originálu),
  pravidlo je zastaralé, dokud se nepřezkoumá. Návody a `SKILL.md` zůstávají česky. `scripts/jazyk.py` hlídá, že anglická vrstva je anglicky.
- **Kontrola anonymity před pushem** (`scripts/anonymita.py`, `.githooks/pre-push`): lokální seznam zakázaných řetězců (jména, čísla osob),
  kontrola všech commitů určených k pushi včetně zpráv, maskovaný nález, nikdy nepřepisuje historii. Instalaci hooku provádí uživatel.
- **Hlídač zápisů** (`tools/hlidac_zapisu.py`): hook zamítne ruční úpravu `data/denik.jsonl`, `data/verejne_otazky.json` a
  generovaných souborů webu a napíše, kterým skriptem se to dělá; čtení, kopie z nich, zápis skriptem, git ani build neblokuje.
  Zapisuje ho `novy_projekt.py` vedle hlídače sítě a vypíná se stejně (`--bez-hlidace`).
- Export webu čte deník a veřejné otázky z nového úložiště, dokud je prázdné, platí dosavadní soubory; chyba formy v novém
  úložišti sestavení zastaví (`CHYBA`). Glosář `GLOSSARY.md` a záznamy rozhodnutí `docs/adr/`.

### Opravy

- **Hlídač sítě neblokuje testování vlastní práce.** `novy_projekt.py` už nezapisuje plošný zákaz `curl`/`wget`
  (`permissions.deny`), který blokoval i `curl` na localhost a na vlastní nasazený web; místo něj je zapnutý úzký hlídač
  (jen weby archivů mimo brzdu). Při aktualizaci se starý zákaz odstraní a hlídač se zapne, takže ochrana archivů neklesne;
  `--bez-hlidace` zůstane vypnutý. Volné jsou localhost, `*.netlify.app`, `*.workers.dev`, nově `*.pages.dev` a vlastní
  domény z `data/web.json` (`domeny`). Test `test_hlidac_rozsah.py`.

## 0.10.1-fork.1 – 13. 11. 2026

Fork na originálu 0.10.1 (sloučeno) a navíc:

### Nové

- **Noční a víkendový režim, fronty úkolů:** `tools/fronta.py` (úkoly na noc, k rozhodnutí, k bádání; slučování duplicit,
  třídění podle priority, mazání hotových, zámek „bádání × úprava skillu“), konfigurace `data/rezim.json` (pracovní doba,
  svátky, počet pomocníků), pravidla v `reference/nocni_rezim.md` a šablony zápisů v `reference/zapisy.md`.
  `kontrola.py` hlásí údaje o procesu (pomocník, „ověřeno na snímku“…) v textech pro web.
- **markdownlint:** `.markdownlint.yaml`, `.editorconfig` a kontrola `.md` v CI.

### Opravy

- `npm run nahled -- --port <číslo>` pustí druhý náhled na jiném portu (`--ignore-lock` přidal i originál, #186).
- Test `test_soal_zoomify.py` hlídá, že 403 zastaví web v brzdě a 404 skončí srozumitelnou hláškou bez opakování.

### Návody

- Metodika z hlášení uživatelů (originál #167, #174, #177, #181, #188): přečíslování domů, smíšené knihy po vsích, dva páry
  stejných jmen v obci, místo původu („ex <obec>“), pasti kurentu a čtení podivných příjmení, gruntovní knihy a kroniky,
  evangelíci na Moravě, průměrná délka generace 30–35 let; portály: ARON MZA (pozemkové knihy zdarma), globální hledání
  a rejstříky SOA Třeboň, Geneteka, FamilySearch pro Slovensko (filiální obce, „Image Restricted“), matriky.online.

## 0.13.1 – 22. 12. 2026

Skill jde nově používat i v Codexu, zatím zkušebně. V Claude Code se nic nemění.

**Nové**

- Codex: nainstalujete ho stejnou větou jako v Claude Code („Nainstaluj mi plugin rodokmen z …“) a aktualizujete větou
  „Aktualizuj plugin rodokmen“.
- Codex standardně blokuje internet, takže by nešlo stahovat z archivů. Při zakládání projektu se vás proto zeptá,
  jestli ho smí pro složku rodokmenu povolit (#42, díky xsigik).
- Kontrola verze pozná i skill nainstalovaný v Codexu a poradí, jak ho aktualizovat.

**Dobré vědět**

- Hlídač sítě funguje jen v Claude Code. V Codexu brzdí stahování samotné nástroje.

## 0.13.0 – 22. 12. 2026

Nové archivy a databáze a společná paměť o farách a knihách. Formát dat se nemění. Nové nástroje se do projektu
dostanou při aktualizaci (Claude ji nabídne sám).

**Velké díky: Borda** za přípravu celého vydání – výběr příspěvků, jejich úpravy a testy (#302).

**Nové**

- Claude si pamatuje, do které fary která ves v které době patřila a za které roky jsou její knihy online. Ke knihám si
  píše, kde je rejstřík a na kterém snímku začíná který rok, takže příště otevře rovnou správné místo. Využijí to všechny
  vaše rodokmeny, proto je to mimo projekt, ve složce `.rodokmen_sdilene` ve vašem uživatelském účtu (#293, díky ondrajanak).
- Židovské matriky, kontrolní matriky a familiantské knihy na zayt.org (#291, díky filiptoth94).
- Sčítání lidu 1857–1921: návod, kde a jak ho v jednotlivých archivech najít. Západní Čechy (Porta fontium) jdou i bez
  prohlížeče. Ukázkový projekt má nově i zápis ze sčítání 1921 (#255, díky xkraust).
- Slovensko: sčítání 1930 na Slovakianě v prohlížeči (#199) a hroby na cintoriny.sk (#117, díky jozefizso).
- Oběti 2. světové války: databáze obětí holocaust.cz (#123), Arolsen Archives (#124) a zemřelí v Mauthausenu (#122).
  Holocaust.cz a Arolsen chtějí souhlas s podmínkami – Claude vám je ukáže, zeptá se a bez vašeho „ano“ nic nestáhne
  (díky srameko).
- Encyklopedie dějin města Brna: adresy, povolání a hroby (#121, díky srameko).

**Návody**

- Než Claude otevře první snímek, zjistí, do které fary ves v hledaném roce patřila.
- Co z holocaust.cz a Arolsenu smí na rodinný web: přepis s citací a odkazem ano, kopie karty z Arolsenu ne.

## 0.12.5 – 21. 12. 2026

Návody, dokumentace a drobnosti od přispěvatelů. Nic se nemění ve formátu dat ani šablony webu, projekty se aktualizují jako obvykle.

**Nové**

- Jednodušší instalace a aktualizace: stačí o ně požádat Clauda („Nainstaluj mi plugin rodokmen z…“), nebo použít
  jeden příkaz v terminálu (díky Borda).
- Doporučené modely: hlavní Claude Opus 5.6 (staré písmo čte výrazně lépe než Opus 5.5), pro pomocníky Sonnet 5.6.
- Přehled všeho, co jde nastavit (velikost a složka mezipaměti snímků, složka brzdy, cesta k `curl`), je
  v `docs/nastaveni.md` (díky AdamFiser).
- Návod ke sporným čtením: nejdřív je znovu projde silnější model ze snímků na disku, uživateli jde jen zbytek
  (díky ondrejcitek-star); u příjmení se vždy ověřuje první písmeno (ſſ × P, Sl- × K, díky svamberk).
- Nové prameny v návodech: písemnosti vrchnosti, zemské desky a databáze vodních mlýnů (díky mandmi92); FamilySearch
  ve vestavěném prohlížeči a sčítání lidu (díky zdenekhejl); SOA Třeboň čti v přiblížení a při varování
  archivu „Příliš mnoho požadavků“ přestaň (díky elhombreforestal).
- Kontrola dat počítá řádky deníku s ID jako `BA-1` a upozorní na opakovaná ID; návody k předání výzkumu a GEDCOM
  (díky vlapacek). eBadatelna hlásí, že čeká na další pokus (díky vlapacek).

**Opravy**

- Knihy úmrtí jdou do archivu po 75 letech od posledního zápisu, ne po 30 (§ 23 zákona 301/2000 Sb.); 30 let platí jen
  pro vydání jednotlivého zápisu na úřadě. Opraveno v návodech, v README i ve výpisu
  `ged_import.py` (díky jirihajek).
- README správně uvádí, že pražské matriky (AHMP) a ZA Opava jdou jen přes Claude in Chrome.
- Brzda zná limity krajských Krameriů (kramerius.cbvk.cz, kramerius.svkpk.cz); nový projekt ignoruje složky
  `.playwright-mcp/` a `dokumenty/originaly/` (díky jirihajek a vlapacek).
- Překlep ve větě o dotazech na uživatele (díky chrabros).

## 0.12.4 – 21. 12. 2026

Souhrn oprav, které do skillu přinesli přispěvatelé. Změny ve vytváření webu a v kontrole dat se projeví po aktualizaci
projektu (Claude ji nabídne sám).

**Velké díky: Borda** za přípravu celého vydání – výběr příspěvků, jejich opravy a testy (#302).

**Nové**

- Kontrola dat (`kontrola.py`) upozorní na prohozené rodiče (jméno ženy na čísle otce a naopak), osobu zapsanou
  dvakrát a předka, který by byl svým vlastním předkem. Strom a vějíř na webu jdou do 14. generace; vějíř se zvětší
  jen tomu, kdo tak vzdálené předky má (díky ochaloup).
- Mapa na webu ukazuje jen obce, kde osoba sama žila; kontrola vypíše všechny předky, kterým se obec určit nepodařilo
  (díky tomas-novak). Kdo chce na mapě i fary křtů a sňatků, nastaví ve `web.json` `"mapa_fary": true` (díky svamberk).
- Export webu je rychlý: po přidání jednoho rámečku se překreslí jen ten snímek, ne stovky velkých skenů (díky kukulich).
- Tabulky generací na stránce Předci mají stejné sloupce, i na mobilu (díky tomaskuthan).
- Hledání v Krameriu zřetelně označí neveřejná díla; jen veřejná ukáže s `--verejna` (díky dominikvoda, jirihajek a svamberk).
- Trvalé odkazy na snímky AHMP v novém tvaru a převod starých odkazů nástrojem `ahmp_odkaz.py` (díky ondrajanak).

**Opravy**

- Odkaz na snímek ARON otevře správný snímek, ne první (#18, díky dplachetka a ondrajanak); `aron_img.py odkazy --opravit`
  opraví starší odkazy v projektu.
- Snímky na čtení a přepis se stahují v plném rozlišení (#119, díky AdamFiser); když nejde stáhnout celý sken, záloha
  po dlaždicích zůstává poloviční, aby archiv nedostal 4× víc požadavků.
- Roky „* asi 1700“ na webu už nevypadají jako přesný rok a „* asi 1633 – † 1716“ neztratí úmrtí (#297, díky mosladil).
- Úmrtí „před 1740“ se na webu a ve vějíři ukáže celé, dřív z něj zbyl jen otazník (díky tomas-novak).
- Když archiv zastaví stahování, neodejdou už ani dotazy, které zrovna čekaly ve frontě (díky tomas-novak a svamberk).
- Kontrola hledá citlivé údaje i v hypotézách a deníku, které jdou také na web (díky tomas-novak).
- Export GEDCOM nespadne na stromě, kde je stejný předek zapsaný pod dvěma čísly a druhé číslo nemá řádek
  (díky pavelzbornik).
- Zamčená verze Vite 8.3.8 proti kritické zranitelnosti (díky MichalTichy).
- „Co hledáme“ ukáže štítek stavu i s datem v závorce („Otevřené (12. 11. 2026): …“) a nově také hypotézy.

**Návody**

- Těžké písmo může Claude dát přečíst i pomocníkovi na nejsilnějším modelu; jména a čísla ověřuje zvlášť (částečně #119).

## 0.12.3 – 9. 12. 2026

**Nové**

- Gruntovní (pozemkové) knihy a urbáře SOA Plzeň a okresních archivů kraje (Klatovy, Domažlice, Tachov…) na Porta
  fontium stahuje Claude nástrojem `portafontium.py` v plném rozlišení, stejně jako matriky – stačí adresa knihy
  z prohlížeče. Nečte je tak ze zmenšeného snímku okna, kde se písmo slévá.

**Návody**

- Husté písmo gruntovních knih 18. století (hnědý inkoust na šedém papíře) čte Claude z úzkých pruhů po 3–4 řádcích
  v šedé se zvýšeným kontrastem; na zkušebním zápisu z Kolince (1779) to zvedlo přečtený text z poloviny na dvě
  třetiny (částečně #119).

## 0.12.2 – 9. 12. 2026

**Návody**

- Když se zápis nedaří přečíst (hodně „[…]“, nečtená jména a obce), Claude nejdřív zjistí příčinu – rozlišení
  snímku, kontrast, písmo, chybějící kontext – a zkusí ji odstranit: čte po výřezech, snímek okna prohlížeče
  dělá až po přiblížení, vybledlé písmo s kontrastem. Když to ani tak nejde, napíše, co přečetl, proč zbytek ne
  a co pomůže (plné rozlišení, obec, hledané jméno) – platí i pro jediný obrázek poslaný k přečtení (částečně #119).

## 0.12.1 – 2. 12. 2026

Opravná verze **exportu do GEDCOM** (MyHeritage, Gramps) a jednotný zápis faktů. Do místa události se dostávalo
jméno partnera (např. „Týniště Dorota, Česko“), do příčiny úmrtí věk nebo poznámka („58 let“) a osoba bez
jakéhokoli roku se vyvážela celým jménem, i když mohla žít. Kdo už rodokmen importoval, ať si v cílovém stromu
zkontroluje **místa sňatků, příčiny úmrtí a nejbližší příbuzné bez roků** – nový export je tam sám neopraví.

**Nové**

- Jednotný tvar faktů `značka datum místo, doplněk` – doplněk vždy za čárkou: u sňatku partner
  (`× 1919 Ústí nad Orlicí, Josefa Pokorná`), u úmrtí příčina výslovně s „příčina:“ (`† 1850 Holice, příčina: cholera`).
  Stejný zápis se ukazuje na webu. Ukázkový projekt je v novém tvaru.
- `kontrola.py` vypíše starší zápisy bez čárky s navrženou opravou a sňatky s místem, které není v `mista.json`;
  Claude je opraví v datech, u nejasných se zeptá. Příčinu úmrtí z posledních ~100 let hlásí jako citlivou (na web
  jen se souhlasem).
- Export nehádá: sňatek, u kterého nejde poznat, kde končí obec, vyváží bez místa (text v poznámce); příčinu úmrtí
  vyplní jen u „příčina: …“, ostatní doplňky jsou poznámky. Obojí na konci vypíše, aby je Claude v datech opravil.

**Opravy**

- Export GEDCOM:
  - Jméno partnera se z místa odebere i tehdy, když je ve faktu jen křestní jméno nebo jiný tvar („Dorota“ ~ „Dorothea“,
    „Novák“ ~ „Nováková“); sňatek se pak i správně přiřadí rodině – dřív zůstal jen poznámkou u osoby.
  - Osoba bez jakéhokoli roku: rok narození se odhadne podle potomků; výchozí osoba, rodiče a prarodiče bez roků
    jsou chránění, stejně jako „† ?“ u člověka narozeného nedávno. U nedávno zemřelých se nevyváží ani poznámka
    v závorce u úmrtí (mohla v ní být příčina).
  - Data: měsíce slovy (`14. února 1890`), nejisté čtení (`21. (?) 11. 1837`, `1720?`, `1913(?)`), rozmezí `1890–1895`,
    `před 1785;`; věk za datem (`† 1972, 84 let`) se k datu nepřilepí; neexistující den (`31. 9.`) zůstane jako text
    a export ho vypíše.
  - Číslo domu i ve tvaru `č. 23` a `čp. 5/57` jde do adresy; `Praha-Podskalí` je místo „Podskalí, Praha“; víceslovné
    obce („Horní Branná“, „Nový Hradec Králové“) už nenechávají zbytky názvu v poznámkách.
- Import stromu (`ged_import.py`) zapisuje do faktů jen obec (okres a stát doplní `mista.json`) a partnera za čárkou;
  okres a stát ze starších importů export pozná a nedá je do poznámky ani do příčiny úmrtí (částečně #143).

**Návody**

- `data.md` a šablona `osoby.py`: tvar faktů s čárkou a „příčina:“. Před exportem do GEDCOM spustit kontrolu, opravit
  tvar faktů a projít výpisy exportu (sňatky bez místa, úmrtí bez „příčina:“).

## 0.12.0 – 30. 11. 2026

Hlavní změny: **web s přihlášením i na běžném hostingu s Apache** (FTP, NAS) a **šetrnější práce s archivy
v prohlížeči** – delší pauzy, opatrný limit MZA a žádné obcházení blokace.

**Nové**

- Web na vlastním hostingu s Apache (webhosting přes FTP/SFTP, NAS Synology Web Station): `npm run pripravit-apache`
  sestaví web i s přihlašovací bránou `.htaccess` (rodinná otázka jako na Cloudflare). Když hosting `.htaccess`
  nepodporuje, vrátí chybu, ne otevřený web; `npm run overit -- --url …` po nahrání ověří, že brána funguje.
  Dřív byl web nahraný přes FTP otevřený komukoli.
- Hlídač sítě (volitelný) nově zamítne i čtení webu archivu přes WebFetch – šlo mimo brzdu. Jiné weby (Wikipedie,
  mapy) pustí.

**Opravy**

- Windows: brzda pozná odpověď 429 i u příkazu `curl` s vlastním `-w` (dřív archiv nezastavila) a `npm run overit`
  nepadá s chybou Node (#254, díky Tomáši Krausovi).

**Návody**

- Prohlížeč: mezi stránkami archivu aspoň 10 s, výslovným krokem čekání (v Claude in Chrome i v Playwrightu), stránky
  s náhledy jen výjimečně, žádní pomocníci v prohlížeči.
- MZA: počítat jen s 10–15 snímky denně (limit je na IP adresu), 15 s mezi snímky; po blokaci aspoň den pauza
  a nikdy jiná síť, VPN ani mobilní data – to platí obecně pro všechny archivy.
- SOA Třeboň: nové podmínky použití a postup, jak s nimi pracovat; FamilySearch jako jiná cesta ke knihám Třeboně;
  fara malé obce v „Historické údaje“; oprava souřadnic přiblížení v Claude in Chrome (#258).

## 0.11.1 – 25. 11. 2026

Opravná verze: drobné opravy nástrojů a nový pomocník pro skok na folio v knize.

**Nové**

- `folio.py` – ze 2–3 dvojic snímek=folio, které už v knize znáš, odhadne snímek pro hledané folio nebo stranu
  (`--pagina`); zvládne i knihy, kde se posun mezi foliem a snímkem mění oddíl od oddílu (knihy po vsích, vlepené listy).

**Opravy**

- `vyrez.py` odmítne vstup, který je zároveň jeho výstupem (`zdroje/<klíč>.jpg`) – dřív ho přepsal výřezem a další
  oprava ořezávala už oříznutý obrázek.
- `mista.py` při chybě geokodéru (HTTP 5xx, 629, výpadek sítě) jednou počká a zkusí to znovu; když to nepomůže, uloží
  místa dohledaná do té doby a skončí jednou srozumitelnou větou místo výpisu chyby. Malou osadu, kterou OpenStreetMap
  nenajde, přidá `mista.py pridej "Název" --souradnice 49.6512,15.2031`.

**Návody**

- Upřesňující úpravy v `portaly.md` a `matriky.md`.

## 0.11.0 – 24. 11. 2026

Hlavní změny: **export rodokmenu do GEDCOM** (i do vlastního stromu na MyHeritage) a nový postup pro **ZA Opava
a AHMP Praha**, které nástroje ani Playwright nepouštějí – čtení v Claude in Chrome, celý snímek z mezipaměti
prohlížeče.

**Nové**

- Export do GEDCOM 5.5.1 (`tools/ged_export.py`) – osoby, zápisy s citacemi a výřezy, svazky, místa i dokumenty;
  ZIP s obrázky, nebo rozbalená složka pro Family Tree Builder (cesta do MyHeritage i s obrázky). Žijící a nedávno
  zemřelí jsou jen „Žijící / Chráněná osoba“, pokud uživatel výslovně nechce jinak. Claude export nabídne sám,
  když zmíníte MyHeritage, Ancestry, Geni nebo test DNA (#246, #33; díky Tomáši Krausovi).
- Sloučení s vlastním stromem na MyHeritage: osoby si pamatují ID z importovaného stromu a `ged_export.py --rozdil`
  vyveze jen nové předky a místa napojení, s přehledem ke kontrole před importem do Family Tree Builderu (#247).
- `cache.py z-chromu` složí celý snímek ZA Opava nebo AHMP z dlaždic, které si prohlížeč snímků sám načetl do
  mezipaměti Chromu – archiv nedostane žádný dotaz navíc.

**Opravy**

- Brzda už nezastaví Českou digitální knihovnu (`api.ceskadigitalniknihovna.cz`) kvůli 403 u neveřejného díla.
- `ahmp_scan.py` a `ahmp_search.sh` po sobě mažou dočasné složky – v `/tmp` jich dřív zůstávaly tisíce (#220).
- `napady.py` už nebere datum zdroje v závorce za datum události („dožil se 131 let“).
- Hlídač sítě pozná i `python3.11` a podobné.
- `policie_prihlasky.py` najde i karty s příponou `.JPG`.

**Návody**

- **ZA Opava:** jen v Claude in Chrome (Playwright od listopadu ochrana proti robotům nepustí). Čtení ze snímku
  obrazovky přiblíženého zápisu, celý snímek volitelně z mezipaměti prohlížeče. Tlačítko „Uložit obrázek“
  v badatelně nefunguje (chyba na straně archivu).
- **AHMP Praha:** starý katalog katalog.ahmp.cz archiv 30. 11. 2026 ukončuje – do té doby fungují nástroje, pak nový
  Archivní katalog digi.ahmp.cz jen v Claude in Chrome (stejný postup jako ZA Opava).

## 0.10.2 – 16. 11. 2026

Opravná verze: bezpečnější založení a aktualizace projektu, správný požadavek na Node a pravidla, aby chybné „není
tam“ od pomocníka neschovalo předka.

**Opravy**

- Založení a aktualizace projektu už nemůžou zapsat mimo projekt, když je `.claude/` nebo `.skill_verze` symbolický
  odkaz jinam (#193). Komentář v hlídači sítě, který skener Hermes Agent mylně bral jako nebezpečný kód, je
  přeformulovaný.
- Web potřebuje Node 22.12 nebo novější (Astro 7) – návod chtěl jen Node 20 a s ním web nešel sestavit. `npm run data`
  teď starší Node hned srozumitelně ohlásí.
- `kontrola.py` upozorní na hypotézu (`HYPOTEZY`) zapsanou jinak než `dict(…)` – export webu na ní padal.
- Brzda už nezastaví celý Kramerius na hodiny kvůli HTTP 403 u neveřejného díla (OCR, stránky, obrázky) – to není
  blokace, dílo jen není volně dostupné.

**Návody**

- Záporný výsledek pomocníka („prošel jsem snímky 20–60, není tam“) Claude přijme jen s dokladem – první a poslední
  jméno a data z každého snímku, čtené ve zvětšení – a v deníku rozliší úsek prošlý s dokladem a jen orientačně.
  Chybné „není“ dřív mohlo předka schovat natrvalo.

## 0.10.1 – 13. 11. 2026

Hlavní změna: **ZA Opava a SOA Praha omezily automatizovaný přístup.** ZA Opava od listopadu nepouští nástroje ani
k obrázkům a na úvodní stránce upozorňuje na limity provozu. SOA Praha oznámila „automatizovaná bezpečnostní opatření
a limity“ v eBadatelně. Obě badatelny dál fungují v prohlížeči tempem člověka – ověřil jsem to 13. 11. – a návody
podle toho upravil. U Opavy je nově doporučený prohlížeč Playwright, protože jen v něm jde uložit celý snímek.

**Nové**

- ZA Opava: celý snímek přes Playwright. Prohlížeč snímků stránku sám přiblíží a projde, úryvek z dlaždic, které
  přitom načetl, složí celý snímek – archiv nedostane žádný dotaz navíc a snímek se dál čte z disku. Uloží se do
  sdílené mezipaměti, takže se stejný snímek podruhé neotvírá (#191).
- `zapis.py --prepsat` nahradí položku celou, i když náhrada některá pole nemá.

**Opravy**

- ZA Opava: `soal_zoomify.py` pro Opavu skončí srozumitelnou hláškou s náhradním postupem a brzda skripty na archiv
  zastaví – dřív končil výpisem chyby na HTTP 404 a návod ho pořád doporučoval (#191). Pro SOA Litoměřice nástroj
  funguje dál.
- Lokální web: `npm run nahled` už nehlásí „Another astro preview server is already running“, když běží náhled, který
  pustil Claude (#186).
- `zapis.py` už tiše nepřepíše existující položku kratší verzí – když by se ztratila pole (třeba podrobný seznam obcí
  svazku), nic nezmění a vypíše je.
- `kontrola.py` nově upozorní na překlad uložený pod jiným klíčem než `cs` (na webu se nezobrazil), na rodinný
  dokument bez výřezu (na webu chyběl) a na chybně zapsanou položku `ISSUES`, na které spadl export webu.
- `napady.py` nebere „† před 6/1919“ jako úmrtí v roce 1919 – už nevymýšlí španělskou chřipku ani dlouhověkost.
- `ramecek.py` bez výřezu nespadne a nic nezapíše; `anno_snap.py` srozumitelně ohlásí, že dotaz v čísle novin nemá shodu.
- Kontrola nové verze najde skill nainstalovaný k účtu v aplikaci Claude desktop i z kopie v projektu.

**Návody**

- SOA Praha: co dělat, když eBadatelna omezí i prohlížeč – skončit a čtení předat uživateli (#190).
- ZA Opava: denní limit asi 50 snímků (po prvním odmítnutí ten den skončit), „Server Exception“ hned po CAPTCHA
  limit není, žádné `fetch` na stránce. Matriky ZA Opava a pozemkové knihy Opavy a Olomouce jsou i na FamilySearch
  v plném rozlišení – jak svazky spárovat a proč nikdy nepočítat s odhadnutým posunem snímků.

## 0.10.0-fork.2 – 12. 11. 2026

Fork na originálu 0.10.0 a navíc:

### Nové

- **Dokumenty rodiny mimo přímé předky (např. manželky) jsou na stránce Dokumenty v oddílu svého rodu** (podle rodokmenu správce),
  ne v „Obecné“.
- **Rody začínají dědečkem po mužské linii:** děd (osoba 4, 6) patří do rodu svého otce a je výchozí osobou rodu, u babiček (5, 7)
  rod začíná až u jejich rodičů. Stránka rodu to vysvětluje (u dědečkova rodu uvede, z jakých rodů pochází jeho manželka).
- **Statistiky – ověřené matrikou, věk při sňatku, barvy rodů:** u každé generace je vidět, kolik předků známe a kolik z nich
  je doloženo matrikou; u svateb nejmladší/nejstarší nevěsta i ženich a dva sloupcové grafy „V kolika letech se vdávaly
  ženy“ a „…ženili muži“ (pásma po dvou letech, seznam všech sňatků zrušen); u rodičů nejstarší a nejmladší otec;
  graf „Jak dlouho žili“ má sloupce v barvě rodu. Opraveny chybějící mezery za větami a středník v textu o dožití.
  Svatby jsou ve čtyřech kartách 2×2 (věk a měsíc nahoře, grafy ženy/muži dole); řádky „Nejmladší/Nejstarší …“ mají u svateb
  i u rodičů stejný tvar, ženy první a mladší dřív.
- **Úvodní texty se řídí šířkou stránky:** `.lead`, `.prose`, `.next-step` a grafy ve statistikách už nemají pevnou šířku 46 rem,
  takže na širší stránce text nezalamuje v polovině.
- **Přístupy pro větve rodiny – fáze 3, rody a texty:** zajímavosti, karty na úvodu, příběhy, otázky pro rodinu
  a prameny se k rodu vážou zakladatelem (číslo osoby z rodokmenu správce); větev je vidí, jen když má zakladatele
  v přímé linii, a ukáže je pod svým názvem rodu. Zajímavost bez rodu vidí všichni, kartu na úvodu bez rodu jen přístup s právem texty. Úvod = společný + vlastní text
  přístupu. Odkaz v textu na osobu jiné větve zastaví sestavení přístupu (CHYBA), chybějící názvy rodů přístupu hlásí
  POZOR. Jednotný znak rodu (barevný kruh + název) na Zajímavostech, Co hledáme, Příbězích, Dokumentech (nově po
  rodech) a na úvodu; přepínač vějíře u přístupu s víc výchozími osobami.
- **Přístupy pro větve rodiny – fáze 2, soukromí osob:** žijící se zapsaným souhlasem (`souhlas={"kdo", "datum",
  "rozsah"}` u osoby) vidí s plnými údaji správce a přístupy s právem `soukrome`, které je mají ve vlastní větvi;
  ostatní dál jen jméno a rok narození. Ručně: `soukrome=True` u osoby (i zemřelé) a údaj `"(soukromé) …"` – jen pro
  toho, kdo smí soukromé údaje dané osoby. U skryté osoby zmizí i její zápisy z matrik, sňatek na stránce rodiny,
  boční příbuzní a doklady; doklad s žijícím bez souhlasu (`rozsah` s `doklady`) se neukáže. `kontrola.py` hlídá
  tvar souhlasu a značky, `pristupy.py` ukáže, koho přístup vidí s plnými údaji a kdo je ručně soukromý.
  Správce (přístup `vse` ve webu s přístupy) vidí vše i bez souhlasu; export upozorní na osobní odkazy vedoucí na `vse`.

- **Přístupy pro větve rodiny – fáze 4, dokumenty:** doklad s rodným číslem (`rc`) jde na web až po úmrtním listu
  (`"druh": "umrtni_list"`) nebo začernění (`vyrez.py --zacernit <img> oblasti --osoby …` zapíše `zacerneno`) – pro
  všechny, i správce. Ve verzi přístupu jen doklady, jejichž osoby přístup vidí celé, nebo ručně přidělené
  (`pristupy`); `soukrome: true` jen tomu, kdo smí. `kontrola.py` hlídá `rc` u dokladů, osoby a přístupy.

- **Přístupy pro větve rodiny – fáze 5, poznámky:** přístup s právem `poznamky` vidí i poznámky jiných větví ke
  stránkám, které sám má (společní předci), a píše jen ke svým stránkám (`npm run build` zapíše seznam stránek každé
  verze). Sdílí se jen nové poznámky; autor může zaškrtnout „Jen pro naši větev“, správce označit dodatečně (`npm run poznamky -- --soukrome <id>`). Poznámky správce ostatním větvím ne.
- **Předci a stránka rodu:** sloupec „Život“ s přepínačem „jen roky / celá data“ (volba se pamatuje v prohlížeči) a pevné šířky
  sloupců, aby při posouvání mezi generacemi neskákaly; na stránce rodu přibylo číslo předka (PR #183). Celá data se u žijících
  nikdy nezobrazí (skrytá osoba má `dates` prázdné, jen jméno a rok).
- **Stránka Jména** (`/jmena/`, PR #182): jak často se která křestní jména v rodokmenu opakují, zvlášť mužská a ženská, s počty
  po rodech a rozkliknutím na konkrétní lidi. U přístupů se počítají jen osoby, které přístup vidí; v menu je jen
  tam, kde je co ukázat.
- Návody: sčítání lidu jako zdroj domácností a sourozenců, ověření člověka (ALTCHA) v SOA Třeboň a adresa snímku rovnou
  ve 100 %, krajské Krameriusy s OCR a pravidla pro pomocníky (prohlížeč, čtení ve 100 %, dočasné odkazy na nové osoby,
  přehled výřezů před zápisem) (PR #189).

### Opravy

- Obrázek, který už na web nepatří (doklad s rodným číslem, skrytá osoba), export smaže z `public/` i na webu
  bez přístupů.
- Adresa stránky stejnojmenné osoby (`vaclav-culek-144`) je stejná ve všech verzích webu – dřív ji verze přístupu
  počítala z jiného číslování a odkazy z textů nefungovaly.
- Domy (`stavby.py`) u přístupu s jiným kořenem: osoby se párovaly podle čísel z jiného číslování; teď se převedou
  a osoby mimo přístup se vynechají.
- Časová osa u žijících neprozradí přesné datum narození (dosud bylo dopočitatelné z čísla pro graf).
- Sňatek žijícího se už neukáže na stránce rodiny z údajů manžela či manželky; žijící boční příbuzní (`SIDE`)
  jen jménem.
- Příkaz `svazek` u `aron_img.py`, `portafontium.py` a `ebadatelna.py` zapíše jen svou položku přes `zapis.py`; dřív přepsal
  celý `data/svazky.json` (jiné odsazení a pořadí, v gitu změněný celý soubor) a přeformátoval ručně psané položky.
  `portafontium.py svazek <kniha> vypis` položku jen vypíše (PR #189).
- Brzda: krajské Krameriusy (JVK České Budějovice, SVK Plzeň) nejvýš 1 dotaz za 10 s (PR #189).
- `anno_snap.py` nespadne na odpovědi bez `snippetPages` (PR #189).

## 0.10.0-fork.1 – 10. 11. 2026

Fork na originálu 0.10.0 (přepracované návody, brzda a hlídač, Cloudflare s vlastním názvem webu, opravy exportu a importu – viz níže; předchozí verze originálu 0.9.x je zahrnutá) a navíc:

### Nové

- **Výzkumný deník** na webu má fulltextové hledání (bez diakritiky, více slov = všechna) a přepínač řazení; výchozí je
  nejnovější nahoře a volba se pamatuje v prohlížeči (PR #176, #175).
- **Přístupy pro větve rodiny – fáze 1:** u přístupu objekt `prava` (`soukrome`, `texty`, `poznamky`; nevyplněné = false) a osobní odkazy přímo ve `web.json` (`pristupy[].odkazy`, převod `pozvanky.py prevest`); přístup může mít jen odkazy bez odpovědi. Ve verzi webu přístupu je jeho **přímá linie** (Statistiky, Rody, Mapa, Časová osa, Strom, Předci) a **rozšířená linie** (sourozenci výchozích osob i předků s větvemi, partneři a nově i rodiče partnerů); u osob příznak linie a vlastní větve. Menu ukazuje jen stránky s daty. Nový přehled `tools/pristupy.py` – kdo co vidí.
- **Strom ukazuje jen přímou linii** (předky), i na webu bez přístupů; sourozenci a jejich rodiny jsou dál na stránkách osob.
- **Kontrola rodiny jako grafu** (`tools/graf.py`, PR #135): `graf.py strom strom.ged ["Jméno"]` před importem cizího
  stromu najde dvojníky (Jan = Johann), dítě ve dvou rodinách, cykly a nemožné věky a navrhne `SAME` pro předka na víc
  číslech. `kontrola.py` z něj přebírá jen hlášení o stejné osobě na dvou číslech; věk rodičů a úmrtí rodiče před
  narozením dál hlídá časová kontrola (jde u ní potlačit polem `overeno`).
- Kontrola nové verze skillu (`verze.py`, z originálu 0.9.1) se ptá GitHubu forku a rozumí verzím `X.Y.Z-fork.N`
  (`0.9.2-fork.1` je až za `0.9.2` originálu); stejně pojistka proti aktualizaci projektu starším skillem.
- Zveřejnění na Cloudflare (originál 0.9.0) je ve forku zatím jen pro jednoduchý web s jednou rodinnou otázkou.
  S přístupy nebo osobními odkazy se brána pro Cloudflare nevyrobí a `npm run nasadit-cloudflare` řekne proč (jinak
  by pustila jen jednu odpověď, u webu jen s odkazy dokonce všechny). Přístupy, odkazy a poznámky jsou jen na Netlify.
- Stránka **Zápisy z matrik** je rozdělená podle události: křest / narození, sňatek, úmrtí (a biřmování, soupisy obyvatel, jiné prameny, jsou-li). Rejstřík už není samostatný druh: položka rejstříku je u své události se štítkem „rejstřík“ (`"rejstrik": true`, `druh` = událost); starší `"druh": "I"` web převede sám a `kontrola.py` ho připomene.
- Stránka **Co hledáme** má tři části: **Otázky pro rodinu** (`data/otazky_pro_rodinu.md`, nově i na webu) a **Otevřené otázky** (`ISSUES`) seřazené podle rodů, **Prameny mimo online matriky** (`archivni_dotazy.md`) podle archivů. `ISSUES` má nový tvar `dict(k=…, otazka=…, stav=…, text=…)` – otázka se zařadí k rodu a odkáže na osobu, stav je štítek (dřív se ukazoval kus textu do první dvojtečky); starší dvojice dál fungují.
- `kontrola.py` hlídá „Co hledáme“: otázky ve starém tvaru, oddíly, které nejsou rod nebo archiv, data zápisu („zapsáno …“), zodpovězené položky a citlivé údaje i v otázkách pro rodinu a v pramenech.
- Obrázky pro web se při exportu zmenší a překódují: na stránce nejvýš 1400 px (je-li k zápisu plné rozlišení),
  progresivní JPEG bez metadat, plné rozlišení v kvalitě 82. Na skutečném projektu asi o polovinu méně dat u obrázků
  na stránkách a o čtvrtinu u plného rozlišení – méně přenesených dat a kreditů na Netlify. Upravené verze jsou
  v `pracovni/.web_obrazky/`, další export je bere odtud. Bez ImageMagicku se jen kopíruje jako dřív.

- Poznámky z náhledu (`test--<web>.netlify.app`, nasazení bez `--prod`) jdou do vlastního úložiště `poznamky-test`,
  na ostrém webu se neukážou; `npm run poznamky -- --test` je stáhne zvlášť.

- Poznámky pro správce skillu jsou v `data/poznamky_pro_skill.md` (dřív v kořeni projektu); aktualizace projektu
  starý soubor přesune sama, a když jsou oba, jen upozorní.

### Návody

- `SKILL.md` je zeštíhlený podle originálu (z 44 na 29 KB): postup u žádostí, import stromu a instalace jsou v `reference/`.
- Kredity na Netlify: ostré nasazení 15 kreditů, náhled (bez `--prod`, `--alias test`) zdarma – na zkoušení.

### Opravy

- `kramerius.py` hledá jen veřejná díla (`dostupnost:public`). Text neveřejných stran server nevydá (HTTP 403) a brzda
  to bere jako blokaci, takže zastavila celý Kramerius až na 8 hodin. `--vse` ukáže i neveřejná díla jen jako seznam
  (PR #168).
- Roky: „1889 – před 1936“ se ukáže celé (dřív „1889–?“), nejisté úmrtí „1901 (?)“ jako „1901?“ (PR #140).
- `kontrola.py` hlídá citlivé údaje i v hypotézách a v deníku (u deníku podle okolí nálezu, ne celého řádku;
  sloupec s datem hledání se nepočítá jako rok události) (PR #140).
- Mapa: osoba se nezařadí k obci její matky („roz. Nováková z Bašnic“, „a Rosiny, dcery sedláka … z Hovězí“),
  u muže k obci nevěsty ve sňatku ani k obci fary, okresu a přívlastku („Chlum u Hořic“). `kontrola.py` používá
  stejná pravidla a vypíše všechny předky bez vlastní obce, ne jen tři (PR #139).
- Příběh rodu ukazuje jen rodinné dokumenty osob z toho rodu (dřív všechny, např. vysvědčení jiného rodu).
- Mapa: jedna tečka za místo, s víc rody rozdělená jejich barvami (dřív samostatné tečky posunuté o ~700 m, při
  přiblížení vypadaly jako další místa v polích). Osoba se k obci přiřadí jen podle skutečného údaje – ne podle
  poznámky v závorce („kniha narozených Libice…“), okresu („okr. Havlíčkův Brod“) ani původu partnera u sňatku.

## 0.10.0 – 10. 11. 2026

Hlavní novinka: **přepracované návody.** SKILL.md, který Claude čte v každém sezení, je o třetinu kratší – podrobnosti
k instalaci a importu stromu jsou v samostatných návodech, které čte, až je potřebuje. Anglickou metodickou příručku
nahradila česká `metodika.md`: spojování záznamů, ztotožnění osob, co dělat, když se hledání zasekne, a prameny
na Slovensku, v Rakousku, Polsku, Německu a Maďarsku. Pravidla, na kterých stojí kvalita, zůstala beze změny.

**Nové**

- Dva rodokmeny na jednom účtu Cloudflare: název webu jde nastavit v `web.json` (`cloudflare.web`, výchozí zůstává
  „rodokmen“). Nasazení nově nepřepíše web jiného projektu – když na účtu web stejného jména už je, zastaví se a poradí.
- Úvodní stránka webu na mobilu ukazuje jen vějíř (dřív vějíř i rodokmen pod sebou).
- Vějíř: přibližování kolečkem je úměrné posunu, takže na touchpadu notebooku už neskáče (#165).
- `zapis.py odkaz` přidá k osobě v `osoby.py` odkaz na zápis bez rizika rozbitých uvozovek.
- Staré mapy z archivu ČÚZK: návod na ostrý výřez vsi z indikační skici ve vysokém rozlišení.

**Opravy**

- Windows: zápis dat přes vstup (`zapis.py … -`) už tiše nerozbíjí češtinu; nasazení na Cloudflare funguje i ze složky
  s mezerou v cestě a kontrola soukromí webu na Netlify konečně proběhne. Prosím o zpětnou vazbu, na Windows jsem to
  zkoušel jen nepřímo.
- Brzda proti zablokování archivem chytí i adresu bez `https://`, víc adres nebo rozsah `[1-200]` v jednom `curl`
  a vlastní výpis stavového kódu – dřív tudy mohly odejít dávky dotazů a odmítnutí archivu nezastavilo další.
- ZA Opava: snímky se stahují pomaleji a při odmítnutí se nástroj zastaví místo opakování – po několika snímcích
  rychle za sebou archiv blokoval.
- Hlídač sítě nezamítá nevinné příkazy (text v uvozovkách v commitu nebo poznámce, `grep` vedle Pythonu).
- Export webu nespadne na zástupné osobě bez jména, na opakovaném předkovi odkazujícím na neznámou osobu, na dokumentu
  bez popisu ani na číselné odpovědi na přihlašovací otázku; dva rody stejného jména se na webu objeví oba.
- Import rodinného stromu (GEDCOM) zvládne soubory v UTF-16 a sdílené poznámky a nezasekne se na chybě ve stromu.
- `mista.py pridej` s novým dotazem obec znovu vyhledá – oprava stejnojmenné obce na mapě (#167).
- Matricula: prošlý odkaz už neuloží chybovou stránku jako snímek.
- Soubory dat s neviditelnou značkou BOM z Windows (Poznámkový blok, PowerShell) už nástroje neshodí.
- Nástroje na `--help` a bez argumentů vypíšou nápovědu místo pádu (#157).

**Návody**

- Matriční úřad: zápis starší 100 / 75 / 30 let vydá komukoli i ze svazku, který je ještě na úřadě; mladší jen rodina
  (§ 25b zákona o matrikách). Na Slovensku platí jiná pravidla (#150).
- Pozemkové knihy jsou online i u SOA Třeboň a ZA Opava; doplněný slovníček latinských a německých výrazů.
- Starší projekt se zapnutým hlídačem sítě se o nové verzi dozví i tehdy, když hlídač kontrolu zamítne.

Děkuji všem za podrobné poznámky z praxe a za hotové návrhy oprav.

## 0.9.2 – 7. 11. 2026

**Opravy**

- Kontrola nové verze z 0.9.1 u některých lidí neproběhla: hlídač sítě ji zablokoval (teď pustí skript, který se ptá
  jen GitHubu) a kopie nástroje v projektu nenašla nainstalovaný skill (teď ho najde, a když ne, netvrdí „aktuální“).
  U ručně nakopírovaného skillu radí stáhnout novou verzi z GitHubu místo příkazů pro plugin (#136).
- Windows: hlídač sítě se po aktualizaci projektu nemusel spustit – v nastavení byl jen příkaz `python`, který
  v prostředí Claude Code může vést na nefunkční zástupce z Microsoft Store. Teď je tam vždy plná cesta k Pythonu.
- `npm install` ve `web/` už nehlásí závažnou zranitelnost (knihovna `undici`, používá ji jen sestavení webu).

**Návody**

- MZA Brno: snímky přes Playwright, ne vestavěný prohlížeč Claude desktop (dostává 403 i po pauze). Bílý snímek
  s chybou 403 je blokace, ne pomalé načítání – Claude přestane a řekne to (#147).

Děkuji všem za rychlá hlášení e-mailem i na GitHubu.

## 0.9.1 – 6. 11. 2026

**Nové**

- Kontrola nové verze i proti GitHubu: Claude na začátku konverzace zjistí, jestli nevyšla novější verze, než je
  nainstalovaná (nejvýš jednou denně), a poradí, jak skill aktualizovat. Dřív to poznal, jen když se kopie skillu
  aktualizovala sama, a to se u některých instalací děje se zpožděním hodin až dnů (#98).

**Opravy**

- Aktualizace projektu odmítne starší kopii skillu, než ze které projekt vznikl – projekt se tak nevrátí ke staré verzi.

## 0.9.0 – 6. 11. 2026

Hlavní novinka: **rodinný web se nově zveřejňuje na Cloudflare.** Nasazování i přenos jsou zdarma bez limitu,
takže web jde aktualizovat kdykoli (bezplatný Netlify vystačí jen na zhruba 20 nasazení měsíčně).

**Nové**

- **Zveřejnění na Cloudflare (výchozí).** Uživatel si jen založí účet a v prohlížeči klikne na „Allow“, zbytek
  udělá Claude: navrhne adresu podle rodu (`https://rodokmen.novakovi.workers.dev`), předem ověří, že je volná,
  a web nasadí příkazem `npm run nasadit-cloudflare`. Rodinná otázka chrání stránky i fotky, kontrola po nasazení
  počká, až se nová adresa rozšíří, a ověří, že web bez přihlášení ukáže otázku (#50, #67).
- Kdo má web na Netlify, nic měnit nemusí – `npm run nasadit` funguje dál. Claude teď ale po zveřejnění nenasazuje
  po každém kole, jen na pokyn nebo jednou na konci sezení, a hlášku „Forbidden“ vysvětlí jako vyčerpané kredity (#54).

**Opravy**

- Vlastní server (Docker, CapRover): nginx kvůli přihlašovací otázce vůbec nenastartoval (chyba 502), u otevřeného
  webu padal na dvojí `default`. Image je nově `nginx:stable-alpine` (#56, #61).
- Odpověď na přihlašovací otázku jen z azbuky nebo symbolů: nasazení teď řekne proč, místo „není odpověď“.
- Hlavička `SKILL.md` je platný YAML – hlásil ji jako chybnou GitHub i GitHub Copilot (#131).
- Indikační skici stabilního katastru: v budově je červeně číslo popisné a černě číslo stavební parcely, ne
  naopak (#132).

**Návody**

- Vlastní server: úklid starého image po přestavbě, příprava webu bez Node.js, přihlášení jen přes https,
  za reverse proxy subdoména místo podadresáře.

Děkuji všem, kdo poslali poznámky a opravy – hlavně za zkušenosti s Cloudflare a Dockerem.

## 0.8.2-fork.1 – 6. 11. 2026

Fork na originálu 0.8.2 (Porta fontium podle far a 10 s mezi dotazy, FamilySearch do mezipaměti, `--kontrast`,
`anno.py --ztraty`, kontrola po nasazení na Netlify, brzda při visícím archivu – viz níže) a navíc:

### Nové

- **Osobní odkazy na web** (PR #94): každý příbuzný může dostat vlastní odkaz `https://<web>/?k=<klíč>`
  (`tools/pozvanky.py pridej "Teta Jana"`), který jde jednomu člověku zrušit nebo vyměnit; rodinná otázka platí dál.
  Ve forku navíc **i s přístupy**: `pozvanky.py pridej "Teta Jana" --pristup <id>` – teta pak vidí jen verzi webu
  pro ten přístup; změna `pozvanky.py pristup p1 <id>`. Poznámky ke stránkám fungují i pro příchozí přes odkaz.
  Jen na Netlify (nginx/Docker odkazy neumí).
- Snímky z ARONu na čtení ve výchozím plném rozlišení (PR #120).
- Holocaust.cz (`obeti.py`) a Arolsen (`arolsen.py`) stahují až po souhlasu s podmínkami portálu, který potvrdí
  uživatel sám v terminálu (`souhlas`, jednou za 30 dní; PR #123, #124).
- `smoke_test.py` rozliší i ZASTAVENO (brzda web zastavila) a přeskočí nástroje čekající na souhlas (PR #125).
- README: kapitola Nastavení – mezipaměť snímků, brzda, co jde nastavit v projektu (PR #107).
- **Dějiny významných domů:** `data/stavby.py` (držitelé, obyvatelé, události, čísla popisná v čase, otevřené otázky)
  a nástroj `tools/stavby.py` – `kontrola` (osoby, zápisy, stavy, soukromí), `kandidati` (náměty z `osoby.py`: řemesla
  a domy s více lidmi), `export` (volá ho `export_web.py`). Na stránce Domy je u domu rozbalovací „Dějiny domu“.
- Návod `reference/stavby.md`: formát, přehled pramenů podle doby (gruntovní a pozemkové knihy, sčítání lidu po domech,
  reambulace pro datování novostaveb) a postup. Vznikl podle skillu dejiny-domu.

### Opravy

- Encyklopedie Brna a Mauthausen: srozumitelná hláška při výpadku portálu, spolehlivější čtení výsledků (PR #121, #122).
- Úvodní text bez fotky vede přes celou šířku stránky (dřív jen do tří pětin).
- Kontrola po nasazení (`npm run overit`) běží i po nasazení z čisté složky (`nasadit.mjs`) a pozná přihlašovací
  stránku i bez otázky (jen osobní odkazy).
- `npm run nasadit` z čisté složky (projekt za odkazem) nasadí i funkci poznámek – zkopíruje `src/lib/poznamky.mjs` a doinstaluje `@netlify/blobs`; nasazuje s `--no-build` (web je sestavený předem).

### Návody

- Vybledlé písmo: nejdřív `--kontrast` (originál), u nejhorších snímků `--vylepsit` (navíc doostření).

## 0.8.2 – 5. 11. 2026

**Opravy**

- SOA Plzeň (Porta fontium): nástroje se ptají nejvýš jednou za 10 sekund, jak archiv žádá ve svém robots.txt.
  Stahování je pomalejší, hlavně mapa knihy (#129).

## 0.8.1 – 5. 11. 2026

V dnešním vydání jsem se zaměřil na nejčastěji hlášené problémy a vylepšení.

**Nové**

- Porta fontium: `portafontium.py obec "<obec>"` vypíše všechny knihy obce seskupené podle fary a seřazené podle let.
  Je z toho vidět i přechod obce mezi farami a stejnojmenné obce jiných far.
- FamilySearch: snímek z přihlášeného prohlížeče (Playwright) jde uložit do mezipaměti a do projektu v plném
  rozlišení (`cache.py uloz`) a dál normálně vyříznout. Nový postup pro **Slovensko**: najít faru v katalogu,
  zjistit, do kdy jsou knihy natočené (často jen do 1895), a jak pracovat s neúplným indexem.
- Vybledlé snímky: `vyrez.py` a `overit.py` mají přepínač `--kontrast`. Bledá stránka se už nemá prohlásit za prázdnou.
- Vojáci 1. světové války: `anno.py --ztraty` hledá jen v rakouských seznamech ztrát (pluk, domovská obec, ročník,
  raněn/zajat/padl).
- Netlify: po `npm run nasadit` se web sám otevře bez přihlášení a pozná, jestli ho místo rodinné otázky chrání
  přihlášení k Netlify (ochrana týmu u nových webů). Vypíše, jak ji vypnout. Ručně `npm run overit`.

**Opravy**

- Brzda se zastaví i tehdy, když archiv přijme spojení, ale neodpovídá (noční výpadky). Dřív každé volání čekalo
  přes dvě minuty.
- `anno.py`: filtr podle listu (`ANNO_TITLE`) vracel vždy 0 výsledků.

**Návody**

- ZA Opava: detail svazku neotvírat přímou adresou (ukáže jiný svazek), raději trvalým odkazem `permalink?xid`.
  Vestavěný prohlížeč aplikace Claude archiv odmítne, okno aspoň 1400×900, CAPTCHA řeší uživatel.
- SOA Litoměřice: hledání přes pole Místo, vyzkoušený úryvek pro adresy snímků, jak poznat blokaci.
- MZA: sčítací operáty 1857–1921 (jen v prohlížeči). Nástroj na stahování snímků z MZA nebude, archiv to zakázal.
- Claude in Chrome: výstup JavaScriptu s adresou rozšíření zablokuje – jak to obejít.
- Svazky „dosud uložené na matričním úřadě“, knihy řazené po vsích (neúplný popis, samostatné knihy vsí, pasti
  rejstříků) a posun mezi číslem v rejstříku a snímkem.
- Mapy stabilního katastru: jak se dostat k indikační skice a jak ji číst.
- Výpadky archivů: co dělat, když archiv večer nebo v noci neodpovídá.

Děkuji všem, kdo poslali zkušenosti e-mailem.

## 0.8.0-fork.1 – 4. 11. 2026

Fork na originálu 0.8.0 (bezpečná aktualizace projektu, ARON celým skenem, nové kontroly – viz níže) a navíc:

### Opravy

- `mista.py` dává přednost bodu vsi či města před hranicí obce (bod uprostřed katastru padal u obce s více částmi
  do jiné části nebo do pole).
- `kontrola.py` už nepadá (`UnboundLocalError`) u projektu s `PARTNERI` a bez `RODINA`; neexistující zápis hlídá
  u každé osoby z `RODINA`, ne jen u poslední.
- `npm run nasadit` funguje i u projektu za odkazem (junction/symlink): Netlify CLI tam končilo chybou „build.base …
  must be inside the repository root“, nově se nasazuje z čisté složky `~/.rodokmen-netlify/<projekt>`
  (`web/scripts/nasadit.mjs`).

### Nové

- Web má jen dvě šířky stránek: úzkou pro textové stránky (osoba, zajímavosti, příběhy…) a širokou přes celé okno
  (úvod, mapa, místo, časová osa, deník, poznámky, domy, zdroj); na široké stránce se text nezalamuje v polovině.
- Žádosti archivům a úřadům: `mailto.py` udělá z konceptu odkaz do e-mailu (i Gmail, Outlook, Seznam), přehled
  `data/zadosti.md` a vzory v `reference/zadosti.md` (PR #87).
- Příčina úmrtí u zápisů (`pricina_umrti`: původní znění, překlad, jistota čtení) na stránce osoby i zápisu (PR #92).
- Opravy z issues (PR #89): `zapis.py --smazat`, `overit.py`/`vyrez.py --vylepsit` pro vybledlé snímky,
  `ramecek.py --stranka`, kontrola polí v přepisech, doklady bez online odkazu; odkaz ARON hledá snímek ve všech
  digitálních objektech.
- Stránka předka ukazuje v kartě Děti i **Další děti** zapsané jen v `SIDE` (bratr/sestra dítěte v linii, syn/dcera
  předka) s odkazem na poznámku; děti z `RODINA` tam byly už dřív (obdoba #69 z PR #89 pro data forku).
- `aron_img.py odkazy --opravit` najde správný snímek i v jiném digitálním objektu svazku (nahradí celou adresu),
  nespadne na jednom nedostupném svazku a jde spustit i jako `opravit-odkazy [--zapsat]` jako v originálu.
- Stránka osoby mimo přímou linii (z `RODINA`) má i kapitolu **Předci** (tři generace přes otce a matku, od přímého
  předka dál po číslech) a řádek **Místa** s odkazy na obce z jejích údajů.
- `kontrola.py` hlídá Kekulého čísla: upozorní, když poznámka „otec Václava (72)“ nebo „syn Josefa (40)“
  neodpovídá číslu osoby (rodiče osoby k jsou 2k a 2k+1).

### Návody

- Stránka Domy: odkaz na skill stare-adresy, jak ho nainstalovat a že bez `domy.geojson` se stránka neukáže.
- Rejstřík celé fary (eBadatelna, klíč písmen ke vsím) jako rychlá cesta k zápisu mimo knihu vsi ženicha.
- Poznámky pro správce skillu jdou do issues forku (<https://github.com/mplisek/rodokmen-skill/issues>).
- `smoke_test.py` už nezkouší Třeboň ani eBadatelnu (skriptem zakázané); testy originálu běží i v CI forku.

## 0.8.0 – 4. 11. 2026

Bezpečná aktualizace projektu (vlastní úpravy zůstanou), rychlé stahování z ARONu a přesnější kontrola dat.

**Nové**

- Aktualizace projektu už nepřepisuje vlastní úpravy webu a nástrojů. Projekt si pamatuje šablonu, ze které vznikl,
  a při aktualizaci každý soubor buď přepíše (neupravený), nechá (šablona se nezměnila), nebo sloučí obě změny.
  Kde to nejde, nechá soubor beze změny a Claude s vámi projde, co je nového a co je vaše úprava. Projekt ze starší
  verze se při první aktualizaci přepíše jako dřív, ale původní soubory (nově i `tools/`) zůstanou v záloze
  v `pracovni/` (#79, PR #88).
- ARON: snímek se stahuje celý jedním požadavkem (jako tlačítko „stáhnout“) místo desítek dlaždic. Stránka, která
  trvala minuty, je tu za sekundu, v plném rozlišení přesně původní sken. Zmenšení a výřez se dělají z disku a další
  výřezy téže stránky už archiv nezatěžují.
- `kontrola.py` hlásí sňatek, který nejmenuje partnera z rodokmenu (druhý sňatek vdovce u první ženy), a číslo domu,
  které žádný citovaný zápis nedokládá (#80, PR #86). U předků bez obce na mapě ukáže slova, která vypadají jako obec
  (#81).

**Opravy**

- `mista.py` hledá jen sídla – už nenajde bar nebo kadeřnictví stejného jména – a varuje, když je nové místo přes
  50 km od ostatních (stejnojmenná obec jinde) (#81, PR #85).
- Mezipaměť obrázků ukládá jen celé obrázky: přerušené stažení se neuloží a zkrácený snímek se stáhne znovu.
- Aktualizace projektu neslučuje `package-lock.json`, vezme nový.

**Návody**

- SOA Třeboň: nástroj `trebon.py` je na žádost archivu odstraněn (licence DigiArchivu nepovoluje stahování
  snímků skripty, #91). Matriky se čtou v prohlížeči jako dosud.

Aktualizaci projektu napsal pavelzbornik (PR #88), stejně jako opravu `mista.py` (PR #85) a nové kontroly
(PR #86). Děkuji i všem, kdo poslali zkušenosti e-mailem.

## 0.7.0-fork.1 – 4. 11. 2026

První verze forku postavená přímo na originálu 0.7.0 (historie odpovídá originálu, otevřené pull requesty jsou
sloučené jako merge commity) a pravidla archivů z originálu platí i pro všechno, co fork přidává.

**Nové**

- Web: stránky **Statistiky** a **Domy**, volitelné původní tvary jmen (PR #19), **Osobnosti** (PR #23),
  **stromový graf** celé rodiny s rozbalováním větví a sourozenci (PR #13), **víc příběhů rodu** (PR #49),
  **Časová osa** s pruhy životů předků a seznamem „Co časově nesedí“ (PR #77), **stránka každého místa** s časovou
  osou lidí a událostí, odkaz z mapy (PR #73), vějíř s plynulým posunem a přibližováním (PR #55).
- Web podle projektu: příbuzní z `RODINA` mají vlastní stránky (děti, sourozenci, manželství se počítají stejně
  u všech), volitelné `PARTNERI`, vějíř předků pro libovolnou osobu (`/vejir/<osoba>/`), stránka `/dokumenty/`.
- **Soukromí žijících vynucuje export webu:** žijící a narození v posledních 100 letech bez známého úmrtí jen se
  jménem, rokem narození a vazbami – i na mapě, v Domech, Statistikách a na časové ose.
- **Přístupy k webu:** každá větev rodiny může mít vlastní odpověď a vidí jen svou část rodokmenu (`pristupy` ve web.json).
- **Poznámky ke stránkám:** tlačítko „Připomínka“, přehled `/poznamky/`, `npm run poznamky`.
- `kontrola.py` hlídá **časovou návaznost** narození, sňatků a úmrtí; ověřený neobvyklý údaj se odškrtne polem
  `overeno` (PR #76).
- Nové nástroje (PR #29): SOA Litoměřice (`litomerice.py`, jen když portál nežádá ověření), židovské matriky
  (`vademecum.py`), vězni a oběti 2. sv. války (`arolsen.py`, `mauthausen.py`, `obeti.py`, `vezni.py`), Matricula
  (`matricula.py`, `matricula_snimek.js`), Encyklopedie dějin města Brna (`brno_encyklopedie.py`), `kramerius.py --server`,
  `smoke_test.py` (kontrola síťových nástrojů na živých portálech). MZA Brno: `mza.py` jen hledá knihy, detail
  a snímky jsou v prohlížeči (MZA stahování skriptem nepovoluje). Všechny nové síťové nástroje jdou přes brzdu `slusne.py`.
- Bezpečný zápis datových souborů (`tools/soubory.py`): přerušení nenechá useknutý `svazky.json` ani jiný soubor.

**Opravy**

- ARON: odkaz na snímek otevře správný snímek, ne první; `aron_img.py odkazy` opraví staré odkazy (PR #22).
- SOA Třeboň: správné slepení dlaždic (PR #48).
- Přihlašovací odpověď bez znaků a-z0-9 (např. „***“, azbuka) už neskončí chybou (PR #66); nginx
  `map_hash_bucket_size 128` proti chybě 502 v Dockeru/CapRoveru (PR #56).
- `SKILL.md` se načte i v přísnějších parserech YAML a v GitHub Copilotu (PR #26, PR #59).
- Windows: chybějící kořenový certifikát (Porta fontium, Kramerius, ANNO) brzda doplní přes systémový `curl.exe`
  a spojení zopakuje – ověřování certifikátů zůstává zapnuté.
- AHMP: dočasné dlaždice se smažou i při chybě; stránka Osobnosti ukazuje jen předky; web skripty bez varování
  DEP0190 na Windows.

**Návody**

- Předávání výzkumu a práce s GEDCOM (PR #46), přesnější pokyny pro archivy a opakované pokusy eBadatelny (PR #47),
  vylepšení z praxe – čas aktualizace webu, web ve vnitřní síti, zaniklé obce (PR #41).
- Písemnosti vrchnosti, zemské desky a vodnimlyny.cz (PR #62); nové archivy a poválečné osídlení (PR #29).
- Německé formuláře – co vždy ověřit na výřezu; čísla zápisů společná pro celou farnost (z PR #28).
- Node.js 22.19 nebo novější (Astro 7.3.8).

## 0.7.0 – 3. 11. 2026

Sdílená mezipaměť obrázků: každý snímek se z archivu stáhne jen jednou. A kontrola, která nenechá prázdné rody a mapu.

**Nové**

- Mezipaměť obrázků pro všechny projekty na počítači (`~/.cache/rodokmen_snimky`, nejvýš 5 GB, staré se mažou
  samy). Snímek nebo dlaždici, kterou už nějaký nástroj stáhl, vezme příště z disku bez dotazu na archiv. Porta
  fontium dělá výřezy a náhledy z uloženého snímku. Kolik se ušetřilo, ukáže `cache.py stav` (#71, PR #60).
- eBadatelna (SOA Praha): snímek načtený v prohlížeči se uloží do mezipaměti a dál se čte z disku. Při návratu
  ke snímku (rejstřík, opakované čtení) už archiv nedostane žádný dotaz. `cache.py uloz … --nahled x.jpg` uloží
  snímek a rovnou udělá náhled 1600 px.
- `kontrola.py` hlásí známé pradědečky a prababičky (8–15) bez rodu v `LINES` a doložené předky, jejichž obec
  chybí na mapě. Upozornění, že je čas napsat příběh rodu, přijde i bez vyplněných rodů.

**Opravy**

- Hlídač sítě už nezamítá heredoc, který jen obsahuje text „import http.client“ v řetězci.
- `aron_img.py` si vytvoří výstupní složku sám.

**Návody**

- MZA: listovat v otevřené stránce (návrat je z mezipaměti prohlížeče), stránku neobnovovat. SOA Třeboň stahuje
  při každém zobrazení snímku všechno znovu – přečíst všechny potřebné zápisy najednou.
- Fáze 2: rod do `LINES` hned, jak je znám pradědeček nebo prababička, a každou novou obec do mapy.
- `matriky.md`: náboženství dětí ze smíšených manželství, jiné křestní jméno než v dospělosti, jméno opravené
  v zápisu, ale původní v rejstříku.

Mezipaměť navrhl MarekLu (#71) a první verzi napsal AdamFiser (PR #60). Děkuji i všem, kdo poslali zkušenosti
e-mailem.

## 0.6.4 – 3. 11. 2026

SOA Praha jen přes prohlížeč, orientace v knihách řazených po vsích, opravy nástrojů.

**Nové**

- SOA Praha (eBadatelna) od 2. 11. nástroj rodokmen zakazuje (robots.txt, HTTP 403). Skill proto čte středočeské
  matriky a archiválie jen v prohlížeči eBadatelny: výřez zápisu vykreslí ze snímku, který prohlížeč už načetl,
  a uloží snímek obrazovky. `ebadatelna.py` je zatím vypnutý (kromě odkazů) a brzda skripty na soapraha.cz
  zastaví (#72).
- Nástroj `mapa_knihy.py` pro knihy řazené po vsích: horní pruhy každého N-tého snímku pod sebou (stavba knihy
  na jednom obrázku) nebo sloupec se jmény z několika snímků vedle sebe. ARON, Porta fontium, AHMP, nebo
  z uložených snímků obrazovky (#12).
- Brzda: `slusne.py zastav <web>` – když archiv odmítne prohlížeč, stopka platí i pro skripty a pomocníky.

**Opravy**

- Policejní přihlášky: když portál přiškrtí přístup, umí vrátit kartu úplně jiné osoby. Nástroj teď ověří,
  že karta patří k hledání, jinak skončí chybou a nic neuloží. Brzda pro digi.nacr.cz 1 dotaz za 4 s.
- Vějíř: předek, který je v rodokmenu dvakrát, má na obou místech celou větev předků (#31). Velký plakát
  na pomalejším počítači už nehlásí falešnou chybu.
- Import GEDCOM z MyHeritage: český znak rozdělený na konci řádku se už nerozbije.
- `aron_img.py`: méně souběžných stahování (na macOS padal překlad adres), srozumitelné hlášky u svazku bez
  snímků, neexistujícího svazku a výpadku certifikátu ARONu; bez argumentů vypíše nápovědu (stejně
  `kramerius.py`).
- `kontrola.py`: žádné falešné poplachy u „nejsou dluhy“ a u data dovětku.
- `overit.py` si vytvoří výstupní složku sám.

**Návody**

- Čtení v prohlížeči: tempo 5–10 s mezi stránkami, jeden prohlížeč na archiv, při 403/429/503 hned skončit;
  když nejde ani prohlížeč, pošle snímky obrazovky uživatel.
- `matriky.md`: knihy řazené po vsích – nejdřív popis knihy a rejstřík, mapa knihy, montáž sloupců, pasti.
- MZA: doména actapublica.eu archivu nepatří.

Blokaci eBadatelny nahlásil george190321 (#72), chybu vějíře michalspondr (#31). Děkuji i všem, kdo poslali
zkušenosti e-mailem.

## 0.6.3 – 3. 11. 2026

Opravy po hlášeních z praxe.

**Opravy**

- Brzda: `slusne.py curl` se bez `-A` představí stejně jako nástroje. Porta fontium výchozí „curl“ odmítá (403)
  a brzda to brala jako zablokování archivu.
- SOA Litoměřice změnil koncem října cesty k obrázkům – `soal_zoomify.py` je potřeba dávat celou adresu
  obrázku (návod upraven).

**Návody**

- Příprava (Fáze 0): na macOS ověřit https – Python z python.org po instalaci nemá certifikáty.
- Prohlížeč pro Clauda: jak nainstalovat doplněk Playwright (README a příprava).
- Archivní mapy ČÚZK na nové adrese ags.cuzk.gov.cz/archiv.

Děkuji všem, kdo poslali hlášení e-mailem.

## 0.6.2 – 2. 11. 2026

SOA Třeboň jen přes prohlížeč.

**Nové**

- SOA Třeboň od 2. 11. odmítá stahovací nástroje (`trebon.py` dostává HTTP 403). Skill proto čte jihočeské
  matriky jen v prohlížeči archivu: přiblíží zápis a uloží snímek obrazovky, výřez pak jako u jiných archivů.
  `trebon.py` je zatím vypnutý a brzda skripty na digi.ceskearchivy.cz zastaví.

**Návody**

- `portaly.md`: SOA Třeboň a MZA Brno – vyzkoušené úryvky pro přiblížení zápisu v prohlížeči archivu,
  u Třeboně i trvalý odkaz přímo na zápis.

Kdo pracoval s `trebon.py`: Claude teď místo něj otevře prohlížeč (Playwright). Bez prohlížeče pošlete
snímky obrazovky sami. Děkuji všem, kdo na blokaci upozornili e-mailem.

## 0.6.1 – 2. 11. 2026

MZA Brno jen přes prohlížeč, opravy brzdy a hlídače na Windows.

**Nové**

- MZA Brno (Acta Publica) od 2. 11. blokuje stahovací skripty. Skill proto čte snímky jen v jejich prohlížeči:
  přiblíží zápis a uloží snímek obrazovky (Playwright), výřez pak jako u jiných archivů. Bez prohlížeče pošle
  snímky obrazovky uživatel sám. Skriptem jde jen hledání knih, ostatní adresy MZA brzda zastaví (#64).
- Brzda: když archiv odmítne podruhé za 24 hodin, stopka trvá 2 hodiny, potřetí 8 hodin (#53).
- Brzda hlídá i `curl`, `python` a `bash` spuštěné z Pythonu (#53).

**Opravy**

- Windows: hlídač sítě bez Git for Windows zamítal každý příkaz. Nově se spouští bez shellu, takže funguje
  v Git Bashi i v PowerShellu, i v projektu sdíleném přes OneDrive.
- Windows: brzda nepoznala u `curl` odmítnutí archivu (429/503) a po zablokování poslala další dotaz;
  `slusne.py bash` spuštěný z PowerShellu nebrzdil `curl` uvnitř skriptu (#53).
- Windows se Smart App Control: když `curl` z Gitu nejde spustit, brzda použije systémový `curl.exe`.
- Hlášky brzdy a hlídače na Windows bez rozsypané češtiny.
- Hlídač pozná i `import json, urllib.request`, `python -c "…"`, `bash -c "curl …"` a nástroj Monitor.

**Návody**

- `portaly.md`: MZA – postup v prohlížeči a tipy, jak listovat méně (části matriky, rejstříky, strana → snímek).
- `portaly.md`: židovské matriky Národního archivu ve VadeMeCum místo badatelna.eu (#54).
- README: jak aktualizovat skill (#58).

Kdo má na Windows zapnutý hlídač a Claude mu zamítá každý příkaz: nechte Claude aktualizovat projekt
(nabídne to sám), nebo hlídač vypněte příkazem `novy_projekt.py <projekt> --bez-hlidace`.

Opravy pro Windows a testy připravil svamberk (#53), blokaci MZA nahlásil HonzinaThor (#64).
Děkuji i všem, kdo e-mailem poslali zkušenosti z Windows a nápady k MZA.

## 0.6.0 – 2. 11. 2026

Brzda proti zablokování archivem.

**Nové**

- Brzda `tools/slusne.py`: společný limit dotazů pro každý archiv a všechny procesy na počítači
  (stránky 1 za 2 s, obrázky 10 za s). Když archiv dá najevo, že ho zatěžujeme, stahování se na 30 minut
  zastaví. Nástroje ji mají samy, vlastní skripty a `curl` se spouštějí přes ni (#45).
- Volitelný hlídač sítě (`novy_projekt.py --hlidac`): zamítne příkazy, které by šly na archiv mimo brzdu.
- Projekt má v `.claude/settings.json` zakázané přímé `curl` a `wget`.

**Opravy**

- Úvodní stránka webu s prázdným úvodem už nevypíše „0“.
- `kontrola.py`: žádné falešné poplachy u obce Petrovice nebo kontaktu „Petrovi“, zápisy z hypotéz
  se počítají jako citované, chybějící přihlašovací otázku hlídá až nasazení.
- Legenda vějíře neusekne popis rodu na „čp.“, „roz.“ a podobně.
- `novy_projekt.py --help` už nezaloží složku „--help“.

**Návody**

- SKILL.md: „Šetrně k archivům“ – síť jen přes brzdu, i u pomocníků, na jeden archiv nejvýš jeden pomocník.

Brzdu navrhl MarekLu (#45). Děkuji i všem, kdo poslali vlastní vyzkoušená řešení a zkušenosti s blokacemi.

## 0.5.0 – 24. 10. 2026

Zpětná vazba uživatelů (přes čtyřicet podnětů od šesti lidí).

**Nové**

- `zapis.py` – změní jednu položku dat a formát souboru nechá beze změny.
- `kontrola.py`: schválené citlivé zmínky (`citlive_schvaleno` ve `web.json`) a hranice 100 let.
- `mista.py` zkusí i sousední země.

**Opravy**

- Bezpečnost: otevřené přesměrování po přihlášení na webu.
- Konce řádků LF ve všech zápisech nástrojů.
- `soal_zoomify` bez `montage` (padal na ImageMagick 7.1.2), 4 vlákna, úklid dočasné složky.
- ImageMagick 6 (`convert`) mimo Windows.
- `vyrez` a `overit` odmítnou souřadnice v pixelech.
- `aron_search` při chybě opakuje dotaz.
- Mapa na webu přes celou šířku.

**Návody**

- ZA Opava (přepsáno), MZA Acta Publica, Geneteka API, rejstříky v Matricule.
- Druhopisy, roční výtahy, obce mezi farami, nejisté datum, chybějící nejmladší svazky.
- Přihlášení k Netlify v agentovi, oběti 2. světové války.

## 0.4.7 – 22. 10. 2026

**Opravy**

- Roky „– před 1888“ / „po 1921“ ve vějíři i na webu.
- `policie_prihlasky.py`: karta i pro pořadí nad 20.
- Konce řádků LF (`.gitattributes`, `novy_projekt` převede `.sh`).

**Návody**

- Příbuzenství doslova, datum sňatku ve křtu, špatný měsíc v oddacím zápisu, posun snímek–strana, Windows.

## 0.4.6 – 22. 10. 2026

**Opravy**

- UTF-8 výstup ve všech nástrojích (#11).
- Certifikát Porta fontium.
- `ged_import` čte Brother's Keeper (ANSI, česká data).
- `trebon`: hláška pro neznámá místa.

**Návody**

- winget, kontrola Pythonu, rejstřík místo chybějící matriky, pomocníci, Geneteka.

## 0.4.5 – 22. 10. 2026

**Opravy**

- `trebon.py`: místo bez diakritiky a mezer.
- `soal_zoomify` stahuje jen ze serverů archivů.
- `ramecek` ověří ImageMagick před zápisem.
- `.claude/launch.json` pro náhled webu v Claude desktop.

**Návody**

- Netlify Team protection, civilní matriky v Třeboni, posun stran v eBadatelně, víceznačné obce, heredoc ve Windows.

## 0.4.4 – 22. 10. 2026

**Opravy**

- Kontrola ImageMagicku před stahováním.
- `aron_search`: víc slov a řazení podle fary.
- Kontrola nefunkčních odkazů v textech webu.
- ZA Opava přes `soal_zoomify`.

**Návody**

- Rejstříky podle německého pravopisu.

## 0.4.3 – 21. 10. 2026

**Opravy**

- `overit.py` bere souřadnice jako zlomky.

**Návody**

- Rejstříky o pár stran vedle, evangelické a židovské matriky, údaje z cizích stromů ověřit jménem.

## 0.4.2 – 21. 10. 2026

**Nové**

- Claude sám nabídne aktualizaci projektu (verze skillu v `VERZE`, projekt si ji pamatuje v `.skill_verze`).
- Aktualizace projektu přepíše i změněné šablony webu (se zálohou do `pracovni/`); export odmítne starou šablonu přihlášení (#9).

**Opravy**

- `ftb_export`: vazby v rodinách jen na osoby, které jsou v exportu (#4).
- Porta fontium: odkaz spárovaný přímo se snímkem, kontrola výřezu, čekání po HTTP 429 a pauza mezi požadavky (#5).

## 0.4.1 – 21. 10. 2026

**Nové**

- Vedlejší nálezy se nezahazují (jedna věta v deníku).
- Hřbitovy jako doplňující otázka k úmrtí; formulace k hrobům bez návrhů na otevírání.
- FamilySearch: snímky filmů a limit 429.

**Bezpečnost** (podle externí analýzy)

- Nasazení bez přihlašovací otázky skončí chybou, v cookie jen otisk odpovědi.
- Escapování v mapě, v tooltipu mapy a v legendě vějíře.
- Cache ARON ve složce projektu, `novy_projekt` nepíše přes symlinky.

## 0.4.0 – 21. 10. 2026

**Nové**

- `portafontium.py` – matriky SOA Plzeň bez prohlížeče.
- `ebadatelna.py` – matriky a archiválie SOA Praha bez prohlížeče.
- `ftb_export.py` – záloha MyHeritage (`.ftb`) → GEDCOM a přehled přímé linie.
- Podpora Windows (Python bez `python3`, UTF-8, limit délky příkazu, Chrome/Edge).
- Bohatší ukázková rodina, licence MIT, upozornění v README, odkazy na genealogické společnosti, hlášení chyb přes issues.

**Opravy**

- `ged_import --osoby` escapuje jména (uvozovky ve jménu rozbily `osoby.py`).
- `vyrez.py` maže EXIF/GPS z fotek a otáčí je podle orientace.
- `fan_chart.py`: předek starší než 10. generace neshodí vějíř ani export webu.
- `ebadatelna.py`: stránkování u obcí s víc než 50 knihami; `portafontium.py`: název fary s diakritikou.

## 0.3.0 – 20. 10. 2026

- Oprava roků u neznámého narození.
- Policejní přihlášky, SOA Litoměřice.
- Pomocníci na modelu Sonnet, sporná čtení.

## 0.2.0 – 16. 10. 2026

Poučení z prvního ostrého projektu.

- Nové nástroje: `trebon.py`, `ahmp_*`, `matricula_*`, `anno*`, `kramerius.py`, `overit.py`, `ged_import.py`, `napady.py`.
- Metodika: začínat od nejmladšího zápisu, ověřování pomocníků, noviny u úředníků a vojáků.
- Zajímavosti průběžně a „Příběh rodu“ s konceptem ke schválení.
- `kontrola.py`: citlivé údaje z 20. století na webu.

## 0.1.0 – 16. 10. 2026

První verze: průvodce, nástroje, šablona webu a ukázka.
