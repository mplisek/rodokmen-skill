# Co je nového na webu od posledního ostrého nasazení

> **Stav 28. 12. 2026:** hotové jsou štítky, porovnání a stránka `/novinky/` (`tools/vydani.py`, `reference/web.md`). Proti návrhu
> uživatel vypustil úvod vydání, výběr na titulní stránce a „nové od poslední návštěvy“; u vyřešených otázek je jen otázka.

Návrh z 28. 12. 2026, nic z něj není hotové. Cíl: rodina na webu uvidí, co přibylo, a uživatel před nasazením ví, co jde ven.
Nikdo nesmí novinky průběžně zapisovat, poznají se samy porovnáním dat.

## Rozhodnutí uživatele

1. Novinky vidí všechny přístupy, každý jen ze své větve (co jeho verze webu opravdu obsahuje).
2. Noví žijící příbuzní jsou jen v přehledu pro správce.
3. Na stránce jsou poslední tři vydání, na úvodu jen nejnovější. Opravné vydání přehledy nemění.
4. Testovací a lokální sestavení porovnává vždy s posledním ostrým nasazením.
5. Opřít se o git: ostré nasazení = štítek, soupis novinek uložený v datech jako poznámky k vydání.

## Řešení

**Štítek v gitu projektu** říká, co a kdy je venku. Po úspěšném ostrém nasazení vznikne komentovaný štítek
`web-RRRR-MM-DD` (druhé nasazení téhož dne `-2`) na commitu, ze kterého se web sestavil. Komentář nese druh vydání
(`vydani` / `oprava`) a adresu webu. Data z té doby vydá `git show <štítek>:data/osoby.py`; zvláštní soubor se stavem
posledního vydání proto není potřeba.

**Poznámky k vydání** `data/vydani/RRRR-MM-DD.json`: klíče toho, co přibylo, a krátký úvod schválený uživatelem. Klíče, ne
hotové texty:

```json
{"datum": "2026-12-28", "od": "web-2026-12-03", "uvod": "…", "schvaleno": true,
 "osoby": ["160"], "dolozeno": {"161": ["narozeni"]}, "zapisy": ["holice_krest_1850"],
 "dokumenty": ["foto_dum"], "pribehy": ["mlynari"], "otazky": [12]}
```

**Porovnání:** stav obou dob (tehdejší data ze štítku a dnešní) spočítá tentýž dnešní nástroj, takže nová verze skillu nevyrobí
falešné novinky. Porovnává se jen: osoba existuje, co je doložené (`tools/doklady.py`), zápis, dokument, příběh, zajímavost
a vyřešená otázka. Opravy textu, přečíslování a smazané údaje novinka nejsou (správce je vidí ve výpisu).

## Postup ostrého nasazení

1. `vydani.py priprav` porovná data s posledním štítkem druhu `vydani`, vypíše souhrn a založí poznámky k vydání.
2. Claude navrhne dvě až čtyři věty úvodu, uživatel je schválí.
3. Data i poznámky se uloží do gitu. Neuložené změny v tom, co jde na web, nasazení zastaví: štítek by ukazoval jiný stav, než je venku.
4. Sestavení a nasazení.
5. Teprve po úspěchu vznikne štítek. Poznámky bez štítku znamenají „připravované“; nepovedené nasazení nic nezkazí.

Poznámky jsou v commitu, který se nasazuje, proto po nasazení není potřeba další commit.

| sestavení | co ukáže web | co vznikne |
|---|---|---|
| lokální, testovací | „Připravované vydání“ proti poslednímu štítku a dvě předchozí | nic |
| ostré s novinkami | nové vydání a dvě předchozí | poznámky a štítek `vydani` |
| ostré opravné | stejná tři vydání jako předtím | jen štítek `oprava` |

Opravné vydání se pozná samo, když nic nepřibylo; jinak ho označí volba `--oprava`. Příští řádné vydání porovnává
s posledním štítkem `vydani`, takže co se zveřejnilo opravou, se v novinkách objeví příště a neztratí se.

## Zobrazení

- Stránka se skládá při každém sestavení znovu, i starší dvě vydání, a to z už vyfiltrovaných dat přístupu. Opravené
  jméno se opraví všude, smazaná nebo skrytá osoba zmizí a změna práv platí hned.
- Souhrn po rodech („Novákové: 12 zápisů, 3 noví předci“), podrobnosti po rozkliknutí. Prázdná stránka není v menu.
- Úvod vydání je volný text a podle větví se nefiltruje: nesmí jmenovat osoby, nebo ho uvidí jen přístupy s právem `texty`.
- Jméno žijícího se v novinkách rodiny neobjeví; správce ho má ve svém přehledu.

## Rizika a otevřené otázky

- **Přečíslovaná osoba** (zkratka povýšená na předka) by vypadala jako nová: párovat i podle společných zápisů a `ged`/`uid`.
- **Co není v gitu** (`dokumenty/`, sestavený web) ze štítku obnovit nejde; k porovnání stačí data, která v gitu jsou.
- **Projekt bez gitu:** nasazení funguje dál, jen bez novinek a s jednou větou vysvětlení.
- **Druhý počítač:** štítky se samy neposílají, je potřeba `git push --follow-tags`. Chybí-li štítek k poznámkám, nástroj to ohlásí.
- **Spuštění starých dat:** `osoby.py` ze štítku se spouští jako dnes při exportu, vždy jen z historie vlastního projektu.
- **Vlastní nasazovací skripty projektů** (testovací web) štítek nezakládají, to je správně.
- Štítek a `git commit` dělá nástroj jen jako součást nasazení, které si uživatel vyžádal.

## Kroky

1. `tools/vydani.py`: porovnání, výpis před nasazením a štítek po úspěchu u všech způsobů nasazení (Netlify, Cloudflare, CapRover,
   Apache: nahrává uživatel, štítek až na jeho potvrzení). Web se nemění.
2. Stránka „Co je nového“ a výběr na úvodu, filtr podle přístupů, testy soukromí.
3. Schválený úvod vydání.
4. Podle zájmu „nové od vaší poslední návštěvy“ (pamatuje si jen prohlížeč návštěvníka).

U projektu, který už zveřejněný je, se před prvním vydáním zpětně označí commit posledního ostrého nasazení (vybere ho uživatel).

## Zvažované a zamítnuté

- **Soubor se stavem posledního vydání** (původní návrh): dvojí evidence toho, co git už ví, a po změně formátu falešné novinky.
- **Novinky z deníku nebo z `opravy.jsonl`:** popisují práci, ne výsledek, a jmenují osoby ze všech větví.
- **GitHub Releases:** projekt s rodinnými daty na GitHubu být nemusí a poznámky by neuměly filtrovat podle přístupů.
