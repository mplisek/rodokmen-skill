# Zápisová pravidla a šablony

Jednotná podoba zápisů (stejná věc se zapisuje vždy stejně) a **žádné údaje o procesu v textech, které jdou na web**.

## Co nepatří do dat ani na web

- Kdo práci udělal: „pomocník N3e“, „hlavní agent“, „sonnet“, „Claude“.
- Jak se ověřilo a jak práce probíhala: „ověřeno na snímku“, „čteno na výřezu“, „čtyři oči“, „vlna 3“, čísla úkolů (N12d, U-0412).
- Patří: **zdroj** (kniha, signatura, snímek, strana), **míra jistoty** (`doc` / `prob` / `fam`, „?“ u nejistého čtení) a **fakta**.
- Proces patří jen do front (`data/ukoly_*.md`), deníku (`data/denik.jsonl`) a zpráv commitů – nikdy do `f`, `note`, `shrnuti`, `popis`.

## Šablony

- **Fakt osoby (`f`):** `* D. M. RRRR Místo čp. N; doplněk (kniha, sn., str.)` – stálé pořadí: datum, místo, čp., rodiče/partner,
  zdroj v závorce. Datum vždy `D. M. RRRR`; u neúplného `asi RRRR` nebo `M. RRRR`.
- **Poznámka (`note`):** věcný vztah (otec/matka/manžel), rozpory zdrojů, nejistoty; ne postup bádání.
- **Záznam (`zaznamy.json`):** `nazev` = `<Druh> <jméno>, <místo> čp., <rok> (<kniha>, <strana>)`; `shrnuti` jen obsah zápisu.
- **Záznam deníku (`data/denik.jsonl`):** zapisuje se jen `python3 -I tools/denik.py pridej …` a **vždy má stejnou formu**: datum
  `RRRR-MM-DD`, zdroj s typem (`archiv`, `stopa`, `rodina`, `jiné`), rozsah (u negativního výsledku povinný), hledáno (jedna
  věta, nejvýš 160 znaků), výsledek (`nalezeno`, `vyvráceno`, `nenalezeno`, `částečně`, `nečitelné`, příznak `--overeno`), nález
  (jedna věta, nejvýš 400 znaků), citace, poznámka (rozbalitelně pod řádkem), osoby, odkaz. Oprava je **nový záznam**
  s `--opravuje <id>`, původní se nepřepisuje. Tabulka na webu se z deníku generuje. Chybný záznam se odmítne.
- **Veřejná otázka (`data/verejne_otazky.json`):** zapisuje se `python3 -I tools/otazky.py`; druh `rodina` (otázka, proč,
  co pomůže) nebo `pramen` (archiv, co hledat). Na web jde jen potvrzený záznam. Odrážky z `otazky_pro_rodinu.md`
  nebo `archivni_dotazy.md` převede na koncepty `otazky.py ze-souboru`; plán bádání `ukoly.md` se na web nepřenáší.
- **Úkol v plánu (`data/ukoly.md`):** jeden řádek – velikost [XS] až [XL] nebo [?] (legenda v souboru, výběr `rejstrik.py ukoly XS,S`), osoba (číslo z P nebo zkratka z RODINA), co hledat, kde, případně vodítko;
  hotový se maže (výsledek je v deníku). Plán je vnitřní a při sestavení webu se nečte.
- **Zpráva commitu:** `<typ>: <co se změnilo> (<osoby nebo téma>)`, bez jména pomocníka či modelu.
- **Název feature větve:** `<typ>/<téma>` (např. `skill/fronty-ukolu`), nikdy jen datum.

`tools/kontrola.py` hlásí zakázané výrazy v textech pro web; `denik.py` a `otazky.py` je **odmítnou už při zápisu** a sestavení
webu se kvůli nim zastaví (`export_web.py` hlásí CHYBA).

## Pevná pole pro kontrolní čtení

Zápis, ze kterého se stane `doc`, se čte dvakrát: první čtení (tvoje nebo pomocníka) a kontrolní čtení. Obě vyplní
**tatáž pole podle druhu zápisu** – žádná vlastní pole, žádné celé věty v jednom poli. Pole jsou formulář pro čtení
v `pracovni/`, neukládají se; do dat jde výsledek: u zápisu `overeno: "kontrolni-cteni"` (`oprava.py`), fakta osob
z ověřených polí jako `doc`, řádek deníku s `--overeno` (`cteni.py` po shodě vypíše přesné příkazy).

| Druh | Pole |
|---|---|
| křest (N) | datum narození, datum křtu, jméno dítěte, otec (jméno, stav, dům, obec), matka (jméno, rodné příjmení, otec matky), kmotři (jména) |
| sňatek (O) | datum, ženich (jméno, věk, stav, dům, obec, rodiče), nevěsta (totéž), svědci (jména) |
| úmrtí (Z) | datum úmrtí, datum pohřbu, jméno, stav nebo povolání, dům, obec, věk, příčina (krátké označení) |

- **Kmotři a svědci jen jména v původním pravopise** (bez stavu, povolání a obce; ty patří do přepisu), v obou čteních
  stejně – jinak vzniká falešný spor.
- **Naslepo:** seznam zápisů pro kontrolní čtení nesestavuj výpisem záznamů ani deníku. `cteni.py davka <klíče>` nebo
  `cteni.py davka --od <commit>` dá čtenáři jen očíslované výřezy (se záhlavím stránky, je-li uložený celý snímek),
  druh, svazek, snímek a rámeček a prázdné formuláře. První čtení opiš z uloženého přepisu do polí až po kontrolním
  čtení (`cteni_dNN_1.json`, s `"z_prepisu": true`; pole, která přepis nevede, vynech – budou neověřená, ne sporná).
- Pole, které na výřezu není (měsíc v záhlaví, rok na předchozí straně), uveď v `mimo_vyrez`: je neověřené, ne sporné.
- Shodná pole jsou ověřená i tehdy, když jiná zůstala sporná: fakta z nich smí být `doc`, zápis ale dostane `overeno`
  až po rozhodnutí všech sporů. Nerozhodnuté spory vypíše `cteni.py spory`.
- Porovná je `python3 -I tools/cteni.py porovnej pracovni/cteni_<klíč>_1.json pracovni/cteni_<klíč>_2.json` (formulář:
  `cteni.py vzor N|O|Z`). Shoda pole po běžné normalizaci (mezery, „č.“ = „čp.“, měsíc slovem = číslem, w = v,
  „80 let“ = „80“, latinské a německé tvary křestních jmen, pořadí slov a kmotrů) = ověřeno; spory nástroj připíše do
  `pracovni/sporna_cteni.json`. Jiné písmeno v příjmení nebo obci je spor: obec piš v tvaru ze zápisu.
- Po dávce `cteni.py porovnej-davku --denik <datum>` porovná všechny zápisy a zapíše deník; nejdřív
  ho pusť s `--nanecisto` a rozdíly jen ve formě sjednoť. Aby nebylo co opisovat, dej
  první čtení po polích rovnou do vstupu `nalez.py` (`cteni`).
- Nejasné datum před sporem srovnej s dalšími zápisy téže ruky (`matriky.md` → Nejasné datum).
- Jména lišící se jen háčky a čárkami jsou „shoda, nejisté“: v datech zůstanou s „(?)“.
- V `necitelne` a `mimo_vyrez` jsou jen názvy polí. Pole mimo výřez, jehož přečtené části si odporují (jiný den), je spor.
- **Neshoda = spor pro uživatele**: výřez, pole a obě čtení vedle sebe (dávka sporů, SKILL.md → Spornou věc). Žádné třetí
  ani čtvrté čtení; nový výřez jen tehdy, když je výřez špatný (useknutý, rozmazaný).
- Rozhodnutí uživatele je čtení originálu: pole je `doc`, u zápisu `overeno: "uzivatel"`.
- Neobvyklý zápis (dvojčata v jednom řádku, dodatečná legitimace, přeškrtnutý údaj, údaj jen na okraji) a druh mimo
  tabulku (pozemková kniha, rodinný doklad) rovnou k uživateli.
- Co se do pevných polí nevejde (hodina, okrajové poznámky, delší věta o příčině, kdo pohřbil), zůstává v přepisu a neověřuje
  se pole po poli. Nový druh nebo pole přidává jen správce skillu na pokyn uživatele.
