#!/usr/bin/env python3
"""Kontrola konzistence dat rodokmenu. Spouštějte po každé větší změně a před stavbou webu.

Použití: kontrola.py [--vse]
Vypíše CHYBY (rozbijí web nebo jsou věcně špatně) a UPOZORNĚNÍ (něco chybí, doplnit); dlouhý výčet v jednom
upozornění zkrátí, --vse ho vypíše celý.
Hlídá i časovou návaznost narození, sňatků a úmrtí (pravidla v tools/chronologie.py, stejná jako na webu),
stejnou osobu na dvou číslech bez SAME (tools/graf.py).
Návratový kód 1, pokud jsou chyby.
"""
import ast
import datetime, json, os, re, runpy, shutil, sys, unicodedata

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))   # -I nepřidá složku skriptu: chronologie.py, graf.py…
if sys.argv[1:2] in (["-h"], ["--help"]):   # nápověda místo pádu
    sys.exit(__doc__.strip())
for _s in (sys.stdout, sys.stderr):   # UTF-8 výstup i na Windows bez -X utf8 (cp1250 neumí třeba „→“)
    if hasattr(_s, "reconfigure"):
        _s.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))   # python -I nepřidává složku skriptu do cesty
import chronologie  # noqa: E402 – pravidla časové návaznosti (tools/chronologie.py)
import kontrola_rodiny  # noqa: E402 – rodiče a obce předků proti zápisům (tools/kontrola_rodiny.py)
try:
    from zaznamy_store import POMOCNIK  # noqa: E402 – sdílený vzor údajů o procesu (povolání „pomocník“ neplatí)
except ImportError:
    POMOCNIK = r"pomocník"

try:   # stejná pravidla jako mapa na webu
    from export_web import text_pro_misto, vlastni_text, zil_v
except Exception:   # noqa: BLE001 – starší nebo místně upravený export_web.py (i s chybou při načtení): obce ze všech údajů jako dřív
    def text_pro_misto(text): return text   # noqa: E704
    def vlastni_text(fakty, muz): return " ".join(fakty)   # noqa: E704
    def zil_v(text, rx, fary=False): return bool(rx.search(text))   # noqa: E704
try:   # stejné adresy osob a stejné pravidlo pro žijící jako na webu
    import export_web as web
    web.ODKAZ_OSOBA, web.adresy_podle_jmena, web.davno_mrtvy, web.ZNACKA_ZIJICI   # noqa: B018 – starší export je nemá
except Exception:   # noqa: BLE001
    web = None


ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data")


def jload(name, default):
    p = os.path.join(DATA, name)
    return json.load(open(p, encoding="utf-8-sig")) if os.path.exists(p) else default


def dvojite_klice(zdroj):
    """Stejný klíč dvakrát ve slovníku P, RODINA, SAME nebo LINES: Python tiše nechá platit jen poslední."""
    err = []
    for uzel in ast.parse(zdroj).body:
        if not (isinstance(uzel, ast.Assign) and isinstance(uzel.value, ast.Dict)):
            continue
        jmeno = next((t.id for t in uzel.targets if isinstance(t, ast.Name)), "")
        if jmeno not in ("P", "RODINA", "SAME", "LINES"):
            continue
        radky = {}
        for k in uzel.value.keys:
            if isinstance(k, ast.Constant):
                radky.setdefault(k.value, []).append(k.lineno)
        err += [f"{jmeno}: klíč {k!r} je v data/osoby.py {len(r)}× (řádky {', '.join(map(str, r))}) – platí jen poslední, "
                "ostatní se ztrácejí; slouč je do jedné položky" for k, r in radky.items() if len(r) > 1]
    return err


# „otec Václava (72)“ = tato osoba je otcem osoby 72; „syn Jana Nováka (36)“ = je synem osoby 36.
# Mezi jménem a číslem nesmí končit věta („dcera Václava z Lhoty. Otec Jana (36)“).
_MEZI = r"(?:(?!\w{3}\.\s+[A-ZÁ-Ž])[^()\";]){0,40}?"
_RODIC = re.compile(rf"\b((?i:otec|matka))\s+(\w+){_MEZI}\((\d+)\)")
_DITE = re.compile(rf"\b((?i:syn|dcera))\s+(\w+){_MEZI}\((\d+)\)")


def _stejne_jmeno(gen, jmeno):
    """Jméno v 2. pádě („Václava“, „Josefy“) patří ke křestnímu jménu („Václav“, „Josefa“)?
    V 1. pádě („syn Jan (188)“) jde o zmínku o tom synovi či otci samém, ne o vztah „syn někoho“ – nepočítá se.
    U jmen se stejným 2. pádem (Marie, Jiří) to poznat nejde, ta se počítají."""
    a, b = gen.lower(), (jmeno.split() or [""])[0].lower()
    if a == b and not b.endswith(("e", "i", "í", "y", "ý")):
        return False
    return len(a) >= 3 and len(b) >= 3 and a[:3] == b[:3]


def _hlavni(k, SAME):
    """Hlavní číslo osoby, která je v rodokmenu víckrát (SAME, i přes několik kroků)."""
    videna = set()
    while k in SAME and k not in videna:
        videna.add(k)
        k = SAME[k]
    return k


def kekule(P, SAME=None):
    """Hlídá Kekulého čísla podle poznámek: rodiče osoby k jsou 2k a 2k+1, dítě je k // 2. Upozorní, když fakt
    nebo poznámka osoby zmiňují příbuzného s číslem v závorce, které tomu neodpovídá (předek dostal špatné číslo).
    Jen když osoba s tím číslem existuje a jméno sedí – číslo v závorce může být i rok nebo číslo domu.
    U předka, který je v rodokmenu víckrát (SAME), stačí, když sedí kterékoli z jeho čísel, u obou osob.
    Mlčí, když věta mluví o někom jiném: „matka“ u muže, vztah patří osobě s číslem dřív v téže větě, rodiče ženicha."""
    warn, SAME = [], SAME or {}
    skupiny = {}
    for a in {*SAME, *SAME.values()}:
        skupiny.setdefault(_hlavni(a, SAME), set()).add(a)
    cisla = lambda x: skupiny.get(_hlavni(x, SAME), {x})   # noqa: E731 – všechna čísla téže osoby
    dite = lambda a, b: any(x // 2 == y for x in cisla(a) for y in cisla(b))   # noqa: E731 – b je dítě a
    for k, p in sorted((k, p) for k, p in P.items() if isinstance(k, int) and k > 1):
        nalezy = {}
        zena = vypada_na_zenu(p.get("n", ""))   # podle jména: špatné číslo může být i sudé místo lichého
        zena = k % 2 == 1 if zena is None else zena
        for text in [*p.get("f", []), p.get("note") or ""]:
            for rx, sedi in ((_RODIC, lambda x, n: dite(x, n)), (_DITE, lambda x, n: dite(n, x))):
                for m in rx.finditer(text):
                    n = int(m.group(3))
                    if n not in P or sedi(k, n) or not _stejne_jmeno(m.group(2), P[n].get("n", "")):
                        continue
                    if (m.group(1).lower() in ("matka", "dcera")) != zena:
                        continue
                    pred = re.split(r"[.;]\s+(?=[A-ZÁ-Ž])", text[:m.start()])[-1]
                    if any(int(x) in P and int(x) != n and sedi(int(x), n) for x in re.findall(r"\((\d+)\)", pred)):
                        continue
                    if rx is _DITE and ("×" in pred or m.group(2)[-1].lower() not in "aeěiíyýouů"):   # rodiče ženicha; „syn Jiřík (860)“
                        continue
                    spravne = (f"dítě má mít číslo {k // 2}" if rx is _RODIC
                               else f"rodiče mají čísla {2 * k} a {2 * k + 1}")
                    nalezy[m.group(0)] = (f"osoba {k} ({p.get('n')}): v poznámce „{m.group(0)}“, ale podle Kekulého čísla {spravne}"
                                          " – má předek správné číslo? (rodiče osoby k jsou 2k a 2k+1)")
        warn += nalezy.values()
    return warn


def taz_osoba(P, SAME):
    """Fakt „TÁŽ OSOBA jako 140“ bez odpovídajícího SAME: web i export by z jednoho předka udělaly dva."""
    out = []
    for k, p in P.items():
        for f in p.get("f", []):
            m = re.match(r"\s*TÁŽ OSOBA jako (?:č\.\s*)?(\d+)", str(f), re.I)
            if m and _hlavni(k, SAME) != _hlavni(int(m[1]), SAME):
                out.append(f"osoba {k} ({p.get('n')}): „{m[0].strip()}“, ale v SAME to není – doplň SAME[{k}] = {m[1]}, nebo fakt smaž")
    return out


DATUM_TOKEN = re.compile(r"^(?:asi|≈\S*|cca|kolem|před|po|mezi|od|a|do|[\d./–?-]+,?|(?:leden|ledna|únor|února|březen|"
                         r"března|duben|dubna|květen|května|červen|června|červenec|července|srpen|srpna|září|říjen|"
                         r"října|listopad|listopadu|prosinec|prosince),?)$")
PREDLOZKY = {"nad", "pod", "u", "v", "ve", "na", "při", "za", "pri", "an", "der", "bei", "im", "am", "ob", "in"}
_SLOVO = "[A-ZÁČĎÉĚÍŇÓŘŠŤÚŮÝŽÄÖÜ][a-záčďéěíňóřšťúůýžäöüß]+"
OBEC_RE = re.compile(rf"(?:\b(?i:v|ve|z|ze|na|u)\s+|[*†×]\s*[\d.\s]*\d\s+)"
                     rf"((?:{_SLOVO[:-1]}*(?:[áéíý]|[éíý]m|[ýí]ch|ého|ou)\s+)?{_SLOVO})")   # „Nové Vsi“, „Vysokém Mýtě“


def role_v_zapisech(ns, zaz):
    """Role, kvůli kterým osoba nemá u své události zelenou značku (tools/doklady.py): „jiné“ u vlastního křtu, sňatku či úmrtí
    (stejné datum, nebo má v zápisu sňatku hlavní roli partner) a křtěnec narozený dávno před křtem (nejspíš rodič)."""
    import ucastnici
    from chronologie import udalosti
    from datumy import datum, najdi
    P, R = ns.get("P") or {}, ns.get("RODINA") or {}
    if web is None:   # druh zápisu určuje export_web.py
        return []
    presne = lambda d: d is not None and d.od == d.do   # noqa: E731
    out = []
    for z in zaz:
        ucast = [u for u in (z.get("ucastnici") or [] if isinstance(z, dict) else []) if isinstance(u, dict)]
        lide = [(k, u.get("role")) for u in ucast if (k := ucastnici.klic_osoby(u.get("osoba", ""), ns)) is not None]
        druh, rejstrik = web.druh_zapisu(z) if lide else ("", False)
        rejstrik = rejstrik or "rejstrik" in str(z.get("klic"))
        if druh not in ucastnici.HLAVNI:
            continue
        znak, den = {"N": "*", "O": "×", "Z": "†"}[druh], najdi(str(z.get("datum") or ""))
        volne = [r for r in ucastnici.HLAVNI[druh] if r not in {u.get("role") for u in ucast}]   # hlavní role, kterou v zápisu nikdo nemá
        # partner s hlavní rolí nic neříká u vdovy a vdovce (jde o dřívější manželství) ani v rejstříku (druhého nejmenuje)
        ovdovely = re.search(r"\bvdov", f"{z.get('nazev')} {z.get('shrnuti')}", re.I)
        snoubenci = {k for k, r in lide if druh == "O" and not rejstrik and not ovdovely and r in ucastnici.HLAVNI["O"]}
        for k, role in lide:
            o = (P if isinstance(k, int) else R)[k]
            fakta = [str(x) for x in o.get("f") or []]
            if role == "jiné" and volne:
                data = [d for x in fakta if x.lstrip().startswith(znak) for d in [datum(x)]]
                stejne = presne(den) and any(presne(d) and 0 <= (den.od - d.od).days <= (0 if druh == "O" else 7) for d in data)
                partneri = {ucastnici.klic_osoby(x, ns) for x in o.get("partner") or []} | ({k ^ 1} if isinstance(k, int) and k > 1 else set())
                if stejne or partneri & snoubenci:
                    out.append(f"zápis {z.get('klic')}: osoba {k} má roli „jiné“, ale {'údaj ' + znak + ' má stejné datum' if stejne else 'jeho partner tu má hlavní roli'}"
                               f" – nemá být {' nebo '.join(volne)}?")
            elif role == "křtěnec" and den:
                nar = udalosti({0: dict(o, f=fakta)}, 0)["narozeni"]
                if nar and den.od.year - nar.do.year > 12:
                    out.append(f"zápis {z.get('klic')}: křtěnec {k} se narodil už {nar.text} – není to rodič dítěte?")
    return out


def slova_obce(fakty):
    """Slova z faktů, která vypadají jako obec (po „v/z/na/u“ nebo po datu u */†/×): ukáže, jestli chybí obec, nebo tvar."""
    return list(dict.fromkeys(OBEC_RE.findall(" ".join(fakty))))[:4]


def _md_bez_poznamek(name):
    path = os.path.join(DATA, name)
    return re.sub(r"<!--.*?-->", "", open(path, encoding="utf-8-sig").read(), flags=re.S) if os.path.exists(path) else ""


def nefunkcni_odkazy(ns):
    """Odkazy /osoba/…/ v textech pro web na stránku, která není (adresa se mění se jménem a rokem narození): [věta].
    Stejně je hlásí export webu, tady jsou vidět i bez sestavení."""
    P, R = ns.get("P", {}), ns.get("RODINA", {})
    jmena, adresy = {}, set()
    for osoby, adr in zip((P, R), web.adresy_osob(P, ns.get("SAME", {}), R)):
        adresy |= set(adr.values())
        for k, a in adr.items():
            jmena.setdefault(web.slugify(osoby[k]["n"]), []).append(a)
    pribehy = os.path.join(DATA, "pribehy")
    pribehy = [f"pribehy/{f}" for f in sorted(os.listdir(pribehy)) if f.endswith(".md")] if os.path.isdir(pribehy) else []
    je = lambda f: os.path.exists(os.path.join(DATA, f))   # noqa: E731 – web čte starší soubory, jen když nové nejsou
    soubory = ["zajimavosti.md", *(pribehy or ["pribeh.md"]), "web.json",
               *(["verejne_otazky.json"] if je("verejne_otazky.json") else ["otazky_pro_rodinu.md", "archivni_dotazy.md"]),
               "denik.jsonl" if je("denik.jsonl") else "research_log.md"]
    texty = {f: _md_bez_poznamek(f) for f in soubory}
    texty["osoby.py (hypotézy)"] = json.dumps(ns.get("HYPOTEZY", []), ensure_ascii=False, default=str)
    out = []
    for f, text in texty.items():
        for a in dict.fromkeys(web.ODKAZ_OSOBA.findall(text)):
            if a not in adresy:
                navrh = web.adresy_podle_jmena(a, jmena)[:3]
                out.append(f"{f}: /osoba/{a}/" + (f" → asi {' nebo '.join(f'/osoba/{x}/' for x in navrh)}" if navrh else ""))
    return out


def sporne_zijici(ns):
    """Osoby, které web skryje jen kvůli slovu „žijící“ v poznámce, i když data ukazují jinam nebo mlčí: [věta]."""
    out = []
    for k, o in [*ns.get("P", {}).items(), *ns.get("RODINA", {}).items()]:
        y, note, f = o.get("y"), o.get("note"), o.get("f", [])
        if not web.zijici(y, note, f) or web.zijici(y, "", f):
            continue
        if web.davno_mrtvy(y, f):
            out.append(f"osoba {k} ({o.get('n')}): poznámka ji označuje „Žijící“, podle dat už nežije")
        elif not web.ZNACKA_ZIJICI.search(note or ""):
            out.append(f"osoba {k} ({o.get('n')}): slovo „žijící“ v poznámce a žádný rok, podle kterého by šlo poznat, že nežije")
    return out


def ztracene_roky(ns):
    """Osoby, u kterých web v životních datech neukáže letopočet z pole `y`, nebo tam chybí úmrtí uvedené ve faktech: [věta]."""
    out = []
    for k, o in [*ns.get("P", {}).items(), *ns.get("RODINA", {}).items()]:
        y = (o.get("y") or "").strip()
        ukaze = web.years(y)
        narozeni = y.split("†")[0] if y.startswith("*") else ""   # rozmezí narození „* 1652–1657“ web zkracuje na první rok
        chybi = [r for r in re.findall(r"\d{4}", y) if r not in ukaze and r not in narozeni]
        if chybi:
            out.append(f"osoba {k} ({o.get('n')}): „{y}“ → „{ukaze}“")
        elif len(re.findall(r"\d{4}", y)) == 1 and not re.search(r"[†–]", y):
            umrti = next((m[1] for f in o.get("f", []) if (m := re.match(r"\s*†[^;(]*?(\d{4})", str(f)))), None)
            if umrti:
                out.append(f"osoba {k} ({o.get('n')}): „{y}“, ve faktech † {umrti}")
    return out


def co_hledame(ns, P, LINES):
    """Stránka „Co hledáme“: ISSUES (otevřené otázky), otazky_pro_rodinu.md (oddíly podle rodů) a archivni_dotazy.md
    (oddíly podle archivů). Hlídá tvar, data zápisu, zodpovězené otázky a rody bez LINES."""
    warn, R, SAME = [], ns.get("RODINA", {}), ns.get("SAME", {})
    for n, i in enumerate(ns.get("ISSUES", []), 1):
        if isinstance(i, dict):
            k = i.get("k")
            if not i.get("otazka"):
                warn.append(f"ISSUES {n}: chybí „otazka“")
            if i.get("stav", "otevřené") not in ("otevřené", "hypotéza", "vyřešeno"):
                warn.append(f"ISSUES {n}: stav „{i.get('stav')}“ – má být otevřené, hypotéza nebo vyřešeno")
            if k is not None and SAME.get(k, k) not in P and k not in R:
                warn.append(f"ISSUES {n} ({i.get('otazka', '')[:40]}): osoba k={k!r} není v P ani v RODINA")
            text = str(i.get("text", ""))
        elif isinstance(i, (tuple, list)) and len(i) > 1:
            text = str(i[1])
            if not re.match(r"(Vyřešeno|Hypotéza|Otevřené)\s*(\([^)]*\)\s*)?:", text):
                warn.append(f"ISSUES {n} ({str(i[0])[:40]}): převeď na dict(k=…, otazka=…, stav=…, text=…) – "
                            "web ji jinak neumí zařadit k rodu ani poznat stav (reference/data.md)")
        else:
            text = ""
            warn.append(f"ISSUES {n} ({str(i)[:40]}): chybný tvar – má být dict(k=…, otazka=…, stav=…, text=…)")
        if len(text) > 400:
            warn.append(f"ISSUES {n}: text má {len(text)} znaků – na webu ho čte rodina, zkrať na pár vět "
                        "(signatury a snímky patří do deníku)")
    jmena = {k: v[0] for k, v in LINES.items()}
    kmen = lambda t: re.sub(r"[^a-z]", "", unicodedata.normalize("NFKD", t).encode("ascii", "ignore").decode().lower())[:5]
    for name, druh in (("otazky_pro_rodinu.md", "rod"), ("archivni_dotazy.md", "archiv")):
        md = _md_bez_poznamek(name)
        if not md:
            continue
        if re.search(r"\(zapsáno [^)]*\)|deník č\.", md):
            warn.append(f"{name}: datum zápisu nebo číslo deníku („zapsáno …“, „deník č.“) jde na web – smaž ho, "
                        "pořadí určuje rod nebo archiv, ne datum")
        if re.search(r"(?mi)^\s*(?:[-*]|\d+\.).*\b(ODPOVĚZENO|zodpovězeno|vyřešeno)\b", md):
            warn.append(f"{name}: obsahuje zodpovězenou položku – smaž ji, odpověď patří do udaje_od_rodiny.md "
                        "nebo do deníku")
        nadpisy = re.findall(r"(?m)^## +(.+)$", md)
        if druh == "rod":
            nezname = [h for h in nadpisy if not any(kmen(h.split()[0]) == kmen(j.split()[0]) for j in jmena.values())
                       and not re.match(r"(?i)(dokumenty|obecn|celá rodina|ostatní)", h)]
            if nezname:
                warn.append(f"{name}: oddíl {', '.join(f'„{h}“' for h in nezname[:4])} není rod z LINES – web ho nezařadí; "
                            "oddíly = názvy rodů (8–15), nahoře „Dokumenty doma“ a „Obecně“")
        elif nadpisy:
            podle_osob = [h for h in nadpisy if not re.search(r"(?i)archiv|SOA|SOkA|AHMP|ZA |MZA|úřad|fara|muzeum|knihovn", h)]
            if podle_osob:
                warn.append(f"{name}: oddíl {', '.join(f'„{h}“' for h in podle_osob[:3])} nevypadá jako archiv ani úřad – "
                            "oddíly mají být podle archivů (SOA Zámrsk, Matriční úřad …), rod a osobu napiš do odrážky")
    return warn


def zapisy_staveb():
    """Klíče zápisů citované dějinami domů (data/stavby.py → r u držitelů, obyvatel a událostí)."""
    cesta = os.path.join(DATA, "stavby.py")
    if not os.path.exists(cesta):
        return set()
    try:
        D = runpy.run_path(cesta).get("D") or {}
        return {r for s in D.values() for kat in ("udalosti", "drzitele", "obyvatele") for it in s.get(kat, []) for r in it.get("r", [])}
    except Exception:   # noqa: BLE001 – rozbitý soubor hlásí stavby.py kontrola
        return set()


def zajimavosti_bez_rodu():
    """Oddíly zajímavostí bez řádku „Rod:“ i bez <!-- rody: N --> (stejná pravidla jako export_web.py)."""
    path = os.path.join(DATA, "zajimavosti.md")
    if not os.path.exists(path):
        return []
    oddily = re.split(r"(?m)^(?=## )", open(path, encoding="utf-8-sig").read())
    bez = [o.splitlines()[0][3:].strip() for o in oddily if o.startswith("## ")
           and not re.search(r"(?m)^Rod:|<!--\s*rody?\s*:\s*\d|<!--\s*obecn", o)]
    if not bez:
        return []
    return [f"zajimavosti.md: {len(bez)} oddílů bez rodu uvidí každý přístup ({', '.join(f'„{h}“' for h in bez)}) – přidej "
            "pod nadpis „Rod: [Název](/rod/<slug>/)“, nebo u záměrně obecného oddílu komentář <!-- obecná -->"]


_CISLOVKY = {"dva": 2, "dvě": 2, "tři": 3, "čtyři": 4, "pět": 5, "šest": 6, "sedm": 7, "osm": 8}


def pocet_rodu_v_uvodu(cfg, LINES):
    """Úvod webu s napsaným počtem rodů („šest rodů“), který nesedí s LINES. S přístupy nesedí skoro vždy někomu."""
    warn = []
    for t in (cfg.get("uvod") or {}).get("odstavce") or []:
        for m in re.finditer(rf"\b(\d{{1,2}}|{'|'.join(_CISLOVKY)})\s+rod(?:y|ů)\b", str(t), re.I):
            n = _CISLOVKY.get(m.group(1).lower()) or int(m.group(1))
            if LINES and (n != len(LINES) or cfg.get("pristupy")):
                warn.append(f"web.json uvod: „{m.group(0)}“, v datech je rodů {len(LINES)}"
                            + (" a každý přístup jich vidí jinak" if cfg.get("pristupy") else "")
                            + " – piš {pocet_rodu} nebo {rody}, export je doplní podle přístupu (reference/web.md)")
    return warn


# Křestní jména, u kterých koncovka -a/-e neurčí pohlaví: mužská na -a, ženská bez -a/-e a jména mužská i ženská.
JMENA_MUZ = {"Ilja", "Kuba", "Honza", "Jura", "Míla", "Jirka", "Sáva", "Toma", "Ota", "Franta", "Jarda", "Fanda", "Tonda",
             "Vilda", "Uwe", "Luka", "Barnaba", "Kosma"}
JMENA_ZENA = {"Elisabeth", "Elisabet", "Agnes", "Ruth", "Gertrud", "Edith", "Judith", "Judit", "Miriam", "Ingrid", "Dagmar",
              "Carmen", "Margareth", "Margit", "Hedwig", "Theres", "Hildegard", "Karin", "Ester", "Esther", "Adelheid",
              "Brigitt", "Lisbeth", "Elsbeth", "Irmgard", "Mechthild", "Walburg", "Notburg", "Kriemhild", "Beatrix",
              "Lilith", "Sibyl", "Maří", "Máří"}
JMENA_OBOJI = {"Nikola", "Andrea", "Saša", "Sasa", "Luca", "Mika", "Kim", "Jona", "Elia", "Noa"}   # rozhodne příjmení


# „Vrba (křestní jméno nečteno)“, ne „Anna Malá (druhé křestní jméno Marie)“
NEZNAME_KRESTNI = re.compile(r"\((?![^)]*druh[éá])[^)]*(?:křestní[^)]*(?:nečt|nečit|nezn|nezji|chyb|\?)|(?:nečt|nečit|nezn|nezji)\w*\s+křestní)")


def vypada_na_zenu(jmeno):
    """Podle prvního křestního jména (a příjmení na -ová): True žena, False muž, None nejde poznat (zkratka, „N. N.“,
    „neuveden“, „Vrba (křestní jméno nečteno)“, jméno mužské i ženské bez příjmení na -ová, mužské jméno s příjmením na -ová)."""
    slova = re.sub(r"\(.*?\)", "", jmeno or "").split()
    if not slova or "neuveden" in jmeno or NEZNAME_KRESTNI.search(jmeno) or not slova[0].isalpha() or len(slova[0]) < 2:
        return None
    krestni = slova[0]
    zensky_tvar = len(slova) > 1 and slova[-1].endswith("ová")   # Nováková × Novák
    if krestni in JMENA_OBOJI:
        return True if zensky_tvar else None
    if krestni in JMENA_MUZ:
        tip = False
    elif krestni in JMENA_ZENA:
        tip = True
    else:
        tip = krestni[-1] in "aeáé"   # Anna, Marie, Kateřina × Jan, Jiří, Matěj
    return None if zensky_tvar and not tip else tip   # mužské jméno s příjmením na -ová: nelze rozhodnout


def zaznamy_mimo_tabulku(path):
    """Počet nadpisů s datem v deníku vedeném po nadpisech; precteno.py, web ani počet řádků je nevidí."""
    if not os.path.exists(path):
        return 0
    with open(path, encoding="utf-8-sig") as f:
        return sum(bool(re.match(r"#{2,6}\s.*\b(?:\d{4}-\d{2}-\d{2}|\d{1,2}\.\s*\d{1,2}\.\s*\d{4})", l)) for l in f)


ZDROJ_CP = re.compile(r"\([^)]*\b(?:strom|vyprávění|rodin)|\((?:podle |dle |z )?(?:pozemkov\w* knih\w*|kronik\w*|literatur\w*|PK\s*\d)", re.I)
CITACE_MATRIKY = re.compile(r"\([NOZ] \d[^)]*\b(?:pag|str|sn)\.")


def je_predek(p, d):
    """Je číslo p týmž číslem jako d, nebo jeho předkem (Kekuléovo číslo: rodič má číslo děleno dvěma)?"""
    while d > p:
        d //= 2
    return d == p


# Poznámka, která už říká, že je nejistá vazba (ne „povoláním pravděpodobně kovář“).
NAPOJENI = re.compile(r"(?i)napojení|vede přes|\bprob\b|\bvazb|pravděpodobn\w*\s+(?:předek|předk|rodič|syn|dcer|otec|matk|totož)")


def slabsi_clanek(k, P, SAME):
    """Nejbližší potomek na cestě k osobě 1, který není doložený ani od rodiny, nebo None (vazba je pevná)."""
    while k > 1:
        k //= 2
        p = P.get(SAME.get(k, k))
        if p and p.get("st", "unk") in ("prob", "mh", "unk"):
            return SAME.get(k, k)
    return None


def delka_data(tokeny):
    """Kolik prvních slov faktu patří datu („asi 1720“, „květen 1789“, „před XI 1834“)."""
    i = 0
    while i < len(tokeny) and (DATUM_TOKEN.match(tokeny[i]) or i + 1 < len(tokeny)
                               and re.fullmatch(r"(?:I{1,3}|IV|VI{0,3}|IX|XI{0,2})\.?", tokeny[i])
                               and re.fullmatch(r"\d{4}[,;]?", tokeny[i + 1])
                               and not (i and re.fullmatch(r"\d{4}", tokeny[i - 1]))):
        i += 1
    return i


def research_log_stats(path):
    """Počet řádků deníku s číslem nebo textovým ID (1, BA-1, STR-10) a ID, která se opakují (bez ohledu na velikost písmen)."""
    id_re = re.compile(r"^\|\s*(\d+|[A-Za-z][A-Za-z0-9]*-\d+)\s*\|")
    videno, duplicity, radku = {}, set(), 0
    if not os.path.exists(path):
        return radku, []
    with open(path, encoding="utf-8-sig") as f:
        for l in f:
            m = id_re.match(l)
            if not m:
                continue
            radku += 1
            klic = m.group(1).casefold()
            if klic in videno:
                duplicity.add(videno[klic])
            else:
                videno[klic] = m.group(1)
    return radku, sorted(duplicity, key=str.casefold)


STAV_LIMIT = 10 * 1024   # data/STAV.md: vstupní bod sezení, ne historie


def hlidace_bez_programu():
    """Programy hlídačů z .claude/settings.json, které na tomto počítači nejsou: hlídač by se bez upozornění nespustil."""
    try:
        with open(os.path.join(os.path.dirname(DATA), ".claude", "settings.json"), encoding="utf-8-sig") as f:
            skupiny = json.load(f)["hooks"]["PreToolUse"]
        prikazy = [h for s in skupiny for h in s["hooks"] if "hlidac_" in json.dumps(h)]
    except (OSError, ValueError, KeyError, TypeError):
        return []
    chybi = []
    for h in prikazy:
        program = str(h.get("command") or "")
        if not isinstance(h.get("args"), list) and (m := re.match(r'\s*(?:&\s*)?(?:"([^"]+)"|(\S+))', program)):   # tvar se shellem
            program = m[1] or m[2]
        if program and not shutil.which(program) and program not in chybi:
            chybi.append(program)
    return chybi


def main():
    err, warn, info = [], [], []
    vse = "--vse" in sys.argv[1:]

    def vypis(polozky, n, oddelovac="; "):   # výčet v jednom upozornění: prvních n, s --vse všechny
        return oddelovac.join(polozky if vse else polozky[:n]) + ("" if vse or len(polozky) <= n else " …")
    ns = {}
    try:
        zdroj_osob = open(os.path.join(DATA, "osoby.py"), encoding="utf-8-sig").read()
        exec(zdroj_osob, ns)
    except Exception as e:  # noqa: BLE001
        sys.exit(f"CHYBA: data/osoby.py nejde načíst: {e}")
    err += dvojite_klice(zdroj_osob)
    stav_md = os.path.join(DATA, "STAV.md")
    if os.path.exists(stav_md) and os.path.getsize(stav_md) > STAV_LIMIT:
        warn.append(f"data/STAV.md má {os.path.getsize(stav_md) // 1024} kB (nejvýš {STAV_LIMIT // 1024}), čte se na začátku každého sezení: "
                    "v „Rozpracováno“ nech jen poslední předání, výsledky patří do deníku a plán do ukoly.md")
    if bez_programu := hlidace_bez_programu():
        warn.append(f"hlídače v .claude/settings.json se nespustí, Python tu není: {', '.join(bez_programu)} (přeinstalovaný, "
                    "nebo jiný počítač) – oprav je aktualizací projektu: SKILL_DIR/tools/novy_projekt.py <složka projektu>")
    P, SIDE, LINES, SAME = ns.get("P", {}), ns.get("SIDE", []), ns.get("LINES", {}), ns.get("SAME", {})
    zaz = jload("zaznamy.json", [])
    import ucastnici   # účastníci zápisu: kontrola tvaru a odvození vazby zápis ↔ osoba (tools/ucastnici.py)
    for z in zaz:
        for c in ucastnici.over(z, ns) if isinstance(z, dict) else []:
            err.append(f"zápis {z.get('klic')}: {c}")
    ucastnici.dopln_r(ns, zaz)
    svazky, prep, hl = jload("svazky.json", {}), jload("prepisy.json", {}), jload("zvyrazneni.json", {})
    keys = [z.get("klic") for z in zaz]
    dup = {k for k in keys if keys.count(k) > 1}
    if dup:
        err.append(f"zápisy se stejným klíčem: {sorted(dup)}")
    keys = set(keys)
    stare = [z.get("klic") for z in zaz if z.get("druh") == "I"]
    if stare:   # rejstřík není událost: druh = křest/sňatek/úmrtí, rejstrik: true
        warn.append(f"zaznamy.json: {len(stare)} zápisů má druh „I“ (např. {stare[0]}) – nastav druh události (N, O, Z) a "
                    "„rejstrik“: true (zapis.py zaznamy <klíč> - --sloucit; reference/data.md)")
    jine = sorted({z.get("druh") for z in zaz} - {"N", "O", "Z", "B", "S", "J", "I", None})
    if jine:
        warn.append(f"zaznamy.json: neznámý druh {', '.join(map(str, jine))} – platné jsou N, O, Z, B, S, J")

    if 1 not in P:
        err.append("chybí osoba 1 (výchozí osoba rodokmenu)")
    for k, p in P.items():
        if not isinstance(k, int) or k < 1:
            err.append(f"osoba {k!r}: číslo musí být kladné celé číslo")
            continue
        if k > 1 and k // 2 not in P and k not in SAME:
            warn.append(f"osoba {k} ({p.get('n')}): v rodokmenu chybí její dítě {k // 2} – je číslo správně?")
        zena = vypada_na_zenu(p.get("n", "")) if k > 1 else None
        if zena is not None and zena != (k % 2 == 1):
            warn.append(f"osoba {k} ({p.get('n')}): sudé číslo je otec, liché matka, ale jméno vypadá na "
                        f"{'ženu' if zena else 'muže'} – nejsou rodiče prohození?")
        st = p.get("st", "unk")
        if st not in ("doc", "prob", "fam", "mh", "unk"):
            err.append(f"osoba {k}: neznámý stav '{st}'")
        for r in p.get("r", []):
            if r not in keys:
                err.append(f"osoba {k} ({p.get('n')}) cituje neexistující zápis '{r}'")
        if st == "doc" and not p.get("r"):
            warn.append(f"osoba {k} ({p.get('n')}) je 'doc' (doloženo), ale necituje žádný zápis")
    for s in SIDE:
        if s.get("k") not in P:
            err.append(f"boční příbuzný '{s.get('n')}' patří k neexistující osobě {s.get('k')}")
        for r in s.get("r", []):
            if r not in keys:
                err.append(f"boční příbuzný '{s.get('n')}' cituje neexistující zápis '{r}'")
        if not (s.get("t") or "").strip():
            warn.append(f"boční příbuzný '{s.get('n')}' nemá text (t) – na webu bude jen jméno")
    R = ns.get("RODINA", {})
    PARTNERI = ns.get("PARTNERI", [])
    odkazy = ({v for o in R.values() for v in [o.get("otec"), o.get("matka"), *o.get("partner", [])] if isinstance(v, str)}
              | {v for pr in PARTNERI for v in (pr.get("a"), pr.get("b")) if isinstance(v, str)})
    for oid, o in R.items():
        kde = f"RODINA '{oid}' ({o.get('n')})"
        if o.get("sex") not in ("M", "F"):
            err.append(f"{kde}: chybí sex=\"M\" nebo \"F\"")
        if o.get("st", "fam") not in ("doc", "prob", "fam", "mh", "unk"):
            err.append(f"{kde}: neznámý stav '{o.get('st')}'")
        for pole in ("otec", "matka"):
            v = o.get(pole)
            if isinstance(v, str) and v not in R:
                err.append(f"{kde}: {pole} '{v}' není v RODINA")
            elif isinstance(v, int) and not isinstance(v, bool) and (v < 1 or v not in P and v not in SAME):
                err.append(f"{kde}: {pole} {v} – takový předek v P není (1 = výchozí osoba, u jejích dětí)")
        for v in o.get("partner", []):
            if isinstance(v, str) and v not in R or isinstance(v, int) and v not in P and v not in SAME:
                err.append(f"{kde}: partner {v!r} neexistuje")
        if not (o.get("otec") or o.get("matka") or o.get("partner")) and oid not in odkazy:
            warn.append(f"{kde}: není s nikým spojen (chybí otec, matka i partner) – na webu bude jen samostatná stránka; "
                        "nejistého příbuzného raději jako poznámku do SIDE")
        for r in o.get("r", []):
            if r not in keys:
                err.append(f"{kde} cituje neexistující zápis '{r}'")
    for pr in PARTNERI:
        for v in (pr.get("a"), pr.get("b")):
            if isinstance(v, str) and v not in R or isinstance(v, int) and v not in P and v not in SAME or v is None:
                err.append(f"PARTNERI {pr.get('a')!r} × {pr.get('b')!r}: osoba {v!r} neexistuje (číslo z P nebo klíč z RODINA)")
    warn += kekule(P, SAME) + taz_osoba(P, SAME) + role_v_zapisech(ns, zaz)
    for a, c in SAME.items():
        if isinstance(a, int) and isinstance(c, int) and (je_predek(a, c) or je_predek(c, a)):
            err.append(f"SAME: {a} -> {c}, ale jedno číslo je předkem druhého – osoba by byla svým vlastním předkem")
        elif c not in P:
            err.append(f"SAME: {a} -> {c}, ale osoba {c} neexistuje")
        elif not P[c].get("n") or P[c]["n"] in ("?",) or P[c]["n"].startswith(("otec neuveden", "matka neuvedena")):
            err.append(f"SAME: {a} -> {c}, ale osoba {c} je zástupná (bez jména) – alias musí ukazovat na skutečnou osobu")
    for k in LINES:
        if k not in range(8, 16):
            err.append(f"LINES: rod {k} – rody mají čísla 8 až 15 (pradědečci a prababičky)")
    nazvy = {}
    for k, v in sorted(LINES.items()):
        nazvy.setdefault(str(v[0]).strip().lower(), []).append(k)
    for n, ks in nazvy.items():
        if len(ks) > 1:
            err.append(f"LINES: rody {', '.join(map(str, ks))} mají stejný název „{LINES[ks[0]][0]}“ – rozliš je "
                       "(např. „Novákové z Holic“ a „Novákové z Chrudimi“), web by je jinak nerozlišil")
    docs_k = [d for d in jload("dokumenty.json", []) if isinstance(d, dict)]
    from pohled import _slug as slug_pristupu   # stejné id přístupu jako export
    ids_pristupu = {"vse"} | {slug_pristupu(p.get("nazev") or "") or f"pristup-{i}"
                              for i, p in enumerate(jload("web.json", {}).get("pristupy") or [], 1) if isinstance(p, dict)}
    try:
        from pohled import nacti_pristupy, nesedici_rody
        ns_p = dict(ns)
        for k, v in (("P", {}), ("SIDE", []), ("LINES", {}), ("ISSUES", []), ("HYPOTEZY", []), ("SAME", {}), ("RODINA", {}), ("PARTNERI", [])):
            ns_p.setdefault(k, v)
        for p in nacti_pristupy(jload("web.json", {})) or []:
            warn += nesedici_rody(ns_p, p)
    except SystemExit as e:   # chybné nastavení přístupů hlásí export a brána
        warn.append(f"přístupy: {e}")
    for d in docs_k:
        if not (d.get("popis") or "").strip():
            warn.append(f"dokument {d.get('img')} nemá popis – na webu bude bez popisku")
        # doklady s rodnými čísly (reference/soukromi.md): rc, zacerneno, pristupy
        for pole in ("rc", "zacerneno", "osoby"):
            for r in d.get(pole) or []:
                if not (r in P or r in R):
                    err.append(f"dokument {d.get('img')}: {pole} – osoba {r!r} není v P ani v RODINA")
        for pid in d.get("pristupy") or []:
            if pid not in ids_pristupu:
                err.append(f"dokument {d.get('img')}: pristupy – přístup „{pid}“ ve web.json není (jsou: {', '.join(sorted(ids_pristupu))})")
        if "rc" not in d and (d.get("druh") in ("rodny_list", "oddaci_list", "umrtni_list", "domovsky_list", "obcansky")
                              or re.search(r"rodn[ýé] list|oddací list|úmrtní list|rodné číslo|občansk", d.get("popis") or "", re.I)):
            warn.append(f"dokument {d.get('img')}: doklad – vyplň \"rc\": [osoby, jejichž rodné číslo na něm je] (i prázdný "
                        "seznam, když RČ nemá); doklad s RČ žijícího se zveřejní až po úmrtním listu nebo začernění "
                        "(vyrez.py --zacernit)")
        if isinstance(d, dict) and d.get("img") and not os.path.exists(os.path.join(ROOT, "vyrezy", d["img"] + ".jpg")):
            warn.append(f"dokument {d.get('img')}: chybí vyrezy/{d['img']}.jpg – na webu se nezobrazí "
                        "(originál z dokumenty/ zmenši do vyrezy/, reference/data.md)")
    for i, x in enumerate(ns.get("ISSUES", [])):
        if not (isinstance(x, (str, dict)) or (isinstance(x, (tuple, list)) and len(x) == 2
                                       and all(isinstance(y, str) for y in x))):
            err.append(f"ISSUES[{i}]: má být text, nebo dvojice (\"Otázka\", \"Stav…\"), ne {type(x).__name__} "
                       f"{str(x)[:60]} – export webu by na tom spadl")
    for i, h in enumerate(ns.get("HYPOTEZY", [])):
        if not isinstance(h, dict):
            err.append(f"HYPOTEZY[{i}]: má být dict(rod=…, nadpis=…, text=…, polozky=[…], zaznamy=[…]), ne "
                       f"{type(h).__name__} {str(h)[:60]} – na webu by se nezobrazila (reference/data.md)")
        elif any(not (isinstance(x, (tuple, list)) and len(x) == 2) for x in h.get("polozky", [])):
            err.append(f"HYPOTEZY[{i}]: každá položka v „polozky“ má být dvojice (\"jméno\", \"text\") – export by spadl")
    for k, t in jload("prepisy.json", {}).items():
        if not isinstance(t, dict):
            err.append(f"prepisy.json „{k}“: má být {{\"orig\": …, \"cs\": …}}")
            continue
        nezname = sorted(set(t) - {"orig", "cs"})
        if nezname:
            warn.append(f"prepisy.json „{k}“: neznámý klíč {', '.join(nezname)} – web čte jen „orig“ (přepis) "
                        "a „cs“ (překlad), text se nezobrazí")
        elif not (t.get("cs") or "").strip():
            warn.append(f"prepisy.json „{k}“: chybí překlad („cs“)")

    cited = ({r for p in list(P.values()) + list(R.values()) for r in p.get("r", [])} | {r for s in SIDE for r in s.get("r", [])}
             | {r for h in ns.get("HYPOTEZY", []) if isinstance(h, dict) for r in h.get("zaznamy", [])}
             | zapisy_staveb())
    for k, sv in svazky.items():
        if not isinstance(sv, dict):
            err.append(f"svazek {k}: má být objekt {{\"archiv\": …, \"svazek\": …}}")
        elif isinstance(sv.get(k), dict):
            err.append(f"svazek {k}: údaje jsou vnořené ještě jednou pod klíčem „{k}“ – oprav: zapis.py svazky {k} "
                       "<vstup jen s poli svazku> --prepsat")
        elif not str(sv.get("svazek") or "").strip():
            warn.append(f"svazek {k}: chybí pole „svazek“ (signatura a obsah knihy) – na kartě zápisu bude prázdné")
    for z in zaz:
        k = z.get("klic", "?")
        if "pricina_umrti" in z:
            cause = z["pricina_umrti"]
            if z.get("druh") != "Z" or not isinstance(cause, dict):
                err.append(f"zápis {k}: příčina úmrtí musí být objekt u zápisu druhu Z")
            else:
                stav = cause.get("stav")
                if stav not in ("uvedena", "necitelna", "nevyplnena", "bez_rubriky"):
                    err.append(f"zápis {k}: neznámý stav příčiny úmrtí '{stav}'")
                for f in ("puvodni", "cesky", "jistota", "poznamka"):
                    if f in cause and not isinstance(cause[f], str):
                        err.append(f"zápis {k}: příčina úmrtí – '{f}' musí být text")
                if stav == "uvedena" and not all(isinstance(cause.get(f), str) and cause[f].strip()
                                                 for f in ("puvodni", "cesky", "jistota")):
                    err.append(f"zápis {k}: uvedená příčina úmrtí potřebuje původní výraz, český překlad a jistotu")
                if "jistota" in cause and cause["jistota"] not in ("doc", "prob"):
                    err.append(f"zápis {k}: jistota čtení příčiny úmrtí musí být 'doc' nebo 'prob'")
                if stav in ("necitelna", "nevyplnena", "bez_rubriky") and cause.get("cesky"):
                    err.append(f"zápis {k}: příčina úmrtí ve stavu '{stav}' nemá mít český překlad")
                if stav in ("nevyplnena", "bez_rubriky") and cause.get("puvodni"):
                    err.append(f"zápis {k}: příčina úmrtí ve stavu '{stav}' nemá mít původní výraz")
        for f in ("klic", "druh", "datum", "nazev", "shrnuti"):
            if not z.get(f):
                err.append(f"zápis {k}: chybí pole '{f}'")
        if z.get("svazek") and z["svazek"] not in svazky:
            err.append(f"zápis {k}: svazek '{z['svazek']}' není v data/svazky.json")
        if z.get("ukazka"):   # vymyšlený zápis ukázkové rodiny – nemá snímek ani přepis
            continue
        sv = svazky.get(z.get("svazek", ""))
        sv = sv if isinstance(sv, dict) else None
        if not z.get("odkaz") and not (sv or {}).get("url") and not (sv and not sv.get("portal")):
            # svazek bez „portal“ = doklad od rodiny nebo z badatelny, online odkaz nemá (#37)
            warn.append(f"zápis {k}: chybí odkaz na snímek (pole 'odkaz')")
        if not os.path.exists(os.path.join(ROOT, "vyrezy", k + ".jpg")):
            warn.append(f"zápis {k}: chybí výřez vyrezy/{k}.jpg")
        elif k not in hl:
            warn.append(f"zápis {k}: chybí rámeček (tools/ramecek.py)")
        if k not in prep:
            warn.append(f"zápis {k}: chybí přepis a překlad v data/prepisy.json")
        if k not in cited:
            warn.append(f"zápis {k}: necituje ho žádná osoba (doplnit do 'r' u osoby, bočního příbuzného nebo položky stavby)")
    for k, v in prep.items():   # web čte jen „orig“ a „cs“ – jiné pole (třeba „preklad“) by tiše chybělo (#74)
        if not isinstance(v, dict):
            err.append(f"přepis {k}: má být objekt {{\"orig\": …, \"cs\": …}}")
            continue
        jine = sorted(set(v) - {"orig", "cs"})
        if jine:
            warn.append(f"přepis {k}: pole {', '.join(jine)} web nezobrazí – přepis patří do „orig“, překlad do „cs“")
        for pole, co in (("orig", "přepis originálu"), ("cs", "český překlad")):
            if not str(v.get(pole) or "").strip():
                warn.append(f"přepis {k}: chybí {co} (pole „{pole}“) – na webu bude prázdný")

    znamy = [k for k in range(8, 16) if P.get(k, {}).get("st") in ("doc", "prob")]
    chybi = [f"{k} ({P[k].get('n', '?')})" for k in znamy if k not in LINES]
    if chybi:   # bez LINES web neukáže rody ani barvy ve vějíři
        warn.append(f"LINES: chybí rod pro {', '.join(chybi)}"
                    " – jakmile znáš pradědečky a prababičky (8–15), vyplň v data/osoby.py LINES (reference/data.md)")

    warn += co_hledame(ns, P, LINES)
    if jload("web.json", {}).get("pristupy"):   # s víc přístupy vidí oddíl bez rodu každý z nich – často omylem
        warn += zajimavosti_bez_rodu()

    # Časová návaznost: stejná pravidla ukazuje web na stránce Časová osa; ověřený údaj se odškrtne polem overeno.
    for k in sorted(k for k in P if isinstance(k, int)):
        o = P[k].get("overeno")
        if o is None:
            continue
        if not isinstance(o, dict):
            warn.append(f"osoba {k}: overeno má být slovník {{\"pravidlo\": \"proč údaj platí\"}}")
            continue
        for x in o:
            if x not in (platna := (*chronologie.PRAVIDLA, *kontrola_rodiny.PRAVIDLA)):
                warn.append(f"osoba {k}: overeno – neznámé pravidlo '{x}' (platná: {', '.join(platna)})")
    for v in chronologie.kontrola(P, SAME):
        warn.append(f"časová návaznost u osoby {v.k}: {v.text} Pokud údaj platí, přidej k osobě {v.k} "
                    f"do overeno: \"{v.pravidlo}\": \"proč údaj platí\"")
    if web:
        try:
            odkazy, zijici, roky = nefunkcni_odkazy(ns), sporne_zijici(ns), ztracene_roky(ns)
        except (KeyError, TypeError, AttributeError, ValueError):   # chybný tvar osoby hlásí kontroly výš
            odkazy, zijici, roky = [], [], []
        if roky:
            warn.append(f"{len(roky)} osob má v přehledech neúplné roky života – doplň pole y ve tvaru „* 1754 – † 1835“: " + vypis(roky, 10))
        if odkazy:
            warn.append(f"{len(odkazy)} nefunkčních odkazů na osobu v textech pro web (adresa se mění se jménem a rokem narození) – oprav: "
                        + vypis(odkazy, 10))
        if zijici:
            warn.append(f"{len(zijici)} osob web skryje kvůli slovu „žijící“ v poznámce – mluví-li o někom jiném, napiš ho jinak, nebo doplň "
                        "rok; skutečně žijící označ na začátku poznámky „Žijící“ (reference/soukromi.md): " + vypis(zijici, 10))
    # stejnou osobu na dvou číslech bez SAME (tools/graf.py) hlídá kontrola níž („rodina jako graf“), jednou

    mista = jload("mista.json", {})
    vzory = []
    for n, e in mista.items():
        try:
            vzory += [re.compile(e.get("re") or re.escape(n))] if "lat" in e else []
        except re.error:   # špatný výraz hlásí kontrola míst níž
            pass
    # jméno ženy: rodné příjmení, ne „Marie Tesařová (Plíšková)“ (příjmení po sňatku je vidět u manžela)
    for kde, o in [(f"osoba {k}", p) for k, p in P.items()] + [(f"RODINA '{k}'", o) for k, o in ns.get("RODINA", {}).items()]:
        m = re.search(r"\((\w+(?:ová|á))\)\s*$", o.get("n", ""))
        if m:
            warn.append(f"{kde} ({o['n']}): v n je příjmení po sňatku „{m.group(1)}“ – piš jen rodné příjmení "
                        "(neznámé: „(příjmení neznámé)“); příjmení po sňatku je vidět u manžela")
    # soukromí osob (reference/soukromi.md): souhlas žijícího se zveřejněním, ruční „soukrome“, údaj „(soukromé) …“
    for kde, o in [(f"osoba {k}", p) for k, p in P.items()] + [(f"RODINA '{k}'", o) for k, o in ns.get("RODINA", {}).items()]:
        sh = o.get("souhlas")
        if sh is not None:
            if not isinstance(sh, dict) or not str(sh.get("kdo") or "").strip() or not str(sh.get("datum") or "").strip():
                err.append(f"{kde} ({o.get('n')}): souhlas musí mít kdo a datum – "
                           "souhlas={'kdo': 'Jméno', 'datum': 'RRRR-MM-DD', 'rozsah': ['udaje', 'doklady']}; jinak neplatí")
            elif not set(sh.get("rozsah") or []) <= {"udaje", "doklady"}:
                err.append(f"{kde} ({o.get('n')}): souhlas – rozsah zná jen 'udaje' a 'doklady'")
        if "soukrome" in o and not isinstance(o["soukrome"], bool):
            err.append(f"{kde} ({o.get('n')}): soukrome má být True nebo False")
        for f in o.get("f", []):
            if isinstance(f, str) and re.match(r"\s*\(soukrom", f, re.I) and not re.match(r"\s*\(soukromé\) \S", f, re.I):
                warn.append(f"{kde} ({o.get('n')}): soukromý údaj piš přesně „(soukromé) text“ – „{f[:40]}“ se jinak "
                            "ukáže všem")
    muz = lambda k, p: p.get("sex", "M") == "M" if k == 1 else k % 2 == 0   # noqa: E731
    fary = jload("web.json", {}).get("mapa_fary") is True   # stejná volba jako v export_web.py
    schvaleno = jload("web.json", {}).get("mapa_bez_obce_schvaleno") or []   # obec v zápisu nejistá
    if not isinstance(schvaleno, list):
        err.append("web.json: mapa_bez_obce_schvaleno má být seznam čísel osob, např. [370, 586]")
        schvaleno = []
    bez_obce_ok = set()
    for x in schvaleno:
        if isinstance(x, int) and not isinstance(x, bool) or isinstance(x, str) and x.isdigit():
            bez_obce_ok.add(int(x))
        else:
            err.append(f"web.json: mapa_bez_obce_schvaleno obsahuje „{x}“ – má to být číslo osoby")
    bez_mista = [k for k, p in sorted(P.items()) if isinstance(k, int) and p.get("st") == "doc" and p.get("f")
                 and k not in bez_obce_ok
                 and not any(zil_v(vlastni_text([text_pro_misto(f) for f in p["f"]], muz(k, p)), rx, fary) for rx in vzory)]
    if bez_mista:   # mapa na webu ukáže jen obce z data/mista.json, kde osoba sama žila (ne obec matky, fara…)
        seznam = ", ".join(f"{k} {P[k].get('n', '?')}" + (f" [{', '.join(s)}]" if (s := slova_obce(P[k]["f"])) else "")
                           for k in bez_mista)   # všechny – ukázka tří schovala obce, které chyběly
        warn.append(f"mapa: {len(bez_mista)} doložených předků nemá v údajích žádnou svou obec z data/mista.json ({seznam})"
                    " – přidej jejich obce: tools/mista.py pridej \"Obec\", pak tools/mista.py; když obec v zápisu"
                    " nejde určit, přidej číslo osoby do web.json → mapa_bez_obce_schvaleno")

    if mista:
        import mista as mista_mod   # noqa: PLC0415 – vzdálenost míst (tools/mista.py)
        body, vyrazy = {}, {}
        for n, e in mista.items():
            if isinstance(e, dict) and not e.get("hypoteza") and (b := mista_mod.bod(e)):
                try:
                    body[n], vyrazy[n] = b, re.compile(e.get("re") or re.escape(n))
                except re.error:
                    pass
        obce_osoby = {}
        for k, p in P.items():
            if isinstance(k, int) and k not in SAME and isinstance(p.get("f"), list):
                text = vlastni_text([text_pro_misto(str(f)) for f in p["f"]], muz(k, p))
                obce_osoby[k] = {n for n, rx in vyrazy.items() if zil_v(text, rx, fary)}
        daleko_ok = jload("web.json", {}).get("mapa_daleko_schvaleno") or []
        if not isinstance(daleko_ok, list):
            err.append("web.json: mapa_daleko_schvaleno má být seznam obcí nebo „číslo obec“, např. [\"Vídeň\", \"72 Olomouc\"]")
            daleko_ok = []

        def kde(k, rx):   # úryvek údaje, kde obec stojí
            return next((f"{'…' if m.start() > 25 else ''}{f[max(0, m.start() - 25):m.end() + 15]}" for f in map(str, P[k]["f"]) if rx.search(text_pro_misto(f)) and (m := rx.search(f))), "")

        for n, lide in kontrola_rodiny.vzdalene_obce(P, SAME, obce_osoby, body, mista_mod.vzdalenost_km).items():
            lide = [(k, d) for k, d in lide if n not in daleko_ok and f"{k} {n}" not in daleko_ok]
            if lide:
                warn.append(f"mapa: {n} je daleko od ostatních obcí rodiny u předků "
                            + vypis([f"{k} {P[k].get('n')} ({d} km, „{kde(k, vyrazy[n])}“)" for k, d in lide], 10, ", ")
                            + " – nejde o jinou obec stejného jména, knihu, příjmení nebo cizí obec v údaji? Oprav údaj nebo re v mista.json; když tam opravdu žili, přidej "
                            f"„{n}“ (nebo jen „{lide[0][0]} {n}“) do web.json → mapa_daleko_schvaleno")

    def kmeny(s):   # první 4 písmena slov bez diakritiky; text v závorce se nepočítá
        s = "".join(c for c in unicodedata.normalize("NFD", re.sub(r"\(.*?\)", "", s).lower())
                    if not unicodedata.combining(c))
        return {w[:4] for w in re.findall(r"[a-z]{3,}", s)}

    obce = []   # všechny platné výrazy obcí, i bez souřadnic (vzory výš jsou jen obce na mapě)
    for n, e in mista.items():
        try:
            obce.append(re.compile(e.get("re") or re.escape(n)))
        except re.error:
            pass

    def bez_obce(f):   # „× 1950 Holice Karel Hrubý“ → bez obce hned za datem (Holice ≠ Holický), jméno zůstane
        i = re.match(r"×[\s\d.,?/–-]*", f).end()
        for rx in obce:
            m = rx.match(f, i)
            if m and m.end() > i:
                return f[:i] + " " + f[re.compile(r"\w*").match(f, m.end()).end():]
        return f

    def neznamy(p):   # jako placeholder() v export_web.py
        return p.get("n", "").startswith(("otec neuveden", "matka neuvedena")) or p.get("n", "") in ("", "?")

    # vazba na původní strom (ged/uid z ged_import.py) – pro sloučení s MyHeritage (ged_export.py --rozdil)
    gedy = {}
    for k, p in P.items():
        g = p.get("ged")
        if g is None:
            continue
        if not isinstance(g, str) or not re.fullmatch(r"@[^@\s]+@", g):
            err.append(f"osoba {k}: ged {g!r} není ID osoby z GEDCOM (tvar @I123@)")
            continue
        gedy.setdefault(g, []).append(k)
    for g, ks in gedy.items():
        hlavni = {SAME.get(k, k) for k in ks}
        if len(hlavni) > 1:
            warn.append(f"osoby {', '.join(map(str, sorted(ks)))} mají stejné ged {g} – jde o tutéž osobu (pak SAME), "
                        "nebo je jedno ID špatně")
    if gedy:
        bez = sorted(k for k, p in P.items() if isinstance(k, int) and k not in SAME and not neznamy(p) and not p.get("ged"))
        if bez:
            info.append(f"{len(bez)} osob bez vazby na původní strom (ged) – nově zjištěné, při sloučení s MyHeritage "
                        f"budou nové osoby: {', '.join(map(str, bez[:20]))}{' …' if len(bez) > 20 else ''}")
    try:
        rod = kontrola_rodiny.Rodina(ns, zaz, prep if isinstance(prep, dict) else {})
        jine, chybejici = kontrola_rodiny.jina_matka(rod), kontrola_rodiny.nezalozeni(rod, neznamy)
    except (KeyError, TypeError, AttributeError, ValueError):   # chybný tvar osoby nebo zápisu hlásí kontroly výš
        jine, chybejici = [], []
    for k, r, ve_stromu, v_krtu in jine:
        warn.append(f"osoba {k}: křest {r} jmenuje matku „{v_krtu}“, ve stromu je {ve_stromu} – není to křest jmenovce? Ověř na snímku; "
                    f"platí-li obojí, přidej k osobě {k} do overeno: \"matka-ve-krtu\": \"proč údaj platí\"")
    for k, kdo, jmeno, kde in chybejici:
        warn.append(f"osoba {k}: {kde} jmenuje {'otce' if kdo == 'otec' else 'matku'} „{jmeno}“, ve stromu chybí – založ osobu {2 * k + (kdo == 'matka')}, "
                    f"nebo přidej k osobě {k} do overeno: \"nezalozeni-rodice\": \"proč ji nezakládat\"")
    slabe = {}   # předek je doložený jen tak dobře jako nejslabší článek řetězu k osobě 1 (reference/matriky.md)
    for k, p in P.items():
        if isinstance(k, int) and k > 1 and k not in SAME and p.get("st") in ("doc", "fam") \
                and not NAPOJENI.search(p.get("note") or ""):
            for misto in [k] + sorted(a for a, c in SAME.items() if c == k and isinstance(a, int)):   # i druhé místo ve stromu
                d = slabsi_clanek(misto, P, SAME)
                if d:
                    slabe.setdefault(d, []).append(f"{k}" if misto == k else f"{k} (jako {misto})")
    if slabe:
        info.append(f"{len({x.split()[0] for ks in slabe.values() for x in ks})} předků je doc nebo fam, ale k osobě 1 vedou přes slabší článek, takže "
                    "jejich napojení je jen pravděpodobné – napiš to do note („napojení pravděpodobné, vede přes …“): "
                    + vypis([f"přes {d} ({P[d].get('n')}, {P[d].get('st', 'unk')}): "
                             + vypis(sorted(ks, key=lambda x: int(x.split()[0])), 10, ", ") for d, ks in sorted(slabe.items())], 5))
    try:
        from jmena import KRESTNI, bez_diakritiky   # noqa: PLC0415
    except ImportError:   # test nebo ruční kopie jen s kontrola.py: bez seznamu jmen
        KRESTNI, bez_diakritiky = {}, str

    znama = {bez_diakritiky(t) for cz, tvary in KRESTNI.items() for t in (cz, *tvary.split())}

    def krestni(slovo):
        return bez_diakritiky(slovo.strip(".(?)")) in znama

    bez_carky, mimo_mista = [], []
    s_roz = [f"{k} ({p['n']})" for k, p in P.items() if re.search(r"(?<!\w)roz(?:\.|ená\b)", p.get("n") or "")]
    if s_roz:
        warn.append("jméno s „roz.“ – do n patří jen rodné příjmení, příjmení po muži do faktu „provd. …“ "
                    "(jinak se v exportu GEDCOM dostane mezi křestní jména): " + vypis(s_roz, 10, ", "))
    for k, p in P.items():   # sňatek „× Jméno“ má jmenovat partnera na sousedním čísle (k ^ 1, SAME vzít v úvahu)
        satky = [kmeny(bez_obce(f)) for f in p.get("f", []) if isinstance(f, str) and f.startswith("×")]
        satky = [s for s in satky if s]
        if not isinstance(k, int) or not satky:
            continue
        kandidati = {k ^ 1} | {a ^ 1 for a, c in SAME.items() if c == k and isinstance(a, int)}
        partneri = {sp for sp in {SAME.get(sp, sp) for sp in kandidati} if sp in P and not neznamy(P[sp])}
        if partneri and not any(kmeny(P[sp].get("n", "")) & s for sp in partneri for s in satky):
            sp = min(partneri)
            warn.append(f"osoba {k} ({p.get('n')}): žádný sňatek (×) nejmenuje partnera {sp} ({P[sp].get('n')})"
                        " – patří sňatek k této osobě, je číslo správně?")
        jmena = set().union(*(kmeny(P[sp].get("n", "")) for sp in partneri)) if partneri else set()
        for f in p.get("f", []):   # „× 1919 Ústí nad Orlicí Josefa Pokorná“ → čárka mezi místem a partnerem
            if not (isinstance(f, str) and f.startswith("×")):
                continue
            tokeny = f[1:].split()   # „× květen 1789 Mikuláš Balvín“ – bez data, ať se měsíc nebere jako místo
            n_data = delka_data(tokeny)
            od = re.match(r"×(?:\s*\S+){%d}" % n_data, f).end()
            od += re.match(r"[\s\d.,?/–-]*(?:[IVX]+\.\s*)?", f[od:]).end()   # „× II. Jméno“: pořadí sňatku není místo
            zbytek = f[od:]
            usek = re.sub(r"\(.*?\)", "", zbytek).split(",")[0].split(";")[0]
            usek = re.sub(r"(?<!\w)(?:čp\.|č\.\s?p\.|č\.)\s*\d+[\w/]*", " ", usek)
            slova = usek.split()
            if slova and krestni(slova[0]):   # „× datum Jméno Příjmení“, „× datum, Jméno …“: místo fakt neuvádí
                continue
            i = next((j for j, w in enumerate(slova) if kmeny(w) & jmena), None)
            if i:
                # návrh = původní text jen s vloženou čárkou (čp. a závorky zůstanou)
                bez_zavorek = re.sub(r"\(.*?\)", lambda m: " " * len(m.group()), f[od:])
                pred = od + re.search(rf"(?<!\w){re.escape(slova[i])}(?!\w)", bez_zavorek).start()
                bez_carky.append(f"{k}: „{f}“ → „{f[:pred].rstrip()}, {f[pred:]}“")
            misto = " ".join(slova[:i] if i is not None else slova)
            # „× asi 1849, Marie Malá (1. manželka)“ – čárka hned za datem a za ní jméno, ne „Řetová, Anna Malá“ ani „Nová Ves“
            bez_mista = (n_data and tokeny[n_data - 1].endswith(",") and len(slova) > 1 and slova[1][:1].isupper()
                         and (slova[0][-1] not in "áéíý" or slova[0] in JMENA_MUZ)
                         and not any(kmeny(x) & jmena for x in re.split(r"[,;]", re.sub(r"\(.*?\)", "", zbytek))[1:]))
            # místo sňatku, které export nenajde v mista.json: obec doplnit, nebo je v „místě“ jméno („Řetová Dorota, …“)
            if misto and not bez_mista and misto[:1].isupper() and not any(rx.search(misto) for rx in obce):
                mimo_mista.append(f"{k}: „{f}“ (místo „{misto}“)")
    if bez_carky:
        warn.append(f"{len(bez_carky)} sňatků bez čárky mezi místem a partnerem (do exportu GEDCOM by se jméno mohlo "
                    "dostat do místa) – oprav v data/osoby.py na „× datum místo, partner“: "
                    + ("; ".join(bez_carky) if "--carky" in sys.argv else vypis(bez_carky, 5)))
    if mimo_mista:
        warn.append(f"{len(mimo_mista)} sňatků s místem, které není v mista.json – export GEDCOM ho nepozná "
                    "(bez čárky místo vynechá, s čárkou vezme text, jak je). Je-li to obec, přidej ji "
                    "(mista.py pridej); je-li v místě jméno nebo jiný text, přepiš fakt na „× datum obec, partner“ "
                    "(nejasné se zeptej uživatele): " + vypis(mimo_mista, 8))
    doplnky = []   # „† 1944 Holice tuberkulóza“ → „† 1944 Holice, tuberkulóza“ (doplněk za místem vždy za čárkou)
    for k, p in P.items():
        for f in p.get("f", []):
            if not (isinstance(f, str) and f[:1] in "*†"):
                continue
            tokeny = f[1:].split()
            i = delka_data(tokeny)
            if i and tokeny[i - 1].endswith(","):
                continue                                   # „* 1890, nemanželský“ – bez místa
            usek = re.split(r",|;|\s[–—]\s(?=[a-záčďéěíňóřšťúůýž])", re.sub(r"\(.*?\)", " ", " ".join(tokeny[i:])))[0]
            usek = re.sub(r"(?<!\w)(?:čp\.|č\.\s?p\.|č\.)\s*\d+[\w/]*", " ", usek)
            slova = usek.split()
            if len(slova) < 2:
                continue
            # doplněk = první slovo s malým písmenem za názvem obce, které není předložka („Holice tuberkulóza“,
            # ne „Ústí nad Orlicí“ ani „v Holicích“); víceslovné obce mají další slova velkým písmenem
            c = next((j for j, w in enumerate(slova) if w[:1].isupper()), None)
            j = next((j for j, w in enumerate(slova) if c is not None and j > c and w[:1].islower()
                      and (w not in PREDLOZKY or j + 1 == len(slova) or slova[j + 1][:1].islower())), None)
            if j is None:
                continue
            misto, zbytek = " ".join(slova[:j]), slova[j:]
            if zbytek and not all(w.isdigit() for w in zbytek):
                doplnky.append(f"{k}: „{f}“ → „… {misto}, {' '.join(zbytek)}“")
    if doplnky:
        warn.append(f"{len(doplnky)} faktů (*, †) s doplňkem za místem bez čárky (v exportu GEDCOM by u obce mimo "
                    "mista.json skončil v místě) – oprav v data/osoby.py na „* datum místo, doplněk“: " + vypis(doplnky, 5))

    # Číslo domu v zápisu: za „čp.“, „č.“, „čís.“, „No“, „N.“, „N°“, „Nro“, „Nr.“, „Haus“, „domu“, v poli „[Dům] …“
    # nebo hned za obcí z mista.json („z Břilic 23“). Datum („5. 1. 1767“, „23. února“, „9. 9bris“), věk, rok
    # ani číslo zápisu, strany či snímku („zápis č. 23“) dům nedokládají.
    mesic = (r"ledna|února|března|dubna|května|června|července|srpna|září|října|listopadu|prosince|"
             r"jänner|januar|feber|februar|märz|april|mai|juni|juli|august|september|oktober|october|november|"
             r"dezember|december|januarii|februarii|martii|aprilis|maii|junii|julii|augusti|septembris|octobris|"
             r"novembris|decembris|[7-9x]bris|10bris|jan|feb|mär|apr|aug|sept?|okt|oct|nov|dez|dec")
    ne_datum = rf"(?!\d|\.\s*(?:\d|(?:{mesic})(?![^\W\d_])))"
    za_cislo = r"(\d+)" + ne_datum
    s_predponou = re.compile(r"(?<![^\W\d_])(?:čp|čís|č|nro|nr|no|n°|n|haus|dům|domu|domě)\.?\s*" + za_cislo, re.I)
    pole_domu = re.compile(r"\[[^\]\n]*(?:dům|domu|haus)[^\]\n]*\]([^\n|\[]*)", re.I)
    po_obci = re.compile(r"\w*,?\s+(\d{1,3})" + ne_datum, re.I)   # číslo hned za obcí, ne rok
    ne_dum = re.compile(r"(?<![^\W\d_])(?:zápis\w*|záznam\w*|stran\w*|str|list\w*|fol|folio|sním\w*|sn|pag)\.?\s*$",
                        re.I)

    def cisla_domu(t):   # každé pole zvlášť, aby se pole „[Dům]“ nepřelilo do dalšího textu
        cisla = {m.group(1) for m in s_predponou.finditer(t) if not ne_dum.search(t[max(0, m.start() - 12):m.start()])}
        cisla |= {c for v in pole_domu.findall(t) for c in re.findall(r"(?<!\d)" + za_cislo, v, re.I)}
        for rx in obce:   # výraz obce se jen hledá, do jiných výrazů se nevkládá (vlastní příznaky a skupiny)
            for m in rx.finditer(t):
                c = po_obci.match(t, m.end())
                if c and m.end() > m.start():
                    cisla.add(c.group(1))
        return cisla
    cisla_zaz = {z.get("klic"): cisla_domu(str(z.get("shrnuti", ""))) | cisla_domu(str(z.get("nazev", ""))) for z in zaz}
    ukazka_zaz = {z.get("klic") for z in zaz if z.get("ukazka")}
    zapisy_osoby = {}   # předek v rodokmenu dvakrát (SAME): zápisy hlavní osoby i všech aliasů
    for k, p in P.items():
        zapisy_osoby.setdefault(SAME.get(k, k), set()).update(p.get("r", []))
    for k, p in P.items():   # čp. z faktů má být v citovaném zápisu
        zapisy = zapisy_osoby.get(SAME.get(k, k), set())
        if p.get("st") != "doc" or not zapisy - ukazka_zaz:   # vymyšlené zápisy ukázky přepis nemají
            continue
        dolozena = set().union(*(cisla_zaz.get(r, set()) | cisla_domu(str(prep.get(r, {}).get("orig", "")))
                                 | cisla_domu(str(prep.get(r, {}).get("cs", ""))) for r in zapisy))
        fakta = [f for f in p.get("f", []) if isinstance(f, str)   # „(podle stromu)“, „(z vyprávění)“ = zdroj označený
                 and not ZDROJ_CP.search(f) and not CITACE_MATRIKY.search(f)]
        for c in sorted(set(re.findall(r"čp\.\s*(\d+)", " ".join(fakta))) - dolozena, key=int):
            warn.append(f"osoba {k} ({p.get('n')}): čp. {c} není v žádném citovaném zápisu – ověřit, "
                        "nebo označit zdroj (strom, vyprávění)")

    for name, e in mista.items():
        if "lat" not in e:
            warn.append(f"místo {name}: nemá souřadnice (spusťte tools/mista.py)")
        try:
            re.compile(e.get("re") or "")
        except re.error as ex:
            err.append(f"místo {name}: špatný výraz '{e.get('re')}': {ex}")

    cfg = jload("web.json", {})
    warn += pocet_rodu_v_uvodu(cfg, LINES)
    # Chybějící přihlašovací otázku nehlásit pořád – ohlídá ji až nasazení (export_web.py --nasazeni).
    ukazka = ("Rodokmen Novákových", "(ukázka", "vymyšlená rodina", "kovárnu v Holicích čp. 112")
    if any(u in json.dumps(cfg, ensure_ascii=False) for u in ukazka) and "Novák" not in P.get(1, {}).get("n", ""):
        warn.append("web.json: jsou v něm ještě ukázkové texty (Novákovi) – nastav název, příběh a kontakt")

    # Citlivé věci, které jdou na web: ISSUES („Co hledáme“), poznámky a fakta osob, boční příbuzní, texty.
    citlive = re.compile(r"sebevra|vzal[a]? si život|oběsil|zastřelil[a]? se|utopil[a]? se|alkohol|vězen|kriminál|"
                         r"rozvod|rozvedl|psychiatr|léčebn|duševn|rakovin|nemanželsk|cizoložst|dluh|exekuc|interrupc|potrat|"
                         r"příčina:", re.I)   # „† 1990 Praha, příčina: …“ – zdravotní údaj

    hranice = datetime.date.today().year - 100   # posledních ~100 let; staré matriční údaje (nemanželské dítě v 18. stol.) nevadí

    def recent(text):   # datum v závorce („Dovětek (3. 11. 2026)“) je datum zápisu poznámky, ne události
        text = re.sub(r"\(\s*\d{1,2}\.\s*\d{1,2}\.\s*\d{4}\s*\)", "", text)
        return any(int(y) >= hranice for y in re.findall(r"\b(19\d\d|20\d\d)\b", text))

    def bez_dat_zapisu(note):   # v poznámkách osob a hypotéz je celé datum z 20xx datum zápisu, ne rok události
        return re.sub(r"\b\d{1,2}\.\s*\d{1,2}\.\s*20\d\d\b|\b20\d\d-\d\d-\d\d\b", "", note)

    def popreno(text, m):   # „nejsou dluhy“, „bez dluhů“, „nebyl rozveden“ – slovo je popřené
        return re.search(r"(?:^|\s)(?:bez|žádn\w*|nejsou|nebyl\w*|neměl\w*|nemá\w*|není)\s+(?:\w+\s+)?$",
                         text[max(0, m.start() - 30):m.start()], re.I)
    schvaleno = [s for s in (cfg.get("citlive_schvaleno") if isinstance(cfg.get("citlive_schvaleno"), list) else [])
                 if isinstance(s, str) and len(s.strip()) >= 3]

    def schvalene(text, m):   # uživatel to na web pustil: v web.json „citlive_schvaleno“ je úryvek textu s tímto slovem
        for s in schvaleno:
            i = text.find(s)
            while i >= 0:
                if i <= m.start() and m.end() <= i + len(s):
                    return True
                i = text.find(s, i + 1)
        return False
    texty = [("ISSUES", i if isinstance(i, str) else " ".join(map(str, i.values() if isinstance(i, dict) else i)))
             for i in ns.get("ISSUES", []) if isinstance(i, (str, tuple, list, dict))]
    for k, p in P.items():
        fakta = " ".join(p.get("f", [])) + " "
        text, doba = fakta + p.get("note", ""), fakta + bez_dat_zapisu(p.get("note", ""))
        roky = [int(y) for y in re.findall(r"\b1[5-9]\d\d|20\d\d\b", p.get("y", "") + " " + doba)]
        mladsi = f" {hranice}" if roky and min(roky) >= 1870 or k < 8 else ""
        texty.append((f"osoba {k}", text + mladsi, doba + mladsi))
    texty += [(f"boční příbuzný {s.get('n')}", s.get("n", "") + " " + s.get("t", "")) for s in SIDE]
    texty += [(f"RODINA {oid}", " ".join(o.get("f", [])) + " " + o.get("note", "") + " " + o.get("y", ""),
               " ".join(o.get("f", [])) + " " + bez_dat_zapisu(o.get("note", "")) + " " + o.get("y", ""))
              for oid, o in R.items()]
    for z in zaz:
        cause = z.get("pricina_umrti")
        if isinstance(cause, dict):
            text = " ".join(str(cause.get(f, "")) for f in ("puvodni", "cesky", "poznamka"))
            texty.append((f"příčina úmrtí {z.get('klic')}", text + " " + str(z.get("datum", ""))))
    for f in ("zajimavosti.md", "pribeh.md", "otazky_pro_rodinu.md", "archivni_dotazy.md"):
        path = os.path.join(DATA, f)
        if os.path.exists(path):
            obsah = open(path, encoding="utf-8-sig").read()
            texty += [(f, odst) for odst in re.split(r"\n\s*\n|\n(?=#)", obsah)]   # odstavce i oddíly „## …“
    story_dir = os.path.join(DATA, "pribehy")
    if os.path.isdir(story_dir):
        for name in sorted(os.listdir(story_dir)):
            if name.endswith(".md"):
                path = os.path.join(story_dir, name)
                obsah = open(path, encoding="utf-8-sig").read()
                texty += [(f"pribehy/{name}", odst) for odst in re.split(r"\n\s*\n|\n(?=#)", obsah)]
    # na web jdou i hypotézy (stránky rodů) a deník
    for h in ns.get("HYPOTEZY", []):   # web ukazuje nadpis, text i položky „jméno – text“ (chybnou položku hlásí kontrola výš)
        if isinstance(h, dict):
            polozky = " ".join(f"{x[0]} {x[1]}" for x in h.get("polozky", [])
                               if isinstance(x, (tuple, list)) and len(x) == 2 and all(isinstance(y, str) for y in x))
            text = f"{h.get('nadpis', '')} {h.get('text', '')} {polozky}"
            texty.append((f"hypotéza {h.get('nadpis', '')}", text, bez_dat_zapisu(text)))
    log = os.path.join(DATA, "research_log.md")
    if os.path.exists(log):   # na web jde celý soubor; v řádku tabulky bez sloupců č. a datum (datum hledání není rok události)
        for n, l in enumerate(open(log, encoding="utf-8-sig"), 1):
            m = re.match(r"^\|\s*(\d+)\s*\|[^|]*\|(.*)$", l)
            texty.append((f"deník ř. {m.group(1)}" if m else f"deník (řádek {n} souboru)", m.group(2) if m else l))
    for kde, text, *doba in texty:   # doba = text, ze kterého se pozná stáří (bez dat zápisu poznámek)
        denik = kde.startswith("deník")   # řádek deníku míchá roky z různých století – rozhoduje jen okolí nálezu
        if not denik and not recent(doba[0] if doba else text):
            continue
        m = next((m for m in citlive.finditer(text) if not schvalene(text, m) and not popreno(text, m)
                  and (not denik or recent(text[max(0, m.start() - 80):m.end() + 80]))), None)
        if m:
            warn.append(f"CITLIVÉ ({kde}): „…{text[max(0, m.start() - 40):m.end() + 40].strip()}…“ – jde na web; "
                        f"zeptej se uživatele, jestli to tam smí být (reference/soukromi.md); když ano, "
                        f"přidej úryvek textu s tím slovem do web.json „citlive_schvaleno“")

    has_story = os.path.exists(os.path.join(DATA, "pribeh.md"))
    if os.path.isdir(story_dir):
        has_story = has_story or any(name.endswith(".md") for name in os.listdir(story_dir))
    if not has_story:
        hlavni = min(LINES) if LINES else 8   # bez LINES rod po meči (otec otce otce)
        jmeno = (LINES[hlavni][0] if LINES else
                 (P.get(8) or P.get(1) or {}).get("n", "").split()[-1:] or ["po meči"])
        jmeno = jmeno if isinstance(jmeno, str) else jmeno[0]
        n = max((k.bit_length() for k in P if isinstance(k, int) and k >= 8 and k >> (k.bit_length() - 4) == hlavni),
                default=0)
        if n >= 6:
            warn.append(f"rod {jmeno} má už {n} generací – je čas napsat příběh rodu "
                        f"(data/pribeh.md, reference/pribehy.md); koncept nejdřív ukaž uživateli v chatu")

    try:   # rodina jako graf (tools/graf.py): věk rodičů 2k a 2k+1, stejná osoba na dvou číslech bez SAME
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import graf
        # věk rodičů a úmrtí rodiče před narozením už hlídá chronologie.py (jde potlačit polem overeno); z graf.py jen dvojníci
        warn += [w for w in graf.predci(P, SAME) if "nejspíš tatáž jako" in w]
    except ImportError:
        pass

    # údaje o procesu (kdo práci udělal, jak se ověřilo, čísla úkolů) v textech pro web – pravidla: reference/zapisy.md
    proces = re.compile(POMOCNIK + r"|\bagent\w*|\bsonnet\b|\bClaude\b|(?:ověřen\w*|čten\w*|přečten\w*) (?:na|z) (?:snímk\w+|výřez\w+|výřezu)"
                        r"|\bvlna \d|\bN\d{1,2}[a-z]\b|\bU-\d{4}\b|čtyř oči|nečteno mnou|mnou ověřen", re.I)
    nalezy = []
    for k, o in P.items():
        for pole, text in [("f", x) for x in o.get("f", [])] + [("note", o.get("note", ""))]:
            for m in proces.finditer(text or ""):
                nalezy.append(f"osoba {k} ({pole}): „{m.group(0)}“")
    for z in zaz.values() if isinstance(zaz, dict) else zaz:
        for pole in ("nazev", "shrnuti"):
            for m in proces.finditer(z.get(pole, "") or ""):
                nalezy.append(f"zápis {z.get('klic', '?')} ({pole}): „{m.group(0)}“")
    if nalezy:
        warn.append(f"{len(nalezy)} výskytů údajů o procesu v textech pro web (kdo práci udělal, jak se ověřilo) – patří jen do front a deníku"
                    f" (reference/zapisy.md); seznam: kontrola.py --proces")
        if "--proces" in sys.argv:
            for n in nalezy:
                print("  proces:", n)

    log = os.path.join(DATA, "research_log.md")
    rows, duplicate_ids = research_log_stats(log)
    if duplicate_ids:
        err.append(f"deník obsahuje duplicitní identifikátory: {', '.join(duplicate_ids)}")
    denik = os.path.join(DATA, "denik.jsonl")   # strukturovaný deník má přednost před starou tabulkou
    if os.path.exists(denik):
        with open(denik, encoding="utf-8-sig") as f:
            rows = sum(1 for radek in f if radek.strip())
    elif not rows and (mimo := zaznamy_mimo_tabulku(log)):
        warn.append(f"deník má {mimo} záznamů pod nadpisy, ale žádný řádek tabulky – tools/precteno.py ani web je neuvidí; "
                    "přepiš je do deníku (tools/denik.py, reference/data.md)")
    print(f"{len(P)} osob, {len(zaz)} zápisů, {len(svazky)} svazků, {rows} řádků deníku")
    for e in err:
        print("CHYBA:", e)
    for w in warn:
        print("upozornění:", w)
    for i in info:
        print("informace:", i)
    if not err and not warn:
        print("Vše v pořádku.")
    sys.exit(1 if err else 0)


if __name__ == "__main__":
    main()
