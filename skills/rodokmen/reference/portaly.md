# Portály archivů a jak z nich dostat snímky

Matriky jsou online u osmi státních archivů (a židovské ještě v Národním archivu) – podle toho, **kde předci žili** (dnešní kraje zhruba odpovídají):

| Archiv | Oblast | Portál s matrikami | Vyzkoušeno se skillem |
|---|---|---|---|
| SOA Zámrsk | východní Čechy (Hradecký a Pardubický kraj) | ARON – aron.vychodoceskearchivy.cz | **ano – hotové nástroje** |
| SOA Praha | střední Čechy | eBadatelna – ebadatelna.soapraha.cz | **jen v prohlížeči** – archiv nástroj od 2. 11. 2026 zakazuje (postup níže; i urbáře a gruntovní knihy) |
| SOA Plzeň | západní Čechy | Porta fontium – portafontium.eu | **ano – nástroj `portafontium.py`** |
| SOA Třeboň | jižní Čechy | digi.ceskearchivy.cz | **jen v prohlížeči** – archiv nástroj od 2. 11. 2026 odmítá (postup níže) |
| SOA Litoměřice | severní Čechy | Digitální badatelna – digi.soalitomerice.cz | **částečně – `litomerice.py`, `soal_zoomify.py`** (portál může žádat ověření v prohlížeči, viz níže) |
| AHMP | hl. m. Praha | do 30. 11. 2026 katalog.ahmp.cz, pak Archivní katalog digi.ahmp.cz/pragapublica | **do 30. 11. 2026 `ahmp_search.sh`, `ahmp_scan.py`**, pak jen v prohlížeči (Claude in Chrome, postup jako ZA Opava) |
| MZA Brno | jižní Morava, Vysočina z části | Acta Publica – <www.mza.cz/actapublica> | **jen v prohlížeči** – snímek obrazovky přiblíženého zápisu (postup níže) |
| ZA Opava | severní Morava a Slezsko, Olomoucko a Litovelsko | Digitální badatelna – digi.archives.cz/da/ | **jen v prohlížeči, Claude in Chrome** – snímek obrazovky přiblíženého zápisu, celý snímek z mezipaměti prohlížeče (postup níže; CAPTCHU řeší uživatel) |
| Národní archiv | židovské matriky (HBMa), soupisy; pražské policejní přihlášky 1850–1914 | HBMa: VadeMeCum NA – vademecum.nacr.cz (Digitální badatelna → Matriky židovských náboženských obcí; stará adresa badatelna.eu už nepatří archivu); digi.nacr.cz/prihlasky2 | přihlášky **ano – `policie_prihlasky.py`**; židovské matriky **ano – `vademecum.py`**, kopie knih na zayt.org `zayt.py` |
| Památník Terezín | čeští vězni v táborech (Buchenwald, Dachau, Mauthausen, Flossenbürg…), Malá pevnost, ghetto | pamatnik-terezin.cz/databaze | **ano – `vezni.py`** |
| Arolsen Archives | vězni, oběti a nuceně nasazení, vysídlené osoby (DP) – desítky milionů jmen | collections.arolsen-archives.org | **ano – `arolsen.py`** |
| Archiv města Brna | Encyklopedie dějin města Brna (osobnosti, ulice, hroby) | encyklopedie.brna.cz | **ano – `brno_encyklopedie.py`** |
| Matricula Online | církevní matriky Rakouska (i Vídně), Německa, Polska, Srbska… | data.matricula-online.eu | **navigace ano – `matricula.py`**; obrázky v prohlížeči |
| Mauthausen Memorial | zemřelí v Mauthausenu a pobočkách | raumdernamen.mauthausen-memorial.org | **ano – `mauthausen.py`** |
| Terezínská iniciativa | oběti nacistické perzekuce (Židé z českých zemí) | holocaust.cz/databaze-obeti | **ano – `obeti.py`** |
| VHÚ / VÚA-VHA | vojáci 1. světové války (seznamy ztrát, vojenské matriky), válečné hroby | digitalnistudovna.mo.gov.cz, valecnehroby.army.cz | nevyzkoušeno (ze zkušebního prostředí nedostupné) |

Sčítání lidu (sčítací operáty 1857–1921) po archivech: `scitani.md`.
Adresy u nevyzkoušených portálů ověř při prvním použití (portály se mění). Když nástroj selže, spusť `python3 -I tools/smoke_test.py [nástroj]`:
jedním bezpečným dotazem ověří síťové nástroje a řekne, jestli portál neodpovídá (NEDOSTUPNÉ), brzda web zastavila (ZASTAVENO), nebo se portál změnil (CHYBA) – pak je třeba opravit
nástroj i tento návod. Test nic nestahuje a souhlas s podmínkami portálů za uživatele nepotvrzuje. Pro pohraničí a mimo ČR viz `metodika.md`
(Matricula pro Rakousko/Německo, Geneteka pro Polsko, FamilySearch a Slovakiana pro Slovensko) a níže. Hroby na Slovensku
(i na několika českých hřbitovech) najde `tools/cintoriny.py`, viz oddíl Hroby a hřbitovy.

**Claude in Chrome – výstup JavaScriptu** (platí pro všechny portály):

- Výstup, který obsahuje adresu s parametry (`?`, `&`, `=`) nebo dlouhý hex, rozšíření zahodí jako
  „[BLOCKED: Cookie/query string data]“. Vracej jen cestu (`location.pathname`, `new URL(a.href).pathname`) a hodnoty
  parametrů zvlášť, případně znaky `?&=` nahraď mezerami; celou adresu slož až v shellu.
- Výstup se ořízne asi na 1000 znaků (u seznamů asi 30 řádků) – delší seznamy vypisuj po částech (`.slice(0, 25)`, …).
- Snímky obrazovky na těžkých stránkách padají na timeout; text čti přes `get_page_text` / `read_page` nebo
  `innerText`.

## ARON (SOA Zámrsk) – hotové nástroje

- **Hledání svazků:** `python3 -I tools/aron_search.py "Holice"` → řádky `apu_id | signatura, roky | druh, obce`.
  Popis obsahuje druh knihy (NAROZENÝCH / ODDANÝCH / ZEMŘELÝCH, index) a všechny obce farnosti.
- **Informace o svazku:** `python3 -I tools/aron_img.py <apu_id> info` → název a počet snímků.
- **Stažení snímku:** `python3 -I tools/aron_img.py <apu_id> <snímek> 0 pracovni/holice_n_57.jpg`
  (0 = plné rozlišení – vždy na čtení a výřez; 1 = poloviční jen na rychlou orientaci, např. hledání stránky podle záhlaví).
  Jen část stránky v plném rozlišení: `… <snímek> 0 pracovni/detail.jpg 0.0,0.4,1.0,0.7`.
  Nástroj stáhne celý sken jedním požadavkem (jako tlačítko „stáhnout“ v ARONu) a zmenšení i výřez dělá z disku;
  další výřezy téže stránky už na archiv nejdou. Dlaždice (desítky pomalých požadavků) jen jako záloha; bez výslovně
  zadané úrovně a bez výřezu se pak stahuje poloviční rozlišení (plné by bylo asi 4× víc požadavků, např. 391 místo 108 dlaždic).
- **Odkaz na snímek** (pole `odkaz` v `zaznamy.json`): `python3 -I tools/aron_img.py <apu_id> link <snímek>`.
  Odkazy z dřívějších verzí (id souboru PUBLISHED) otevřou knihu na jiném snímku – najde je
  `aron_img.py odkazy`, opraví `aron_img.py odkazy --opravit` (v `data/`, pak znovu `npm run data`).
- **Svazek do dat:** `python3 -I tools/aron_img.py <apu_id> svazek` (klíč = prvních 8 znaků apu_id → pole `svazek` v zápisu).
- V ARON jsou i další fondy (některé gruntovní knihy, kroniky, sčítací operáty okresních archivů – `scitani.md`) –
  `aron_search.py "Obec" "název fondu"`.
- Stejnojmenných obcí bývá víc (Vinice u Hořic × Vinice u Velké Jesenice). Výsledky jsou seřazené podle farnosti;
  zúžit jde víc slovy oddělenými čárkou, která musí být v popisu všechna: `aron_search.py "Vinice,Hořice"`
  (nebo hledej sousední obec či farní obec).
- U starých far hledej nejdřív **souhrnné indexy** (popis „index NAROZENÝCH…“ přes mnoho let), často sahají do 17. století.
- Obec nenalezena? Zkus název **bez přívlastku** („Lhota“ místo „Horní Lhota“) a starý název. Starší matriky
  (před ~1784) bývají ve faře sousedního města; indexy fary mají oddíly po vesnicích
  („Copulati Gross Lhota“).
- Ber ohled na server: stahuj jen to, co čteš; žádné hromadné stahování celých svazků.

## Prohlížeč pro portály, kam skript nesmí – `tools/prohlizec.py`

Portály ze `ZAKAZ` (SOA Třeboň, eBadatelna, ZA Opava, MZA) se čtou jen v prohlížeči tempem člověka. Prohlížeč spouští
a ovládá `tools/prohlizec.py` (Claude sám, ne pomocník) (`stav`, `start`, `otevri <url> [--listovani]`, `klik`, `pis`, `text`, `snimek pracovni/…png`,
`karty`, `karta <n>`, `zavri <n>`, `stop`); uživatel nic
nespouští ani nenastavuje. Nástroj používá vlastní instanci Edge (vlastní profil, ladicí port, bez adresy portálu při startu) a drží pravidla sám:
pauza aspoň 10 s (u MZA 15 s), nejvýš 120 otevření stránky za hodinu, jeden archiv na relaci, stop při HTTP 403/429/503 a při CAPTCHA
(zapíše se do brzdy `slusne.py`, výstupní kód 4), výzva k přihlášení se vrací uživateli (kód 5). Hook `hlidac_site.py` ruční `Start-Process` prohlížeče
s adresou takového portálu nebo s `--remote-debugging-port` zamítne; povolený je jen `prohlizec.py`. Čtení pořád jen tempem člověka; smyčky přes celé
svazky jsou zakázané (SKILL.md → Šetrně k archivům).
Otevře-li `klik` novou kartu (knihy v DigiArchivu i v eBadatelně), nástroj na ni přepne sám; zpět `karta <n>`, uklidit
`zavri <n>`. Na ladicí port se nepřipojuj `curl`em ani vlastním skriptem. Na prvek čeká až 60 s (portál po startu umí být
dlouho prázdný).
Volej ho jedním příkazem na jeden krok. **Žádný pomocný skript ani nové okno PowerShellu**, které by jeho příkazy
řetězily do dávky stahování; zamítne-li spuštění kontrola oprávnění, neobcházej ji.

## SOA Třeboň (digi.ceskearchivy.cz) – jen v prohlížeči

- **Od 2. 11. 2026 archiv nástroj odmítá** (HTTP 403 podle User-Agentu „rodokmen“), `trebon.py` je odstraněn a brzda
  skripty na digi.ceskearchivy.cz zastaví. Neobcházej to (jiný User-Agent, vlastní skript). Matriky čti v prohlížeči
  (nejlépe Playwright) stejně jako u MZA: přiblížit zápis, uložit snímek obrazovky, `vyrez.py`. Tempo aspoň 10 s mezi
  stránkami, výslovným krokem čekání (SKILL.md, Šetrně k archivům), jen stránky, které čteš, žádní pomocníci; záložku
  NÁHLEDY (asi 15 miniatur naráz) otevírej jen výjimečně. Bez prohlížeče ať pošle snímky
  obrazovky uživatel.
- **Ověření člověka (ALTCHA):** od 10. 11. 2026 může portál před snímkem ukázat „Ochrana webu aktivována… ověřte, že
  jste člověk“. Ověření projde jen uživatel sám ve svém prohlížeči – ty ho neřeš ani neobcházej, skonči a řekni mu to.
  Okno o skončené relaci stačí potvrdit.
- **Čti vždy v přiblížení**, z úvodního pohledu (~25 %) se rukopis čte chybně a „v knize nic není“ z něj neplatí. Snímek
  rovnou přiblížený: `https://digi.ceskearchivy.cz/<kniha>/<snímek>/<x>/<y>/<zoom>/0` (x, y = střed pohledu v px, celý
  snímek asi 4550 × 3350; levá strana `…/1300/1000/45/0`, další řady `y` ≈ 2200). Strana 45–55 %, jeden zápis 80–100 %.
  Počkej asi 4 s na doostření. Tuto adresu dej i do `odkaz`.
- **Tempo: nejvýš jeden snímek (2 pohledy) za ~20 s.** Po osmi pohledech po 4 s přišlo „Příliš mnoho požadavků, varování
  1 z 5“ – co s ním, je v SKILL.md → Šetrně k archivům.
- **Podmínky archivu (listopad 2026):** při otevření knihy vyskočí „Podmínky použití“ (totéž v Nápovědě, kap. 2,
  `https://digi.ceskearchivy.cz/help/2`), které upřesňují podmínky využití AI. Správce skillu je vykládá tak, že
  omezují **stahování snímků** (skripty, dlaždice, `fetch`, export za uživatele), ne čtení v prohlížeči a snímek
  obrazovky přiblíženého zápisu tempem člověka. Je to výklad, ne svolení archivu: řekni ho uživateli a nech rozhodnout
  jeho. Okno s podmínkami („Rozumím a přijímám“) odklikne uživatel sám, ne ty. Když nesouhlasí, použij jinou cestu
  (FamilySearch níže, nebo snímky přečte či vestavěným exportem pro registrované pošle uživatel); nikdy neskonči bez ní.
- **Jiná cesta: FamilySearch.** Katalog má knihy SOA Třeboň po farách („Czech Republic, <okres>, <fara>, church records“,
  autor „State Regional Archive. Třeboň“), snímky po přihlášení. Svazky s posledním zápisem po ~1925 jsou zamčené
  a dobrovolnické rejstříky DigiArchivu tam nejsou.
- Fara malé obce: stránka obce v DigiArchivu ji uvádí v „Historické údaje“ (farní úřad).
- Obec: `https://digi.ceskearchivy.cz/<Obec>` (bez diakritiky a mezer, např. `RatiborskeHory`) → stránka místa, vlevo
  „Matriční knihy“ (stránka je v rámci `ram_obsah`) → seznam knih s roky a obcemi; kliknutí otevře knihu v nové záložce.
  Prvek v rámci vyber v `prohlizec.py klik` selektorem
  `"iframe[name=ram_obsah] >> internal:control=enter-frame >> text=<text>"`.
  **Zkontroluj název a okres**: u stejnojmenných obcí portál vybere jinou (Buk → Bukovka), u měst i okres nebo synagogu.
  Název sídla farnosti sám neurčuje, které obce svazek pokrývá: porovnej popis a seznam obcí u konkrétní knihy,
  případně její úvodní snímky. Malé osady portál nezná (Malá Chyška) – hledej farní nebo sousední obec a osadu v popisu knih.
  Malé osady portál nezná (Malá Chyška) – hledej farní nebo sousední obec a osadu v popisu knih.
  Na stránce místa jsou vlevo i **sčítání lidu** (v anglické verzi CENSUS), **pozemkové knihy** (LAND REGISTERS)
  a **kroniky** (CHRONICLES) – sčítání viz `scitani.md`.
- Snímek: `https://digi.ceskearchivy.cz/<kniha>/<snímek>` (zároveň trvalý odkaz). Knihy mívají dobrovolnický jmenný
  rejstřík (stránka místa → „Rejstříky“) – obrovská úspora; ne každá kniha ho má. Prázdný výsledek nebo chybějící
  písmeno **nedokazuje, že osoba v matrice není**; rejstřík je jen pomůcka, zápis ověř v samotné matrice.
  Adresa `…/<kniha>/<snímek>/<x>/<y>/100/0` otevře snímek rovnou ve **100 %** se středem v bodě x, y (pixely plného
  rozlišení) – na čtení a snímek obrazovky jednoho zápisu stačí, bez ručního přibližování.
- **Každé zobrazení snímku stáhne všechny dlaždice znovu** – i šipka zpět na snímek, který byl právě na obrazovce
  (rám se načte znovu s novým tokenem, mezipaměť prohlížeče nepomůže). Na snímku proto vyřiď všechno najednou: přibliž
  a přečti všechny zápisy, které můžeš potřebovat, než přejdeš dál.
- Prohlížeč je Zoomify v rámci `ram_obsah`. Postup: snímek okna (scale css) → odečti rohy zápisu → úryvek níže
  (browser_evaluate) schová panely Navigátor a Náhledy, přiblíží zápis a vrátí odkaz `/<kniha>/<snímek>/<x>/<y>/<zoom>/0`
  přímo na zápis (do `odkaz`) → snímek okna v rozlišení zařízení do `pracovni/trebon_<kniha>_<snímek>.png` → `vyrez.py`
  (ořízni lištu nahoře a dole):

  ```js
  async () => {
    const [x0, y0, x1, y1] = [185, 688, 590, 795];   // rohy zápisu na snímku okna (CSS px)
    const f = document.querySelector('iframe[name=ram_obsah]'), d = f.contentDocument, vp = f.contentWindow.Z.Viewport;
    if (!d.getElementById('rodokmen-skryj')) d.head.insertAdjacentHTML('beforeend',
      '<style id="rodokmen-skryj">#navigat_b,#thumbs_b{display:none!important}</style>');
    const r = f.getBoundingClientRect(), z = vp.getZoom(), c = vp.calculateCurrentCenterCoordinates();
    const W = vp.getViewW(), H = vp.getViewH();
    const obr = (x, y) => ({x: (x - r.left - W / 2) / z + c.x, y: (y - r.top - H / 2) / z + c.y});
    const a = obr(x0, y0), b = obr(x1, y1);
    vp.zoomAndPanToView((a.x + b.x) / 2, (a.y + b.y) / 2, Math.min(W / (b.x - a.x), H / (b.y - a.y)));
    await new Promise(ok => setTimeout(ok, 6000));
    return location.href;
  }
  ```

  Souřadnice ber vždy z aktuálního snímku okna (po načtení stránky nebo `vp.reset()`), ne ze staršího. V Claude in
  Chrome má snímek obrazovky jiné měřítko než CSS px – souřadnice z něj vynásob `innerWidth / šířka snímku`.
- **Globální hledání** (pole „Globální hledání…“ nahoře) prohledává i poznámky uživatelů u snímků a jmenný rejstřík sčítání
  1921. Dotaz **v uvozovkách** („Jméno Příjmení“) vrátí dobrovolnické výpisy rodin s číslem knihy a snímku; bez uvozovek
  desetitisíce výsledků. Dobrovolnický přepis je i dobré „druhé čtení“ už přečteného zápisu. Je to nápověda, zápis ověř na snímku.
- **Místní rejstříky knih:** záložka „Rejstříky“ → u obce „rok → snímek“ zvlášť pro N, O, Z; u knih, kde má každá ves
  vlastní oddíl, jsou čísla v rejstříku stránky v oddílu vsi. Ušetří desítky až stovky načtení.
- **Sčítání lidu** (1890–1921) se otevírá jako matrika; dům = 1 snímek (1910 dva), číslo domu vpravo nahoře – skokem na
  odhadnutý snímek a čtením hlavičky se rychle zkalibruje. Velkostatky mají vlastní osadu („… Zámek“), čeleď je tam. Soupisy
  poddaných mají jména chalup – rychle ukážou, zda „příjmení“ není jen jméno chalupy.
- **Odkazy:** krátký tvar `<kniha>/<n>` není vždy snímek n (u některých knih n−1 nebo n+2); spolehlivý je
  `DA?menu=3&id=<kniha>&page=<snímek>`. Signál k zastavení je stránka „Příliš mnoho požadavků“; s rozestupem 10 s prošlo
  za den asi 275 stránek bez odmítnutí.
- Svazek do `svazky.json` přes `zapis.py` (Ostatní portály, krok 4, klíč `trebon_<kniha>`).
- Některé fary mají knihy po vesnicích, které nejsou v seznamu knih místa (Vacov → Žár) – hledej podle titulků knih fary.
- **Sčítání lidu 1857–1921** se jmennými rejstříky napříč archivem (HLEDÁNÍ → Jmenné rejstříky → Typ materiálu:
  Sčítání lidu): postup v `scitani.md`.
- **Civilní matriky (1920–1945) lidí bez vyznání** jsou v knihách okresních úřadů (např. Tábor, kniha 12304) a mají
  dobrovolnický rejstřík. Dobrá cesta, když farní matrika mlčí. U obce se neukážou (patří okresu) – hledej u okresního města.
- U oddacích rejstříků zkus při neúspěchu hledat také pod příjmením ženicha; řazení se může lišit. Číslo folia
  z rejstříku nepřeváděj pevným offsetem na snímek: najdi folio v knize a ověř okolní strany podle číslování a roku.

## SOA Plzeň (Porta fontium, portafontium.eu) – `tools/portafontium.py`, bez prohlížeče

- **Obec → knihy:** `portafontium.py obec "<obec>"` → všechny knihy s obcí v popisu, seskupené podle fary a seřazené podle
  let (kniha | obce | roky a druhy: `*` N, `oo` O, `+` Z, `i` index | popis). Je z něj vidět i přechod obce mezi farami
  (Bučí: Dolní Bělá do 1795, Krašovice od 1787) a civilní matriky okresních úřadů. Portál hledá i historické a podobné
  názvy – stejnojmenné obce jiných far (Bučí × Buč u Komárova) vyřaď podle sloupce obcí. Nic nenalezeno? Zkus jiný tvar
  (Stajanovice × Stojanovice, německý název) nebo sousední obec.
- `portafontium.py fara <fara>` → všechny knihy fary ve stejném tvaru. `<fara>` je název („Dolní Bělá“, „Mýto“ –
  diakritiku nástroj odstraní) nebo část adresy fary (`dolni-bela`); stejnojmenné fary mají příponu okresu
  (`plana-ps`, `radnice-ro`) – správnou adresu ukáže `obec`.
- `portafontium.py info <kniha>` (`dolni-bela-17`) → signatura, druh, text desky a **obsah** – u knih psaných po vesnicích
  vypíše, na kterých foliích je která obec („Ves X z let 1862–1901 = fol. 121–200“).
- `portafontium.py snimek <kniha> <snímek> pracovni/x.jpg [nahled] [x0,y0,x1,y1]` → celá stránka v plném rozlišení jedním
  požadavkem (IIIF), `nahled` = 1/4. Číslo snímku = pořadí náhledu v prohlížeči; soubory nesou číslo folia
  (`dolni-bela-17_0951` = fol. 95), takže u knih se souvislou foliací je **snímek ≈ folio**.
  Odkaz z cizího rodokmenu (MyHeritage) s `…_0450` v adrese je proto folio 45, ne snímek – stáhni i sousední snímek.
- `link <kniha> <snímek>` → trvalý odkaz, `svazek <kniha>` → `svazky.json` (klíč `pf_<kniha>`).
- Zaniklé obce (Slavkovský les, Doupovsko, pohraničí): stejné jméno má často víc vsí (Schönlind = Krásná Lípa u Kraslic
  i zaniklá Krásná Lípa u Sokolova). Rozhodne sousední obec z rodinných údajů a fara: např. Schönlind ve Slavkovském lese
  → fara Kostelní Bříza (`kostelni-briza`), Perlsberg/Lazy a Rockendorf/Žitná → fara Smrkovec (`smrkovec`). Svatby hledej
  i ve faře nevěsty (sousední fara), oddací rejstříky jsou v knihách `…ooi`.
- **Tempo:** portál žádá 10 s mezi dotazy (robots.txt „Crawl-delay: 10“) – brzda to drží sama, i u snímků.
- Bez prohlížečového User-Agentu portál vrací 403 (nástroj ho posílá). Jmenné hledání portál nemá – indexy jsou jen uvnitř knih
  (`*i`, `ooi`, `+i` v seznamu knih fary). Stránky portálu proto nestahuj přes `slusne.py curl` – dostane 403 a brzda
  zastaví celý portál na 30 minut; používej `portafontium.py`.
- Kromě matrik má portál **kroniky** (u části okresů jen ukázka prvních snímků) a u některých okresů **sčítání lidu
  1857–1921**. Sčítání: `portafontium.py scitani "<obec>" "<soudní okres>"`, `domy <id>` (postup v `scitani.md`);
  kroniky jen v prohlížeči.
- Knihy bez popisu („Plný popis bude zveřejněn…“, typicky 20. století): `info` neřekne, zda je kniha po obcích, nebo
  chronologická – stáhni `nahled` prvních dvou a pár dalších snímků. U oddacích knih 20. století náhled stačí na jména
  snoubenců; plné rozlišení jen u nalezeného zápisu.
- **Gruntovní knihy a urbáře** (záložka Úřední knihy, adresa `…/amtsbuch/<archiv>/<fond>/<kniha>`, i okresní archivy kraje –
  Klatovy, Domažlice, Tachov…): `info`, `snimek`, `link` a `svazek` berou i takovou knihu – celou adresu nebo
  `soap-kt/am-kolinec/k05` (klíč `pf_soap-kt_am-kolinec_k05`). Knihu najdi v prohlížeči: Vyhledávání → Úřední knihy
  (Místo = obec, Typ knihy = pozemková kniha). Nikdy je nečti ze snímku okna prohlížeče – stáhni snímek nástrojem
  a čti po pruzích (`matriky.md` → Když se zápis nedaří přečíst).

## SOA Praha (eBadatelna, ebadatelna.soapraha.cz) – jen v prohlížeči

- **Od listopadu 2026 archiv omezuje i automatizovaný provoz** (oznámení na úvodní stránce: „automatizované bezpečnostní
  opatření a limity“). Čtení v prohlížeči tempem člověka dál funguje (ověřeno 13. 11. 2026 v Playwrightu). Narazíš-li
  na stránku s omezením, „Forbidden“ nebo snímek, který se nenačte, skonči: `python3 -I tools/slusne.py zastav
  ebadatelna.soapraha.cz "omezení v prohlížeči"` a čtení předej uživateli.
- **Od 2. 11. 2026 archiv nástroj zakazuje** (robots.txt „User-agent: rodokmen – Disallow: /“, HTTP 403),
  `ebadatelna.py` stahovat nesmí (fungují `link`, `a-link` a `snimek` ze snímků uložených z prohlížeče) a brzda
  skripty na soapraha.cz zastaví. Neobcházej to (jiný User-Agent, vlastní skript, fetch). Matriky čti v prohlížeči
  (nejlépe Playwright).
  Tempo aspoň 10 s mezi stránkami, výslovným krokem čekání (SKILL.md, Šetrně k archivům), jen stránky, které čteš,
  žádní pomocníci. Bez prohlížeče
  ať pošle snímky obrazovky uživatel.
- Hledání: Matriky → pole „lokalita“ vyplň obcí bez posledního písmene (`browser_type`) a poslední písmeno napiš
  se `slowly` (teprve to ukáže našeptávač; psaní po písmenech do prázdného pole se připojí k textu „lokalita“). Vyber
  celý název (`.ui-menu-item`, „Obec - obec X - okres Y“), Vyhledat. Seznam knih jedním `browser_evaluate`:
  `[...document.querySelectorAll('table tr')].map(r => [...r.cells].map(c => c.innerText.trim()).join(' | ') + ' | ' + (r.querySelector('a')?.getAttribute('href') ?? ''))`
  (kniha | původce | okres | lokality | roky N, O, Z, indexy | snímků | `/pages/MatrikaPage/matrikaId/<id>`).
- Claude in Chrome: čitelný výřez bez dalšího načtení uloží `computer` `zoom` se `save_to_disk: true`; snímek, který zůstal na
  „Načítám…“, obvykle spraví jedno obnovení stránky (podle zkušenosti uživatelů).
- Popis knihy: `https://ebadatelna.soapraha.cz/pages/MatrikaPage/matrikaId/<id>` (archiválie
  `…/pages/ArchivaliePage/archivalieId/<id>`) – `document.body.innerText`. „Obecný popis matriky“ uvádí u knih psaných
  po vsích **rozvržení stran** („1–48 Ves A, 49–82 Ves B …“, každá ves může mít vlastní stránkování) – neodhaduj snímek
  podle roku, ale podle stran vsi; je-li rejstřík, začni jím.
  Archiv popis ořezává asi na 250 znaků (konec rozvržení chybí) – úplný seznam vsí je v poli Lokality, zbytek viz
  `matriky.md` (Knihy řazené po vsích).
- Snímek: `https://ebadatelna.soapraha.cz/d/<matrikaId>/<snímek>` (archiválie `/a/<archivalieId>/<snímek>`, zároveň
  trvalý odkaz, do `odkaz`; šipky „<“ a „>“ v prohlížeči na tuto adresu taky přejdou). Prohlížeč načte celý snímek
  v plném rozlišení. **Ulož ho jednou do mezipaměti a dál pracuj z disku** – archiv už nedostane žádný další dotaz.
  Při listování ulož každý zobrazený snímek hned (uložení archiv nic nestojí) a před dalším krokem se podívej, jestli
  další snímek už nemáš – pak ho čti z disku a v prohlížeči přejdi rovnou na adresu toho, který ještě nemáš:
  1. Už ho máš? `python3 -I tools/cache.py najdi <adresa snímku> --nahled pracovni/nahled.jpg` – vypíše cestu
     a udělá náhled (1600 px), pak prohlížeč neotevírej.
  2. Jinak otevři adresu, počkej na načtení (pár s) a ulož ho (`browser_evaluate` s `filename: "pracovni/ebad.json"`):

     ```js
     () => {
       const im = document.getElementById('scanImage');
       if (!im || !im.complete || !im.naturalWidth) return 'snímek se ještě načítá – zkus to za chvíli';
       const c = document.createElement('canvas'); c.width = im.naturalWidth; c.height = im.naturalHeight;
       c.getContext('2d').drawImage(im, 0, 0);
       return JSON.stringify({w: c.width, h: c.height, adresa: location.origin + new URL(im.src).pathname.split(';')[0],
                              data: c.toDataURL('image/jpeg', 0.92)});
     }
     ```

     a `python3 -I tools/cache.py uloz pracovni/ebad.json --nahled pracovni/nahled.jpg` (uloží snímek, udělá náhled
     1600 px ke čtení stránky a soubor .json smaže).
  3. Jiný náhled nebo výřez z uloženého snímku bez sítě: `python3 -I tools/ebadatelna.py snimek <matrikaId> <snímek>
     pracovni/x.jpg [nahled] [x0,y0,x1,y1]` (archiválie `a-snimek`), dál `vyrez.py` jako u jiných archivů.
  Bez Playwrightu (Claude in Chrome neumí výsledek uložit do souboru) ať snímek uloží uživatel (snímek obrazovky).
- **Rejstříky hledej i vedle knihy:** samostatné knihy rejstříků leží pod sousedními `matrikaId` a v seznamu knih
  snadno zaniknou (popis „kniha obsahuje jen rejstřík“, pole „Narození / index“) – před listováním knihy bez rejstříku
  projdi popisy `matrikaId` ±5. Rejstřík bývá rozdělený na části (písmeno B 1784–1819, pak znovu B 1820–1880); projdi
  všechny, než napíšeš „není“. Rejstříky uvádějí i roky, pro které kniha online ještě není.
- **Tlačítko portálu pro stažení** uloží otevřený snímek v plném rozlišení – funguje i bez `browser_evaluate`:
  `prohlizec.py klik "text=▼" --stahni pracovni/<název>.jpg` stažený soubor uloží; když se stažení nespustí, řekne to
  (zkontroluj stránku a klikni znovu, nikdy ve smyčce). Bez `--stahni` se soubor po odpojení nástroje ztratí. Jen
  snímky, které čteš, po jednom. Přiblížení tlačítkem „+“ je vždy na střed, na okraj stránky proto použij uložený snímek a `vyrez.py`.
- Po `prohlizec.py start` otevři nejdřív úvodní stránku (přímá adresa snímku skončí `ERR_ABORTED`). První otevření bývá
  prázdné i 45 s a první snímek obrazovky bílý – počkej, než se obrázek načte.
- **Procházení knihy po vsích:** v prohlížeči snímků je záložka „Náhledy“ (8 snímků na stránku) – nejrychlejší cesta, jak
  v knize najít začátky oddílů vsí. Rozvržení folií z „Obecného popisu“ dá posun snímek = folio + konstanta; čti ho jako
  první a konstantu ověř na 2–3 snímcích.
- **Jmenné rejstříky farností** bývají po typech zápisu (svatba / křest / úmrtí s čísly listů) a uvnitř po písmenech; od
  konce abecedy zpět se hledá snadno (kurentní R vypadá jako D). U rejstříků po letech bývají řádky šikmé: rok a list
  ověř proti sousednímu jménu, které už v matrice máš. Starší farní rejstříky bývají rozdělené (jedna kniha po vsích
  pro první desetiletí, od určitého roku po písmenech) a doplňuje je pozdější abecední opis – projdi **všechny** rejstříky
  farnosti včetně prvních snímků. U farností se jmenným rejstříkem ženichů a křtěnců s písmenem knihy a stranou začni
  vždy jím: od jednoho nálezu vede k sňatku rodičů a prarodičům v řádu minut; převod strana → snímek odvoď ze dvou knih.
- Stažení tlačítkem se dokončí až po pár sekundách; hned následující `prohlizec.py snimek` poslouží jako čekání.
  Na první klik se stažení občas neprovede bez hlášky (viz výše, `--stahni` to hlásí).
- Starší snímky bývají z mikrofilmu nebo silně vybledlé – výřez dělej s `--kontrast` (`vyrez.py`, `overit.py`;
  viz `matriky.md`, Čtení písma) a poznamenej to v přepisu.
- Svazek do `svazky.json` přes `zapis.py` (Ostatní portály, krok 4, klíč `ebad_<matrikaId>`, archiválie `ebad_a_<id>`).
  Denní údržba portálu kolem 4:44 (asi 2 minuty); večer a v noci bývá nedostupná (zhruba 22:45–0:45 a kolem 2:00).

## AHMP Praha – do 30. 11. 2026 nástroje, pak jen v prohlížeči (Claude in Chrome)

**Starý katalog katalog.ahmp.cz archiv 30. 11. 2026 ukončuje** (oznámení na katalogu a na <www.ahmp.cz>, novinka
z 25. 8. 2026); nástroje pak skončí hláškou. Do té doby:

- `bash tools/ahmp_search.sh "Smíchov"` → svazky Sbírky matrik: popis | farnost | (XID, id, počet snímků).
- `python3 -I tools/ahmp_scan.py <XID> <snímek> pracovni/x.jpg [1] [x0,y0,x1,y1]` → snímek (1 = poloviční rozlišení).
- Starý tvar odkazu `permalink?xid=<XID>&scan=<N>` (i `katalog.ahmp.cz/...`) archiv od 12. 12. 2026 ve všech případech
  hlásí oknem „POUŽÍVÁTE ZASTARALÝ ZPŮSOB ODKAZOVÁNÍ!“ – **nepoužívej ho ani pro otevírání, ani do dat** (viz níže).

**Nový Archivní katalog `https://digi.ahmp.cz/pragapublica/`** – stejný software jako ZA Opava (platí tamní postup
a pasti: `vysledekDetail` přímou adresou, `showZoomifySeparate`, tlačítko „Uložit obrázek“ nefunguje). Nástroje
nepouští (robots.txt „Disallow: /“, ochrana proti robotům). Úvodní stránka má stejné upozornění na automatizované
prohlížení jako ZA Opava – platí tamní odstavec **Podmínky archivu** (vysvětli uživateli, nech rozhodnout jeho;
jinak čte uživatel sám a posílá snímky obrazovky). Pracuj v **Claude in Chrome** tempem člověka, jen snímky, které
čteš, žádné dávky ani pomocníci. Stránka s ověřením (`human/challenge`) může přijít kdykoli a není pokyn pokračovat.
Hledání: dlaždice **Matriky** (nebo „Sbírka matrik“ na úvodní stránce) a obec
v poli „Místo / Lokalita“; ID snímků a entitu zjistíš jako u ZA Opava. Čti ze **snímku obrazovky přiblíženého
zápisu**; celý snímek složí `cache.py z-chromu` (dlaždice z `digi-images.ahmp.cz` drží Chrome jen **1 hodinu** –
skládej hned po projití stránky). Správnou farnost najdeš podle seznamů na <https://www.ahmp.cz/index.html?mid=75>
(vnitřní Praha podle čísla popisného, vnější obvody podle obce); odkazy v nich vedou přímo na svazky.

- **Odkazy AHMP (nový tvar, ověřeno 12. 12. 2026):** na knihu `https://digi.ahmp.cz/pragapublica/permalink/<UUID knihy>`
  (UUID knihy = dosavadní `xid`; velikost písmen nech, jak ji dává archiv – u knihy zapsané malými písmeny se
  velká písmena nepřijala), na snímek `https://digi.ahmp.cz/pragapublica/permalink/<UUID knihy>/<UUID snímku>`
  (UUID snímku malými písmeny). **UUID snímku se z čísla neodvodí.** Zjistíš ho z DOM stránky knihy: otevři knihu
  novým odkazem (`permalink/<UUID knihy>`, případně `entityDetail/<UUID knihy>?actualDetailTab=attachmentsImg` až po
  načtení `permalink/…` v téže relaci, nebo klikni na ikonu „Obrazové přílohy“ `#attachmentsImg`); v prohlížečce je
  rozbalovací seznam čísel snímků `select[name=imageNumber]` s hodnotami `<pořadí> <uuid snímku>` pro **všechny snímky
  knihy najednou** (stejné UUID je v odkazu `showZoomifySeparate?imageNumberSeparate=<pořadí>&myEntityUuid=<kniha>&myImageUuid=<uuid>`).
  Jedno načtení stránky knihy tedy stačí na celý svazek. Tlačítko s řetízkem dává jen odkaz
  na celou knihu. Staré odkazy v datech převede `python3 -I tools/ahmp_odkaz.py mapa.json data/zaznamy.json … [--zapis]`
  podle mapy `{xid: {pořadí: uuid}}`; chybí-li kniha či snímek v mapě, odkaz zůstane a nástroj ho vypíše.
- Pražské matriky 1890–1940 většinou **nemají rejstříky** a farností je mnoho – bez přesného data a farnosti
  (z úmrtí/sňatku nebo od rodiny) je hledání velmi drahé.
- Rejstřík sňatků na konci knihy mají jen některé farnosti (např. Žižkov sv. Rocha ano); bez rejstříku je nutné znát farnost i rok.

### AHMP – rejstříky a civilní matriky

Postupy o obsahu knih (11/2026, vyzkoušeno ve starém katalogu; zkratky svazků a čísla snímků v novém katalogu ověř).

- **Rejstřík je nejrychlejší cesta** k neznámému příbuznému i k úmrtí neznámého data. Hledej tři druhy: rejstřík na
  konci farní knihy (u některých farností předměstí z 19. století v každé knize), souhrnné abecední
  rejstříky farnosti jako **samostatné svazky „i1“–„i4“** (zvlášť narození, oddaní, zemřelí; často za celé století) a
  u knih zemřelých a narozených z let 1880+ samostatný index, i když kniha žádný rejstřík nemá.
  Hledej je v katalogu dotazem na zkratku farnosti s „i“ (dotaz na jméno farnosti je nevypíše).
- Rejstřík po písmenech: pokračování bývá vepsané u jiného písmene („viz lit. E“) – zkontroluj konec oddílu.
- **Rejstřík oddaných** uvádí u ženicha i příjmení nevěsty: projitím celého rejstříku najdeš sňatky všech dcer rodiny
  naráz. Některé knihy mají na konci novodobý rejstřík ženich + nevěsta.
- **Rejstřík narozených** u matrik vedených po obcích uvádí čísla listů (zjisti posun snímek–list v oddílu), samostatný
  index uvádí stranu a rok svazku. Po přečtení písmene si vypiš všechny děti jmenovce, i bočního (`matriky.md`).
- **Strana ≠ snímek − konstanta:** mezi stránkami bývají nafocené vložené lístky a listiny, listy bývají přehozené.
  Posun ověř na vzorku poblíž cíle. Rozsah let v katalogu nemusí sedět s obsahem knihy.
- Celý snímek rejstříku v polovičním rozlišení ve skupinové montáži přečíst nejde: vyřízni textový sloupec pravé strany
  (asi 50–90 % šířky) a dej 2–3 výřezy vedle sebe v původní velikosti.
- **Civilní (magistrátní) matriky 20. století** mají v katalogu zkratky „MG…“; lidé bez vyznání jsou jen tam. Zápis
  o úmrtí uvádí datum a místo narození, bydliště, příčinu a pohřeb (2 zápisy na dvojstranu, po datech).

## SOA Litoměřice (severní Čechy) – `tools/soal_zoomify.py`

Stejný software jako ZA Opava (Digitální badatelna; Opava ale nástroje už nepouští) – platí i tamní pasti (`vysledekDetail` přímou adresou ukáže jiný
svazek, výstup JavaScriptu bez parametrů v Claude in Chrome).

- `https://digi.soalitomerice.cz/digitalnibadatelna/` má na vstupu automatické ověření (asi 15 s „počítání“, projde
  samo) → knihu a cestu k obrázkům najdi v prohlížeči (Playwright nebo Claude in Chrome), snímky stahuj nástrojem.
- **Hledání:** ikona Matriky a obec do pole **„Místo / Lokalita“** (hlavní fulltext vrací všech ~18 000 matrik), Enter.
  Výsledky všechny najednou (počet na stránku přepni jedním výběrem, neprocházej stránky). Svazek otevři kliknutím
  ve výsledcích a **na detailu ověř signaturu**. Popis knihy uvádí „Územní rozsah“ (obce knihy) – čti ho první.
  Knihy bývají **rozdělené po obcích** s vlastním stránkováním a rejstříkem na konci.
- **Adresy snímků** (záložka snímků, `actualDetailTab=attachmentsImg`) zjisti úryvkem – jen pro snímky, které čteš
  (nejvýš pár najednou), postupně s pauzou 10 s (`browser_evaluate`; na stránce téhož svazku, jinak showZoomify vrací prázdnou odpověď):

  ```js
  async () => {
    const snimky = [1, 50, 120];   // jen snímky, které opravdu čteš
    const ent = document.querySelector('[entityuuid]').getAttribute('entityuuid');
    const ids = Object.fromEntries([...document.querySelectorAll('select.getScanSelect option')].map(o => o.value.split('%20')));
    const out = [];
    for (const n of snimky) {
      if (!ids[n]) { out.push(`${n}: snímek v knize není`); continue; }
      const h = await (await fetch(`/digitalnibadatelna/showZoomify/${ent}/${ids[n]}`)).text();
      if (h.trim().length < 300 && !/images\//.test(h)) { out.push(`${n}: BLOKACE („${h.trim().slice(0, 20)}“) – přestaň na 35 minut`); break; }
      const m = h.match(/https?:\/\/images\.[^"'\s]+?\/images\/[^"'\s]+?\.jpe?g/i);
      out.push(`${n}: ${m ? m[0] : 'adresa v odpovědi nenalezena'}`);
      await new Promise(ok => setTimeout(ok, 10000));
    }
    return out.join('\n');
  }
  ```

  Složka v cestě (`…/images/0046/…`, `…/NAD-856/dao/images/0701/…`) se liší mezi knihami i uvnitř jedné knihy –
  adresu nikdy neskládej, vždy celou z výstupu.
- Snímky stahuj nástrojem: `python3 -I tools/soal_zoomify.py "<celá adresa>" 0 pracovni/x.jpg` (0 = plné rozlišení,
  1 = poloviční, 2 = čtvrtinové na orientaci). Obrázkový server images.soalitomerice.cz cookies nepotřebuje, ale **omezuje**: po sérii snímků bez pauzy vrací 429,
  jednou i první požadavek hned po vypršení dvouhodinové blokace dostal 503 (blokace pak 8 h) – jak dlouho si server
  adresu pamatuje, nevíme. Stahovat po jednom snímku s pauzou ≥ 10 s; po vypršení blokace začít jedním snímkem a pak pomalu.
- **POZOR na blokaci aplikace** (obrázky ne): přijde už po 25–100 rychlých krocích (listování výsledky, Zpět, rychlé
  `fetch`). Ohlásí ji stránka „!“ s **HTTP 200** (asi 116 bajtů) – kontroluj obsah, ne stavový kód. Dotazy jen postupně
  (žádné `Promise.all`), pauza aspoň 10 s, vždy jen jedna smyčka; po blokaci 35 minut nic (další pokusy ji prodlužují).
  Pomocníkům to napiš do zadání.
- Nástroj `litomerice.py` (`hledat`, `info`, `snimek`, `link`, `svazek`) umí hledání knih i snímky bez prohlížeče, ale jen dokud
  portál nežádá ověření. Hlásí-li „ověření v prohlížeči“, postupuj podle návodu výše (nic neobcházej). Limit zhruba 100 rychlých
  požadavků na stránky portálu platí i pro něj (jeden `snimek`/`info`/`link` jsou ~4 požadavky).
- **Sčítání lidu** (ikona Operáty, okresní archivy kraje): postup v `scitani.md`.

## ZA Opava (severní Morava, Slezsko, Olomoucko, Litovelsko) – jen v prohlížeči, Claude in Chrome

- Pozor na hranici: obce na Litovelsku a Olomoucku patří pod **ZA Opava**, ne pod MZA Brno.
- Portál `https://digi.archives.cz/da/` zobrazuj běžným způsobem v prohlížeči. Pokud žádá ověření nebo CAPTCHA,
  vyřeší ji uživatel; neobcházej ochranu a nepokračuj automatizovanými požadavky.
- Katalogová obec sama o sobě nedokládá, že je online příslušná matrika ani že pokrývá hledanou dobu. Ověř konkrétní
  svazek a jeho popis v portálu.
- `soal_zoomify.py` umí zpracovat celou adresu `https://` obrázku na serveru archivu. Použij přesnou adresu
  konkrétního snímku, pokud ji portál zpřístupní; URL neskládej ani neodvozuj z jiné stránky či snímku.
  Úroveň `2` je pro orientaci, `0` pro čtení nalezeného zápisu. Snímky otevírej jednotlivě; žádné hromadné stahování
  ani obcházení chyb 403, limitů nebo jiných ochran.
- Ověřeno v říjnu 2026: `digi.archives.cz` vrací jen kontrolní stránku Radware („Radware Page“, cookies `__uzm*`) – bez JavaScriptu se
  k hledání nedostaneš. **Ochranu neobcházej**; hotový nástroj pro hledání tu proto není (jen stahování snímků).
- **Co ZA Opava pokrývá** (podle její zprávy o činnosti za 2025; sídlo Opava, pobočka Olomouc): bývalý Severomoravský kraj, tedy státní okresní archivy
  **Bruntál, Frýdek-Místek, Jeseník, Karviná, Nový Jičín, Olomouc, Opava, Prostějov, Přerov a Šumperk**. Obce na Litovelsku a Olomoucku patří pod **ZA Opava**, ne pod MZA Brno.
  Např. Vrbno pod Pradědem (okres Bruntál, německy Würbenthal) je tedy v Opavě.
- **Valašsko** (Vsetín, Valašské Meziříčí, Rožnov, Krhová) leží v olomoucké arcidiecézi; farní matriky olomoucké arcidiecéze drží **ZA Opava** a FamilySearch uvádí
  jako původ snímků matrik Valašského Meziříčí právě Opavu. Okresní archiv Vsetín (úřední spisy) je ale pod Moravským zemským archivem (není v seznamu okresních archivů
  ZA Opava) a v Acta Publica (`mza.py`) Valašsko při zkoušce v říjnu 2026 není (část Zlínska tam je, např. Zlín-Malenovice). **Matriky Valašska tedy hledej nejdřív v Opavě**
  (digi.archives.cz) a spisy ve SOkA Vsetín; hranici si ověř u konkrétní farnosti v seznamu původců obou archivů.
- **Bez prohlížeče to nejde.** Badatelna `https://digi.archives.cz/da/` (stará adresa matriky.archives.cz jen přesměruje)
  má ochranu proti robotům (Radware) a nepouští nástroje ani k obrázkům (robots.txt „Disallow: /“, images.archives.cz
  vrací skriptům 403/404) – `soal_zoomify.py`, curl ani WebFetch, brzda je zastaví. Pracuj jako člověk, jeden
  snímek po druhém, jen snímky, které čteš.
  **Podmínky archivu:** úvodní stránka badatelny uvádí, že aplikace není určena k automatizovanému prohlížení
  a vytěžování dat softwarovými nástroji. Správce skillu to vykládá tak, že jde o hromadné a automatické
  procházení a stahování (skripty, roboti, dávky), ne o čtení jednotlivých snímků, které uživatel vede a jeho
  asistent v jeho vlastním prohlížeči otevírá na jeho pokyn a jeho tempem. Je to výklad, ne svolení archivu:
  řekni ho uživateli i se zněním oznámení a nech rozhodnout jeho. Když nesouhlasí on, nebo to nechceš dělat ty,
  použij jinou cestu (FamilySearch, nebo čte uživatel sám – viz níže); nikdy neskonči bez ní. Řekni mu to předem i s tím,
  že čtení můžeš odmítnout i uprostřed práce (třeba po stránce s ověřením) a že jeho pokyn na tom nemusí nic změnit.
  **Prohlížeč: Claude in Chrome** (uživatel ho připojí příkazem `/chrome`) – v uživatelově Chromu ověření obvykle
  proběhne bez CAPTCHY (24. 11. 2026). **Playwright ne:** od listopadu 2026 ho Radware pozná a po CAPTCHA se
  ověření („Verifying your browser…“) točí donekonečna. **Vestavěný prohlížeč aplikace Claude** archiv odmítne hned
  („Anomaly detected“).
  Ověření projde jen v kartě v popředí. Okno aspoň 1400×900, v užším se nezobrazí filtry ani snímek. **CAPTCHU**
  (když přijde, pak zhruba po hodině) **vyřeší uživatel** v okně prohlížeče, ty nikdy.
- **Bez asistovaného prohlížení** (uživatel nechce, Claude in Chrome nemá, nebo to odmítneš): matriky ZA Opava
  jsou i na FamilySearch (níže „Totéž na FamilySearch“), nebo čte uživatel sám – řekni mu svazek (signaturu)
  a číslo snímku, on snímek otevře, přiblíží zápis a pošle snímek obrazovky; ty z něj čteš a zapisuješ jako jindy
  (`vyrez.py` ze snímku obrazovky).
- Hledej obec a vyfiltruj Matriky (ikona, potom znovu lupa). Hledání vrací i civilní matriky (u obce stovky svazků) –
  filtr „Datum od – do“ (podle začátku svazku, např. 1680–1873) nechá jen církevní. Knihy bývají řazené po obcích
  a na konci mají rejstřík. Vedle farních knih bývají i **druhopisy** („T“ v signatuře, viz `matriky.md`).
  Když pole Signatura „zamrzne“ a vrací pořád předchozí knihu, napiš obec do hlavního fulltextového pole (Enter)
  nebo ji vyber v poli „Územní rozsah“ z našeptávače.
- **Detail svazku nikdy neotvírej přímou adresou `vysledekDetail/<id>`.** Badatelna drží výsledky hledání v relaci
  a taková adresa ukáže N-tý (bez `page` první) výsledek posledního hledání nebo snímky naposledy otevřeného
  svazku – ne svazek z adresy. Svazek otevři trvalým odkazem `https://digi.archives.cz/da/permalink?xid=<id>`
  (id je konec cesty odkazu ve výsledcích, `vysledekDetail/<id>`) – ten ukáže svazek podle id bez ohledu na poslední
  hledání, ale jen v prohlížeči, který už prošel ověřením. Jinak klikni ve výsledcích (ikona snímků v řádku, nebo
  mozaika výsledků a dvojklik na náhled). **Vždy na stránce ověř signaturu a název knihy**, než z ní cokoli čteš.
  Číslo snímku zadané do ovladače prohlížeče někdy ukáže snímek o 1–2 vedle – skutečné číslo je vpravo nahoře, ověř ho
  před čtením i před zápisem do `odkaz`.
- **Indexy MyHeritage jako rozcestník:** MyHeritage má zindexované matriky ZA Opava (narození, sňatky, úmrtí).
  Detail záznamu ukazuje snímek matriky a z adresy obrázku je vidět signatura svazku a číslo snímku – zápis pak otevři a přečti v badatelně ZA Opava. Jen jednotlivé záznamy tempem člověka
  (`soukromi.md`, Placené a cizí služby), údaj z indexu je vodítko, ne doklad.
- **Seznam svazků a ID snímků si hned ulož** do `pracovni/<svazek>/` – relace po pár hodinách vyprší a výsledky
  hledání platí jen v ní. Na detailu svazku: entita `document.querySelector('[entityuuid]').getAttribute('entityuuid')`
  (u svazků uložených v jiném archivu nemá tvar UUID – nehledej ji regexem), ID snímků jsou hodnoty
  `select.getScanSelect option` (tvar „N%20uuid“). Snímek pak otevřeš kdykoli bez hledání (jediná přímá adresa,
  která na relaci nezávisí):
  `/da/showZoomifySeparate?imageNumberSeparate=N&myEntityUuid=<entita>&myImageUuid=<uuid>`.
- **Čtení: snímek obrazovky přiblíženého zápisu** (výchozí, funguje na všech systémech). Na stránce
  `showZoomifySeparate` přibliž zápis `Z.Viewport.zoomAndPanToView(x, y, 0.5)` (souřadnice originálu, rozměr
  v `Z.imageW`/`Z.imageH`; 1 = plné rozlišení na těžko čitelné místo), počkej 2–3 s, myš odsuň mimo zápis
  (`hover` na okraj okna – jinak je kurzor v obraze) a ulož oblast zápisu: `computer` → `zoom` s `region` a
  `save_to_disk` (ostřejší než celý snímek obrazovky). Soubor z výsledku zkopíruj do `pracovni/` a dál `vyrez.py`
  jako u jiných archivů – přiblížený zápis je zároveň výřez pro web. Dlaždice nestahuj ani neskládej vlastním
  `fetch`/`new Image()` – to jsou dotazy navíc, které prohlížeč sám nedělá.
- **Celý snímek (volitelně, z mezipaměti prohlížeče)** – na rejstřík nebo když se ke stránce budeš vracet. Funkční
  stažení badatelna nemá (tlačítko „Uložit obrázek“ u detailu svazku nic neudělá – chyba skriptu archivu
  `sendInput is not defined`; obraz z plátna prohlížeče vzít nejde, dlaždice nemají CORS). Dlaždice, které si
  prohlížeč snímků načte, ale Chrome drží 10 hodin na disku a `cache.py` z nich snímek složí bez jediného dotazu
  na archiv (ověřeno 24. 11. 2026 na macOS; na Windows má Chrome jiný formát mezipaměti, zatím neověřeno):
  1. Už ho máš? `python3 -I tools/cache.py najdi "<adresa showZoomifySeparate…>" --nahled pracovni/nahled.jpg`.
  2. Otevři snímek **jeho adresou** `showZoomifySeparate…` a projdi stránku po pohledech (`javascript_tool`;
     2,5 s na pohled jako člověk, při polovičním rozlišení 4–6 pohledů):

     ```js
     await new Promise(r => setTimeout(r, 3000));
     const z = 0.5;   // 1 = plné rozlišení (4× víc dlaždic), jen na těžko čitelné místo
     const [W, H, vw, vh] = [Z.imageW, Z.imageH, Z.viewerW, Z.viewerH];
     const sx = vw / z, sy = vh / z, nx = Math.ceil(W / sx), ny = Math.ceil(H / sy);
     const stred = (n, i, s, D) => n === 1 ? D / 2 : Math.min(D - s / 2, s / 2 + i * s);
     for (let j = 0; j < ny; j++) for (let i = 0; i < nx; i++) {
       Z.Viewport.zoomAndPanToView(stred(nx, i, sx, W), stred(ny, j, sy, H), z);
       await new Promise(r => setTimeout(r, 2500));
     }
     [Z.imagePath, W + 'x' + H, nx * ny + ' pohledů']
     ```

  3. `python3 -I tools/cache.py z-chromu "<adresa showZoomifySeparate…>" <Z.imagePath> <W>x<H> pracovni/x.jpg
     --nahled pracovni/nahled.jpg` (s `--plne` pro plné rozlišení, když jsi v kroku 2 procházel se `z = 1`). Uloží
     snímek do mezipaměti a do `pracovni/x.jpg`; dál `vyrez.py`. Hlásí-li chybějící dlaždice, zopakuj krok 2; když
     nepřibudou (jiný prohlížeč, Windows), zůstaň u snímků obrazovky.
  Jen snímky, které čteš, žádné dávky celých svazků ani pomocníci na tomto archivu.
- **POZOR na blokování**: rychlé dotazy → CAPTCHA, „operace vyhodnoceny jako
  nestandardní“ nebo „Access blocked“ na 30 minut. Pauza aspoň 10 s mezi stránkami (krok čekání), stránky výsledků neprocházej
  za sebou a nepouštěj smyčky na pozadí ani dávky celých svazků. **Žádný `fetch`** (na `showZoomify`, permalinky
  ani nic jiného) – ochrana proti robotům ho zachytí, u permalinků hned napoprvé; čísla a adresy snímků zjišťuj
  jen běžnou navigací, po jednom.
  - **Denní limit:** oficiální archiv neuvádí; ze zkušenosti asi **50 snímků** (a 200–300 stránek aplikace) za den.
    Pak „Server Exception“ v okně snímku, „Přístup zablokován!“ i na úvodní stránce. Po prvním odmítnutí ten den
    skonči (`python3 -I tools/slusne.py zastav digi.archives.cz "denní limit"`) – druhé odmítnutí blokaci prodlouží.
    Hlášení uživatelů bývají i nižší (20–40 snímků za 2–3 dny) – počítej s rezervou.
  - **„Server Exception“ hned po CAPTCHA** (přesměrování přes `/da/human/verify`) limit není: otevři znovu
    `https://digi.archives.cz/da/` nebo adresu snímku; když to nepomůže, jednou zavři kartu a otevři novou – ověření
    pak obvykle projde samo. Teprve potom ber chybu jako limit.
- **Totéž na FamilySearch:** matriky ZA Opava (sbírka „Czech Republic, Church Books, 1552–1981“, signatury
  `217000010-…`) a pozemkové a gruntovní knihy Opavy a Olomouce („Land Records, 1450–1889“) jsou na FamilySearch
  v plném rozlišení a bez CAPTCHY – dobrá náhrada, když Opava blokuje nebo došel denní limit (postup v oddílu
  FamilySearch níže). Svazek páruj přes „vol. NNNN“ v katalogu FS = inventární číslo ZA Opava (popisky let ve FS bývají
  chybné). **Čísla snímků se liší knihu od knihy** (0, ±1, někde +7 až +8, jinde jiné pořadí listů): před čtením
  z FS porovnej stránku s archivem (folio nebo pagina, rok, aspoň dvě jména), nikdy nepočítej s odhadnutým posunem.
  Do `odkaz` dej snímek, ze kterého jsi opravdu četl.
- **Rejstříky úmrtí** ZA Opava uvádějí u jména věk a datum – rychle odliší stejnojmenné.

## MZA Brno (jižní Morava, Acta Publica) – jen v prohlížeči

- Portál `https://www.mza.cz/actapublica/`, bez přihlášení. **Od 2. 11. 2026 MZA blokuje stahovací skripty** (ověření
  Altcha, adresy dlaždic s tokenem) a výjimky nedělá. Skriptem jen hledání knih (níže, brzda 1 dotaz za 4 s, jiné
  adresy MZA brzda zastaví). Snímky jen v jejich prohlížeči: přiblížit zápis a uložit snímek obrazovky. Žádné
  stahování, `fetch` ani skládání dlaždic, žádní pomocníci. **Prohlížeč: Playwright** (uloží snímek do souboru).
  **Vestavěný prohlížeč Claude desktop pro MZA nepoužívej** – podle hlášení uživatelů dostává na snímky 403 i po dni
  pauzy, zatímco běžný prohlížeč projde. Bez Playwrightu ať uživatel otevře snímek ve svém prohlížeči a pošle snímky
  obrazovky sám (celá dvoustrana na orientaci, pak přiblížený zápis – kolečko myši, macOS Cmd+Shift+4,
  Windows Win+Shift+S) a ulož je do `pracovni/`.
- Kniha: `python3 -I tools/slusne.py curl -s "https://www.mza.cz/actapublica/matrika/hledani?typ=obec&search_by_obec=<obec>&page=<n>"`
  → HTML tabulka (číslo knihy, původce, roky N/O/Z, počet snímků, odkaz `matrika/detail/<id>`; číslo knihy ≠ id).
  Výsledky po 20 – projdi i další stránky, než řekneš, že tam obec není. **Výsledek obsahuje knihy všech
  far, které ves kdy měly**, i starou mateřskou faru. Všechny stránky naráz stáhne a do přehledu far zapíše
  `python3 -I tools/fary.py mza "<ves>"` (jen katalog, do limitu snímků se nepočítá). U velkých far jsou samostatné svazky rejstříků (N/O/Z) – začni jimi. Fary založené
  kolem 1784 mají starší zápisy v mateřské faře. Ověření na detailu knihy proběhne samo za pár sekund.
- Detail knihy má „Části matriky“ s rozsahy snímků (narození 1–43, index narozených 43–93, u knih pro víc obcí po obcích).
  Snímek s hledaným rokem odhadni (snímky ÷ roky). Rejstříky uvádějí stranu, ne snímek: přečti čísla stran na 1–2 snímcích
  a dopočítej (vztah bývá lineární, kniha od knihy jiný).
- **Listuj v otevřené stránce** (`viewer.goToPage(n-1)`, šipky) – návrat na už zobrazený snímek jde z mezipaměti
  prohlížeče a MZA nic nestojí. Stránku neobnovuj a adresu snímku znovu neotvírej: nové načtení dostane nový token
  a stáhne všechny dlaždice znovu.
- Prohlížeč je OpenSeadragon v proměnné `viewer`: `viewer.goToPage(n-1)`, `viewer.viewport.goHome(true)` a snímek okna
  (scale css) – rok a měsíc v záhlaví. U nalezeného zápisu odečti z aktuálního snímku okna rohy zápisu a přibliž ho
  úryvkem (browser_evaluate); pak ulož snímek prvního prvku `.openseadragon-container` v rozlišení zařízení do
  `pracovni/mza_<kniha>_<snímek>.png` (Playwright ukládá jen do složky projektu) a dál `vyrez.py` jako u jiných portálů:

  ```js
  async () => {
    const [x0, y0, x1, y1] = [145, 435, 595, 500];   // rohy zápisu na snímku okna (CSS px)
    const vp = viewer.viewport, e = viewer.container.getBoundingClientRect();
    const P = (x, y) => vp.pointFromPixel(new OpenSeadragon.Point(x - e.left, y - e.top));
    const a = P(x0, y0), b = P(x1, y1);
    vp.fitBounds(new OpenSeadragon.Rect(a.x, a.y, b.x - a.x, b.y - a.y), true);
    await new Promise(ok => setTimeout(ok, 5000));
    return location.href;
  }
  ```

- Nezobrazuj celou stránku v plném rozlišení (velké okno) – stovky dlaždic naráz a MZA vrací 503. Tempo u MZA aspoň
  **15 s** mezi snímky, výslovným krokem čekání (SKILL.md, Šetrně k archivům), jen stránky, které opravdu čteš. Když
  ověření nepustí nebo MZA hlásí chybu, skonči a řekni to uživateli.
- **Limit: počítej jen s 10–15 snímky denně.** Limit je na IP adresu – sdílí ho všichni ve stejné síti a platí i pro
  běžný prohlížeč uživatele; každé přiblížení se počítá (stahuje nové dlaždice). Než začneš, vyber s uživatelem snímky,
  které opravdu potřebuješ (rejstřík, odhad snímku podle let), a do limitu se vejdi.
- **Blokace snímků (403/429):** stránka i ověření projdou, ale snímek zůstane bílý a dlaždice vrací 403 nebo 429.
  **Není to pomalé načítání – okamžitě přestaň**, nezkoušej znovu a řekni to uživateli. MZA počítá za delší dobu:
  blokace může přijít hned na první snímek i po dni klidu. Pauza aspoň celý den, pak zkus nejvýš jeden snímek.
  **Jinou síť, VPN ani mobilní data po blokaci nikdy** – stopka platí pro archiv, ne pro připojení.
- Dlaždice vracející **410** není blokace – vypršel token v adrese; stačí znovu otevřít stejnou adresu snímku (`?image=…jp2`).
- Trvalý odkaz = adresa v prohlížeči `…/matrika/detail/<id>?image=<soubor>.jp2` (soubor končí číslem snímku × 10:
  snímek 16 → `…-00160.jp2`). Svazek do `svazky.json` přes `zapis.py` (Ostatní portály, krok 4).
- Doména actapublica.eu MZA nepatří (MZA to potvrdila) – nepoužívej ji, jen <www.mza.cz/actapublica>. Když MZA nejde
  otevřít vůbec od začátku (ještě žádný snímek, typicky přes VPN), ať uživatel zkusí VPN vypnout – po blokaci ne (výše).
- `tools/mza.py hledat|puvodce` jen hledá knihy (stejné dotazy jako výše, přes brzdu). Detail knihy, odkaz na snímek i snímky jsou od 2. 11. 2026
  jen v prohlížeči, skriptem je MZA nepovoluje (brzda je zastaví) – viz výše.
- **Sčítací operáty (1857–1921) nejsou v Acta Publica**, ale v samostatném portálu
  `https://www.mza.cz/scitacioperaty/digisada/search` – jen v prohlížeči (brzda jiné adresy MZA nepustí), stejná pravidla
  jako u matrik: žádné stahování ani skládání dlaždic; postup v `scitani.md` (MZA Brno).
- **ARON MZA – pozemkové knihy zdarma:** `https://www.mza.cz/aron`, fond **C 17 „MZA v Brně: Pozemkové knihy“** (strom po
  panstvích → „Celé panství“ / „Jednotlivé obce“; hledání `…/aron/arch-desc?q=<obec> pozemková kniha`). Bez přihlášení
  (na rozdíl od FamilySearch) a jsou tam i knihy, které na FamilySearch chybí. Pro Moravu je to první místo, kde gruntovní
  knihy hledat. Je to **web MZA, takže jen prohlížeč a žádné skripty** – dlaždice jdou přes IIPImage a dotaz na celý obrázek
  vrací 403. Čtení: přetáhni zápis do středu, 3–4× klikni na lupu „+“ v liště a ulož díly (`zoom` se `save_to_disk`, levá
  a pravá půlka); při přechodu na další snímek se přiblížení ztratí. Vybledlý inkoust: `--kontrast` u `vyrez.py`.
- **Badatelna MZA** (stav 11/2026): archiválie objedná jen podle přesné citace (fond, inv. č.), focení vlastním
  fotoaparátem je zdarma, skeny stojí asi 25 Kč za stranu.

## Po válce přistěhovaní, reemigranti, přesídlení (osídlování pohraničí 1945–1950)

Ověřené (2026-10): v Národním archivu je fond **Ministerstvo práce a sociální péče, Praha** (NAD 1028), inv. č. 655, sign. 3521: „Reemigrace – čs. reemigrační mise ve Vídni,
reemigrační střediska v Žatci, Berouně, Chebu, reemigrace z jednotlivých zemí (Argentina, Bulharsko, Čína, Francie, Německo, Polsko, **Rumunsko**…), 1946–1949“ – nezdigitalizováno
(0 snímků), jde o badatelnu (dotaz do `archivni_dotazy.md`). Další fondy hledej `vademecum.py hledat "reemigrace"` a podle obce. Zbytek postupu níže je z literatury (nevyzkoušeno):
Matriky tady nestačí: lidé, kteří přišli po 1945 do pohraničí (Volyňští Češi, reemigranti z Rumunska, Jugoslávie,
Polska, Slováci a Češi z vnitrozemí), mají v matrikách jen narození a sňatky *před* příchodem v jiné farnosti, často v zahraničí.
Skill pro ně zatím nemá hotový nástroj ani vyzkoušený portál. Postup, který je podle literatury rozumný, ale na skutečném případu
ho nikdo neověřil – vždy ho zapiš do `STAV.md` a výsledek do `data/poznamky_pro_skill.md`:

1. **Zeptej se rodiny**: odkud a kdy přišli, na jaké hospodářství/dům (číslo popisné!), jaké měli doklady (osídlenecký
   dekret, přídělová listina, domovský list, repatriační průkaz).
2. **Rodiště před příchodem** (matriky v cizině): Volyň – skeny jsou na Ukrajině a v Polsku, ne online; Rumunsko/Jugoslávie –
   FamilySearch a farní matriky v místě; Polsko – Geneteka, Matricula (viz níže). Mladší než 100/75/75 let jen na matričním úřadě.
3. **Úřední spisy o osídlení**: národní výbory (MNV, ONV), osídlenecké komise a Národní pozemkový fond; písemnosti IX. odboru
   ministerstva zemědělství jsou podle literatury v archivu Ministerstva zemědělství ČR a nejsou uspořádané, přehled pramenů
   k Volyňským Čechům v Národním archivu je v článku L. Kločkové (Sborník NM, 2015). Spisy konkrétního domu/hospodářství hledej
   ve **státním okresním archivu** (SOkA) podle obce, fond „Místní národní výbor <obec>“ a „Okresní národní výbor“. Online to
   většinou není – zapiš do `archivni_dotazy.md` (archiv, fond, obec, číslo domu, jméno) a pošli dotaz archivu.
4. **Evidence obyvatel do 1953** (Praha): podle webů zastupitelských úřadů se o ni žádá přes Národní archiv (zvláštní formulář),
   zatímco AHMP má pražské matriky. Pro 1850–1914 viz policejní přihlášky výše; ověř si aktuální postup u archivu.
5. **Německé obyvatelstvo, které odešlo** (odsun) – jeho matriky jsou v archivech pohraničí normálně (Litoměřice, Plzeň,
   Opava); osud po odsunu v Německu: Arolsen, Lastenausgleichsarchiv (Bayreuth) – nevyzkoušeno.
6. **Narození, sňatky a úmrtí českých občanů v cizině** zapisuje **Zvláštní matrika** (Úřad městské části Brno-střed, odbor matrika, Dominikánská 264/2, Brno; podle
   webu MV zápis podáš osobně, přes zastupitelský úřad nebo přes kterýkoli matriční úřad v ČR, se zahraničním dokladem; zápis je bez poplatku, stejnopis 300 Kč – údaje ověř,
   mění se). Pro starší události zjisti u úřadu, jestli a čím lze zápis doložit. Hodí se u předků narozených v zahraničí, kteří měli československé občanství.
7. **Evidence obyvatel a sčítání** (do 1946) jsou u okresních archivů; FamilySearch je katalogizuje jako „Czech Republic, <okres>, <obec>, census, 1869-1946“.
   Mohou ukázat předchozí (německé) obyvatele domu, kam se rodina přistěhovala. Rodina, která dorazila až 1947, v nich ještě být nemusí.
Žádný z těchto kroků nenahrazuje hledání v matrikách; je to jen cesta, jak zjistit, **odkud rodina přišla**, aby se mělo
kde matriky hledat.

## Židovské matriky 1784–1949 (Národní archiv) – `tools/vademecum.py`, bez prohlížeče

- **Pozor:** dřívější adresa `badatelna.eu` už s Národním archivem nesouvisí (v říjnu 2026 je to cizí web). Židovské matriky jsou
  v **Archivním VadeMeCum** `https://vademecum.nacr.cz` (NA se přestěhoval na na.gov.cz). Dva fondy: **HBMa** „Matriky židovských
  náboženských obcí v českých krajích“ (NAD 167, 1784–1949) a **HBM** „Židovské kontrolní matriky“ (NAD 144, opisy vedené u farních
  úřadů, 1780–1911 – dobré, když originál chybí). Knihy jsou po židovských obcích (např. „FÚ Dambořice“) a letech, ne po jménech.
- `vademecum.py hledat "Obec" [--jen-snimky] [--stran N]` → `xid | druh | inv. č. | NAD | roky | popis | počet snímků`. Hledá fulltextem, takže
  najde i obec, která je uvedena jen v rejstříkových heslech spádových obcí. **Název židovské obce a seznam obcí v knize** vypíše
  `vademecum.py info <xid>` – tam ověř, že je to správná kniha. Roky v popisu bývají „(i)“ = s rejstříkem.
- `vademecum.py snimek <xid> <snímek> pracovni/x.jpg [nahled] [x0,y0,x1,y1]`, `link <xid> <snímek>` (trvalý odkaz na sken),
  `svazek <xid>` (do `svazky.json`, klíč `nacvm_<prvních 8 znaků xid>`). Snímek vyžaduje ImageMagick; staví na `soal_zoomify.py`.
- Matriky jsou psané **německy** (kurent/latinka) a tištěné rubriky jsou německé (Der Verstorbenen, Der Geborenen…); jména se píší
  německy (Jakob, Moses), přijmení jednotlivých osob se v 19. století pravopisně liší.
- Lhůty jako u církevních matrik (narození 100, sňatky a úmrtí 75 let); mladší židovské matriky jsou na matričním úřadě.
- Oběti, jejichž rodiny jsou v těchto matrikách, najdeš i v `obeti.py` (viz níže). Stejné VadeMeCum má i další archivy,
  nástroj je zatím nastavený jen na Národní archiv.

## Vojáci 1. světové války – nevyzkoušeno

- **Seznamy ztrát c. a k. armády** (Verlustlisten, 1914–1919, tištěné; jména, domovská obec, datum narození, stav) jsou digitalizované
  ve **Digitální studovně Ministerstva obrany** (digitalnistudovna.mo.gov.cz, plný text) a v Kramerius NK / ANNO. Odkazy shrnuje
  stránka VHÚ „Seznamy ztrát rakousko-uherské armády“ (vhu.cz/knihovna). Vojenské úmrtní matriky téhož portálu uvádějí
  podle VHÚ přes 160 000 padlých.
- **Centrální evidence válečných hrobů**: valecnehroby.army.cz. Databázi VÚA-VHA (kartotéka padlých) shrnují webové odkazy MZV.
- Servery ministerstva obrany jsou ze zkušebního prostředí skillu nedostupné (brána vrací 502 – nejspíš blokují zahraniční IP),
  proto nástroj hotový není. `kramerius.py` umí `--server https://<knihovna>` (API Kramerius v5); studovna MO používá stejný typ adres (`/uuid/uuid:…`), takže
  to může fungovat: `kramerius.py 'text_ocr:"Jan Novák"' 10 --server https://digitalnistudovna.mo.gov.cz`. Při zkoušce z prostředí skillu (říjen 2026) server odpověděl,
  ale jeho certifikát nebyl důvěryhodný (CERTIFICATE_VERIFY_FAILED) – **kontrolu certifikátu nevypínej**; na počítači uživatele to může jít, nebo studovnu použij v prohlížeči.

## Encyklopedie dějin města Brna (encyklopedie.brna.cz; Masarykova univerzita a Muzeum města Brna) – `tools/brno_encyklopedie.py`

- `brno_encyklopedie.py hledat "Bakala dirigent"` → až ~30 zásahů fulltextu (osobnost, ulice, objekt, spolek…) s úryvkem a odkazem; portál vrací jen první stránku,
  zužuj dalším slovem; slov, která spolu v heslech nejsou, může být moc (nic nenajde). `detail osobnosti:15` (nebo odkaz z výpisu) vypíše celé heslo: narození, úmrtí, **bydliště s adresou**, vzdělání,
  zaměstnání, **hrob (hřbitov, skupina, číslo hrobu)**, poznámky.
- Je to tištěná encyklopedie významných osob a míst, ne evidence obyvatel – běžní předkové tu být nemusí. U brněnských řemeslníků a úředníků ale často dá adresy,
  povolání a hrob na Ústředním hřbitově (a z toho pokračuj v matrikách MZA – hledání `mza.py`, snímky jen v prohlížeči). Zdroj cituj jako „Encyklopedie dějin města Brna“.
  robots.txt portálu nic nezakazuje; nástroj jde přes brzdu `slusne.py`.

## Další pomůcky a zdroje (ověřeno 2026-10)

- **Historický lexikon obcí ČR 1869–2015** (ČSÚ, `csu.gov.cz` – web se přestěhoval z czso.cz; hledej „Historický lexikon obcí“): změny názvů, příslušnost obcí k okresům, počty
  obyvatel a domů při sčítáních. Pomůže, když obec zanikla, změnila jméno nebo okres.
- **GOV – Genealogisches Ortsverzeichnis** (gov.genealogy.net): historická německá a česká jména obcí a farní příslušnost (Würbenthal = Vrbno pod Pradědem). Portál je chráněný
  kontrolou prohlížeče (Anubis) – otevři ho **v prohlížeči uživatele**, nástrojem nejde.
- **Online-OFB** (online-ofb.de): přepsané německé farní knihy včetně sudetských obcí (rodiny po rodinách). Pro německé předchozí obyvatele pohraničí; hledej obec v seznamu.
- **JewishGen** (jewishgen.org/databases): databáze židovských rodin z Čech, Moravy, Rakouska, Maďarska; část vyžaduje bezplatnou registraci.
- **Kroniky obcí a školní kroniky**: bývají digitalizované ve fondech archivů (v ARON `aron_search.py "Obec" "kronika"`, v Porta fontium a eBadatelně podle fondu). Obecní kronika
  často popisuje osídlení po 1945 (odkud kdo přišel) a rodiny po jménech.
- **Digitální badatelna Národního archivu** (na.gov.cz → Badatelna → Digitální badatelna) zahrnuje též Knihy židovských familiantů, Desky zemské, Monasterium (listiny),
  Translokační plány židovských obydlí, Sbírku staničních kronik (železničáři) a Politické procesy 50. let; ve VadeMeCum je prohledá `vademecum.py hledat`.
- **matriky.online** – rejstřík matrik napříč archivy (filtr původce, typ, roky; u nenaskenovaných „jen v badatelně“):
  rychlý přehled, co od farnosti existuje. Pozor, výchozí filtr „rok do 1900“ skryje mladší svazky. Starší matrikyonline.cz
  je jen zrcadlo vybraných zámrských svazků. Otevírej v prohlížeči (ne skriptem).
- **Hřbitovní databáze** (BillionGraves, ceskehrbitovy.cz) dávají pro venkov málo; evidence hrobových míst je u správce
  hřbitova, online jen „významné osobnosti“.

## Pražské policejní přihlášky 1850–1914 (Národní archiv) – `tools/policie_prihlasky.py`

- Karty pražských rodin: hlava rodiny, manželka s rokem a místem narození, děti s roky, adresy, někdy místo sňatku.
  Výborné, když rodina žila v Praze a nevíš farnost (pražské matriky nemají rejstříky).
- `python3 -I tools/policie_prihlasky.py Kolar [Jan] [1850] [1870]` – příjmení bez diakritiky (začátek jména), jméno a roky
  narození volitelně. Bez prohlížeče vrátí jen prvních 20 výsledků, proto hledej co nejúžeji.
  Kartu stáhni `policie_prihlasky.py karta <pořadí> pracovni/karta.jpg Kolar [Jan] [1850] [1870]` (stejné hledání; jde i pořadí
  nad 20) – vypíše citaci a trvalý odkaz (`index.php?action=link&ref=czarch:CZ-100000010:874&karton=K&folium=F`).
- **Nepokrývá Smíchov, Vinohrady, Žižkov, Karlín a další předměstí před 1922** (byla to samostatná města) – tak to bylo zjištěno při
  hledání; Národní archiv na své stránce uvádí, že policejní rajon od 1853 zahrnoval i Karlín, Libeň, Smíchov a další, takže u předměstí
  nehledej jistotu v žádném směru a zkus obě cesty. Náboženství karty neuvádějí.

## Židovské matriky a familiantské knihy (zayt.org) – `tools/zayt.py`, bez prohlížeče

Soukromý web s kopiemi knih z Národního archivu. Kdyby odmítal, čti knihu u Národního archivu.

- `zayt.py hledej "Nový Bydžov"` → kniha, název, sídlo, počet snímků, odkaz do archivu. (i) = s rejstříkem. Místo je sídlo
  náboženské obce nebo fary – když obec nenajdeš, zkus větší sousední nebo jen začátek slova (názvy bývají skloňované).
- **Tři sbírky, projdi všechny:** `matriky` (židovské 1784–1949, s mezerami), `kontrolni` (opisy vedené katolickými faráři,
  hlavně do 1849, někdy jediné zápisy; hledej i farní obec), `familianti` (1811–1848, **jen Čechy**: rodiče, manželka,
  synové a předchozí držitel povolení k sňatku, často o generaci dvě dál než matriky).
- **Familiantská kniha:** jedna rodina = zpravidla jeden snímek. Jména přehlédni `zayt.py prehled <kniha> 18-32
  pracovni/jmena.jpg` (nejvýš 20 snímků), snímek stáhni `zayt.py snimek <kniha> <snímek> 0 pracovni/x.jpg`.
- Cituj fond, inventární číslo a folio Národního archivu (`zayt.py info <kniha>`). Folio není číslo snímku (`folio.py`).
- Stejné jméno nestačí, v okolí ho mívá víc rodin: ověř obec, dům, otce a manželku.

## Matricula (Rakousko, Německo, Polsko, Itálie, Srbsko, Slovinsko; data.matricula-online.eu) – `tools/matricula.py`, `tools/matricula_*.sh`

- **`matricula.py` (bez prohlížeče, ověřeno)** najde farnost, knihu a číslo snímku: `oblasti [cesta]` (země a diecéze), `fary oesterreich/wien [slovo]`,
  `knihy oesterreich/wien/01-am-hof` (druh, roky, úložiště), `snimky oesterreich/wien/01-am-hof/01-01` (popisky snímků včetně rejstříků „Index“).
  Matricula nehledá podle obce ani jména – znáš-li farnost (z úmrtí, sňatku, od rodiny), ušetří to hodně času. **Obrázky ale chrání token počítaný
  JavaScriptem prohlížeče; nástroj ho nenapodobuje.** Snímek stáhne `node tools/matricula_snimek.js <cesta-knihy> <snímek> pracovni/x.jpg`: otevře knihu v pravém prohlížeči
  (Playwright: jednou `npm install playwright && npx playwright install chromium`), počká, až si stránka sama načte obrázek, a uloží ho (ověřeno na vídeňské knize, ~1,3 MB na snímek).
  Hlídá, aby číslo snímku nepřesáhlo počet snímků knihy (prohlížeč jinak tiše dá poslední snímek). Stahuj jen to, co čteš. Bez Playwrightu: Claude in Chrome nebo ruční uložení.
- **Vídeň:** 567 farností pod `oesterreich/wien/<obvod>-<farnost>` (např. `01-am-hof`). Podle přednášky FamilySearch (2023) jsou oddací a úmrtní knihy
  online do 1938 a křty do 1922, mladší se postupně otevírají – ověř na portálu. Židovské matriky Vídně: Israelitische Kultusgemeinde a mikrofilmy ve
  Wiener Stadt- und Landesarchiv (WStLA). Bydliště před 1976: dotaz WStLA (online formulář). Hřbitovní databáze **friedhoefewien.at → Verstorbenensuche**
  (nástroj nevznikl: widget volá bránu api.wstw.at přes zabezpečenou proxy portálu a samotná brána vyžaduje přihlášení, takže bez obcházení autentizace to nejde; hledej v prohlížeči). Vídeňští Češi: rodina se často „ztratí“ ve Vídni – hledej křest dětí a sňatek ve farnosti bydliště.
- **Srbsko (Matricula):** část Banátu a Vojvodiny (např. `serbien/subotica`) – ověř, jestli je tam hledaná fara. **Polsko** (Slezsko, Opolsko) viz Geneteka níže.
- Bez přihlášení. Seznam knih: `…/de/oesterreich/<diecéze>/<farnost>/?page=N`; snímek knihy `…/<id>/?pg=<snímek>`
  (zároveň trvalý odkaz).
- URL obrázku obsahuje `csrf` a `ctrl` počítané JavaScriptem → je potřeba prohlížeč (Playwright / Claude in Chrome):
  otevři knihu, klikni na stránku (`.docview-pagelink`), URL obrázku vezmi z `performance.getEntriesByType('resource')`
  a stáhni `bash tools/matricula_dl.sh "<url>" pracovni/x.jpg`. Víc stránek: soubor řádků „<snímek> <url>“ → `matricula_batch.sh`.
- Rejstřík najdeš bez prohlížeče: HTML stránky knihy má seznam `labels` s popisky snímků („04-Index Taufe_0001“).
- Vojenské matriky (např. Štýrský Hradec) tam nejsou – jsou v Kriegsarchivu ve Vídni (offline).

## Slovensko, Maďarsko, Rumunsko (Banát, Sedmihradsko) – nevyzkoušeno, jen návod

Stav ověřený v říjnu 2026 ze zkušebního prostředí skillu: slovenské (archives.gov.sk), maďarské (adatbazisokonline.hu, Hungaricana, Arcanum) a rumunské
(arhivelenationale.ro) archivní servery byly **nedostupné nebo za Cloudflare (HTTP 403)**, proto nástroje nevznikly. Postup pro uživatele (přes jeho prohlížeč):

- **FamilySearch** (přihlášení zdarma; viz oddíl níže) je pro tyto země hlavní cesta: katalog podle místa → „Church Books / Anyakönyvek / Cirkevná matrika“.
  Slovensko: církevní matriky zhruba 1590–1895 (snímky online), jména často maďarsky/latinsky; **Maďarsko**: církevní matriky (rodné, oddací, úmrtní)
  do 1895, občanské matriky od 1895; **Rumunský Banát a Sedmihradsko**: farní matriky Banátu byly mikrofilmovány 1939–40 (rozsah zhruba 1760–1850), latinsky a německy.
- **Hranice a jména:** do 1918 byly Slovensko, Banát i Sedmihradsko v Uhrách – obce mají **maďarské názvy** (a německé, rumunské); hledej v matrikách pod tím, co platilo v době zápisu.
  Jména: Ferenc = František, József = Josef, János = Jan; příjmení Magyar je „Maďar“ (Madar).
- **Státní archivy** (Slovenský národný archív a štátne archívy; Magyar Nemzeti Levéltár; Arhivele Naționale – např. pobočka Timiș má občanské matriky
  1717–1951): většina knih není online, žádost o výpis podle obce a roku. Mladší matriky (do 100/75/30 let) jen na matričním úřadě.
- **Čeští reemigranti z Rumunska (Banát):** české obce v Banátu (Svatá Helena, Gerník, Eibentál, Bígr, Rovensko aj.) a jejich obyvatelé se po 1945 vraceli do
  Československa (zejména 1946–1950) a usazovali v pohraničí. K původu rodiny zapiš: obec v Banátu, vyznání, jméno rodiny v Banátu (často německy/česky pomaďarštěné). Cesta:
  rozhovor s rodinou → FamilySearch (farní matriky obce) → spisy o osídlení/reemigraci (viz „Po válce přistěhovaní“ výše).
- **Maďarsky/slovensky psané zápisy**: čti pomalu, tabulky mají rubriky (rodiče, kmotři, vyznání); Claude umí maďarštinu a slovenštinu, latinu a němčinu, ale u písma buď opatrný (označ nejistá místa „(?)“).

## Polsko – Szukaj w Archiwach a Geneteka

- **Szukaj w Archiwach** (szukajwarchiwach.gov.pl, polské státní archivy se skeny matrik): portál je chráněný systémem Imperva Incapsula (JavaScriptová kontrola
  prohlížeče), prostým HTTP nic nevrátí. Nástroj proto nevznikl; ochranu neobcházíme. Hledej v prohlížeči uživatele (jmenný index u části souborů, „Wyszukiwanie zaawansowane“).

## Polsko – Geneteka (geneteka.genealodzy.pl)

- Zdarma dobrovolnické indexy křtů, sňatků a úmrtí po farnostech; hledej ve webovém rozhraní (vojvodství → farnost →
  příjmení). Index je vodítko – skeny často online nejsou (farní nebo diecézní archiv), pak zápis žádej tam.
- **Farní příslušnost se měnila**: obec mohla patřit k sousední faře (Lipowa → Radziechowy do 1896) – hledej i tam.
- Nestahuj hromadně: PTG uvádí „linkujemy, nie pobieramy danych“ (odkazujeme, nestahujeme) a po desítkách rychlých dotazů
  server vrací nefiltrovaná data. Dotazy dávkuj, s pauzami, a výsledky si ověř.
- Jednotlivý dotaz jde i bez prohlížeče: `https://geneteka.genealodzy.pl/api/getAct.php?draw=1&start=0&length=10&bdm=B&rid=B&w=12sl&search_lastname=<příjmení>&search_name=&search_lastname2=&search_name2=&from_date=1850&to_date=1900&exac=1`
  (`bdm`/`rid` B křty, S sňatky, D úmrtí; `w` vojvodství, např. 12sl slezské, 08op opolské) → JSON. Past: `recordsTotal` > 0
  a prázdné `data` – zkus jen jedno příjmení bez křestního jména a užší roky. Stránkování opakuje řádky.
- Prázdná `data` při `recordsTotal` > 0 se stává i u malých výsledků (1–5): pomůže pauza 15–20 s a **širší rozsah let**
  (1852–1854 místo 1853). Příjmení s diakritikou (Cieślar) API často nevrátí – hledej přes příjmení druhého snoubence bez
  diakritiky. Index Istebné (slezské vojvodství) má u sňatků čísla domů, věk a často datum narození, užitečné pro Těšínsko.
  Poznámky „Uwagi“ (čísla domů, věk, datum) jsou ve webovém rozhraní v atributu `title` řádku; index uvádí i rodiče
  snoubenců, takže sourozence poznáš podle shodných rodičů a domu.
- Skeny některých polských far jsou i na Matricule (výše) nebo FamilySearch (níže).

## FamilySearch (přes uživatelův přihlášený prohlížeč)

- Přihlášení je potřeba i na hledání v indexech. Slovensko je zindexované hodně (hlavně křty), české matriky jen zčásti:
  podle zkušenosti uživatelů má sbírka „Czech Republic, Church Books, 1552–1981“ (1804263) snímky i neúplný jmenný rejstřík
  z oblastí archivů Litoměřice, Zámrsk, Opava a Třeboň. Knihy se dají i listovat: vyznání → okres → fara → kniha.
  Některá fara stojí v seznamu okresů samostatně a má tam jiné svazky než pod okresem – než napíšeš „není“, projdi ho celý.
- **Náhrada, když archiv neodpovídá:** signatury jsou jiné, knihu poznáš podle druhu zápisů a let. U knih z ARONu (SOA Zámrsk)
  sedělo i číslo snímku, u Opavy ne – ověř ho na známém zápisu. Jedna kniha bývá ve dvou svazcích se stejnými lety v názvu:
  zkontroluj počet snímků a první a poslední stranu.
- **Podmínky** (verze 1. 9. 2023): prohlížet a stahovat pro osobní nekomerční potřebu se smí, hromadné stahování
  a vytěžování obsahu bez písemného svolení ne. Čti jen to, co potřebuješ, po jedné stránce.
- **Bez Playwright MCP vlastní prohlížeč:** `python3 tools/prohlizec.py start`, `otevri https://www.familysearch.org/`,
  uživatel se v tom okně přihlásí sám (přihlášení zůstane v profilu projektu). Pak `otevri <adresa katalogu, hledání
  nebo snímku>`, `text`, `pis`, `klik`, `snimek pracovni/x.png`; jeden snímek uloží `klik "<tlačítko stažení>"
  --stahni pracovni/x.jpg`. Pauzy 10 s a stop při 403/429 hlídá nástroj. Níže popsané volání z kontextu stránky tudy nejde.
  Prohlížeč filmu: mřížka náhledů je kreslená a klik na náhled nefunguje, první snímek otevře uživatel. Na další skoč číslem:
  `pis 'input >> nth=0' '17'` a `klavesa Enter` (nebo klik mimo pole), stáhni tlačítkem
  `klik 'role=button[name=/stáhnout|download/i] >> nth=0' --stahni …`. Změna `?i=` v adrese `ark:` snímek nezmění.
- Jen když ho má uživatel otevřený a sám nabídne. Z kontextu stránky lze volat JSON API
  `https://www.familysearch.org/service/search/hr/v2/personas?q.surname=…&q.givenName=…&q.fatherGivenName=…&count=20`
  (`fetch(…, {credentials:'include'})`); výsledky v `entries[].content.gedcomx`. Rozsah let: `q.birthLikeDate.from=…&q.birthLikeDate.to=…`
  (stejně `marriageLikeDate`, `deathLikeDate`), přesná shoda přípona `.exact=on`; `q.isPrincipal=true` vynechá nevěsty.
- Užitečné na indexy matrik a hroby (BillionGraves, Find a Grave). Výsledek je vodítko – ověř v matrice.
- Neměň uživateli otevřené karty (po hledání vrať původní adresu). Stránky za Cloudflare neobcházej – ať je uživatel
  otevře sám a pošle snímek obrazovky.
- Snímky filmu (DGS): seznam přes `POST /search/filmdatainfo/image-data` s `{"type":"film-data","args":{"dgsNum":"00…","state":{"i":"0"},"locale":"cs"}}`
  (`images[]` = ARK). Snímek: `https://www.familysearch.org/service/records/storage/deepzoomcloud/dz/v1/<ARK 3:1:…>/$dist`
  (plné rozlišení), malé náhledy `…/image_files/8/0_0.jpg`. **Po ~1000 rychlých požadavcích přijde HTTP 429** a blokace
  na desítky minut – stahuj jen konkrétní snímky po jednom, aspoň 10 s po sobě; hromadné procházení knih nedělej.
- **Slovensko** (sbírka „Slovakia Church and Synagogue Books 1592–1935“; bez účtu FamilySearch to nejde):
  1. **Fara:** katalog `https://www.familysearch.org/search/catalog/results?q.keywords=Farský úrad <obec>` (také
     „Grécko-katolícka …“, „Evanjelická …“). Najde i fary celého okolí – v závorce za farou je obec, pod kterou je
     katalog vede. Hledání podle místa (`q.place`) a maďarské názvy obcí často nenajdou nic nebo stejnojmennou obec v ČR.
  2. **Natočené roky:** v záznamu fary přečti tabulku filmů (`browser_evaluate`, jen text, bez odkazů):
     `[...document.querySelectorAll('tr')].map(r => [...r.cells].map(c => c.innerText.trim()).join(' | '))`
     → Poznámka (druhy a roky) | Film | **DGS**. Název záznamu přeceňuje: „Cirkevná matrika, 1762–1927“ má křty,
     sňatky i úmrtí jen do **1895** (do 1927 jen biřmování). Po ~1895 vedl stát civilní matriky – mladší zápisy jsou
     ve státním archivu nebo na matričním úřadě (na Slovensku státní matriky 100 let od posledního zápisu; církevní knihy v archivu po 90 letech od zápisu), ne online.
  3. **Index je neúplný** (hlavně křty) a jména zkomolená, u dvou křestních jmen bývá jen jedno; `q.anyPlace`
     výsledky nefiltruje, jen řadí. Hledej přes rodiče a bez křestního jména, jinak listuj snímky filmu (DGS výše;
     nejdřív rejstřík „Zoznam krstov A–Z“, bývá na začátku knihy).
  4. **1900–1940:** doklady od rodiny (rodné listy dětí uvádějí i prarodiče), náhrobky a evidence hrobů (Košice:
     gisplan.kosice.sk; cintoriny.sk jen část obcí). Rusíni vedení po 1950 jako pravoslavní mají starší zápisy
     v řeckokatolických knihách.
- **Filiální obec katalog nevede** („Farský úrad <obec>“ nic nenajde): hledej v rejstříku osob vzácné příjmení rodu
  (`q.surname=…&q.anyPlace=Slovakia`), z výsledku vyčti faru a pak přes drobečkovou navigaci prohlížeče snímků otevři seznam
  knih fary. „Event Place“ v indexu je fara, ne obec bydliště. Seznam knih je i u far, které katalog vypisuje neúplně.
- **Neúplnost a past 403:** sňatky a úmrtí ve slovenských knihách často nejsou v indexu – listuj. Některé filmy téže fary
  jsou „Image Restricted“ (403, „unavailable for online viewing“), starší film přitom může být volný: 403 u jednoho filmu
  není blokace. Filmy se střídají s duplikáty „Correction“ (každý druhý snímek je tentýž), při listování je přeskakuj.
  Index u Moravy je slabý, katalog má ale sčítání 1857–1921, pozemkové knihy a stabilní katastr (originály ZA Opava).
- **Snímek do projektu (Playwright):** nástroje dostanou od FamilySearch 403, snímek vydá jen přihlášený prohlížeč.
  Uživatel se jednou přihlásí v okně Playwrightu (přihlášení zůstane). ARK snímku je v adrese prohlížeče
  (`/ark:/61903/3:1:…`) i ve výsledcích hledání. Nejdřív `python3 -I tools/cache.py najdi <adresa nebo ark>
  --nahled pracovni/nahled.jpg` – je-li snímek už uložený, prohlížeč nepotřebuješ. Jinak `browser_evaluate`
  s `filename: "pracovni/fs.json"`:

  ```js
  async () => {
    const ark = '3:1:XXXX-XXXX-XXX';
    const adresa = `https://www.familysearch.org/service/records/storage/deepzoomcloud/dz/v1/${ark}/$dist`;
    const r = await fetch(adresa, {credentials: 'include'});
    if (!r.ok) return `HTTP ${r.status} – snímek nejde stáhnout (přihlášení? omezený snímek?)`;
    const b = await r.blob(), bm = await createImageBitmap(b);
    const data = await new Promise(ok => { const f = new FileReader(); f.onload = () => ok(f.result); f.readAsDataURL(b); });
    return JSON.stringify({w: bm.width, h: bm.height, adresa, data});
  }
  ```

  a `python3 -I tools/cache.py uloz pracovni/fs.json pracovni/fs_<ark>.jpg --nahled pracovni/nahled.jpg` (snímek
  v plném rozlišení do mezipaměti i do `pracovni/`, json smaže). Dál `vyrez.py` jako u jiných archivů.
- **Bez Playwrightu (Claude in Chrome neumí ukládat do souboru):** ať uživatel snímek stáhne tlačítkem Download
  (nebo ho se souhlasem stáhneš ty) – soubor přijde do `~/Downloads` jako `<id snímku>.jpg`, chvíli může mít
  příponu `.tmp`. Přesuň **jen soubor s očekávaným názvem**, nikdy „nejnovější soubor ve Stažených“ (je tam i cizí).
  Žádné vlastní přijímače na localhostu ani jiné obcházení ochran prohlížeče.
- **Vestavěný prohlížeč aplikace Claude** (desktop, i z cloudového vlákna propojeného s počítačem): FamilySearch
  v něm funguje, když se uživatel v panelu jednou přihlásí (přihlášení vydrží dny). Vyzkoušeno 11/2026:
  - **Vypršené přihlášení** se nehlásí chybou: `$dist` vrací 403, `personas` s filtrem sbírky 401 a bez filtru 200,
    ale jen sčítání USA 1950. Před větším hledáním ověř, že na stránce není „SIGN IN“, a případně požádej uživatele.
  - `personas` jde volat obyčejným `fetch` ze stránky FS (cookie stačí). Hlavičku s tokenem z cookie si nevyráběj –
    bezpečnostní kontrola nástrojů to správně zablokuje; výsledky pak čti z tabulky stránky hledání.
  - **Když snímek nejde načíst (401, 403), neobcházej to:** ať ho uživatel stáhne tlačítkem Download, nebo ho přečti
    z obrazovky a výřez doplň později.
  - **Jeden snímek obrazovky na stránku matriky:** do plátna slož vedle sebe jen sloupce datum + jméno + rodiče
    z horní a dolní půlky stránky. Snímek obrazovky skrytého panelu bývá napoprvé starý nebo nedokreslený – po změně
    obsahu počkej 1–2 s a udělej dva (první zahoď). Při velkém plátně (přes 4000 px) to brzdí, zmenši ho na ~1600 px.
  - Přehled knihy bez prohlížeče FS: dlaždice `…/deepzoomcloud/dz/v1/<ark>/image_files/<úroveň>/<x>_<y>.jpg`
    (256 px; úroveň 8 ≈ náhled, 10 ≈ celá dvojstrana, 11–12 ke čtení) vložené jako `<img>`. Hlavičky mnoha snímků
    vedle sebe rychle najdou rok nebo čp. Film předtím jednou otevři v prohlížeči FS. Tempo jako výše (429).
- **Index:** příjmení bývají silně zkomolená (Novák/Nowak/Nowacsek, Kolář → Kolá). Sourozence hledej přes
  rodiče (`q.motherSurname`, `q.fatherGivenName`) bez příjmení dítěte, nebo se zástupným znakem
  (`q.givenName=Franciscus&q.surname=Nov*`) s rozsahem let a bez místa. Rodiče ve výsledku hned ukážou, zda jde o naši rodinu.
- **Katalog přeceňuje i plete:** rozsah let v názvu nemusí na filmu být (sňatky „1742–1912“ na filmu až od 1826),
  na konci filmu bývají jiné fary a stejnojmenné obce se pletou („<Obec>, census“ byla stejnojmenná obec v jiném okrese). Před hledáním
  projdi film po desítkách snímků (karty „ITEM“) a zkontroluj úvodní list (okres). Knihy po ~1910 hlásí „Snímek
  s omezeným přístupem“ – online nejsou. Slovenské filmy mívají vzadu knihu biřmovaných s věkem a rodiči.
- **Sčítání lidu Moravy a Slezska** (ZA Opava; katalog „<Obec>, census, 1857–1946“, sbírka Czech Republic Census)
  jsou na FamilySearch po obcích 1857, 1869, 1880, 1890, 1900, 1910, 1921 – neindexované, ale volně ke čtení.
  Po konci veřejných matrik (asi 1910) jsou nejlepší cestou k **sourozencům, číslu domu a povolání**: kdo v domě
  bydlel, kdo byl na výměnku, u koho žily děti, když rodiče odešli. Na dům připadají 2–4 snímky; číslo domu je
  na obálce domu (1910, i se jménem majitele) nebo vpravo nahoře na seznamu osob. Nejdřív si udělej mapu
  „snímek → čp.“ z výřezů záhlaví, pak čti jen domy, které potřebuješ. Data narození se od matrik liší o dny.

## Slovakiana – sčítání 1930 na Slovensku (slovakiana.sk), jen v prohlížeči

Hárek = jedna domácnost: jména, vztahy, data a místa narození, datum sňatku, rok přistěhování, domovská obec, povolání. Most
mezi matrikami (online do ~1895) a pamětí rodiny. Hárky 1939 a 1940 jsou začerněné, nezačerněné vydá SNA na žádost.
Archiv stahování snímků skriptem nechce (robots.txt), čti v prohlížeči a mezi kroky čekej aspoň 10 s. Ověřeno 12/2026.

1. `https://slovakiana.sk/scitacie-harky` → cookies odmítni → hledej obec slovensky. Hledání je fulltextové (najde i ulice),
   u výsledku zkontroluj obec a okres. Číslo domu je v poli ulice za lomítkem (`-, -/68` = dům 68).
2. Otevři **„Prehľad sčítacieho obvodu“** (hnědý náhled) – seznam domů a majitelů. Podle něj jdi rovnou na hárek domu.
3. Na stránce hárku zvětši snímek tlačítkem **+** (dvakrát) a posouvej tažením, pak snímek obrazovky → `vyrez.py`.
4. Odkaz `https://slovakiana.sk/scitacie-harky/<cair-id>`, zdroj „Sčítanie ľudu 1930, Slovenský národný archív, škatuľa X,
   hárok Y“ (údaje jsou na stránce hárku).

## Databáze obětí nacistického pronásledování (holocaust.cz) – `tools/obeti.py`

- Terezínská iniciativa: Židé deportovaní z českých zemí, vězni terezínského ghetta, Romové a Sintové z tábora v Letech u Písku. `obeti.py hledat --prijmeni Neumannová --jmeno Anna
  [--bydliste Ostrava] [--misto-narozeni …] [--rok 1906]` → jméno, datum narození, transporty (Terezín → Osvětim…), osud, odkaz; `obeti.py detail <odkaz nebo číslo-jméno>` → poslední bydliště
  před deportací, adresa v protektorátu, transporty, související dokumenty. Příjmení hledej **v ženském tvaru** a nejdřív samotné.
- Portál při vstupu žádá o „Podmínky vstupu do databáze“ (citlivé údaje, osobní odpovědnost uživatele). Nástroj proto bez souhlasu nic nestahuje (kód 4) a **souhlas musí potvrdit uživatel sám**:
  `obeti.py souhlas` v samostatném terminálu (jednou za 30 dní, přes `!` to nejde); Claude ho nikdy nepotvrzuje za uživatele. robots.txt hledání nezakazuje.
- Údaje jsou citlivé – na web jen se souhlasem rodiny (`soukromi.md`). Je to vodítko k osudu a k původu rodiny (poslední bydliště), ne náhrada matriky.

## Hroby a hřbitovy

- Kde jsou předci pohřbeni, víš z rozhovoru s rodinou (Fáze 1). Fotky náhrobků (jména, data, rodná příjmení) jsou
  cenný pramen hlavně pro 20. století, kde matriky ještě nejsou přístupné.
- Evidence hrobových míst: správa hřbitova (kdo je v hrobě uložen, kdo platí nájem – často žijící potomek);
  řada měst má online vyhledávání hrobů. Mezinárodně BillionGraves a Find a Grave.
- **cintoriny.sk** (Slovensko a několik českých hřbitovů) – `tools/cintoriny.py`, bez prohlížeče. Na Slovensku po roce 1900
  často jediný pramen online: kdo leží spolu a data narození.
  - `hledat --prijmeni Izso [--jmeno J] [--rodne R] [--obec Lučenec] [--narozeni-od 1900 --narozeni-do 1910]` – hledá od začátku
    slova bez diakritiky (Kováč i Kovács); ženy hledej i podle rodného příjmení.
  - `hrob 68:68002334 [--foto pracovni/hrob.jpg]` – všichni uložení v hrobě; odkaz na kartu dej do `zdroje`.
  - **Datum 1. 1. bývá zástupné** (správa znala jen rok). Data ber jako `mh` a ověř v matrice.

## Noviny a ročenky – `tools/anno.py`, `tools/anno_snap.py`, `tools/kramerius.py`

**Kdy se vyplatí:** státní a vrchnostenští úředníci, soudci, učitelé, faráři, důstojníci, vojenští lékaři, notáři,
poštmistři, starostové, podnikatelé – noviny otiskovaly jmenování, přeložení, vyznamenání, penze, konkurzy, oznámení
sňatků a parte (zhruba od 1860). Z toho plyne, **kde člověk kdy žil** → kde hledat křty dětí, sňatek, úmrtí.
A když osoba „chybí“ v očekávaných matrikách (stěhovala se se službou). **Spíš ne:** sedláci a řemeslníci na vsi.

- ANNO (rakouské noviny 1700–1950, i Prager Zeitung, Wiener Zeitung): `python3 -I tools/anno.py '"Johann Nowak"' 1860 1915 [stran] [--snip]`
  – jména **německy** („Johann Nowak“, „Wenzel Dworschak“). Výřez místa: `tools/anno_snap.py <docId> "<dotaz>" pracovni/x.jpg`.
  ALEX a annoshow jsou za Cloudflare – neobcházet. Ze zkušebního cloudového prostředí ANNO spojení resetuje (nástroj je v pořádku, jde o síť).
- Kramerius NK ČR (české noviny, ročenky, adresáře): `python3 -I tools/kramerius.py 'text_ocr:"Jan Novák" AND datum_begin:[1900 TO 1910]'`.
  Hledá jen veřejná díla: text neveřejných stran (autorská ochrana, zhruba díla po roce 1925) server nevydá, vrátí 403
  a brzda by pak zastavila celý Kramerius na hodiny. `--vse` ukáže i neveřejná, jen jako seznam – uživatel je otevře
  v ndk.cz se čtenářským účtem nebo v knihovně. Text (`streams/TEXT_OCR`) stahuj jen u výsledků s `public`.
- **Krajské Krameriusy** mívají víc volně přístupných regionálních titulů (krajské noviny, výroční zprávy škol)
  a méně blokují než NK ČR – např. JVK České Budějovice (kramerius.cbvk.cz), SVK Plzeň (kramerius.svkpk.cz), MZK Brno.
  API v7 bez přihlášení (přes `slusne.py curl`): hledání
  `https://<server>/search/api/client/v7.0/search?q=text_ocr:"…"&fq=model:page`, text stránky
  `…/api/client/v7.0/items/uuid:<pid>/ocr/text`, obrázek stránky `…/items/uuid:<pid>/image`, odkaz pro lidi
  `https://<server>/uuid/<uuid>`. Fulltext neskloňuje – hledej i tvary v pádech („v Horní Lhotě“, „z Horní Lhoty“).
  Tempo nejvýš 1 dotaz za 10 s a asi 10 za hodinu (po ~15 dotazech za 20 minut přišlo 403 na hodinu). 403 u titulu
  s licencí DNNT není blokace, jen nepřístupný dokument.
- Vojenské schematismy: fulltext na archive.org (např. `militrschematis13kriegoog` = 1850).
- **Vojáci 1. světové války – seznamy ztrát** (ANNO, plný text): `python3 -I tools/anno.py '"Příjmení Jméno"' 1914 1919 3 --snip --ztraty`
  (jen `vll` Verlustliste, `vlv` abecední rejstřík s číslem seznamu, `nvv` Nachrichten über Verwundete; jiné listy
  `ANNO_TITLE=ptb,wrz`). Záznam: hodnost, pluk, setnina, **domovská obec, ročník**, raněn/zajat/padl – např.
  „Hromadko Wenzel, Inft., IR. Nr. 98, 4. Marschkomp., Rokosnitz, 1881, Schuß …“. Pořadí je „Příjmení Jméno“, německy
  (Wenzel, Johann) a zkus i bez háčků; shodu potvrď obcí a ročníkem. Běžná příjmení mají tisíce výskytů – hledej
  vzácným příjmením nebo domovskou obcí v německém tvaru. Krajské noviny otiskovaly seznamy padlých okresu.
  Padlí na frontě v domovské matrice zemřelých často nejsou. Kartotéka padlých VÚA je jen v Digitální badatelně MO
  po registraci (stará databáze VÚA už neexistuje).
- **Rizika:** jména se opakují a fulltext šumí („Winter“ = i zima, „Novák“ = nový obyvatel). Ztotožni jen při shodě víc údajů (bydliště,
  funkce navazující na matriku, časová posloupnost). Zdroj je „J“ (jiný pramen) – vodítko a příběh, ne náhrada matriky.
- Výstřižky jsou skvělé na web: ulož do `dokumenty/noviny/`, přes `vyrez.py` a do `dokumenty.json`.
- Pořadí: nejdřív matriky; noviny, když chybí stopa kvůli stěhování, nebo když jde o úředníka/vojáka a chceme příběh.

## Ostatní portály – obecný postup

Nástroje pro ně hotové nejsou. Postupuj takto a výsledek zapiš do `STAV.md`, ať to příště víš:

1. Otevři portál v prohlížeči (Claude in Chrome / Playwright, pokud jsou k dispozici; jinak požádej uživatele).
   Najdi fond „Sbírka matrik“ / „Matriky“ a svazek podle obce a let.
2. **Snímek:** většina prohlížečů má tlačítko ke stažení obrázku – ulož do `pracovni/`. Když ne, podívej se v síťovém
   provozu, odkud se načítají dlaždice/obrázky (IIIF, DeepZoom, Zoomify), a stáhni celý obrázek touto cestou – jednotlivě,
   jen snímky, které čteš, a jen když to archiv nezakazuje (`<portál>/robots.txt`, podmínky užití). Krajní možnost: požádej uživatele, ať snímek uloží a dá do `pracovni/`.
3. **Trvalý odkaz** na snímek (tlačítko „trvalý odkaz“/permalink, jinak URL svazku + číslo snímku; u AHMP viz odstavec „Odkazy AHMP“ výše) dej do `odkaz` v zápisu.
4. Svazek zapiš přes nástroj: objekt `{"archiv": "SOA Třeboň", "portal": "digi.ceskearchivy.cz",
   "svazek": "N Volary 1784–1820, sign. …", "popis": "obce…", "url": "<odkaz na svazek>"}` napiš do `pracovni/svazek.json`
   a spusť `python3 -I tools/zapis.py svazky <klíč> pracovni/svazek.json` (ručně ani skriptem `svazky.json` neupravuj).
5. Dál stejně jako u ARON: `vyrez.py`, `ramecek.py`, přepis, osoby, deník.
6. Když se postup osvědčí, napiš pro portál vlastní malý nástroj podle `portafontium.py` (bez prohlížeče, jen když to archiv nezakazuje)
   a postup zapiš do `STAV.md`. Poznatek zapiš i do `data/poznamky_pro_skill.md` (pro správce skillu).

## Starší prameny (17.–18. století)

- **Soupis poddaných podle víry 1651** – celé rodiny s věkem, po krajích; edice Národního archivu jako PDF
  (na.gov.cz → Výzkum, publikace → Publikace → E-knihy; na stránce publikace odkaz na PDF – Boleslavsko, Berounsko,
  Loketsko, Plzeňsko, Kouřimsko, Rakovnicko, Čáslavsko, Chrudimsko, Hradecko-Bydžovsko, Bechyňsko…). Svazky jsou
  **volně ke stažení zdarma**, nic se nekupuje ani nepůjčuje – ať je uživatel stáhne (stovky stran, jednotky MB)
  do `dokumenty/soupis1651/`. Postup:
  1. **Nejdřív úvod svazku**: soupis se nezachoval celý. V úvodu edice je seznam panství (a statků), jejichž soupis
     se dochoval (za Boleslavsko jen 11 panství a 27 statků, asi 41 % panství). Najdi panství, kam ves v roce 1651
     patřila (vrchnost uvádějí starší zápisy v matrikách nebo popis obce), a podívej se, jestli v seznamu je. Když není, soupis pro ves nemáš – zapiš to do
     deníku a dál nehledej. Úvod říká i to, jestli se u panství zapsali všichni poddaní, nebo jen část (v některých
     krajích jen nekatolíci) – pak chybějící rodina nic nedokazuje. Soupis je řazený **podle panství, ne podle obcí**:
     stejnojmenná ves může patřit k jinému panství, než čekáš – ověř ji podle sousedních vsí v soupisu.
     Ves rychle najdeš přes **rejstřík míst na konci svazku** (má i německá jména obcí a odkazy „viz“).
  2. **Text z PDF**: `pdftotext -layout -f <od> -l <do> svazek.pdf pracovni/soupis.txt` (jen strany panství).
     `pdftotext` u těchto edic **rozbije diakritiku** (ě → ì, ř → ø, š a ž zmizí úplně), takže hledání „Šaršoun“
     nic nenajde. Hledej proto **část jména bez písmen s diakritikou** (u „Šaršoun“ třeba `grep -i "ar.\?oun"`),
     několik pravopisných variant (s/ss/ß, w/v, y/i, ſ čtené jako f), **německé tvary** příjmení (např. Kwaiser,
     Qweiser) a název vsi. Edice navíc přepisuje dobový pravopis (Šaršoun → „Šaroun“).
  3. **Přečti stránku jako obrázek**, ne z textu: `pdftoppm -f <strana> -l <strana> -r 150 -png svazek.pdf
     pracovni/soupis_s<strana>` a výsledný obrázek si prohlédni. Z obrázku dělej i výřez pro web
     (`vyrez.py`) – text z `pdftotext` jako přepis nepoužívej.
  4. **Zápis do dat:** svazek do `svazky.json` (archiv „Národní archiv – edice Soupisu poddaných 1651“, kraj, rok
     vydání, `url` na PDF), zápis s klíčem např. `soupis1651_<ves>_<příjmení>`, `odkaz` = adresa PDF + „s. <strana>“.
     Soupis je přepis v edici, ne originál; údaj z něj je doložený, ale **ztotožnění s předkem z matrik je obvykle jen
     `prob`** (věk je zaokrouhlený, jména se opakují). `doc` jen když sedí ves, jméno, věk i členové domácnosti
     (manželka, děti) s pozdějšími matrikami.
  `pdftotext` a `pdftoppm` jsou z balíku poppler (macOS `brew install poppler`, Linux `poppler-utils`). Chybí-li
  (častěji na Windows), přečti strany přímo z PDF nástrojem pro čtení souborů (Read umí PDF po stranách, nejvýš 20
  najednou) a obrázek strany pro výřez ať uživatel uloží jako snímek obrazovky do `pracovni/`.
  Soubory z na.gov.cz bývají **zamčené** (šifrování s prázdným uživatelským heslem) a textová vrstva **vynechává š a ž**
  („Marù“): příjmení z textu čti jako nejisté (?), jisté je až čtení z obrázku strany. Ves bývá v soupisu **jiného kraje**,
  než napovídá dnešní okres (horské vsi statku Valy leží v soupisu Chrudimska) – hledej podle panství. Nemáš-li nástroj
  na zamčené PDF, nech uživatele strany uložit jako snímky obrazovky.
- **Panství → fond velkostatku v ARONu:** `aron_search.py "<obec>" "Velkostatek"` najde i fondy velkostatků (gruntovní
  a purkrechtní knihy, knihy listin). Malá ves se v popisu často neobjeví (jen sousední obce nebo název statku), proto hledej
  i sousední obec, sídlo panství a dřívější statek. Panství a jeho dřívější příslušnost spolehlivě dá Sommer (Das Königreich
  Böhmen, veřejně v Krameriu; text stránky `…/streams/TEXT_OCR` je UTF-16, obrázek `IMG_FULL`) a Archiv český XXII (výtahy
  z purkrechtních register). Pak `aron_img.py <apu_id> info`: „scans 0“ znamená jen badatelnu.
- **Berní rula 1654** – jen hospodáři s půdou; edice a rejstříky v knihovnách (Kramerius/DNNT).
- **Gruntovní (pozemkové) knihy** – převody domů z otce na syna; online jen část: SOA Plzeň téměř vše (`portafontium.py`, viz výše), SOA Praha část,
  **SOA Třeboň** pozemkové knihy velkostatků (jen v prohlížeči: stránka obce → „Pozemkové knihy“; kniha je vidět jen
  u obce, ke které je přiřazená – hledej i u sídla panství), **ZA Opava** urbáře a pozemkové knihy v Digitální
  badatelně (snímky na stejném serveru jako matriky). Část knih z Třeboně a Opavy je i na FamilySearch („Czech Republic,
  Land Records, 1450–1889“). Ostatní archivy spíš badatelna. Fond „Velkostatek <panství>“.
- **Další písemnosti vrchnosti (fond „Velkostatek <panství>“, do 1850)** – když matrika nestačí (původ přistěhovalce,
  vojáka, chybějící rodiče): soupisy poddaných (po letech, celé domácnosti s věkem), knihy svatebních smluv a kontraktů,
  sirotčí knihy a pozůstalostní spisy (dědici, jejich věk a bydliště), protokoly invalidů a propuštěných vojáků,
  výhostní (propouštěcí) listy, urbáře. Postup: najdi panství z matričního zápisu („poddaný panství X“) → kartu fondu
  v katalogu archivu (ARON / Digitální badatelna) → inventář otevři jako strom. Fond bývá i v **jiném** archivu než
  matriky; „Index ne“ v katalogu neznamená, že kniha nemá místní rejstřík (zkus začátek i konec knihy). Karta bez
  skenů neznamená, že kniha neexistuje → zapiš do `archivni_dotazy.md`. Stopu na vrchnostenský soud dávají i výzvy
  dědicům v novinách (ANNO, Prager Zeitung: „Edikt … Herrschaft X“).
- **Zemské desky** (Národní archiv; Morava MZA Brno) – evidence **deskových statků**: šlechta, svobodníci, majitelé
  deskových dvorů a některá města. Pro poddané sedláky a chalupníky v nich nic nebude (ti jsou v gruntovních knihách).
  Vyplatí se jen u předka-svobodníka nebo majitele statku; středověké a raně novověké zápisy částečně jako edice
  v Czech Medieval Sources (sources.cms.flu.cas.cz, kategorie „Desky zemské“). Originály jen v badatelně.
- **Mlýny a mlynáři – vodnimlyny.cz** (pozor: `databaze.vodnimlyny.cz` neexistuje, databáze je na
  `www.vodnimlyny.cz/mlyny/objekty/`). Karta mlýna má sekci **Historie** s držiteli mlýna v chronologickém sledu
  (často z gruntovních knih, urbářů, katastrů), prameny a fotky. Vyplatí se, když je předek mlynář nebo se narodil
  „ve mlýně“ / v čp. mlýna: potvrdí rod na mlýně přes generace, dá příběh a obrázky na web. Hledá se podle obce,
  katastru, toku i jména mlynáře (pole jsou dobrovolně vyplněná – „nenalezeno“ nic nedokazuje). Bez prohlížeče:
  GET `/mlyny/objekty/` (cookies), pak POST tamtéž s hlavičkou `X-Requested-With: XMLHttpRequest` a poli
  `_do=filter-form-submit`, `city=<Obec>` (nebo `miller=<Příjmení>`), `send=Filtrovat` → JSON, výsledky v
  `snippets["snippet--items"]` (bez té hlavičky vrátí nefiltrovaný seznam); přesný název obce dá
  `?do=citySuggestions&q=<Obec>`. Stránky „Prameny k poznávání vodních mlýnů“ na témže webu popisují, kde hledat dál
  (soupis mlýnů 1704, vodní knihy, kroniky mlynářských rodů). Otevírej jen konkrétní mlýn předka, databázi neprocházej (web si vyhrazuje práva proti vytěžování), a cizí fotky
  nedávej na web bez svolení. Údaje z karty ber jako odkaz na pramen, ne jako doklad –
  předka ověř v matrice / gruntovní knize.
- **Mapy stabilního katastru (1824–43)** – kde stál dům s číslem popisným: ags.cuzk.gov.cz/archiv (Archiv ČÚZK; stará adresa archivnimapy.cuzk.cz už nefunguje).
  Na **císařských otiscích** chybí u části listů barvy a čísla domů. Lepší jsou **indikační skici**: mají čísla domů
  a u pozemků jméno majitele („N. 13“ = patří k domu čp. 13). Dům bez pozemků mimo ves = domkář bez polí.
  Jméno majitele samotného domu bývá jen v písemném operátu (archiv, ne online). Výřezy map patří na web k rodině.
  - **Postup (jen v prohlížeči, služby jsou za tokenem – ten si stránka bere sama, nevypisuj ho):** na ags.cuzk.gov.cz/archiv
    najdi katastrální území, klikni do mapy na obec → „Indikační skici“ (nebo „Císařské povinné otisky“) → ID rastru
    (např. `HRA235018400`). Skica pak jde otevřít přímo: `https://ags.cuzk.gov.cz/archiv/openmap.html?typ=skicic&idrastru=<ID>`
    (list otisku `typ=cioc`); načítá se asi 20 s. ID rastru dá i tlačítko `#btn_skicic` v okně obce. Osada často nemá
    vlastní katastr (Polom → k. ú. Lhota u Dobrušky) – hledej podle sousední obce.
  - **Ostrý výřez vsi (lepší než snímek obrazovky):** stránka si skicu kreslí voláním `…/archiv_nespojene_skici/ImageServer/exportImage`
    (u otisku obdobná služba) s `bbox` v S-JTSK a `size` v pixelech. V prohlížeči (javascript) vezmi poslední takovou adresu
    z `performance.getEntriesByType('resource')`, přepočítej `bbox` na výřez vsi (bod obrázku px, py → x = x0 + (x1−x0)·px/W,
    y = y1 − (y1−y0)·py/H podle původního `bbox` a `size`), `size` nastav na šířku 2000–4000 px ve stejném poměru stran
    (server pustí nejvýš 15000 × 4100) a obrázek stáhni přes `fetch` ve stránce. Token v adrese nech být a nevypisuj ho.
    Uložení: `URL.createObjectURL(blob)` → odkaz `<a download="skica_obec.jpg">` a klik (prohlížeč ho uloží do stažených
    souborů, Playwright do své výstupní složky), pak přesuň do `dokumenty/`. Kolem 1,4 m na pixel jsou čitelná jména
    držitelů i čísla parcel. Jen výřezy vsí pro rodinu, žádné hromadné stahování listů.
  - **Morava:** odkaz vede do prohlížeče MZA (fond D 9, často dva listy: původní z 30. let a reambulace ze 70. let 19. stol.).
    MZA stahovací skripty zakazuje – jen přiblížit a snímek obrazovky (jako u matrik MZA). Listy Moravy nejsou georeferencované.
  - **Čtení:** v budově je **červeně číslo popisné** a **černě číslo stavební parcely** (pozemkové parcely mají čísla
    červená); záměna přečte celou ves obráceně. Při pochybnosti ověř na pár domech: vrstva pozemkového katastru
    (archiv_spojene_pk) s adresními body RÚIAN ukáže, na které parcele stojí dnešní čp. „N° 35 Příjmení“ u pozemku
    = patří k domu čp. 35.
    Žlutá stavba dřevěná, růžová zděná. Popisky bývají vzhůru nohama (výřez otoč o 180°). U měst bývá intravilán prázdný.
    Na web dej výřez se zakroužkovaným domem (u rodiny mívají staré mapy velký úspěch).
- **Dnešní adresa domu** podle čísla popisného: RÚIAN (ČÚZK, vrstva AdresniMisto). Pozor, staré centrum mívá od 19. století
  stejná čp., ale předměstí a vesnice čísla přečíslovávaly. Hodí se na „procházku po stopách předků“.
  Stavbu podle obce a čísla popisného najde i nahlizenidokn.cuzk.gov.cz (ověření adresy z dokladu); vlastník je za
  CAPTCHou a je to údaj o žijícím člověku – nezjišťuj ho.

## Vězni koncentračních táborů, oběti, nuceně nasazení, vysídlení (2. světová válka a po ní)

**Postup:** nejdřív česká databáze (`vezni.py` – má i rodiště a transporty), pak Arolsen (nejširší), pak tábor, kde člověk zemřel.
Shoda jména není ztotožnění – jména se v táborových dokumentech píší různě (Novák/Nowak/Novak) a datum narození tam bývá chybné; ověř
datum a místo narození na kartě a v rodině. Údaje jsou citlivé – na web jen se souhlasem rodiny (`soukromi.md`).

- **Památník Terezín – databáze politicky a rasově pronásledovaných osob** – `tools/vezni.py`: `hledat --prijmeni Novák --jmeno Josef [--narozeni "15. 3. 1910"]`,
  `detail <odkaz>`. Čeští vězni v Buchenwaldu, Dachau, Flossenbürgu, Mauthausenu, Ravensbrücku, Malé pevnosti, na Pankráci, v ghettu a internačním táboře.
  Detail uvádí bydliště, kdo vězně předal, transporty a čísla, a **kde je originál** (často Národní archiv).
- **Arolsen Archives** – `tools/arolsen.py`: `hledat "Příjmení Jméno 1905"` (spojení „a zároveň“, hláskové varianty; portál dává po 1000 záznamech, další přes `--od 1000`),
  filtry `--misto-narozeni Praha`, `--rodne`, `--cislo <číslo vězně>`, `--narodnost Czech`, `--vyznani Jewish` (národnost a vyznání jen přesným názvem z portálu; při chybě nástroj vypíše nabídku),
  `--podrobne` (otec, matka, vyznání, povolání, místo věznění, poslední bydliště), `karta <id> pracovni/x.jpg`
  stáhne kartotéční kartu nebo dokument (kopii archiv nedovoluje předávat dál: na web dej přepis, citaci a odkaz, ne obrázek). Obsahuje kartotéky Dachau, Mauthausenu, Buchenwaldu, Flossenbürgu, Terezína, **část Osvětimi**, seznamy
  transportů, nuceně nasazené a poválečné **vysídlené osoby (DP)**. Datum narození je v databázi měsíc/den/rok (nástroj převádí). U Osvětimi
  (a dalších) chybějí v databázi zápisy, které se nedochovaly; nenalezení neznamená, že tam člověk nebyl.
  **Vstupní prohlášení:** portál při vstupu žádá o souhlas s podmínkami (citlivé údaje, trestní odpovědnost za porušení zákonů o ochraně údajů). Nástroj proto bez souhlasu nic nestahuje
  (kód 4) a **souhlas musí potvrdit uživatel sám**: `arolsen.py souhlas` v samostatném terminálu (jednou za 30 dní, přes `!` to nejde); Claude ho nikdy nepotvrzuje za uživatele. Podmínky:
  arolsen-archives.org/en/materials/terms-of-use/ (programový přístup k větším souborům nabízí archiv na požádání).
- **Mauthausen – Raum der Namen** – `tools/mauthausen.py hledat "Novak"`: jen zemřelí v Mauthausenu a pobočkách (Gusen, Ebensee, Melk…), často s fotografiemi a životopisem.
- **Židé z českých zemí** – `tools/obeti.py` (holocaust.cz, Terezínská iniciativa): jméno, narození, poslední bydliště před deportací, transporty.
- **Osvětim**: databáze Muzea Auschwitz (victims.auschwitz.org) má na serveru neúplný certifikát, ze skillu proto nejde; ověř ji v prohlížeči.
  Pro české oběti: holocaust.cz, Památník Terezín (rodinný tábor Terezín v Birkenau) a Arolsen.
- **Dachau**: Gedenkstätte Dachau odpovídá na písemné dotazy o vězních (`kz-gedenkstaette-dachau.de` → Forschung und Sammlung → Anfrage zu Häftlingen);
  online kartotéka je v Arolsenu. **Další tábory** (Buchenwald, Flossenbürg, Ravensbrück, Sachsenhausen): Arolsen a stránky pamětníků jednotlivých táborů.
- **Vysídlení a odsun**: Arolsen (DP, nuceně nasazení – vyhledej v `arolsen.py`), Národní archiv (fondy o odsunu a o uprchlících z pohraničí 1938 – v katalogu
  na na.gov.cz), **Lastenausgleichsarchiv Bayreuth** a **Sudetendeutsches Archiv München** (kartotéky odsunutých, vyplácení náhrad – nevyzkoušeno,
  weby ze zkušebního prostředí nedostupné), **Paměť národa** (memoryofnations.eu – vzpomínky pamětníků na osídlování, odsun, tábory; nevyzkoušeno).
- **Popravení, vězni gestapa, odboj**: Národní archiv (fondy Policejní ředitelství, Gestapo, Mimořádný lidový soud), Památník Terezín (Malá pevnost), Ústav pro studium
  totalitních režimů (ustrcr.cz). Katalogy a kartotéky jsou jen částečně online – zapiš dotaz do `archivni_dotazy.md`.

## Mauthausen – Raum der Namen (raumdernamen.mauthausen-memorial.org) – `tools/mauthausen.py`

- `mauthausen.py hledat "Novak" [--stran N]` → jméno | roky | narození | úmrtí | odkaz na stránku osoby (často s fotografiemi a životopisem), po 25 osobách; zužuj křestním jménem
  (rok nezná). Jsou tu jen **zemřelí** v Mauthausenu a pobočkách (Gusen, Ebensee, Melk…), přeživší ne (ty hledej v Arolsenu, viz výše). Jména bývají v místním tvaru (Novak, Nowak).
  Portál nemá robots.txt ani vstupní prohlášení; nástroj jde přes brzdu `slusne.py`. Údaje jsou citlivé – na web jen se souhlasem rodiny (`soukromi.md`).

## Příjmení dnes a DNA

- **Rozšíření příjmení dnes**: kdejsme.cz (počty nositelů po okresech). Rychle ukáže, jestli je příjmení vzácné a kde
  jsou jeho „hnízda“. Při hledání vzdálených příbuzných vyškrtni vlastní rodinu.
- **DNA** (jen když o to uživatel stojí, a jeho rozhodnutí): autosomální test (MyHeritage, Ancestry) najde bratrance
  do ~5. kolene. **Y-DNA** (FamilyTreeDNA, Y-37 až Big Y) se dědí po meči beze změny. Ověří, jestli dvě linie stejného
  příjmení mají společného předka, a u nemanželského dítěte může shoda s jiným příjmením ukázat otce. Kontakt se žijícími
  příbuznými vždy jen přes uživatele.
Všechno, co jde jen v badatelně, zapisuj do `data/archivni_dotazy.md` (archiv, fond, inventární číslo, co hledat).
