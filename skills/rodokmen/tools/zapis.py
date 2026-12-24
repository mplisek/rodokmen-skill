#!/usr/bin/env python3
"""Přidá nebo nahradí jednu položku v datech projektu – formát souboru zůstane stejný (odsazení 1, české znaky, konce
řádků LF), takže změna v historii je jen ta jedna položka.

Použití (z kořene projektu):
  zapis.py <soubor> <klíč> <vstup.json> [--sloucit | --prepsat]
    soubor     zaznamy | svazky | prepisy | zvyrazneni | mista | dokumenty   (= data/<soubor>.json)
    klíč       zaznamy: „klic“ zápisu; dokumenty: „img“; ostatní: klíč ve slovníku (id svazku, klíč zápisu, obec)
    vstup.json soubor s jedním objektem JSON (napiš ho nástrojem Write do pracovni/), „-“ = ze vstupu
    --sloucit  jen změní / doplní uvedená pole, ostatní pole položky nechá
    --prepsat  nahradí položku celou, i když nový vstup některá dosavadní pole nemá (ta se ztratí)
Položka se stejným klíčem se nahradí, jinak se přidá na konec. Chyběla-li by v náhradě pole, která položka měla,
nástroj nic nezmění a vypíše je (pak --sloucit, nebo --prepsat). Python skripty ani `sed -i` na data nepoužívej.

  zapis.py prepisy <klíč zápisu> --nahrad "staré" "nové"
    Oprava slova v přepisu: nahradí text v „orig“ i „cs“ (kde je); „nové“ smí být prázdné. Když text chybí nebo je v poli
    víckrát, nic nezmění (dej delší úsek).
  zapis.py --smazat <klíč zápisu>
    smaže zápis, který se ukázal jako omyl (cizí rodina): položku v zaznamy, prepisy a zvyrazneni (zbytek souborů beze
    změny) a výřezy vyrezy/<klíč>.jpg a zdroje/<klíč>.jpg přesune do pracovni/smazano_<datum>/ (jdou vrátit).
    Když zápis ještě cituje osoba, boční příbuzný nebo text na webu (osoby.py, pribeh.md, zajimavosti.md, web.json),
    nic nesmaže a vypíše kde; zmínky v deníku a dalších poznámkách jen ohlásí.
  zapis.py odkaz <osoba> <klíč zápisu> [<klíč> …]
    Přidá klíč(e) do seznamu `r` v data/osoby.py: osoba = Kekulého číslo (P), nebo část jména bočního příbuzného
    (SIDE, musí sedět na jediného). Zbytek souboru zůstane doslova, klíč musí být v zaznamy.json.

  zapis.py ged <číslo osoby> <@I…@> [<uid>]
    Vazba osoby na původní strom (GEDCOM z MyHeritage…): nastaví v data/osoby.py pole ged (a uid = _UID).
    Hromadně pro celý strom: ged_import.py <strom.ged> "Výchozí osoba" --ged-id --zapsat.
"""
import ast, json, os, re, shutil, sys, time
for _s in (sys.stdout, sys.stderr):   # UTF-8 výstup i na Windows bez -X utf8 (cp1250 neumí třeba „→“)
    if hasattr(_s, "reconfigure"):
        _s.reconfigure(encoding="utf-8", errors="replace")
if hasattr(sys.stdin, "reconfigure"):   # vstup „-“ (roura, heredoc) je UTF-8; na Windows by se jinak četl v cp1250
    sys.stdin.reconfigure(encoding="utf-8-sig")

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))   # -I nepřidává složku skriptu
import soubory  # noqa: E402 – zápis celého souboru naráz, počká na zamčený soubor (tools/soubory.py)
SEZNAMY = {"zaznamy": "klic", "dokumenty": "img"}   # soubory se seznamem: pole, podle kterého se položka pozná
SLOVNIKY = {"svazky", "prepisy", "zvyrazneni", "mista"}
WS = re.compile(r"\s*")


def polozky(text):
    """Položky nejvyšší úrovně: [(klíč nebo None, začátek hodnoty, konec hodnoty)] – pozice v původním textu."""
    dec, i = json.JSONDecoder(), WS.match(text).end()
    otevreni, i, out = text[i], i + 1, []
    while True:
        i = WS.match(text, i).end()
        if text[i] in "]}":
            return out
        klic = None
        if otevreni == "{":
            klic, i = dec.raw_decode(text, i)
            i = WS.match(text, WS.match(text, i).end() + 1).end()   # za dvojtečku
        _, j = dec.raw_decode(text, i)
        out.append((klic, i, j))
        i = WS.match(text, j).end()
        if text[i] == ",":
            i += 1


def jako(text, s, e, v):
    """Hodnota v JSON ve stejném stylu jako text[s:e] (na jednom řádku, nebo odsazená po jedné mezeře)."""
    if "\n" not in text[s:e]:
        return json.dumps(v, ensure_ascii=False)
    odsazeni = text[text.rfind("\n", 0, s) + 1:s]
    odsazeni = odsazeni[:len(odsazeni) - len(odsazeni.lstrip())]
    return json.dumps(v, ensure_ascii=False, indent=1).replace("\n", "\n" + odsazeni)


def prepis_v_poradku(klic, v):
    """prepisy.json: web čte jen „orig“ (přepis) a „cs“ (překlad); jiné pole by na webu tiše chybělo (#74)."""
    jine = sorted(set(v) - {"orig", "cs"})
    chybi = [p for p in ("orig", "cs") if not isinstance(v.get(p), str) or not v[p].strip()]
    if jine or chybi:
        sys.exit(f"Přepis „{klic}“ nezapsán: má mít jen pole „orig“ (přepis originálu) a „cs“ (český překlad), "
                 "obě neprázdná." + (f" Chybí: {', '.join(chybi)}." if chybi else "")
                 + (f" Navíc: {', '.join(jine)} – web je nezobrazí (překlad patří do „cs“)." if jine else ""))


def bez_polozky(text, poz, idx):
    """Text JSON bez položky idx – zbytek souboru zůstane doslova (stejně jako při nahrazení)."""
    if len(poz) == 1:
        zacatek = WS.match(text).end()
        return text[:zacatek + 1] + text[text.rindex("]" if text[zacatek] == "[" else "}"):]
    if idx > 0:   # od konce předchozí hodnoty: „,\n <klíč>: hodnota“
        return text[:poz[idx - 1][2]] + text[poz[idx][2]:]
    zacatek = WS.match(text, WS.match(text).end() + 1).end()      # první položka (u slovníku i s klíčem)
    za = WS.match(text, poz[0][2]).end() + 1                      # za čárku
    return text[:zacatek] + text[WS.match(text, za).end():]


def kdo_cituje(klic):
    """Kde v datech je klíč zápisu ještě použitý (osoby.py, markdown, web.json)."""
    data = os.path.join(ROOT, "data")
    vzor = re.compile(r"(?<![\w-])" + re.escape(klic) + r"(?![\w-])")
    return [f for f in sorted(os.listdir(data)) if f.endswith((".py", ".md")) or f == "web.json"
            if vzor.search(open(os.path.join(data, f), encoding="utf-8-sig").read())]


BLOKUJE = ("osoby.py", "pribeh.md", "zajimavosti.md", "web.json")   # z nich vzniká obsah webu – citace musí pryč


def smazat(klic):
    zminky = kdo_cituje(klic)
    cituje = [f for f in zminky if f in BLOKUJE]
    if cituje:
        sys.exit(f"Zápis „{klic}“ nesmazán: ještě ho cituje {', '.join('data/' + f for f in cituje)}. "
                 "Nejdřív ho odeber z „r“ osob a z textů, pak smaž znovu.")
    smazano, nove = [], {}
    for nazev in ("zaznamy", "prepisy", "zvyrazneni"):
        path = os.path.join(ROOT, "data", nazev + ".json")
        if not os.path.exists(path):
            continue
        text = open(path, encoding="utf-8-sig").read()
        data = json.loads(text) if text.strip() else None
        if not data:
            continue
        poz = polozky(text)
        if nazev in SEZNAMY:
            idx = next((n for n, x in enumerate(data) if isinstance(x, dict) and x.get(SEZNAMY[nazev]) == klic), None)
        else:
            idx = next((n for n, (k, _, _) in enumerate(poz) if k == klic), None)
        if idx is None:
            continue
        novy = bez_polozky(text, poz, idx)
        ocekavano = [x for n, x in enumerate(data) if n != idx] if nazev in SEZNAMY else \
            {k: v for k, v in data.items() if k != klic}
        if json.loads(novy) != ocekavano:   # pojistka: smazala se právě ta jedna položka
            sys.exit(f"data/{nazev}.json: smazání by změnilo víc než jednu položku – nic jsem nezměnil.")
        nove[path] = novy.encode("utf-8")
        smazano.append(f"data/{nazev}.json")
    zaloha = {p: open(p, "rb").read() for p in nove}
    try:
        for p, obsah in nove.items():
            soubory.zapis_bajty(p, obsah)
    except OSError as e:   # buď všechny soubory, nebo žádný
        potize = soubory.obnov(zaloha)
        sys.exit(f"Zápis „{klic}“ nesmazán, soubor nejde zapsat ({e}). " + ("POZOR: " + "; ".join(potize) if potize else "Data jsou beze změny."))
    kam = os.path.join(ROOT, "pracovni", "smazano_" + time.strftime("%Y%m%d"))
    for slozka in ("vyrezy", "zdroje"):
        obr = os.path.join(ROOT, slozka, klic + ".jpg")
        if os.path.exists(obr):
            os.makedirs(os.path.join(kam, slozka), exist_ok=True)
            shutil.move(obr, os.path.join(kam, slozka, klic + ".jpg"))
            smazano.append(f"{slozka}/{klic}.jpg → {os.path.relpath(kam, ROOT)}/{slozka}/")
    if not smazano:
        sys.exit(f"Zápis „{klic}“ v datech není.")
    print(f"smazán zápis „{klic}“: " + "; ".join(smazano))
    jinde = [f for f in zminky if f not in BLOKUJE]
    if jinde:
        print(f"Zmiňuje ho i {', '.join('data/' + f for f in jinde)} – text nech, odkaz na web („/zdroj/{klic}/“) "
              "případně uprav (npm run data ho ohlásí jako nefunkční).")
    print("Do deníku (tools/denik.py) zapiš, proč zápis nepatří k rodině – ať ho příště nikdo nenajde „znovu“.")


def bajty_pozice(src):
    """(řádek, sloupec v bajtech UTF-8) z ast → pozice v bajtech celého souboru."""
    starts, n = [0], 0
    for radek in src.split(b"\n"):
        n += len(radek) + 1
        starts.append(n)
    return lambda line, col: starts[line - 1] + col


def nacti_osoby(src):
    ns = {}
    exec(compile(src, "data/osoby.py", "exec"), ns)
    return ns


def odkaz(osoba, klice):
    path = os.path.join(ROOT, "data", "osoby.py")
    src = open(path, "rb").read()
    try:
        strom = ast.parse(src)
        pred = nacti_osoby(src)
    except Exception as e:
        sys.exit(f"data/osoby.py nejde načíst ({e}) – oprav ho nejdřív (git diff ukáže poslední změnu).")
    try:
        zaznamy = {z.get("klic") for z in json.load(open(os.path.join(ROOT, "data", "zaznamy.json"), encoding="utf-8-sig"))}
    except (OSError, ValueError) as e:
        sys.exit(f"data/zaznamy.json nejde přečíst ({e}).")
    chybi = [k for k in klice if k not in zaznamy]
    if chybi:
        sys.exit(f"Zápis {', '.join(chybi)} v data/zaznamy.json není – nejdřív ho zapiš (zapis.py zaznamy …).")

    def hodnota(jmeno):   # P = {…} / SIDE = […] na nejvyšší úrovni
        for uzel in strom.body:
            if isinstance(uzel, ast.Assign) and any(isinstance(t, ast.Name) and t.id == jmeno for t in uzel.targets):
                return uzel.value
        return None

    if re.fullmatch(r"\d+", osoba):
        P, k = hodnota("P"), int(osoba)
        volani = None
        if isinstance(P, ast.Dict):
            volani = next((v for kl, v in zip(P.keys, P.values) if isinstance(kl, ast.Constant) and kl.value == k), None)
        if volani is None:
            sys.exit(f"Osoba {k} v P (data/osoby.py) není.")
        popis, stare = f"osoba {k} ({pred['P'][k].get('n')})", pred["P"][k]
    else:
        side = hodnota("SIDE")
        kandidati = []
        for i, v in enumerate(side.elts if isinstance(side, ast.List) else []):
            n = next((kw.value.value for kw in getattr(v, "keywords", []) if kw.arg == "n" and isinstance(kw.value, ast.Constant)), "")
            if osoba.lower() in str(n).lower():
                kandidati.append((i, v, n))
        if len(kandidati) != 1:
            sys.exit(f"Bočního příbuzného „{osoba}“ " + ("v SIDE není." if not kandidati else
                     "je víc: " + "; ".join(n for _, _, n in kandidati) + " – napiš delší část jména."))
        i, volani, n = kandidati[0]
        popis, stare = f"boční příbuzný {n}", pred["SIDE"][i]
    jako_dict = isinstance(volani, ast.Call) and getattr(volani.func, "id", "") == "dict" and not volani.args
    if not (jako_dict or isinstance(volani, ast.Dict)):
        sys.exit(f"{popis}: čekal jsem dict(…) nebo {{…}} – uprav ručně.")

    nove = [k for k in klice if k not in (stare.get("r") or [])]
    if not nove:
        print(f"{popis}: zápis už má, nic neměním.")
        return
    pos = bajty_pozice(src)
    if jako_dict:
        r = next((kw.value for kw in volani.keywords if kw.arg == "r"), None)
    else:
        r = next((v for kl, v in zip(volani.keys, volani.values) if isinstance(kl, ast.Constant) and kl.value == "r"), None)
    # styl uvozovek podle souboru: první řetězec v položce (v ukázce a z importu bývají apostrofy)
    prvni = next((n for n in ast.walk(volani) if isinstance(n, ast.Constant) and isinstance(n.value, str)), None)
    apostrof = prvni is not None and src[pos(prvni.lineno, prvni.col_offset):][:1] == b"'"
    retez = lambda k: (repr(k) if apostrof else json.dumps(k, ensure_ascii=False))
    vlozit = ", ".join(retez(k) for k in nove).encode("utf-8")
    if r is not None:
        if not isinstance(r, ast.List):
            sys.exit(f"{popis}: r není seznam [ … ] – uprav ručně.")
        konec = pos(r.end_lineno, r.end_col_offset) - 1          # pozice „]“
        pred_z = src[:konec].rstrip()
        oddel = b"" if not r.elts else (b" " if pred_z.endswith(b",") else b", ")
    else:
        konec = pos(volani.end_lineno, volani.end_col_offset) - 1   # pozice „)“ nebo „}“
        pred_z = src[:konec].rstrip()
        klic_r = b"r=[" if jako_dict else (retez("r") + ": [").encode()
        oddel = (b" " if pred_z.endswith(b",") else b", ") + klic_r
        vlozit += b"]"
    if r is not None and not r.elts:   # r=[] → r=["klíč"]
        novy = src[:konec] + vlozit + src[konec:]
    else:   # za poslední prvek / argument; mezery a konec řádku před „]“ či „)“ zůstanou
        novy = pred_z + oddel + vlozit + src[len(pred_z):]

    # pojistka: soubor jde načíst, u osoby přibyly jen ty klíče a nic jiného se nezměnilo
    try:
        po = nacti_osoby(novy)
    except Exception as e:
        sys.exit(f"Úprava by rozbila data/osoby.py ({e}) – nic jsem nezapsal, uprav ručně.")
    ocekavane = dict(pred)
    if popis.startswith("osoba"):
        ocekavane["P"] = {**pred["P"], k: {**stare, "r": (stare.get("r") or []) + nove}}
    else:
        ocekavane["SIDE"] = [*pred["SIDE"][:i], {**stare, "r": (stare.get("r") or []) + nove}, *pred["SIDE"][i + 1:]]
    for jmeno in ("P", "SIDE", "LINES", "ISSUES", "HYPOTEZY", "SAME"):
        if po.get(jmeno) != ocekavane.get(jmeno):
            sys.exit(f"Úprava by změnila i {jmeno} – nic jsem nezapsal, uprav ručně.")

    soubory.zapis_bajty(path, novy)
    print(f"data/osoby.py: {popis} – přidán zápis {', '.join(nove)}")


def nastav(k, pole):
    """Nastaví u osoby k v P (data/osoby.py) textová pole (např. ged, uid): existující hodnotu nahradí, chybějící
    pole přidá na konec dict(…). Zbytek souboru zůstane doslova; pojistka jako u odkaz()."""
    path = os.path.join(ROOT, "data", "osoby.py")
    src = open(path, "rb").read()
    try:
        pred = nacti_osoby(src)
    except Exception as e:
        sys.exit(f"data/osoby.py nejde načíst ({e}) – oprav ho nejdřív (git diff ukáže poslední změnu).")
    if k not in pred.get("P", {}):
        sys.exit(f"Osoba {k} v P (data/osoby.py) není.")
    stare = pred["P"][k]
    zmeny = {kl: v for kl, v in pole.items() if stare.get(kl) != v}
    if not zmeny:
        print(f"data/osoby.py: osoba {k} ({stare.get('n')}) – už má {', '.join(f'{a}={b}' for a, b in pole.items())}")
        return
    novy = src
    for kl, v in zmeny.items():
        strom = ast.parse(novy)
        P = next((u.value for u in strom.body if isinstance(u, ast.Assign)
                  and any(isinstance(t, ast.Name) and t.id == "P" for t in u.targets)), None)
        volani = next((v2 for kk, v2 in zip(P.keys, P.values) if isinstance(kk, ast.Constant) and kk.value == k), None) \
            if isinstance(P, ast.Dict) else None
        jako_dict = isinstance(volani, ast.Call) and getattr(volani.func, "id", "") == "dict" and not volani.args
        if not (jako_dict or isinstance(volani, ast.Dict)):
            sys.exit(f"osoba {k}: čekal jsem dict(…) nebo {{…}} – uprav ručně.")
        pos = bajty_pozice(novy)
        prvni = next((n for n in ast.walk(volani) if isinstance(n, ast.Constant) and isinstance(n.value, str)), None)
        apostrof = prvni is not None and novy[pos(prvni.lineno, prvni.col_offset):][:1] == b"'"
        retez = lambda s: (repr(s) if apostrof else json.dumps(s, ensure_ascii=False)).encode("utf-8")
        if jako_dict:
            uzel = next((kw.value for kw in volani.keywords if kw.arg == kl), None)
        else:
            uzel = next((v2 for kk, v2 in zip(volani.keys, volani.values)
                         if isinstance(kk, ast.Constant) and kk.value == kl), None)
        if uzel is not None:   # nahradit hodnotu
            a, b = pos(uzel.lineno, uzel.col_offset), pos(uzel.end_lineno, uzel.end_col_offset)
            novy = novy[:a] + retez(v) + novy[b:]
        else:                  # přidat za poslední argument / položku
            konec = pos(volani.end_lineno, volani.end_col_offset) - 1   # „)“ nebo „}“
            pred_z = novy[:konec].rstrip()
            oddel = b" " if pred_z.endswith(b",") else b", "
            klic = (kl + "=").encode() if jako_dict else retez(kl) + b": "
            novy = pred_z + oddel + klic + retez(v) + novy[len(pred_z):]
    try:
        po = nacti_osoby(novy)
    except Exception as e:
        sys.exit(f"Úprava by rozbila data/osoby.py ({e}) – nic jsem nezapsal, uprav ručně.")
    ocekavane = dict(pred)
    ocekavane["P"] = {**pred["P"], k: {**stare, **zmeny}}
    for jmeno in ("P", "SIDE", "LINES", "ISSUES", "HYPOTEZY", "SAME"):
        if po.get(jmeno) != ocekavane.get(jmeno):
            sys.exit(f"Úprava by změnila i {jmeno} – nic jsem nezapsal, uprav ručně.")
    soubory.zapis_bajty(path, novy)
    print(f"data/osoby.py: osoba {k} ({stare.get('n')}) – " + ", ".join(f"{a}={b}" for a, b in zmeny.items()))


def main():
    if len(sys.argv) == 3 and sys.argv[1] == "--smazat":
        return smazat(sys.argv[2])
    if sys.argv[1:2] == ["ged"]:
        if len(sys.argv) not in (4, 5) or not re.fullmatch(r"\d+", sys.argv[2]) \
                or not re.fullmatch(r"@[^@\s]+@", sys.argv[3]):
            sys.exit("Použití: zapis.py ged <číslo osoby> <@I…@> [<uid>]  (ID osoby z původního GEDCOM, např. @I500001@)")
        return nastav(int(sys.argv[2]), {"ged": sys.argv[3], **({"uid": sys.argv[4]} if len(sys.argv) == 5 else {})})
    if sys.argv[1:2] == ["odkaz"]:
        if len(sys.argv) < 4:
            sys.exit(__doc__)
        return odkaz(sys.argv[2], sys.argv[3:])
    if "--nahrad" in sys.argv:
        if len(sys.argv) != 6 or sys.argv[1] != "prepisy" or sys.argv[3] != "--nahrad":
            sys.exit('Použití: zapis.py prepisy <klíč zápisu> --nahrad "staré" "nové"')
        return nahrad_v_prepisu(sys.argv[2], *sys.argv[4:])
    args = [a for a in sys.argv[1:] if a not in ("--sloucit", "--prepsat")]
    sloucit, prepsat = "--sloucit" in sys.argv, "--prepsat" in sys.argv
    if sloucit and prepsat:
        sys.exit("--sloucit a --prepsat nejdou spolu – vyber jedno.")
    if len(args) != 3:
        sys.exit(__doc__)
    if args[0] not in {*SEZNAMY, *SLOVNIKY}:
        navrh = os.path.splitext(os.path.basename(args[0]))[0]
        sys.exit(f"Neznámý soubor „{args[0]}“. Piš jen název bez cesty a přípony: {', '.join(sorted({*SEZNAMY, *SLOVNIKY}))}"
                 + (f" (tady „{navrh}“)." if navrh in {*SEZNAMY, *SLOVNIKY} else "."))
    nazev, klic, vstup = args
    try:
        obj = json.load(sys.stdin if vstup == "-" else open(vstup, encoding="utf-8-sig"))
    except (OSError, ValueError) as e:
        sys.exit(f"Vstup {vstup} není platný JSON: {e}")
    zapis(nazev, klic, obj, sloucit, prepsat)


def nahrad_v_prepisu(klic, stare, nove):
    """Nahradí úsek textu v přepisu i překladu; nejednoznačnou nebo nenalezenou náhradu odmítne celou."""
    try:
        with open(os.path.join(ROOT, "data", "prepisy.json"), encoding="utf-8-sig") as f:
            p = json.load(f).get(klic)
    except (OSError, ValueError) as e:
        sys.exit(f"data/prepisy.json nejde přečíst ({e}).")
    if not isinstance(p, dict):
        sys.exit(f"Přepis „{klic}“ v data/prepisy.json není.")
    if not stare or stare == nove:
        sys.exit("Není co nahradit: „staré“ je prázdné nebo stejné jako „nové“.")
    pocty = {pole: str(p.get(pole) or "").count(stare) for pole in ("orig", "cs")}
    if not any(pocty.values()):
        sys.exit(f"Text „{stare}“ v přepisu „{klic}“ není – nic jsem nezměnil.")
    if max(pocty.values()) > 1:
        sys.exit(f"Text „{stare}“ je v přepisu „{klic}“ víckrát ({', '.join(f'{a} {n}×' for a, n in pocty.items() if n)}) – nic jsem "
                 "nezměnil, dej delší úsek, který je v poli jen jednou.")
    zmeny = {pole: p[pole].replace(stare, nove) for pole, n in pocty.items() if n}
    zapis("prepisy", klic, zmeny, sloucit=True)
    print("nahrazeno v: " + ", ".join(zmeny) + ("" if len(zmeny) == 2 else " (v druhém poli text není – zkontroluj, jestli tam nepatří jiná oprava)"))


def zapis(nazev, klic, obj, sloucit=False, prepsat=False):
    """Zapíše jednu položku do data/<nazev>.json, zbytek souboru nechá doslova. Volají ho i jiné nástroje
    (`aron_img.py`, `portafontium.py`, `ebadatelna.py` u příkazu svazek)."""
    if not isinstance(obj, dict):
        sys.exit("Vstup musí být jeden objekt JSON ({…}).")
    if nazev in SLOVNIKY and set(obj) == {klic} and isinstance(obj[klic], dict):   # uložilo by se vnořené dvakrát
        sys.exit(f"Vstup je zabalený v klíči „{klic}“ – nic jsem nezapsal. Do vstupu patří jen pole položky "
                 f"({{…}}), klíč už je v příkazu.")
    path = os.path.join(ROOT, "data", nazev + ".json")
    seznam = nazev in SEZNAMY
    if seznam and obj.setdefault(SEZNAMY[nazev], klic) != klic:
        sys.exit(f"Klíč „{klic}“ nesedí s „{SEZNAMY[nazev]}“ ve vstupu („{obj[SEZNAMY[nazev]]}“).")
    text = open(path, encoding="utf-8-sig").read() if os.path.exists(path) else ""
    try:
        data = json.loads(text) if text.strip() else ([] if seznam else {})
        if not isinstance(data, list if seznam else dict):
            raise ValueError("čekal jsem " + ("seznam [ … ]" if seznam else "slovník { … }"))
    except ValueError as e:
        sys.exit(f"data/{nazev}.json nejde přečíst ({e}) – oprav ho nejdřív (git diff ukáže poslední změnu).")

    poz = polozky(text) if data else []
    if seznam:
        idx = next((n for n, x in enumerate(data) if isinstance(x, dict) and x.get(SEZNAMY[nazev]) == klic), None)
    else:
        idx = next((n for n, (k, _, _) in enumerate(poz) if k == klic), None)
    stare = None if idx is None else (data[idx] if seznam else data[klic])
    nove = {**stare, **obj} if sloucit and isinstance(stare, dict) else obj
    ztracena = sorted(set(stare) - set(nove)) if isinstance(stare, dict) and not prepsat else []
    if ztracena:   # tiché přepsání by smazalo pole (např. podrobný seznam obcí svazku)
        sys.exit(f"data/{nazev}.json: „{klic}“ už existuje a náhrada nemá pole {', '.join(ztracena)} – nic jsem "
                 "nezměnil. Doplnit / změnit jen uvedená pole: --sloucit; nahradit celé (pole se ztratí): --prepsat.")
    if not poz:   # prázdný nebo nový soubor
        text = json.dumps([nove] if seznam else {klic: nove}, ensure_ascii=False, indent=1) + "\n"
    elif idx is not None:   # nahradit jen text té jedné položky, zbytek souboru zůstane doslova
        _, s, e = poz[idx]
        text = text[:s] + jako(text, s, e, nove) + text[e:]
    else:   # přidat za poslední položku ve stejném stylu
        _, s, e = poz[-1]
        radek = text[text.rfind("\n", 0, s) + 1:s]
        odsazeni = radek[:len(radek) - len(radek.lstrip())]
        text = (text[:e] + ",\n" + odsazeni + ("" if seznam else json.dumps(klic, ensure_ascii=False) + ": ")
                + jako(text, s, e, nove) + text[e:])
    if nazev == "prepisy":
        prepis_v_poradku(klic, nove)
    json.loads(text)   # pojistka: výsledek musí být platný JSON

    soubory.zapis_text(path, text)   # celý soubor naráz – při chybě nezůstane rozepsaný
    print(f"data/{nazev}.json: {'přidáno' if idx is None else 'změněno'} „{klic}“")


if __name__ == "__main__":
    main()
