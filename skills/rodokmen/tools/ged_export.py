#!/usr/bin/env python3
"""Export rodokmenu do GEDCOM 5.5.1 (pro MyHeritage, Gramps, Ancestry a jiné rodokmenové programy).

Použití (z kořene projektu, na Windows `python -I -X utf8 tools/ged_export.py …`):
  python3 -I tools/ged_export.py                  -> pracovni/rodokmen.zip (rodokmen.ged + složka media/ s obrázky)
  python3 -I tools/ged_export.py --slozka         -> pracovni/rodokmen/ (rodokmen.ged + media/ rovnou rozbalené
                                                     – k importu ve Family Tree Builderu nebo Gramps; cesty
                                                     k obrázkům absolutní, FTB relativní nenačte; výřezy
                                                     zápisů i přímo u osoby a zdroj = jeden zápis s výřezem,
                                                     FTB obrázky z citací zahodí; obrázky v plném
                                                     rozlišení ze zdroje/, jako detail na webu)
  python3 -I tools/ged_export.py --bez-obrazku    -> pracovni/rodokmen.ged (jen text, bez odkazů na obrázky)
  … --plne-rozliseni   přidá k zápisům i výřezy v plném rozlišení (zdroje/); s --slozka zbytečné – ta bere
                       plné rozlišení rovnou
  … --cp-v-miste       číslo popisné i do místa události („Holice čp. 112, okres Pardubice, …“) – pro MyHeritage,
                       který adresu (ADDR) u narození, sňatku a úmrtí nezobrazí; ADDR zůstane pro jiné programy
  … --koren <číslo>    jen tato osoba a její předci (např. --koren 3 = maminčina strana); čísla osob zůstanou,
                       výchozí soubor pracovni/rodokmen_koren3.zip
  … --vystup <soubor>  jiný výstup (.zip, s --bez-obrazku .ged, s --slozka složka; ne ve složce web/)
  … --prepsat          přepsat existující výstup (jinak nástroj skončí a nic nezmění; ve složce jen rodokmen.ged
                       a media/ – složku s jinými soubory nepřepíše nikdy)
  … --zijici           i údaje žijících a nedávno zemřelých – jen na výslovné přání uživatele (Claude se předem
                       zeptá); do cizí služby jen s vědomím, že údaje dostane i ona; nikdy na web
  … --rozdil <strom.ged>  sloučení se stromem na MyHeritage: jen nové osoby (bez vazby ged) a kotvy (osoby ze
                       stromu, ke kterým se nové připojují; jméno a data ze stromu) + přehled pracovni/rozdil_zmeny.md
                       (výchozí výstup pracovni/rozdil…); vazbu ged dá ged_import.py --ged-id
  … --se-zmenenymi     s --rozdil i osoby ze stromu s novými zápisy a obrázky (každá = ruční spojení ve FTB)

Čte data/osoby.py, zaznamy.json, svazky.json, prepisy.json, mista.json, dokumenty.json a obrázky z vyrezy/ (zdroje/).
Rodiny odvozuje z Kekulého čísel, fakta (`* 14. 2. 1890 Holice čp. 112`) převádí na události GEDCOM.
Zápis z matriky cituje u události jen tehdy, když sedí druh i rok (křest syna v `r` otce není otcovo narození);
ostatní zápisy cituje u osoby. Žijící zůstanou ve stromu jen jako „Žijící osoba“, zemřelí do 30 let jako „Chráněná
osoba“ (bez údajů). Kotva v --rozdil má i u chráněné osoby jméno a data ze stromu (vrací jen to, co strom už má).
Na konci vypíše souhrn: co v exportu je, co vynechal a co se nepodařilo převést.
"""
import os as _os, sys as _sys; _sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__))); from prikazy import prikaz  # noqa: E402 – příkazy podle systému (tools/prikazy.py)
__doc__ = prikaz(__doc__)
import calendar, datetime, functools, hashlib, json, os, re, shutil, sys, unicodedata, urllib.parse, zipfile
import datumy  # noqa: E402 – čtení dat (tools/datumy.py)

TOOLS = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(TOOLS)
DATA = os.path.join(ROOT, "data")
VYREZY = os.path.join(ROOT, "vyrezy")
ZDROJE = os.path.join(ROOT, "zdroje")

MONTHS = "JAN FEB MAR APR MAY JUN JUL AUG SEP OCT NOV DEC".split()
STATUS = {"doc": "doloženo matrikou", "prob": "pravděpodobné", "fam": "údaj od rodiny",
          "mh": "jen z cizího rodokmenu", "unk": "neznámé"}
QUAY = {"doc": "3", "prob": "2"}
KIND_EVENT = {"N": "BIRT", "O": "MARR", "Z": "DEAT"}
O_JINYCH = re.compile(r"\bvdov\w*\s+po\b[^,;]*|\b(?:svěd[ek]|svědc|družb|družič|oddáv|oddal|příbuzn|bratr|švagr)[^;]*", re.I)   # část údaje „×“ o jiných lidech
PRESNOST = re.compile(r"\b(?:\d+|JAN|FEB|MAR|APR|MAY|JUN|JUL|AUG|SEP|OCT|NOV|DEC)\b")   # den, měsíc, rok: „1 SEP 1885“ je stejně přesné jako „12 SEP 1899“
MARKERS = {"*": "BIRT", "†": "DEAT", "×": "MARR"}
CZ_MONTHS = {m: i for i, ms in enumerate((
    "leden ledna", "únor února", "březen března", "duben dubna", "květen května", "červen června",
    "červenec července", "srpen srpna", "září", "říjen října", "listopad listopadu", "prosinec prosince"))
    for m in ms.split()}
DATE_TOKEN = re.compile(r"^(?:asi|≈\S*|cca|kolem|před|po|mezi|od|a|do|[\d./–-]+\??[,;]?|(?:"
                        + "|".join(CZ_MONTHS) + r")[,;]?)$")
NOT_OCCU = ("dcera", "syn ", "vdova", "vdovec", "bratr", "sestra", "manžel", "nemanžel", "provd", "roz.", "žil",
            "bydl", "zemřel", "narozen", "pohřben", "křtěn", "táž osoba", "otec", "matka", "tchán", "tchyně", "kmotr",
            "svědek", "svědkyně", "poddan")
KREST = r"(?:pokř\.|pokřtěna?\b|křtěna?\b|křest\b)"
POHREB = r"(?:pohř\.|pohřbena?\b|pohřeb\b)"
KREMACE = r"(?:kremace\b|zpopelněna?\b|zpopelnění\b)"
UMRTI = ("DEAT", "BURI", "CREM")   # pohřeb a kremace také znamenají, že osoba nežije
# Povolání v 1. pádě (data.md) podle přípony; „syn uhlíře“ ani „u kováře“ proto nevyhoví
POVOLANI = re.compile(r"(?<![\w-])(?:(?!(?:kalend|invent|olt|m)ář|(?:vlast|dluž|účast|poruč|násled|společ|nájem|svobod)ník)"
                      r"\w+(?:ář|ař|íř|ýř|ník|ářka|ařka|ířka|ýřka)|(?:půl|čtvrt)?(?:sedlák|láník)|voják|myslivec|strojvedoucí|ovčák|pasák|rybák"
                      r"|(?:děl|rol|chalup|náde)nice|podruh|podruhyně|švec|tkadlec|kupec|pastevec|krejčí|mistr|tovaryš|učeň|forman"
                      r"|vozka|učitel|učitelka|ředitel|ředitelka|stavitel|konšel|sládek|porybný|hajný|hospodský|hostinský|hospodyně|ponocný"
                      r"|kočí|čeledín|děvečka|služka|služebná|selka|švadlena|fořt|kaplan|kněz|kantor|inženýr|topič|řidič|šofér"
                      r"|brusič|strojvůdce|montér|správce|nájemce|v domácnosti)(?!\w)", re.I)
NEJISTE = re.compile(r"(?i)\?|(?<!\w)(?:asi|prý|snad|možná|nejspíš|zřejmě|pravděpodobně|ne|nebyla?|není)(?!\w)")
PROTECT_DEATH_YEARS = 30    # nedávno zemřelí (stejná lhůta jako u archivu pro úmrtí)
LIVING_BIRTH_YEARS = 100    # bez úmrtí a narozen v posledních 100 letech = žijící
ZAPIS_PREDEM = 30           # zápis u osoby může být starší než ona nejvýš o generaci (svatba rodičů)
SIDE_MLADSI = 45            # dítě předka zapsané v SIDE bývá až o tolik let mladší
SKRYTY_NAZEV = "Zápis"      # místo názvu zápisu, ve kterém je i chráněná osoba
RECENT_YEARS = 100          # poznámky a příčiny úmrtí jen u lidí starších než ~100 let
CLOUD = ("Google Drive", "Můj disk", "My Drive", "GoogleDrive", "OneDrive", "Dropbox", "iCloud", "Mobile Documents")


# ---------- pomocné ----------

def jload(name, default):
    path = os.path.join(DATA, name)
    if not os.path.exists(path):
        return default
    with open(path, encoding="utf-8-sig") as f:
        return json.load(f)


def load_people():
    ns = {}
    exec(open(os.path.join(DATA, "osoby.py"), encoding="utf-8-sig").read(), ns)
    for name, default in (("P", {}), ("SIDE", []), ("SAME", {})):
        ns.setdefault(name, default)
    return ns


def placeholder(p):
    return p["n"].startswith(("otec neuveden", "matka neuvedena")) or p["n"] in ("", "?")


def is_portrait(key):
    """Portrét osoby = dokument s „portret“ kdekoli v názvu (bez ohledu na diakritiku a velikost písmen) a jednou osobou."""
    name = unicodedata.normalize("NFD", os.path.basename(key))
    return "portret" in "".join(c for c in name if not unicodedata.combining(c)).casefold()


def year(text):
    m = re.search(r"\d{4}", text or "")
    return int(m.group()) if m else None


def chunks(s, n=240):
    """Dlouhý text na kusy pro CONC (GEDCOM 5.5.1 má řádek nejvýš 255 znaků); nedělí u mezery, aby se neztratila."""
    out = []
    while len(s) > n:
        i = n
        while i > n // 2 and (s[i - 1].isspace() or s[i].isspace()):
            i -= 1
        out.append(s[:i])
        s = s[i:]
    return out + [s]


def gtext(level, tag, value):
    out = []
    for k, line in enumerate((value or "").replace("\r", "").split("\n")):
        parts = chunks(line.rstrip())
        head = f"{level} {tag}" if k == 0 else f"{level + 1} CONT"
        out.append(f"{head} {parts[0]}" if parts[0] else head)
        out += [f"{level + 1} CONC {p}" for p in parts[1:]]
    return out


# ---------- data a místa ----------

COUNTRY = re.compile(r"(?:Česko|Česká republika|Czech Republic|Czechia|Čechy|Bohemia|Böhmen|Morava|Moravia|Mähren|"
                     r"Slezsko|Silesia|Slovensko|Slovakia|Rakousko|Austria|Österreich|Německo|Germany|Deutschland|"
                     r"Polsko|Poland|Polska|Rakousko-Uhersko|Austria-Hungary)\b")
REGION = re.compile(r"\b(?:okres|kraj|district|region|Bezirk|Kreis)\b", re.I)


def _day_ok(d, m, y):
    """Den v měsíci existuje (31. 9. ne; 29. 2. jen v přestupném roce)."""
    return 1 <= d <= calendar.monthrange(y, m)[1] if y >= 1 else False


ROMAN = {r: i for i, r in enumerate("I II III IV V VI VII VIII IX X XI XII".split(), 1)}


def _one_date(t):
    t = t.strip().rstrip(",;")
    m = re.fullmatch(r"(\d{1,2}\.\s*)?([IVX]+)\.?\s*(\d{4})", t)       # „XI 1834“, „14. XI. 1834“
    if m and m[2] in ROMAN:
        t = f"{m[1] or ''}{ROMAN[m[2]]}. {m[3]}"
    m = re.fullmatch(r"(?:(\d{1,2})\.\s*)?(\w+)\s+(\d{3,4})", t)       # „14. února 1890“, „únor 1890“
    if m and m[2].lower() in CZ_MONTHS:
        mon = MONTHS[CZ_MONTHS[m[2].lower()]]
        if not m[1]:
            return f"{mon} {m[3]}"
        return f"{int(m[1])} {mon} {m[3]}" if _day_ok(int(m[1]), CZ_MONTHS[m[2].lower()] + 1, int(m[3])) else None
    m = re.fullmatch(r"(\d{1,2})\.\s*(\d{1,2})\.\s*(\d{3,4})", t)
    if m and 1 <= int(m[2]) <= 12 and _day_ok(int(m[1]), int(m[2]), int(m[3])):
        return f"{int(m[1])} {MONTHS[int(m[2]) - 1]} {m[3]}"
    m = re.fullmatch(r"(\d{1,2})\s*[./]\s*(\d{3,4})", t)     # „3/1867“, „8. 1945“ = měsíc a rok
    if m and 1 <= int(m[1]) <= 12:
        return f"{MONTHS[int(m[1]) - 1]} {m[2]}"
    if re.fullmatch(r"\d{3,4}", t):
        return t
    return None


def ged_date(text):
    """České datum → GEDCOM. Vrací (hodnota, převedeno); co nejde převést, je fráze v závorkách."""
    t = re.sub(r"\s+", " ", (text or "").strip())
    if not t:
        return "", True
    t = re.sub(r"^≈\s*", "asi ", t)
    m = re.fullmatch(r"(.+?) ?\?", t)                   # „1720?“, „14. 2. 1890?“ – nejisté datum
    if m and _one_date(m[1]):
        return f"ABT {_one_date(m[1])}", True
    m = re.fullmatch(r"(\d{3,4}) ?[–-] ?(\d{3,4})", t)  # „1890–1895“
    if m:
        return f"BET {m[1]} AND {m[2]}", True
    m = re.fullmatch(r"(?:mezi|od) (.+?) (?:a|do|–|-) (.+)", t)
    if m and _one_date(m[1]) and _one_date(m[2]):
        return f"BET {_one_date(m[1])} AND {_one_date(m[2])}", True
    m = re.fullmatch(r"po (.+?) a před (.+)", t)        # „po VII 1807 a před IV 1822“
    if m and _one_date(m[1]) and _one_date(m[2]):
        return f"BET {_one_date(m[1])} AND {_one_date(m[2])}", True
    for pre, tag in (("asi ", "ABT"), ("cca ", "ABT"), ("kolem ", "ABT"), ("před ", "BEF"), ("po ", "AFT")):
        if t.startswith(pre) and _one_date(t[len(pre):]):
            return f"{tag} {_one_date(t[len(pre):])}", True
    v = _one_date(t)
    if v:
        return v, True
    return "(" + t.replace("(", "").replace(")", "") + ")", False


class Places:
    """Obce z mista.json (výraz `re`) → název pro PLAC a souřadnice."""

    def __init__(self, mista):
        self.items = []
        for name, e in mista.items():
            if e.get("hypoteza") or e.get("dum"):   # dům na mapě není obec, čp. jde do adresy
                continue
            try:
                rx = re.compile(e.get("re") or re.escape(name))
            except re.error:
                continue
            self.items.append((name, e, rx))

    def find(self, text):
        """Nejdřívější (při shodě nejdelší) nalezená obec → (název, záznam, text bez celých slov názvu)."""
        best = None
        for name, e, rx in self.items:
            m = rx.search(text)
            if m and (best is None or (m.start(), -(m.end() - m.start())) < (best[0], -best[1])):
                best = (m.start(), m.end() - m.start(), name, e)
        if not best:
            return None, None, text
        s, e = best[0], best[0] + best[1]
        while s > 0 and text[s - 1].isalnum():     # „Holic“ v „Holicích“ – odebrat celé slovo
            s -= 1
        while e < len(text) and text[e].isalnum():
            e += 1
        # první slovo názvu před shodou („Horní |Branná“ při výrazu „Branná“) – jen slovo, které v názvu obce je
        m = re.search(r"(\w+)\s+$", text[:s])
        if m and m[1] in best[2].split():
            s = m.start()
        # zbytek víceslovného názvu, který výraz `re` nezachytil („Nový Hradec| Králové“, „Buk| u Prachatic“)
        e += re.match(r"(?:\s+(?:(?:u|nad|pod|na)\s+)?[A-ZÁČĎÉĚÍŇÓŘŠŤÚŮÝŽ][a-záčďéěíňóřšťúůýž]+)*", text[e:]).end()
        return best[2], best[3], re.sub(r"\s+", " ", text[:s] + " " + text[e:]).strip()

    @staticmethod
    def plac(name, e):
        """Plný název z OpenStreetMap (bez PSČ), když začíná názvem obce; jinak jen název."""
        parts = [p.strip() for p in (e.get("osm") or "").split(",") if p.strip()]
        parts = [p for p in parts if not re.fullmatch(r"\d{3} ?\d{2}", p)]
        return ", ".join(parts) if parts and parts[0] == name else name


def _stems(text):
    """První 4 písmena slov bez diakritiky (jako kmeny() v kontrola.py): Dorota ~ Dorotha, Novák ~ Nováková."""
    s = "".join(c for c in unicodedata.normalize("NFD", text.lower()) if not unicodedata.combining(c))
    return {w[:4] for w in re.findall(r"[a-z]{3,}", s)}


def parse_fact(fact, places, partner_names=()):
    """„* 14. 2. 1890 Holice čp. 112 (pozn.)“ → událost. Vrací dict nebo None (fakt bez značky)."""
    fact = fact.strip()
    tag = MARKERS.get(fact[:1])
    if not tag:
        return None
    tokens = re.sub(r"(\d)\(\?\)", r"\1 (?)", fact[1:]).split()   # „1913(?)“ = „1913 (?)“
    i, unsure = 0, False
    def roman(j):      # římský měsíc jen s rokem hned za ním („V 1774“), jinak je to předložka („V Holicích“, „V 101 letech“)
        return (j + 1 < len(tokens) and tokens[j].rstrip(".") in ROMAN and re.fullmatch(r"\d{4}\??[,;]?", tokens[j + 1])
                and not (j and re.fullmatch(r"\d{4}\??", tokens[j - 1])))   # za celým rokem už měsíc nezačíná
    def nxt_date(j):   # samotné „–“ nebo „(?)“ patří k datu, jen když za ním datum pokračuje („a před 1822“ také)
        j += j < len(tokens) and tokens[j - 1] == "a" and tokens[j] == "před"
        return j < len(tokens) and (roman(j) or DATE_TOKEN.match(tokens[j]) and re.search(r"\d", tokens[j]))
    while i < len(tokens) and (roman(i) or DATE_TOKEN.match(tokens[i]) and (tokens[i] not in ("–", "-", "a", "do") or nxt_date(i + 1))
                               or tokens[i] in ("(?)", "?") and i and nxt_date(i + 1)):
        unsure |= tokens[i] in ("(?)", "?")              # „21. (?) 11. 1837“ – část data čtená nejistě
        i += 1
        if tokens[i - 1].endswith((",", ";")):           # „† 1972, 84 let“ – za čárkou už datum nepokračuje
            break
    if i and i < len(tokens) and tokens[i] == "(?)":     # „† 29. 11. 1830 (?) – …“
        unsure, i = True, i + 1
    date_text = " ".join(t for t in tokens[:i] if t not in ("(?)", "?")).rstrip(",;")
    if i and tokens[i - 1].endswith(";"):
        tokens[i:i] = [";"]                                   # „† před 1785; jméno …“ – oddělovač doplňku
    rest = " ".join(tokens[i:])
    date, ok = ged_date(date_text)
    notes = (["datum čteno nejistě"] if unsure else []) + [n.strip() for n in re.findall(r"\(([^)]*)\)", rest) if n.strip()]
    rest = re.sub(r"\s*\([^)]*\)", "", rest)
    if i and tokens[i - 1].endswith(",") and re.match(r"pohřb|pohřeb", rest):
        rest = ", " + rest                                    # „† 1954, pohřben v Holicích“: místo úmrtí neznáme
    head, comma, extra = (re.split(r"(,|;|\s[–—]\s(?=[a-záčďéěíňóřšťúůýž]))", " " + rest, maxsplit=1) + ["", ""])[:3]   # oddělovač doplňku: čárka
    comma = comma.strip()                                                               # (i „;“ a „ – “ ze starších dat)
    segs = [x.strip() for x in extra.split(",")] if comma else []
    hier = []   # „Holice, okres Pardubice, Česko“ z importu stromu (ged_import.py) – správní celky, ne poznámka
    ci = next((i for i, x in enumerate(segs) if COUNTRY.match(x)), None)
    if ci is not None:
        m = COUNTRY.match(segs[ci])
        hier = segs[:ci] + [m.group().strip()]
        segs = ([segs[ci][m.end():].strip()] if segs[ci][m.end():].strip() else []) + segs[ci + 1:]
    else:
        while segs and REGION.search(segs[0]):
            hier.append(segs.pop(0))
    extra = ", ".join(segs)
    addr = None
    m = re.search(r"(?<!\w)(?:čp\.|č\.\s?p\.|č\.)\s*(\d+(?:/\d+)?\w*)", head)   # „č. 23“ ve starších zápisech = číslo domu
    if m:
        addr = "čp. " + m[1]
        head = head[:m.start()] + " " + head[m.end():]
    partner_found = False
    if tag == "MARR":
        for pn in partner_names:
            if pn and pn in head:
                head = head.replace(pn, " ")
                partner_found = True
        # jen část jména („Týniště Dorota“, jiný tvar příjmení): místo končí před prvním slovem jména partnera
        hlavni = {s for pn in partner_names for s in _stems(re.sub(r"\([^)]*\)", "", pn or ""))}
        stems = {s for pn in partner_names for s in _stems(re.sub(r"\((?!\w+\))[^)]*\)", "", pn or ""))}   # i „Markéta (Margareta)“
        words = head.split()
        # partner je až za čárkou („Svatá Helena, Anna Malá“): slovo názvu obce ani jméno ze závorky místo neukončí
        za_carkou = any(_stems(x) & stems for x in segs)
        obec = set((places.find(head)[0] or "").split()) if za_carkou else set()
        cut = next((j for j in range(len(words)) if words[j] not in obec and _stems(words[j]) & (hlavni if za_carkou else stems)
                    and (j or places.find(words[0])[0] is None)), None)   # „× 1823 Barbora“ – bez místa
        if cut is not None:
            head, partner_found = " ".join(words[:cut]), True
        head = re.sub(r"(?:^|\s+)(?:s|se)(?:\s+(?:s|se))*\s*$", "", head.rstrip())      # „Holice s Josefou …“
        if segs and not partner_found:   # „× 1919 Ústí nad Orlicí, Josefa Pokorná, vdova“: za čárkou partner
            j = next((j for j, x in enumerate(segs) if _stems(x) & stems), 0)   # „Praha, kostel …, Josefa Raatzová“
            za = segs[j].partition(";")[2].strip()   # „…, Josefa Pokorná; tehdy krejčí“ – doplněk za středníkem zůstane
            extra = ", ".join(segs[:j] + ([za] if za else []) + segs[j + 1:])
        notes = [n for n in notes if n.strip() != "?"]   # „Rosálie Skeržiková (?)“ – nejisté jméno partnera
    head = re.sub(r"\s+", " ", head).strip()
    tail, unclear = "", False
    if tag != "MARR":   # „Arbenitz (?)“ – samotný otazník by v poznámce nic neřekl
        notes = ["nejisté čtení" if n.strip() == "?" else n for n in notes]
    if tag != "MARR":   # „Kluky čp. 7 na souchotiny“, „Holice tuberkulóza“: doplněk bez čárky za názvem obce
        head, tail = split_tail(head)
    cause = ""   # příčina úmrtí jen výslovně „příčina: …“ (za čárkou nebo v závorce) – jinak poznámka, nehádá se
    if tag == "DEAT":
        rx = re.compile(r"(?i)příčina:\s*([^,;()]+)")
        for src in ("extra", "tail", "notes"):
            vals = notes if src == "notes" else [extra if src == "extra" else tail]
            for j, v in enumerate(vals):
                m = rx.search(v)
                if m and not cause:
                    cause = m[1].strip()
                    rest = re.sub(r"^[\s,;]+|[\s,;]+$", "", v[:m.start()] + v[m.end():])
                    rest = re.sub(r"\s*[,;]\s*[,;]\s*", ", ", rest)
                    if src == "notes":
                        vals[j] = rest
                    elif src == "extra":
                        extra = rest
                    else:
                        tail = rest
        notes = [n for n in notes if n]
    if tail:
        notes.append(tail)
    name, entry, left = places.find(head) if head else (None, None, "")
    if name:
        plac = Places.plac(name, entry)
        m = re.match(r"-\s?([A-ZÁČĎÉĚÍŇÓŘŠŤÚŮÝŽ]\w*)(?=\s|$)", left)   # „Praha-Podskalí“ → „Podskalí, Praha, Česko“
        if m:
            plac, left = f"{m[1]}, {plac}", left[m.end():].strip()
        if left and tag != "MARR" and not re.fullmatch(r"(?i)(?:v|ve|z|ze|na|u|do)", left):   # u sňatku je zbytek jméno partnera
            notes.append(left)
    else:
        plac, entry = ", ".join([head] + hier) if head else "", None
        if tag == "MARR" and not partner_found and not comma and plac:
            # „× 1734 Týniště Dorota“, obec mimo mista.json a bez čárky: kde končí obec, nejde poznat – místo
            # nevyplnit (žádné „Týniště Dorota“), text do poznámky; export ho vypíše k opravě dat
            notes.append(head)
            plac, unclear = "", True
        if hier and plac and not plac[:1].isupper():
            plac = ""
        if plac and not plac[:1].isupper():            # „v Holicích“ – nejde o název obce, jen poznámka
            notes.append(plac)
            plac = ""
    return dict(tag=tag, date=date, date_ok=ok, date_text=date_text, plac=plac, place=entry, addr=addr,
                notes=notes, extra=extra.strip(), cause=cause, unclear=unclear, raw=fact, year=year(date_text))


def parse_events(fact, places, partner_names=()):
    """Fakt → seznam událostí: křest a pohřeb jsou samostatné (CHR, BURI, CREM), ne poznámka u narození a úmrtí.
    „* (pokř.) 26. 9. 1850 Lhota“, „* a pokř. …“, „* 5. 5. 1855 Lhota, pokřtěna 6. 5.“, „† (pohřeb) …“, „†…; pohřben 21. 1.“"""
    fact = fact.strip()
    e = parse_fact(fact, places, partner_names)
    if e is None or e["tag"] == "MARR":
        return [e] if e else []
    znacka = fact[0]
    for tag, slovo in (("CHR", KREST),) if znacka == "*" else (("BURI", POHREB), ("CREM", KREMACE)):
        m = re.match(rf"[*†]\s*(a\s+)?(?:\(\s*{slovo}\s*\)|{slovo})\s*", fact)
        zbytek = fact[m.end():] if m else ""
        if not m:                                     # „* 26. 9. 1850 (pokř.) Lhota“ – datum je datum křtu
            m = re.match(rf"[*†]([^(A-ZÁ-Ž]*\d[^(A-ZÁ-Ž]*)\(\s*{slovo}\s*\)\s*", fact)
            zbytek = f"{m[1].strip()} {fact[m.end():]}" if m else ""
        if not m:
            continue
        druha = parse_fact(f"{znacka} {zbytek}", places, partner_names)
        if not druha["date"]:                         # bez data není co oddělit – zůstane poznámka
            continue
        druha.update(tag=tag, raw=fact)
        if m.lastindex and (m[1] or "").strip() == "a":   # „* a pokř. 3. 5. 1820“ – obojí týž den
            return [dict(druha, tag=e["tag"]), dict(druha, notes=[], extra="", cause="")]
        if tag != "CHR":
            return [druha]
        # den narození neznáme; rok slouží jen k ochraně soukromí a párování. Místo narození nechat jako dosud.
        return [dict(druha, tag="BIRT", date="", date_ok=True, notes=[], extra="")] * bool(druha["plac"]) + [druha]
    for tag, slovo in (("CHR", KREST),) if e["tag"] == "BIRT" else (("BURI", POHREB), ("CREM", KREMACE)):
        vedl = vedlejsi_udalost(fact, tag, slovo, e, places)
        if vedl:
            return [e, vedl]
    return [e]


def vedlejsi_udalost(fact, tag, slovo, hlavni, places):
    """„…, pokřtěna 6. 5.“, „…; pohřben týž den v Lhotě“ → událost, jinak None. Chybějící rok doplní z hlavní události, jen
    když na ni datum navazuje; místo jen uvedené (křtilo se i pohřbívalo často v jiné obci)."""
    mesice = "|".join(CZ_MONTHS)
    m = re.search(rf"(?<!\w){slovo}\s*(?:\(\?\)\s*)?(?:(\d{{1,2}}\.\s*(?:\(\?\)\s*)?(?:\d{{1,2}}\.|(?:{mesice})\b)(?:\s*\d{{4}})?)(?!\d)"
                  r"|((?:týž|tentýž) den|téhož dne))?\s*([^;,()]*)", fact)
    if not m:
        return None
    presne = re.fullmatch(rf"(?:(?:(\d+) )?({'|'.join(MONTHS)}) )?(\d{{4}})", hlavni["date"])
    date = ""
    if m[1]:
        text = re.sub(r"\s*\(\?\)", "", m[1])
        if not re.search(r"\d{4}$", text):
            if not presne:
                return None
            def den(rok):
                d = re.fullmatch(r"(\d+) ([A-Z]{3}) \d+", ged_date(f"{text} {rok}")[0])
                return datetime.date(rok, MONTHS.index(d[2]) + 1, int(d[1])) if d else None
            rok = int(presne[3])
            od = datetime.date(rok, MONTHS.index(presne[2]) + 1 if presne[2] else 1, int(presne[1] or 1))
            if not den(rok) or den(rok) < od:         # přes Nový rok nejvýš dva měsíce, jinak jde o překlep
                rok += 1
                if not den(rok) or (den(rok) - od).days > 62:
                    return None
            text = f"{text} {rok}"
        date, ok = ged_date(text)
        if not ok:
            return None
    elif m[2]:
        if not presne or not presne[1]:
            return None
        date = hlavni["date"]
    name, entry, _ = places.find(m[3]) if m[3].strip() else (None, None, "")
    obec = re.match(r"[A-ZÁ-Ž]\w+(?:\s+(?:(?:u|nad|pod|na)\s+)?[A-ZÁ-Ž]\w+)*(?=\s*$|\s+č)", m[3].strip())   # mimo mista.json
    plac = Places.plac(name, entry) if name else obec[0] if obec else ""
    if not date and not name:
        return None
    return dict(tag=tag, date=date, date_ok=True, date_text=m[1] or m[2] or "", plac=plac, place=entry, addr=None,
                notes=["datum čteno nejistě"] if "(?)" in m[0] else [], extra="", cause="", unclear=False, raw=fact,
                year=year(date) or hlavni["year"])


def povolani(fact):
    """Volný fakt → ([povolání], DATE). „v Lhotě, uhlíř (1880)“ → uhlíř, 1880; „1869 hospodář v čp. 16“ → hospodář, 1869.
    Nejisté („prý kovář“), cizí („sedlák Jan Novák“, „syn Jana, uhlíře“) a ostatní údaje nic – zůstanou poznámkou."""
    text = re.sub(r"\s*\([^)]*\)", "", fact).strip()
    if text.lower().startswith(NOT_OCCU) or NEJISTE.search(fact):
        return [], ""
    out, s_rokem = [], " ".join(re.findall(r"\([^)]*\)", fact))   # rok jen u povolání samotného nebo v závorce
    for i, usek in enumerate(re.split(r"[,;]|\s+a\s+(?=[a-zá-ž])", text)):
        cely = usek
        usek = re.sub(r"^[\s\d./–-]+", "", usek).strip()   # rok nebo datum na začátku
        m = POVOLANI.search(usek)
        pred = usek[:m.start()].strip() if m else ""
        po = usek[m.end():] if m else ""
        if m and (i == 0 and not pred or m[0][:1].islower()) and not re.match(r"\s+[A-ZÁ-Ž][a-zá-ž]", po) \
                and re.fullmatch(r"(?:(?:byla?|později|tehdy|pak|dříve|také|i|a|\w+[ýíá]|(?:v|ve|na)\s+[A-ZÁ-Ž]\w+(?:\s+[A-ZÁ-Ž]\w+)*)(?:\s+|$))*", pred):
            slova = pred.split()                      # „obecní pastýř“ – přívlastek k povolání patří
            j = len(slova)
            while j and re.fullmatch(r"[a-zá-ž]+[ýíá]", slova[j - 1]):
                j -= 1
            po = re.split(r"\s+(?:v|ve|z|ze|na|u|do|při|od|pro|bytem|a|i|tamtéž|čp\.|č\.)(?=\s)|\s*\d", po)[0]
            out.append(" ".join(slova[j:] + [m[0] + po]).strip())
            s_rokem += " " + cely
        elif not (re.match(r"(?:v|ve|z|ze|na|bytem|čp\.|č\.)\s", usek) or not usek):
            break                                     # za jiným údajem už nemusí jít o tuto osobu
    roky = re.search(r"(?<!\d)(1[4-9]\d\d|20\d\d)\s*[–-]\s*(1[4-9]\d\d|20\d\d)(?!\d)", s_rokem)
    if roky:
        return out, f"FROM {roky[1]} TO {roky[2]}"
    roky = set(re.findall(r"(?<!\d)(?:1[4-9]\d\d|20\d\d)(?!\d)", s_rokem))
    return out, roky.pop() if len(roky) == 1 else ""


PREPOSITIONS = {"nad", "pod", "u", "v", "ve", "na", "při", "za", "z", "ze", "an", "der", "bei", "im", "am", "in", "ob"}


def split_tail(head):
    """„Holice tuberkulóza“ → („Holice“, „tuberkulóza“); „Ústí nad Orlicí“ a „v Holicích“ zůstanou celé.
    Doplněk začíná prvním slovem s malým písmenem za názvem, které není předložkou před dalším názvem."""
    w = head.split()
    c = next((j for j, x in enumerate(w) if x[:1].isupper()), None)
    if c is None:
        return head, ""
    for j in range(c + 1, len(w)):
        if w[j][:1].islower() and (w[j] not in PREPOSITIONS or j + 1 < len(w) and w[j + 1][:1].islower()
                                   or j + 1 == len(w)):
            return " ".join(w[:j]), " ".join(w[j:])
    return head, ""


def coord(v, pos, neg):
    return f"{pos if v >= 0 else neg}{abs(v):.4f}"


# ---------- soukromí ----------

# „Žijící – údaje jen základní.“ na začátku poznámky, nebo „… Žijící v Brně.“ jako další věta (za čárkou jen s velkým Ž:
# „bratr Karel, žijící v Praze“ je někdo jiný); „Žijící potomci v USA“ osobu neoznačí nikde
_ZIJICI = (r"žij[íú]c\w*(?!\w|\s+(?:potomc|potomk|příbuzní|sourozenc|dět|synov|dcery|vnuci|vnučky|vnuk\w*i|pravnu|členov|bratři"
           r"|sestry|nositel))")
ZIJICI = re.compile(rf"(?i:(?:^|(?<=[.;:(!?\n]))\W*{_ZIJICI})|(?<=[,–-])\W*(?=Ž)(?i:{_ZIJICI})")


def oznacen_zijici(p):
    return bool(ZIJICI.search(p.get("note") or "") or re.search(r"(?i)žij[íú]c", p.get("y") or ""))


def rok_z_faktu(p):
    """Rok narození jen ve faktu („* 14. února 1960 Brno“, „* Brno 1960“), z rozmezí ten pozdější; jinak 0. Bez hvězdičky
    s rokem platí vlastní křest („křest 1966 Holice“). Číslo domu a poznámka v závorce rok nejsou, v závorce platí jen
    samotné datum („* Brno (1966)“, ne „(zápis opraven 1966)“)."""
    fakta = [str(f).strip() for f in p.get("f") or []]
    return (_rok_udaje(next((f for f in fakta if f.startswith("*")), ""))
            or max(map(_rok_udaje, filter(VLASTNI_KREST.match, fakta)), default=0))


VLASTNI_KREST = re.compile(r"(?i)(?:narozena?|(?:po)?křtěna?|křest)\b(?!\s+(?:jeho|její\w*|syn\w*|dcer\w*|dít\w*|dět\w*|vnu\w*|bratr\w*|sest\w*))")


def _rok_udaje(fakt):
    rok = r"\b(?:1[5-9]\d\d|20\d\d)\b"
    ciste = re.sub(r"\([^)]*\)?|\bč(?:p|ís)?\.\s*(?:p\.\s*)?\d+", " ", fakt)
    m = re.search(rok + r"(?:\s*(?:[–/-]|až|nebo|a)\s*(?:\d{1,2}\.\s*){0,2}" + rok + ")*", ciste)
    data = [m[0]] if m else [z for z in (re.sub(r"^\s*(?:\*|nar\w*\.?|(?:po)?křt\w*|křest|pokř\.)", "", z) for z in re.findall(r"\(([^)]*)", fakt)) if ged_date(z)[1]]
    return max((int(r) for d in data for r in re.findall(rok, d)), default=0)


def horni_rok(text):
    """Rok, do kterého se událost určitě stala: z rozmezí ten pozdější. „po 1905“ a nečitelné datum nic nedokládají."""
    date, ok = ged_date(text or "")
    if not ok or date.startswith(("AFT", "FROM")) and " TO " not in date:
        return None
    return max(map(int, re.findall(r"\d{4}", date)), default=None)


def jmenuje(e, jmeno):
    """Sňatek „× …“ jmenuje tuto osobu: sedí křestní jméno i příjmení (i rodné v závorce)."""
    slova = _stems(re.sub(r"\([^)]*\)", "", e["raw"][1:]))
    n = jmeno.replace("?", "")
    jmena = re.sub(r"\([^)]*\)", "", n).split()
    krestni = _stems(" ".join(jmena[:-1] or jmena))
    prijmeni = _stems(" ".join(jmena[1:][-1:] + re.findall(r"\(([^)]*)\)", n)))
    return bool(slova & krestni) and (not prijmeni or bool(slova & prijmeni))


def life_years(p, events):
    # „* 1950–1955“ = narození mezi roky: platí pozdější, ať rozmezí přes hranici 100 let nikoho neodkryje
    by = next((max(map(int, re.findall(r"\d{4}", e["date"])), default=e["year"]) for t in ("BIRT", "CHR") for e in events
               if e["tag"] == t and e["year"]), None)
    dy = next((e["year"] for t in UMRTI for e in events if e["tag"] == t and e["year"]), None)
    died = any(e["tag"] in UMRTI for e in events)
    y = (p.get("y") or "").strip()
    head, dash, tail = y.partition("–")
    zivot = None if y.startswith("†") else re.match(r"(.*\d.*?)[\s,;–-]*(†.*\d{4}.*)$", y)   # „* 1754 (?), † 1835“
    if zivot:
        head, dash, tail = zivot[1], "–", zivot[2]
    if y.startswith("†"):
        died, dy = True, dy or year(y)
    elif dash and year(tail) and not re.search(r"\bpo\b", tail) and not (y.startswith("*") and "†" not in y):   # „* 1950–1955“ = rozmezí narození
        died, dy = True, dy or year(tail)
    if doba := datumy.zminka(y):   # „doložen 1950–1960“ není narození a úmrtí: mohl by ještě žít
        return max(by or 0, min(doba), rok_z_faktu(p)), dy, died
    z_y = 0
    if not y.startswith(("†", "?")) and year(head):
        rozmezi = y.startswith("*") and "†" not in y and not re.search(r"\bpo\b", tail)   # „* 1890 – po 1950“: 1950 není narození
        z_y = max(year(head), year(tail) or 0) if rozmezi else year(head)
    by = max(by or 0, z_y, rok_z_faktu(p)) or None   # liší-li se y a fakt, platí pozdější
    return by, dy, died


def is_protected(p, events, now, est_birth=None):
    """est_birth: odhad roku narození z potomků, když osoba sama žádný rok nemá (None = nejde odhadnout)."""
    if oznacen_zijici(p):
        return True
    by, dy, died = life_years(p, events)
    by = by or est_birth
    if died:
        if dy is not None:
            return now - dy < PROTECT_DEATH_YEARS
        return by is not None and now - by < LIVING_BIRTH_YEARS   # „† ?“ u člověka narozeného nedávno
    if by is None:
        return p.get("st") == "fam"
    return now - by < LIVING_BIRTH_YEARS


def side_protected(n, now, t="", anchor_birth=None):
    """Boční příbuzný „Josef Novák (1865–1920)“: chráněný, když může žít nebo zemřel nedávno. Bez roku ve jméně rozhodne
    text vztahu a nakonec rok narození předka, u kterého stojí."""
    ys = [int(x) for x in re.findall(r"\b\d{4}\b", n)]
    if len(ys) > 1 or ys and "†" in n:
        return now - ys[-1] < RECENT_YEARS
    umrti, narozeni = (re.search(z + r"[^\d,;]*(?:\d{1,2}\.\s*){0,2}(\d{4})", t) for z in ("†", r"\*"))
    if umrti and now - int(umrti[1]) < RECENT_YEARS:
        return True
    zije = re.search(r"(?i)\bžij(?:e|ící|úci|úca)\b", f"{n} {t}")
    by = ys[0] if ys else int(narozeni[1]) if narozeni else None
    if by:
        return now - by < LIVING_BIRTH_YEARS + (20 if zije else 0)
    return bool(zije) or anchor_birth is not None and now - anchor_birth < LIVING_BIRTH_YEARS + SIDE_MLADSI


# Kdo údaj řekl („údaj poskytl Ivo Nový“, „podle vnučky Evy“), bývá žijící příbuzný: text s jeho jménem ven nejde
# (podle forku Psi-Hotel-Chyne/Rodokmen-Skill-Clamier, MIT).
_VELKE = r"(?:p\.\s*|paní\s+|pan[ae]?\s+)?[A-ZÁČĎÉĚÍĽŇÓŘŠŤÚŮÝŽ]\w+"
_RIKA = (r"(?i:údaj\w*\s+(?:od|má|zná)|poskyt\w*|sděli\w*|dodal\w*|vyprávě\w*|vypráví|pamatuje|"
         r"(?:ví|víme|slyšel\w*|dozvěděl\w*)\s+(?:to\s+|se\s+)?od|"
         r"podle\s+(?:vyprávění|vzpomín\w+|paní|pana|vnu\w+|pravnu\w+|syna|dcery|neteře|synovce|sestřenice|bratrance|tety|strýce))")
KDO_RIKA = re.compile(rf"\b{_RIKA}\b[^.,;()]{{0,40}}?\b{_VELKE}|\b{_VELKE}\s+(?:\w+\s+)?(?i:poskyt|sděli|dodal|vyprávě|vypráví|pamatuje)")


def _hole(text):
    """Malá písmena bez diakritiky, „_“, „/“, „-“ a „+“ jako mezery: stejně se pozná slovo ve větě, ve jménu souboru i v odkazu."""
    s = "".join(c for c in unicodedata.normalize("NFD", (text or "").lower()) if not unicodedata.combining(c))
    return re.sub(r"[_/+-]", " ", s)


# Kdo zápis dnes četl, přepsal nebo našel, a znamení, že člověk žije dnes (vše nad textem z _hole).
CTENAR = re.compile(r"\b(?:cet[al]\w*|precet\w*|(?:pre|o)psal\w*|prepis\w*|preloz\w*|over(?:il|en|ov)\w*|nas(?:el|li|la)\b|nalez\w*|"
                    r"naskenoval\w*|(?:vy)?foti\w*|popsal\w*|poslal\w*)")
DNES_ZIJE = re.compile(r"\b(?:dosud|stale|jeste|dodnes|dnes)\s+(?:zij|nazivu)|\bzijic|\bje\s+nazivu")
NAROZEN = re.compile(r"(?:\*|\bnar\.|\bnaroz?en\w*)\s*(?:(?:asi|cca|kolem|okolo|roku|r\.|v\s+roce)\s*)*(?:\d+\.\s*\d+\.\s*)?(\d{4})")
VETA = re.compile(r"(?<=[\w)][.!?])\s+(?=[A-ZÁČĎÉĚÍĽŇÓŘŠŤÚŮÝŽ])|\n")
DODATKY = {"ml", "st", "mladsi", "starsi", "jr", "sr", "ph", "csc", "drsc", "mba", "dis"}   # za jménem, nejsou příjmení


@functools.lru_cache(maxsize=256)   # stejný text se porovnává se stovkami jmen
def _slova(text):
    return tuple(re.findall(r"[a-z]{2,}", _hole(text)))


def _tvary(slovo):
    """Pády jména bez diakritiky: Ivo → iva, ivovi…, Karel → karla…, Nová → nove, novou. „Jana“ není tvar jména Jan a naopak."""
    r, k = slovo[:-1], slovo[-1]
    konce = {"a": "a y e i u o ou ovi ej", "e": "e i u", "i": "i iho imu im", "y": "y eho emu ym em", "o": "o a ovi u em"}.get(k)
    if konce:
        return {r + x for x in konce.split()}
    kmeny = {slovo} | ({slovo[:-2] + k} if slovo[-2:-1] == "e" else set())
    return {z + x for z in kmeny for x in ("", "a", "e", "i", "u", "em", "ovi")} - (kmeny - {slovo})


def _klic_jmena(jmeno):
    return " ".join(x for x in _slova(jmeno) if x not in DODATKY)


@functools.lru_cache(maxsize=None)
def _tvary_jmena(jmeno):
    """(tvary křestních jmen, tvary příjmení včetně rodného v závorce); jen s jedním slovem prázdné."""
    casti = _klic_jmena(re.sub(r"\([^)]*\)", "", jmeno)).split()
    if len(casti) < 2:
        return set(), set()
    return set().union(*map(_tvary, casti[:-1])), set().union(*map(_tvary, casti[-1:] + list(_slova(" ".join(re.findall(r"\(([^)\d]*)\)", jmeno))))))


def jmeno_v_textu(text, jmeno):
    """Je v textu tahle osoba jménem i příjmením (nebo rodným v závorce) vedle sebe, v kterémkoli pádě?"""
    krestni, prijmeni = _tvary_jmena(jmeno)
    s = _slova(text)
    if prijmeni.isdisjoint(s):
        return False
    return any(a in krestni and any(b in prijmeni for b in s[max(0, i - 1):i] + s[i + 1:i + 3]) for i, a in enumerate(s))


# ---------- export ----------

class Export:
    def __init__(self, with_images=True, full_res=False, living=False, now=None, root=None, cp_in_place=False):
        self.with_images, self.full_res, self.living, self.root = with_images, full_res, living, root
        self.cp_in_place = cp_in_place
        self.now = now or datetime.date.today().year
        self.media = {}            # cesta v ZIP → zdrojový soubor
        self.file_base = None      # s --slozka: FILE jako absolutní cesta do této složky (FTB relativní nenačte)
        self.cutouts_on_person = False  # s --slozka: výřezy zápisů i přímo u osoby (FTB obrázky z citací zahodí)
        self._cited = None         # výřezy zapsané v citacích právě zpracovávané osoby
        self.personal_photo = False  # s --slozka: portrét i jako osobní fotka FTB (okénko osoby ve stromu)
        self.photo_rin = 500000    # čísla fotek jako FTB (MH:P500001…); malá čísla kolidují s čísly, která FTB dá
                                   # ostatním obrázkům při importu – osobní fotka pak ukáže prázdný soubor
        self.prefer_full = False   # s --slozka: obrázek v plném rozlišení ze zdroje/, je-li (jinak vyrezy/)
        self.source_per_record = False  # s --slozka: zdroj = jeden zápis s výřezem (FTB dá obrázek ke zdroji, ne k citaci)
        self.diff_path = None      # --rozdil <strom.ged>: jen nové osoby, kotvy (a se --se-zmenenymi změněné)
        self.with_changed = False
        self.warn, self.unparsed, self.unclear, self.missing = [], [], [], set()
        self.maybe_cause = []      # úmrtí s doplňkem bez „příčina:“ – vypsat, ať Claude příčinu označí
        self.stats = dict(protected=0, notes_skipped=0, side_skipped=0, docs_skipped=0,
                          rec_protected=set(), causes_skipped=0, krty=0, pohrby=0, povolani=0, zemreli=0)
        self.not_occu = []         # krátké volné údaje, ve kterých export povolání nepoznal

    # --- načtení ---
    def load(self):
        ns = load_people()
        self.P, self.SAME, self.SIDE = ns["P"], dict(ns["SAME"]), ns["SIDE"]
        self.RODINA = ns.get("RODINA") or {}
        if 1 not in self.P:
            sys.exit("V data/osoby.py chybí výchozí osoba (číslo 1).")
        self.places = Places(jload("mista.json", {}))
        self.recs = {z["klic"]: z for z in jload("zaznamy.json", []) if z.get("klic")}
        self.svazky = jload("svazky.json", {})
        self.prepisy = jload("prepisy.json", {})
        self.docs = jload("dokumenty.json", [])
        P, SAME = self.P, self.SAME
        for a, c in list(SAME.items()):
            if c not in P or placeholder(P[c]):
                self.warn.append(f"SAME {a} -> {c}: osoba {c} je zástupná nebo chybí, alias vynechán")
                del SAME[a]
        self.persons = [k for k in sorted(P) if k not in SAME and not placeholder(P[k])]
        self.everyone = list(self.persons)   # i mimo --koren: ochrana sdílených zápisů platí pro celý projekt
        if self.root is not None:
            r = SAME.get(self.root, self.root)
            if r not in P or placeholder(P[r]):
                sys.exit(f"--koren {self.root}: osoba s tímto číslem v data/osoby.py není (nebo je zástupná).")
            self.root = r
            inc = self.subtree(r)
            self.persons = [k for k in self.persons if k in inc]
        self.pset = set(self.persons)
        self.aliases = {}
        for a, c in SAME.items():
            self.aliases.setdefault(c, []).append(a)

    def subtree(self, r):
        """Čísla osoby r a všech jejích předků (k >> d == r). Alias SAME uvnitř, jehož hlavní osoba leží v jiné
        větvi, přidá i ji a její předky – je to tatáž osoba."""
        def under(k, c):
            d = k.bit_length() - c.bit_length()
            return d >= 0 and k >> d == c
        sloty = set(self.P) | set(self.SAME)   # alias SAME nemusí mít vlastní řádek v osoby.py
        inc = {k for k in sloty if under(k, r)}
        changed = True
        while changed:
            changed = False
            for a, c in self.SAME.items():
                if a in inc and c not in inc:
                    inc |= {k for k in sloty if under(k, c)}
                    changed = True
        return inc

    def canon(self, k):
        k = self.SAME.get(k, k)
        return k if k in self.pset else None

    def sex(self, k):
        if k == 1:
            return "F" if self.P[1].get("sex") == "F" else "M"
        return "M" if k % 2 == 0 else "F"

    def partner_names(self, k):
        out = []
        for c in {k ^ 1} | {a ^ 1 for a in self.aliases.get(k, [])}:
            c = self.canon(c)
            if c:
                out.append(self.P[c]["n"])
        return out

    def records_of(self, k):
        rs = list(self.P[k].get("r", []))
        for a in self.aliases.get(k, []):
            rs += self.P.get(a, {}).get("r", [])
        return [r for r in dict.fromkeys(rs) if r in self.recs]

    def rec_year(self, key):
        z = self.recs[key]
        m = re.search(r"_(\d{4})$", key)
        return year(z.get("datum")) or (int(m[1]) if m else None)

    def own_birth(self, c):
        """Rok narození osoby c z jejích vlastních údajů (i mimo --koren), jinak None."""
        c = self.SAME.get(c, c)
        p = self.P.get(c)
        if not p or placeholder(p):
            return None
        evs = [e for f in p.get("f", []) if isinstance(f, str) for e in parse_events(f, self.places)]
        by, dy, _ = life_years(p, evs)
        return by or (dy - 60 if dy else None)

    def linie(self, k):
        """[(osoba, o kolik generací níž), …]: k sama a její potomci až k výchozí osobě, nejbližší první. Jde přes všechna
        místa osoby ve stromu (SAME), vzdálenost je po té kratší větvi."""
        out, seen, fronta = [], set(), [(k, 0)]
        while fronta:
            o, g = fronta.pop(0)
            if o in seen:
                continue
            seen.add(o)
            out.append((o, g))
            fronta += [(self.SAME.get(m >> 1, m >> 1), g + 1) for m in (o, *self.aliases.get(o, [])) if m > 1]
        return out

    def snatky(self, o):
        """Roky, do kterých se osoba o prokazatelně vdala či oženila: její fakt „×“, nebo fakt partnera, který ji jmenuje."""
        ev = list(self.marr.get(o, []))
        for m in (o, *self.aliases.get(o, [])):
            c = self.SAME.get(m ^ 1, m ^ 1)
            if m > 1 and o in self.P:
                ev += [e for e in self.marr.get(c, []) if jmenuje(e, self.P[o]["n"])]
        return [r for r in (horni_rok(e["date_text"]) for e in ev) if r]

    def zapisy_do(self, klice):
        """Horní mez narození podle zápisů: zápis u osoby může být i o generaci starší než ona (svatba rodičů)."""
        return [r + ZAPIS_PREDEM for r in (horni_rok(self.recs[z].get("datum")) for z in klice if z in self.recs) if r]

    def latest_birth(self, k):
        """(nejpozdější možný rok narození osoby bez vlastních roků, zda ho něco dokládá). Nejbližší narozený potomek dává
        20 let na generaci, u jeho rodičů jen 15 (matka mohla mít patnáct); níž rok posune sňatek nebo zápis někoho
        z linie. Když v linii narození není, zbývá odhad 20 let na generaci od letoška: ten sám o stáří nic nedokládá."""
        def posun(rok, g):
            return rok - 20 * g + 5 if g else rok
        linie = self.linie(k)
        narozeni = [(g, posun(b, g)) for o, g in linie[1:] for b in [self.own_birth(o)] if b]
        if not narozeni and self.P[k].get("st") == "fam":   # jen z vyprávění
            return self.now, False
        znami = [(o, g) for o, g in linie if o in self.P and not placeholder(self.P[o])]
        doklady = [posun(r, g) for o, g in znami for r in self.snatky(o) + self.zapisy_do(self.records_of(o))]
        if narozeni:
            return min([max(r for g, r in narozeni if g == narozeni[0][0])] + doklady), True
        if self.snatky(k):   # vlastní sňatek platí víc než počet generací
            return min(doklady), True
        est = self.now - 20 * next(g for o, g in linie if o == self.SAME.get(1, 1))
        return (min(doklady), True) if doklady and min(doklady) < est else (est, False)

    def side_skryty(self, s):
        """Boční příbuzný ze SIDE může žít, nebo zemřel nedávno. Stáří doloží i datum zápisu v jeho `r`."""
        inf = self.info.get(self.SAME.get(s.get("k"), s.get("k")))
        predek = inf["birth"] if inf else None
        roky = self.zapisy_do(s.get("r") or [])
        if roky and predek is not None:
            predek = min(predek, min(roky) - SIDE_MLADSI)
        return side_protected(s.get("n", ""), self.now, s.get("t", ""), predek)

    # --- příprava osob ---
    def prepare(self):
        self.info, self.marr, rozebrane = {}, {}, {}
        for k in self.everyone:
            p = self.P[k]
            facts = [f for f in p.get("f", []) if not f.startswith("TÁŽ OSOBA")]
            events, free, marr = [], [], []
            for f in facts:
                evs = parse_events(f, self.places, self.partner_names(k))
                if not evs:
                    free.append(f.strip())
                for e in evs:
                    (marr if e["tag"] == "MARR" else events).append(e)
                e = next((e for e in evs if not e["date_ok"]), None)
                if e and k in self.pset:
                    self.unparsed.append(f"{k} {p['n']}: datum „{e['date_text']}“ ve faktu „{f}“")
                if any(e["unclear"] for e in evs) and k in self.pset:
                    self.unclear.append(f"{k} {p['n']}: „{f}“")
            # týž křest nebo pohřeb ve vlastním faktu i jako doplněk; narození bez data vedle narození s datem
            for t in ("CHR", "BURI", "CREM"):
                stejne = [e for e in events if e["tag"] == t]
                for e in stejne[1:]:
                    if e["date"] == stejne[0]["date"]:
                        events = [x for x in events if x is not e]
            if any(e["tag"] == "BIRT" and e["date"] for e in events):
                events = [e for e in events if e["tag"] != "BIRT" or e["date"]
                          or not any(c["tag"] == "CHR" and c["raw"] == e["raw"] for c in events)]
            self.marr[k], rozebrane[k] = marr, (events, free)
        for k, (events, free) in rozebrane.items():
            p = self.P[k]
            by, dy, died = life_years(p, events)
            est, dolozeno = None, True
            if by is None and dy is None:   # bez roků: odhad z potomků, sňatků a zápisů
                est, dolozeno = self.latest_birth(k)
            prot = not self.living and is_protected(p, events, self.now, est)
            recent = not self.living and (dy or by or est or 0) > self.now - RECENT_YEARS
            # bez faktu o úmrtí, ale určitě po smrti – jinak ho MyHeritage a FTB ukážou jako žijícího
            rok = by or est
            dead = (not prot and not any(e["tag"] == "DEAT" for e in events) and not oznacen_zijici(p)
                    and (died or rok is not None and self.now - rok >= LIVING_BIRTH_YEARS))
            birth = by or est or (dy - 60 if dy else None)
            # known = narození, které něco dokládá; z pouhého počtu generací se stáří partnera neodvodí
            self.info[k] = dict(events=events, free=free, marr=self.marr[k], protected=prot, recent=recent, died=died, dead=dead,
                                birth=birth, known=birth if dolozeno else None)
            if prot:
                self.stats["protected"] += k in self.pset
                self.stats["rec_protected"].update(self.records_of(k))
        for s in self.SIDE:
            if not self.living and self.side_skryty(s):
                self.stats["rec_protected"].update(r for r in s.get("r") or [] if r in self.recs)
        # jména lidí, kteří mohou žít; jmenuje-li se stejně i zemřelý předek, text s tím jménem nikoho neprozradí
        bez_roku = lambda n: re.sub(r"\([^)]*\d[^)]*\)", "", n or "")   # noqa: E731
        lide = [(self.P[k]["n"], self.info[k]["protected"]) for k in self.everyone]
        lide += [(bez_roku(s.get("n")), self.side_skryty(s)) for s in self.SIDE]
        for o in self.RODINA.values():
            ev = [e for f in o.get("f", []) if isinstance(f, str) for e in parse_events(f, self.places)]
            by, _, died = life_years(o, ev)
            rodice = [self.info[r]["birth"] for r in (o.get("otec"), o.get("matka")) if r in self.info and self.info[r]["birth"]]
            est = min(rodice) + SIDE_MLADSI if rodice else None   # bez roku rozhodne rodič; bez rodiče může žít
            lide.append((o.get("n", ""), is_protected(o, ev, self.now, est) or not (by or est or died)))
        predci = {_klic_jmena(n) for n, skryt in lide if not skryt}
        zijici = [] if self.living else sorted({n for n, skryt in lide if skryt and n})
        self.jmenovci = [n for n in zijici if _klic_jmena(n) in predci]
        self.skryta_jmena = [n for n in zijici if _klic_jmena(n) not in predci]

    def stary(self, rok):
        return bool(rok) and rok <= self.now - LIVING_BIRTH_YEARS

    def zije_dnes(self, text):
        t = _hole(text)
        return bool(DNES_ZIJE.search(t)) or any(int(r) > self.now - LIVING_BIRTH_YEARS for r in NAROZEN.findall(t))

    def dnesni(self, text):
        """Text je dnešní dodatek, i když patří ke starému zápisu: kdo četl, kdo řekl, kdo žije, nebo rok z posledních 100 let."""
        t = _hole(text)
        return bool(CTENAR.search(t) or KDO_RIKA.search(text)) or self.zije_dnes(text) or any(
            self.now - LIVING_BIRTH_YEARS < int(r) <= self.now for r in re.findall(r"(?<!\d)\d{4}(?!\d)", t))

    def jmenuje_ziveho(self, text, rok=None, pred=""):
        """Text jmenuje někoho, kdo může žít. U zápisu starého aspoň LIVING_BIRTH_YEARS (rok) jsou jména v něm dobová, hlídají se
        jen dnešní dodatky (pred = řádek před ním). Jméno, které měl i zemřelý předek, vadí jen ve větě, podle které člověk žije dnes."""
        text, pred = urllib.parse.unquote(str(text or "")), urllib.parse.unquote(pred or "")
        if self.living or not text or self.stary(rok) and not self.dnesni(text) and not self.dnesni(pred):
            return False
        return any(jmeno_v_textu(text, n) for n in self.skryta_jmena) or any(
            self.zije_dnes(v) and any(jmeno_v_textu(v, n) for n in self.jmenovci) for v in VETA.split(text))

    def bez_jmen(self, text, nahrada="", rok=None):
        return nahrada if self.jmenuje_ziveho(text, rok) else text

    def nazev_zapisu(self, key):
        """Název zápisu do exportu: u zápisu s chráněnou osobou a u názvu se jménem žijícího jen obecné slovo."""
        return SKRYTY_NAZEV if self.skryty_zapis(key) else self.verejny(self.recs[key].get("nazev", key), self.rec_year(key)) or SKRYTY_NAZEV

    def prepis_radky(self, text, rok):
        """Přepis a překlad bez řádků, které jmenují žijícího (např. kdo zápis četl)."""
        radky = [""] + (text or "").split("\n")
        return "\n".join(r for pred, r in zip(radky, radky[1:]) if not self.jmenuje_ziveho(r, rok, pred)).strip("\n")

    def snimek(self, key):
        """Číslo snímku; poznámka za ním („34 (opsala …)“) jen když nikoho neprozradí."""
        z = self.recs[key]
        s = "" if z.get("snimek") is None else str(z["snimek"]).strip()
        if s and not self.living and (self.skryty_zapis(key) or self.citlivy(s)):
            m = re.match(r"\d+[A-Za-z]?(?!\w)", s)
            return m[0] if m else ""
        return s

    def jmeno_souboru(self, key):
        """Jméno obrázku v exportu; je-li v něm jméno žijícího, nahradí ho otisk (při dalším exportu vyjde stejný)."""
        if not self.jmenuje_ziveho(key, self.rec_year(key) if key in self.recs else None):
            return key
        jmeno = "obrazek_" + hashlib.sha256(key.encode("utf-8")).hexdigest()[:12]
        while jmeno in self.recs or any(d.get("img") == jmeno for d in self.docs):   # takový obrázek už v projektu je
            jmeno += "_x"
        return jmeno

    def citlivy(self, text, rok=None):
        """Volný text říká, kdo údaj poskytl, nebo jmenuje někoho, kdo může žít."""
        return not self.living and bool(text) and (bool(KDO_RIKA.search(text)) or self.jmenuje_ziveho(text, rok))

    def verejny(self, text, rok=None):
        """Volný text do exportu; prázdný, když je citlivý. Je-li citlivá jen závorka, vypadne jen ona."""
        if not self.citlivy(text, rok):
            return text
        self.stats["notes_skipped"] += 1
        text = re.sub(r"\s*\([^()]*\)", lambda m: "" if self.citlivy(m[0], rok) else m[0], text).strip()
        return "" if self.citlivy(text, rok) else text

    def poznamka(self, level, text):
        """Řádky NOTE s volným textem, nebo nic (viz verejny). Text z osoby.py je dnešní i u staré události."""
        text = self.verejny(text)
        return gtext(level, "NOTE", text) if text else []

    # --- rodiny ---
    def families(self):
        fams = {}
        for k in self.persons:
            fa = self.canon(2 * k) if 2 * k in self.P or 2 * k in self.SAME else None
            mo = self.canon(2 * k + 1) if 2 * k + 1 in self.P or 2 * k + 1 in self.SAME else None
            fa, mo = (None if x == k else x for x in (fa, mo))   # chybné SAME (4: 2) nesmí udělat osobu rodičem sebe sama
            if not fa and not mo:
                continue
            fams.setdefault((fa, mo), []).append(k)
        self.fams = []
        for n, ((fa, mo), kids) in enumerate(sorted(fams.items(), key=lambda x: min(x[1])), 1):
            self.fams.append(dict(id=f"@F{n}@", h=fa, w=mo, c=sorted(set(kids))))
        self.famc, self.fams_of = {}, {}
        for f in self.fams:
            for c in f["c"]:
                self.famc.setdefault(c, []).append(f["id"])
            for x in (f["h"], f["w"]):
                if x:
                    self.fams_of.setdefault(x, []).append(f["id"])

    def konec_paru(self, *osoby):
        """Rok, po kterém už se pár vzít nemohl (první doložené úmrtí z obou); jen odhadnuté úmrtí se nepočítá."""
        return min((e["year"] for k in osoby for e in self.info[k]["events"] if e["tag"] in UMRTI and e["year"]
                    and re.match(r"(?:BEF )?(?:\d|[A-Z]{3} \d{4}$)", e["date"]) and not re.match(r"(?:AFT|ABT|EST|CAL) ", e["date"])), default=9999)

    def marriage(self, f):
        """Sňatek páru: fakt „×“ jmenující partnera; z obou vezme nejpřesnější datum a místo."""
        h, w = f["h"], f["w"]
        if not h or not w:
            return None, []
        cands, konec = [], self.konec_paru(h, w)
        for k, other in ((h, w), (w, h)):
            name = re.sub(r"\([^)]*\)", "", self.P[other]["n"]).replace("?", "").split()
            surname = _stems(name[-1]) if len(name) > 1 else set()
            given = _stems(" ".join(name[:-1] if len(name) > 1 else name))
            # jen část údaje o páru: svědek nebo první muž („vdova po …“) stejného příjmení není partner (originál #351)
            mine = [(e, _stems(O_JINYCH.sub("", re.sub(r"\([^)]*\)", "", e["raw"][1:])))) for e in self.info[k]["marr"]
                    if not e["year"] or e["year"] <= konec]
            # celé jméno, pak příjmení (Novák ~ Nováková), pak jen křestní jméno („× 1734 Týniště Dorota“)
            hit = ([e for e, st in mine if st & surname and st & given] or [e for e, st in mine if st & surname]
                   or [e for e, st in mine if st & given])
            for e in hit:
                e["used"] = True
                cands.append(e)
        if not cands:
            return None, []
        best = max(cands, key=lambda e: (e["date_ok"] and bool(e["date"]), len(PRESNOST.findall(e["date"])), bool(e["plac"])))
        if not best["plac"]:
            with_place = [e for e in cands if e["plac"]]
            if with_place:
                best = dict(best, plac=with_place[0]["plac"], place=with_place[0]["place"], addr=with_place[0]["addr"])
        y = best["year"]
        recs = [r for r in dict.fromkeys(self.records_of(h) + self.records_of(w))
                if self.recs[r].get("druh") == "O" and y and self.rec_year(r) == y]
        return best, recs

    # --- zápisy ---
    def match_records(self, k):
        """Zápis → událost jen při shodě druhu a roku (±1 u narození a úmrtí: křest či pohřeb až další rok)."""
        rs = self.records_of(k)
        used, by_event = set(), {}
        # událost s datem má přednost: zápis patří ke křtu či pohřbu, jen když den narození nebo úmrtí neznáme
        for e in sorted(self.info[k]["events"], key=lambda e: (not e["date"], e["tag"] not in ("BIRT", "DEAT"))):
            kind = {"BIRT": "N", "CHR": "N"}.get(e["tag"], "Z")
            for r in rs:
                ry = self.rec_year(r)
                if r not in used and self.recs[r].get("druh") == kind and e["year"] and ry and abs(ry - e["year"]) <= 1:
                    by_event.setdefault(id(e), []).append(r)
                    used.add(r)
        return by_event, used

    def obje(self, level, key, title, src_dir=None, sub="", prim=False):
        src = os.path.join(src_dir or VYREZY, key + ".jpg")
        if self.prefer_full and src_dir is None and os.path.isfile(os.path.join(ZDROJE, key + ".jpg")):
            src = os.path.join(ZDROJE, key + ".jpg")   # plné rozlišení jako detail na webu (vyrezy/ ~1800 px)
        if not self.with_images:
            return []
        if not os.path.isfile(src):
            self.missing.add(os.path.relpath(src, ROOT).replace(os.sep, "/"))
            return []
        soubor = self.jmeno_souboru(key)
        path = f"media/{sub}{soubor}.jpg"
        self.media[path] = src
        file = os.path.join(self.file_base, *path.split("/")) if self.file_base else path
        out = [f"{level} OBJE", f"{level + 1} FILE {file}", f"{level + 2} FORM jpeg"]
        out += gtext(level + 1, "TITL", title)
        if self.personal_photo and not prim:
            # Jako export FTB: číslo fotky a velikost u každého obrázku. Když je má jen dvojice portrétu, FTB ostatní
            # obrázky nenačte (zkoušky T12/T15, plán-myheritage-obrázky.md).
            self.photo_rin += 1
            out += [f"{level + 1} _PHOTO_RIN MH:P{self.photo_rin}", f"{level + 1} _FILESIZE {os.path.getsize(src)}"]
        if prim:
            out.append(f"{level + 1} _PRIM Y")
            if self.personal_photo:
                # Jako export Family Tree Builderu: původní fotka (_PRIM_CUTOUT) + osobní fotka (_CUTOUT) jako samostatný
                # soubor s odkazem _PARENTRIN. Bez _POSITION je osobní fotka celý obrázek. Jen tak ji FTB ukáže
                # v okénku osoby ve stromu – samotné _PRIM (ani _PRIM_CUTOUT) nestačí. Ověřeno zkouškami ve FTB
                # 24. 11. 2026 (plán-myheritage-obrázky.md): nutné i RIN osoby a čísla fotek od 500001.
                self.photo_rin += 2
                parent, cut = self.photo_rin - 1, self.photo_rin
                size = os.path.getsize(src)
                cpath = f"media/{sub}{soubor}_osobni.jpg"
                self.media[cpath] = src
                cfile = os.path.join(self.file_base, *cpath.split("/")) if self.file_base else cpath
                out += [f"{level + 1} _PRIM_CUTOUT Y", f"{level + 1} _PHOTO_RIN MH:P{parent}",
                        f"{level + 1} _FILESIZE {size}",
                        f"{level} OBJE", f"{level + 1} FILE {cfile}", f"{level + 2} FORM jpeg"]
                out += gtext(level + 1, "TITL", title)
                out += [f"{level + 1} _PRIM Y", f"{level + 1} _CUTOUT Y", f"{level + 1} _PHOTO_RIN MH:P{cut}",
                        f"{level + 1} _FILESIZE {size}", f"{level + 1} _PARENTRIN @P{parent}@"]
        return out

    def skryty_zapis(self, key):
        """Zápis, ve kterém je i chráněná osoba: ven jde jen svazek, snímek a datum, ne název, odkaz, text a obrázek."""
        return key in self.stats["rec_protected"] and not self.living

    def citation(self, level, key, st, note=""):
        z = self.recs[key]
        out = [f"{level} SOUR {self.sour_id(key)}"]
        hidden = self.skryty_zapis(key)
        rok = self.rec_year(key)
        nazev, snimek = self.nazev_zapisu(key), self.snimek(key)
        out += gtext(level + 1, "PAGE", f"snímek {snimek} – {nazev}" if snimek else nazev)
        date, ok = ged_date(z.get("datum", ""))
        text = "" if hidden else self.verejny(z.get("shrnuti", ""), rok)
        tr = {} if hidden else self.prepisy.get(key, {})
        for nadpis, pole in (("Přepis", "orig"), ("Překlad", "cs")):
            cast = self.prepis_radky(tr.get(pole), rok)
            if cast:
                text += ("\n\n" if text else "") + nadpis + ":\n" + cast
        if (date and ok) or text:
            out.append(f"{level + 1} DATA")
            if date and ok:
                out.append(f"{level + 2} DATE {date}")
            if text:
                out += gtext(level + 2, "TEXT", text)
        if not hidden:
            img = self.obje(level + 1, key, nazev)
            if img and self._cited is not None:
                self._cited.append(key)
            out += img
            if self.full_res and not self.prefer_full and os.path.isfile(os.path.join(ZDROJE, key + ".jpg")):
                out += self.obje(level + 1, key, nazev + " (plné rozlišení)", ZDROJE, "plne/")
        if z.get("odkaz") and not hidden and not self.jmenuje_ziveho(z["odkaz"], rok):
            out += gtext(level + 1, "NOTE", "Odkaz na snímek: " + z["odkaz"])
        if note:
            out += gtext(level + 1, "NOTE", note)
        if st in QUAY:
            out.append(f"{level + 1} QUAY {QUAY[st]}")
        return out

    def sour_id(self, key):
        z = self.recs[key]
        sv = z.get("svazek") or ""
        sk = sv if sv in self.svazky and not self.source_per_record else "zapis:" + key
        if sk not in self.sources:
            self.sources[sk] = f"@S{len(self.sources) + 1}@"
        return self.sources[sk]

    # --- výstup ---
    def event_lines(self, e, recs, st, level=1):
        out = [f"{level} {e['tag']}"]
        if e["date"]:
            out.append(f"{level + 1} DATE {e['date']}")
        if e["plac"]:
            plac = e["plac"]
            if self.cp_in_place and e["addr"]:   # MyHeritage adresu u události nezobrazí – číslo domu do místa
                obec, sep, rest = plac.partition(", ")
                plac = f"{obec} {e['addr']}{sep}{rest}"
            plac = self.bez_jmen(plac, (e.get("place") or {}).get("name", ""))   # místo mimo mista.json je volný text
            out += gtext(level + 1, "PLAC", plac) if plac else []
            pl = e.get("place") or {}
            if "lat" in pl and "lon" in pl:
                out += [f"{level + 2} MAP", f"{level + 3} LATI {coord(pl['lat'], 'N', 'S')}",
                        f"{level + 3} LONG {coord(pl['lon'], 'E', 'W')}"]
        if e["addr"]:
            out.append(f"{level + 1} ADDR {e['addr']}")
        return out, recs

    def marriage_note(self, k, e):
        """Sňatek, který nejde k rodině (partner je mimo --koren nebo mimo strom). Partner, který může žít, zůstane bez jména.
        Ve faktu může být i jiný partner, než kterého zná strom (druhá žena): jméno projde, jen když sedí křestní jméno i příjmení."""
        partneri = [c for c in {self.SAME.get(x ^ 1, x ^ 1) for x in [k, *self.aliases.get(k, [])]} if c in self.info]
        znamy = any(jmenuje(e, self.P[c]["n"]) for c in partneri)
        rok = horni_rok(e["date_text"]) or self.info[k]["known"] or self.now
        skryt = any(self.info[c]["protected"] for c in partneri) or not znamy and rok > self.now - LIVING_BIRTH_YEARS
        if self.living or not skryt:
            return "Sňatek: " + e["raw"].lstrip("× ").strip()
        self.stats["notes_skipped"] += 1
        return "Sňatek: " + e["date_text"] if e["date_text"] else ""

    def person_lines(self, k):
        p, inf = self.P[k], self.info[k]
        L = [f"0 @I{k}@ INDI"]
        if self.personal_photo:
            L.append(f"1 RIN MH:I{k}")   # bez RIN osoby FTB osobní fotku (_PARENTRIN) nepřiřadí
        if inf["protected"]:   # zemřelí do 30 let nejsou „žijící“ – jen chránění
            L += [f"1 NAME {'Chráněná osoba' if inf['died'] else 'Žijící osoba'}", f"1 SEX {self.sex(k)}", "1 RESN privacy"]
            L += [f"1 FAMC {x}" for x in self.famc.get(k, [])] + [f"1 FAMS {x}" for x in self.fams_of.get(k, [])]
            return L
        clean = re.sub(r"\s+", " ", re.sub(r"\([^)]*\)", "", p["n"]).replace("?", "")).strip()
        parts = clean.split()
        given, surname = " ".join(parts[:-1]), parts[-1] if parts else ""
        if len(parts) == 1:
            given, surname = parts[0], ""
        L += [f"1 NAME {given} /{surname}/".replace("  ", " ")]
        if given:
            L.append(f"2 GIVN {given}")
        if surname:
            L.append(f"2 SURN {surname}")
        st = p.get("st", "unk")
        self._cited = []
        by_event, used = self.match_records(k)
        free_out = []
        for f in inf["free"]:
            m = re.match(r"provd\.\s+(\S+)", f)
            if m:
                L += [f"1 NAME {given} /{m[1]}/", "2 TYPE married"]
                continue
            free_out.append(f)
        L.append(f"1 SEX {self.sex(k)}")
        if inf["dead"]:
            L.append("1 DEAT Y")
            self.stats["zemreli"] += 1
        for e in inf["events"]:
            self.stats["krty"] += e["tag"] == "CHR"
            self.stats["pohrby"] += e["tag"] in ("BURI", "CREM")
            ev, _ = self.event_lines(e, [], st)
            L += ev
            own = [n for n in e["notes"] if n != "datum čteno nejistě"]
            if e["tag"] in UMRTI and (e["extra"] or e["cause"] or own):
                if inf["recent"]:   # u nedávno zemřelých nic (i v závorce může být příčina – zdravotní údaj)
                    self.stats["causes_skipped"] += 1
                    e["notes"], e["extra"] = [n for n in e["notes"] if n == "datum čteno nejistě"], ""
                else:   # příčina jen výslovně „příčina: …“; ostatní doplňky („58 let“, „(zápal plic)“) jsou poznámky
                    if not e["cause"]:
                        self.maybe_cause.append(f"{k} {p['n']}: „{e['raw']}“")
                    if self.verejny(e["cause"]):
                        L += gtext(2, "CAUS", self.verejny(e["cause"]))
                    if e["extra"]:
                        e["notes"].append(e["extra"])
            elif e["extra"]:
                e["notes"].append(e["extra"])
            for n in e["notes"]:
                L += self.poznamka(2, n)
            for r in by_event.get(id(e), []):
                L += self.citation(2, r, st)
        for f in free_out:
            occ, kdy = povolani(f)
            for i, o in enumerate(occ):
                L += gtext(1, "OCCU", o) + ([f"2 DATE {kdy}"] if kdy else [])
                if not i and o != f:                  # celý údaj zůstane jako poznámka u povolání
                    L += self.poznamka(2, f)
            self.stats["povolani"] += len(occ)
            if not occ:
                L += self.poznamka(1, f)
                if len(f) <= 60 and not re.search(r"\d", f) and not f.lower().startswith(NOT_OCCU + ("v ", "ve ", "z ", "ze ")):
                    self.not_occu.append(f"{k}: „{f}“")
        for e in inf["marr"]:
            text = "" if e.get("used") else self.marriage_note(k, e)
            if text:
                L += self.poznamka(1, text)
        puvod = STATUS.get(st) or self.verejny(st)
        if st != "doc" and puvod:
            L += gtext(1, "NOTE", "Původ údajů: " + puvod)
        if p.get("note"):
            if inf["recent"]:
                self.stats["notes_skipped"] += 1
            else:
                L += self.poznamka(1, p["note"])
        for s in self.SIDE:
            if self.canon(s.get("k")) != k:
                continue
            if not self.living and self.side_skryty(s):
                self.stats["side_skipped"] += 1
                continue
            if not self.verejny(s.get("n", "")):
                continue
            popis = self.verejny(s.get("t") or "")
            L += gtext(1, "NOTE", "Příbuzný: " + self.verejny(s["n"]) + (" – " + popis if popis else ""))
        marr_recs = {r for f in self.fams for r in f.get("mrecs", []) if k in (f["h"], f["w"])}
        for r in self.records_of(k):
            if r in used or r in marr_recs:
                continue
            kind = self.recs[r].get("druh")
            note = "Osoba je v zápisu jiné události (např. dítěte nebo rodičů)." if kind in KIND_EVENT else ""
            L += self.citation(1, r, st, note)
        cited, self._cited = self._cited, None
        if self.cutouts_on_person:
            # Family Tree Builder obrázky z citací zahodí (formulář citace pole pro obrázek nemá) a MyHeritage
            # ukazuje u osoby jen její fotky – výřez zápisu proto i přímo u osoby, každý jednou (i výřez sňatku).
            own_marr = [r for f in self.fams if k in (f["h"], f["w"]) for r in f.get("mrecs", [])
                        if not (r in self.stats["rec_protected"] and not self.living)]
            for r in dict.fromkeys(cited + own_marr):
                L += self.obje(1, r, self.nazev_zapisu(r))
        L += self.portrait.get(k, [])
        L += self.doc_links.get(k, [])
        L += [f"1 FAMC {x}" for x in self.famc.get(k, [])] + [f"1 FAMS {x}" for x in self.fams_of.get(k, [])]
        return L

    def family_lines(self, f):
        L = [f"0 {f['id']} FAM"]
        if f["h"]:
            L.append(f"1 HUSB @I{f['h']}@")
        if f["w"]:
            L.append(f"1 WIFE @I{f['w']}@")
        L += [f"1 CHIL @I{c}@" for c in f["c"]]
        prot = any(x and self.info[x]["protected"] for x in (f["h"], f["w"]))
        if prot:
            L.append("1 RESN privacy")
        elif f.get("marr"):
            e = f["marr"]
            st = "doc" if all(self.P[x].get("st") == "doc" for x in (f["h"], f["w"])) else "prob"
            ev, _ = self.event_lines(e, [], st)
            L += ev
            for n in e["notes"] + ([e["extra"]] if e["extra"] else []):
                L += self.poznamka(2, n)
            for r in f["mrecs"]:
                L += self.citation(2, r, st)
        return L

    def documents(self):
        """Rodinné fotky a dokumenty (dokumenty.json) → OBJE u osob; portrét s _PRIM Y."""
        self.portrait, self.doc_links = {}, {}
        seen = set()
        for d in self.docs:
            key = d.get("img")
            if not key or key in seen:
                continue
            seen.add(key)
            persons = list(dict.fromkeys(c for c in (self.canon(k) for k in d.get("osoby", [])) if c))
            if not persons:
                continue
            if not self.living and any(self.info[c]["protected"] for c in persons):
                self.stats["docs_skipped"] += 1
                continue
            if is_portrait(key):
                if len(persons) != 1:
                    self.warn.append(f"portrét {key} musí mít právě jednu osobu – vynechán")
                    continue
                if persons[0] in self.portrait:
                    self.warn.append(f"více portrétů pro osobu {persons[0]} – ponechán první, {key} vynechán")
                    continue
                lines = self.obje(1, key, self.verejny(d.get("popis", "")) or "Portrét", prim=True)
                if lines:
                    self.portrait[persons[0]] = lines
                continue
            for c in persons:
                self.doc_links.setdefault(c, []).extend(self.obje(1, key, self.verejny(d.get("popis", "")) or ("Rodinná fotka nebo dokument" if d.get("popis") or self.jmenuje_ziveho(key) else key)))

    def sources_lines(self):
        L, repos = [], {}
        for sk, sid in self.sources.items():
            L.append(f"0 {sid} SOUR")
            if sk.startswith("zapis:"):
                key = sk[len("zapis:"):]
                z = self.recs[key]
                sv = self.svazky.get(z.get("svazek") or "")
                title = self.nazev_zapisu(key)
                if sv:
                    title += ", " + (self.bez_jmen(sv.get("svazek")) or z["svazek"])
                    if self.snimek(key):
                        title += f", snímek {self.snimek(key)}"
                L += gtext(1, "TITL", title)
                if sv:
                    L += self.volume_lines(sv, repos)
                if self.source_per_record and not (key in self.stats["rec_protected"] and not self.living):
                    L += self.obje(1, key, self.nazev_zapisu(key))
                continue
            sv = self.svazky[sk]
            L += gtext(1, "TITL", self.bez_jmen(sv.get("svazek")) or sk)
            L += self.volume_lines(sv, repos)
        for name, rid in repos.items():
            L.append(f"0 {rid} REPO")
            L += gtext(1, "NAME", name)
        return L

    def volume_lines(self, sv, repos):
        """Archiv (REPO, signatura) a popis svazku – u zdroje-svazku i u zdroje-zápisu."""
        L = []
        if sv.get("archiv"):
            rid = repos.setdefault(self.bez_jmen(sv["archiv"], "Soukromý archiv"), f"@R{len(repos) + 1}@")
            L.append(f"1 REPO {rid}")
            m = re.search(r"sign\.\s*([^,;]+)", self.bez_jmen(sv.get("svazek", "")))
            if m and m[1].strip(" .…"):
                L.append(f"2 CALN {m[1].strip()}")
        note = "; ".join(x for x in (self.verejny(sv.get("popis", "")), self.bez_jmen(("portál " + sv["portal"]) if sv.get("portal") else ""),
                                     self.bez_jmen(("odkaz: " + sv["url"]) if sv.get("url") else "")) if x)
        if note:
            L += gtext(1, "NOTE", note)
        return L

    # --- rozdílový export (fáze 2: sloučení se stromem na MyHeritage přes FTB) ---
    def has_new(self, k):
        """Má osoba ve stromu od skillu něco nového: zápis z matriky nebo obrázek (dokument, portrét)?"""
        return bool(self.records_of(k)) or any(
            k in {self.canon(x) for x in d.get("osoby", [])} for d in self.docs if d.get("img"))

    def diff_classify(self):
        """Roztřídí osoby podle vazby `ged` na původní strom: nové (ve stromu nejsou), kotvy (jsou ve stromu a nová
        osoba se k nim připojuje – rodiče/dítě/partner v rodině s novou osobou), změněné (jsou ve stromu a mají nový
        zápis či obrázek). Do GEDCOM jdou nové a kotvy, se --se-zmenenymi i změněné (bez rodinných vazeb)."""
        sys.path.insert(0, TOOLS)
        import ged_import
        self.tree = ged_import.read(self.diff_path)
        self.tree_date = datetime.date.fromtimestamp(os.path.getmtime(self.diff_path))
        self.tree_age_days = (datetime.date.today() - self.tree_date).days
        self.tree_ind = {r["_id"]: r for r in self.tree.values() if r["_type"] == "INDI"}
        in_tree = set()
        for k in self.persons:
            g = self.P[k].get("ged")
            if g and g in self.tree_ind:
                in_tree.add(k)
            elif g:
                self.warn.append(f"osoba {k} ({self.P[k]['n']}) má ged {g}, které ve stromu {os.path.basename(self.diff_path)} "
                                 "není – exportuji ji jako novou (jiný strom, nebo osoba ve stromu smazána?)")
        new = set(self.persons) - in_tree
        members = lambda f: [x for x in (f["h"], f["w"], *f["c"]) if x]
        fams = [f for f in self.fams if any(m in new for m in members(f))]
        anchors = {m for f in fams for m in members(f) if m in in_tree}
        changed = {k for k in in_tree - anchors if self.has_new(k)}
        sel = new | anchors | (changed if self.with_changed else set())
        self.persons = [k for k in self.persons if k in sel]
        self.fams = fams
        self.famc, self.fams_of = {}, {}
        for f in self.fams:
            for c in f["c"]:
                self.famc.setdefault(c, []).append(f["id"])
            for x in (f["h"], f["w"]):
                if x:
                    self.fams_of.setdefault(x, []).append(f["id"])
        # nová osoba na místě, kde strom už někoho má (rodič osoby ze stromu): jiný předek, nebo nespárovaná tatáž osoba
        occupied = {}
        for k in new:
            c = self.canon(k // 2) if k > 1 else None
            if c in in_tree:
                fa, mo = ged_import.parents(self.tree_ind[self.P[c]["ged"]], self.tree)
                there = fa if k % 2 == 0 else mo
                if there:
                    occupied[k] = there
        # nová osoba, která už ve stromu je jinde (strom ji má, jen ne na tomto místě): stejné jméno, rok ±2 nebo neznámý
        linked = {self.P[k].get("ged") for k in in_tree}
        similar = {}
        def tyear(ind, tags):
            return next((ged_import.year(d) for t, d, pl, x in ged_import.events(ind, self.tree)
                         if t in tags and ged_import.year(d)), None)

        for k in new:
            ev = self.info[k]["events"]
            nb = next((e["year"] for t in ("BIRT", "CHR") for e in ev if e["tag"] == t and e.get("year")), None)
            nd = next((e["year"] for t in UMRTI for e in ev if e["tag"] == t and e.get("year")), None)
            married = [m for f in self.P[k].get("f", []) for m in re.findall(r"provd\.\s+(\S+)", str(f))]
            one_word = len(ged_import.tokens(self.P[k]["n"])) < 2   # „Kateřina“, „Markéta“ – jen se shodou roku
            hits, occ = [], occupied.get(k)
            for gid, ind in self.tree_ind.items():
                if gid in linked or (occ and gid == occ["_id"]):
                    continue
                if not ged_import.same_name(self.P[k]["n"], ged_import.name(ind), married):
                    continue
                sx = ged_import.first(ind, "SEX")
                if sx in ("M", "F") and sx != self.sex(k):
                    continue
                tb, td = tyear(ind, ("BIRT", "CHR")), tyear(ind, ("DEAT", "BURI"))
                if (nb and tb and abs(nb - tb) > 2) or (nd and td and abs(nd - td) > 2) \
                        or (nd and tb and tb > nd) or (nb and td and td < nb):
                    continue   # roky se k sobě nehodí (narozen po smrti, zemřel před narozením…)
                if one_word and not ((nb and tb) or (nd and td)):
                    continue
                hits.append(ind)
            if hits:
                similar[k] = hits
        self.diff = dict(new=sorted(new), anchors=sorted(anchors), changed=sorted(changed), in_tree=in_tree,
                         occupied=occupied, similar=similar)
        self.stats["protected"] = sum(1 for k in sel if self.info[k]["protected"])

    def tree_name_lines(self, ind):
        """NAME osoby ze stromu i s podřízenými (GIVN, SURN, _MARNM – FTB ukazuje příjmení po sňatku)."""
        L = []
        for n in self.tree_sub(ind, "NAME")[:1]:
            L.append(f"1 NAME {n['val'].strip()}")
            L += [f"2 {s['tag']} {s['val'].strip()}" for s in n["_sub"] if s["tag"] in ("GIVN", "SURN", "_MARNM")]
        return L

    @staticmethod
    def tree_sub(node, tag):
        return [n for n in node["_sub"] if n["tag"] == tag]

    def anchor_lines(self, k):
        """Kotva: osoba ze stromu jen tak, jak ji strom zná (jméno, pohlaví, narození, úmrtí) – po importu ji Kontrola
        duplicit ve FTB najde a spojí s originálem; nové osoby se připojí přes ni."""
        ind = self.tree_ind[self.P[k]["ged"]]
        L = [f"0 @I{k}@ INDI"]
        if self.personal_photo:
            L.append(f"1 RIN MH:I{k}")
        # I u chráněné osoby: kotva jen vrací do stromu, co v něm už je (jméno, data ze stromu) – nic z projektu.
        zastupne = "Chráněná osoba" if self.info[k]["died"] else "Žijící osoba"
        L += self.tree_name_lines(ind) or [f"1 NAME {zastupne if self.info[k]['protected'] else self.P[k]['n']}"]
        sx = [n["val"].strip() for n in self.tree_sub(ind, "SEX")]
        L.append(f"1 SEX {sx[0] if sx else self.sex(k)}")
        for tag in ("BIRT", "DEAT"):
            for e in self.tree_sub(ind, tag)[:1]:
                L.append(f"1 {tag}" + (f" {e['val'].strip()}" if e["val"].strip() else ""))
                L += [f"2 {s['tag']} {s['val'].strip()}" for s in e["_sub"] if s["tag"] in ("DATE", "PLAC")]
        L += gtext(1, "NOTE", f"KOTVA pro sloučení: tato osoba už je ve stromu ({self.P[k]['ged']}). Po importu ji "
                              "spojte s originálem (Nástroje → Kontrola duplicit, nebo Osoba → Sloučit osoby).")
        L += [f"1 FAMC {x}" for x in self.famc.get(k, [])] + [f"1 FAMS {x}" for x in self.fams_of.get(k, [])]
        return L

    def changed_lines(self, k):
        """Změněná osoba (--se-zmenenymi) nebo kotva se změnami: plné údaje projektu, ale jméno jako ve stromu."""
        L = self.person_lines(k)
        ind = self.tree_ind[self.P[k]["ged"]]
        if not self.info[k]["protected"] and self.tree_name_lines(ind):
            i = next(i for i, l in enumerate(L) if l.startswith("1 NAME "))
            j = i + 1
            while j < len(L) and L[j].startswith(("2 GIVN", "2 SURN")):
                j += 1
            L[i:j] = self.tree_name_lines(ind)
        note = gtext(1, "NOTE", f"ZMĚNA pro sloučení: osoba už je ve stromu ({self.P[k]['ged']}); po importu ji spojte "
                                "s originálem (Kontrola duplicit) – přenesou se nové zápisy a obrázky.")
        at = next((i for i, l in enumerate(L) if l.startswith(("1 FAMC", "1 FAMS"))), len(L))
        return L[:at] + note + L[at:]

    def diff_report(self, ged_out):
        """Přehled změn pro uživatele (Markdown): kotvy ke spojení, nové osoby, změny u osob ve stromu."""
        d, tree_name = self.diff, os.path.basename(self.diff_path)

        def tname(k):
            ind = self.tree_ind[self.P[k]["ged"]]
            n = next((x for x in self.tree_sub(ind, "NAME")), None)
            nm = re.sub(r"\s+", " ", n["val"].replace("/", " ")).strip() if n else self.P[k]["n"]
            mar = next((s["val"].strip() for s in (n["_sub"] if n else []) if s["tag"] == "_MARNM"), "")
            return nm + (f" ({mar})" if mar else "")

        def life(k):
            return self.P[k].get("y") or "?"

        order = {k: i for i, k in enumerate(self.persons, 1)}
        fid = lambda k: order.get(k, "?")   # FTB dá importovaným osobám ID podle pořadí v souboru (strom má 500…)
        tid = lambda g: re.sub(r"\D", "", g) or g

        def oname(ind):   # osoba ze stromu podle záznamu
            n = next((x for x in self.tree_sub(ind, "NAME")), None)
            by = next((year(s["val"]) for e in self.tree_sub(ind, "BIRT") for s in e["_sub"] if s["tag"] == "DATE"), None)
            return (re.sub(r"\s+", " ", n["val"].replace("/", " ")).strip() if n else "?") + (f" (* {by})" if by else "")

        def rel(k):   # vztah nové osoby k osobám v exportu
            out = []
            for f in self.fams:
                if k in (f["h"], f["w"]):
                    out += [f"rodič osoby {self.P[c]['n']} ({c})" for c in f["c"]]
                if k in f["c"]:
                    out += [f"dítě osoby {self.P[x]['n']} ({x})" for x in (f["h"], f["w"]) if x]
            return "; ".join(dict.fromkeys(out))

        def conflicts(k):
            ind, out = self.tree_ind[self.P[k]["ged"]], []
            for tag, label in (("BIRT", "narození"), ("DEAT", "úmrtí")):
                ty = next((year(s["val"]) for e in self.tree_sub(ind, tag) for s in e["_sub"] if s["tag"] == "DATE"), None)
                oy = next((e["year"] for e in self.info[k]["events"] if e["tag"] == tag and e.get("year")), None)
                if ty and oy and ty != oy:
                    out.append(f"{label}: strom {ty} × projekt {oy}" + (" (doloženo zápisem)" if self.P[k].get("st") == "doc" else ""))
            return out

        anchors = [k for k in d["anchors"] if k in self.persons]
        L = [f"# Změny pro MyHeritage – {datetime.date.today():%d. %m. %Y}", "",
             "**Soukromý pracovní přehled.** Jsou v něm i jména lidí, kteří mohou žít. Nikomu ho neposílejte.", "",
             f"Původní strom: `{tree_name}` (stažen {self.tree_date:%d. %m. %Y}). Soubor k importu: `{ged_out}`.", "",
             *(["**POZOR: strom je starší než týden** – osoby, které do něj mezitím přibyly, tady nejsou vidět a po importu "
                "by vznikly duplicity. Stáhněte čerstvý GEDCOM a export zopakujte.", ""] if self.tree_age_days > 7 else []),
             "Postup ve Family Tree Builderu (na projektu synchronizovaném s MyHeritage; předtím Soubor → Záloha):",
             "1. Soubor → Import GEDCOM → tento soubor → **Merge into project**; pak FTB restartujte (obrázky).",
             "2. Spojte kotvy (oddíl 1) – dvojice ID: importovaná osoba dostane ve FTB ID podle pořadí v souboru (1, 2, 3…),",
             "   originál má ID ze stromu (500…). Nástroje → **Kontrola duplicit** se sníženou citlivostí (kolem 40 %) najde",
             "   většinu kotev (ověřeno 8 z 10); spojujte **jen dvojice z oddílu 1**, ostatní nálezy nechte (starší podobnosti",
             "   ve stromu, nebo jiné osoby – u nových osob s upozorněním „nespojujte“). Co Kontrola nenajde, spojte ručně.",
             "3. Zkontrolujte nové osoby (jsou připojené ke kotvám), pak **Sync**.",
             "4. Po Sync ve FTB znovu Soubor → Export GEDCOM do `dokumenty/` (`strom_<datum>.ged`) a spusťte "
             "`ged_import.py <nový strom> \"Výchozí osoba\" --ged-id --zapsat` – jinak by se nové osoby příště tvářily jako nové.",
             "", f"## 1. Kotvy – spojit s originálem ({len(anchors)})", ""]
        if not anchors:
            L.append("Žádné – nové osoby se nepřipojují k nikomu ze stromu.")
        for k in anchors:
            novi = sorted({m for f in self.fams if k in (f["h"], f["w"], *f["c"]) for m in (f["h"], f["w"], *f["c"])
                           if m and m in d["new"]})
            L.append(f"- **{self.P[k]['n']}** ({life(k)}): spojit **ID {fid(k)} × ID {tid(self.P[k]['ged'])}** "
                     f"({tname(k)} ve stromu); připojují se: {', '.join(self.P[m]['n'] for m in novi)}")
            jini = [f"{'otce' if m % 2 == 0 else 'matku'} {oname(d['occupied'][m])} ({d['occupied'][m]['_id']})"
                    for m in novi if m in d["occupied"] and m // 2 == k]
            if jini:
                L.append(f"  - **POZOR: ve stromu už má {' a '.join(jini)}** – po spojení by měl dvoje rodiče. Rozhodněte "
                         "podle přehledu nových osob níže (jiný předek → původní rodiče ve stromu odpojit/smazat; tatáž "
                         "osoba → zapsat vazbu a export zopakovat).")
        L += ["", f"## 2. Nové osoby ({len(d['new'])})", ""]
        for k in d["new"]:
            L.append(f"- {k} **{self.P[k]['n']}** ({life(k)}), ve FTB ID {fid(k)}" + (f" – {rel(k)}" if rel(k) else ""))
            for o in d["similar"].get(k, []):
                L.append(f"  - **Možná už ve stromu jinde: {oname(o)} (ID {tid(o['_id'])}).** Tatáž osoba? Pak `zapis.py ged {k} "
                         f"{o['_id']}` a export zopakujte (jinak duplicita); jiná – v Kontrole duplicit dvojici ID {fid(k)} × "
                         f"{tid(o['_id'])} **nespojujte**.")
            if k in d["occupied"]:
                o = d["occupied"][k]
                L.append(f"  - **Ve stromu je na tomto místě {oname(o)} ({o['_id']}).** Jiná osoba (výzkum našel jiného "
                         f"předka)? Pak ve FTB rozhodněte, koho ponechat. Tatáž osoba (jiný pravopis, chyba ve stromu)? Pak "
                         f"`zapis.py ged {k} {o['_id']}` a export zopakujte – jinak vznikne duplicita.")
        ch = [k for k in d["changed"]]
        L += ["", f"## 3. Osoby ve stromu s novými údaji ({len(ch)})" +
              (" – v souboru, spojit v Kontrole duplicit" if self.with_changed else
               " – v souboru nejsou (doplňte ručně, nebo export s --se-zmenenymi)"), ""]
        for k in ch:
            bits = []
            recs = self.records_of(k)
            if recs:
                bits.append("zápisy: " + "; ".join(f"{self.recs[r].get('nazev', r)}" for r in recs))
            docs = [d_.get("popis") or d_["img"] for d_ in self.docs if d_.get("img")
                    and k in {self.canon(x) for x in d_.get("osoby", [])}]
            if docs:
                bits.append(f"obrázky: {len(docs)}")
            bits += conflicts(k)
            L.append(f"- {k} **{self.P[k]['n']}** ({life(k)}) = {tname(k)} ({self.P[k]['ged']}): " + " | ".join(bits))
        rozpory = [(k, c) for k in sorted(d["in_tree"]) if k not in ch for c in conflicts(k)]
        if rozpory:
            L += ["", "## 4. Rozpory údajů u ostatních osob ve stromu", ""]
            L += [f"- {k} {self.P[k]['n']}: {c}" for k, c in rozpory]
        return "\n".join(L) + "\n"

    def build(self):
        self.load()
        self.prepare()
        self.families()
        if self.diff_path:
            self.diff_classify()
        self.sources = {}
        for f in self.fams:
            e, recs = self.marriage(f)   # i u chráněného páru – fakty „×“ se tím označí jako použité (nejdou do poznámek)
            if any(x and self.info[x]["protected"] for x in (f["h"], f["w"])):
                e, recs = None, []
            f["marr"], f["mrecs"] = e, recs if e else []
        self.documents()
        verze = ""
        vf = os.path.join(ROOT, ".skill_verze")
        if os.path.isfile(vf):
            verze = open(vf, encoding="utf-8").read().strip()
        today = datetime.date.today()
        L = ["0 HEAD", "1 SOUR RODOKMEN", "2 NAME Rodokmen (skill pro Claude Code)"]
        if verze:
            L.append(f"2 VERS {verze}")
        L += [f"1 DATE {today.day} {MONTHS[today.month - 1]} {today.year}", "1 SUBM @U1@",
              "1 GEDC", "2 VERS 5.5.1", "2 FORM LINEAGE-LINKED", "1 CHAR UTF-8", "1 LANG Czech",
              "0 @U1@ SUBM", "1 NAME Rodokmen"]
        for k in self.persons:
            if self.diff_path and k in self.diff["in_tree"]:
                anchor_only = k in self.diff["anchors"] and not (self.with_changed and self.has_new(k))
                L += self.anchor_lines(k) if anchor_only else self.changed_lines(k)
            else:
                L += self.person_lines(k)
        for f in self.fams:
            L += self.family_lines(f)
        L += self.sources_lines()
        L.append("0 TRLR")
        return "\n".join(L) + "\n"


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if argv[:1] in (["-h"], ["--help"]):
        sys.exit(__doc__.strip())
    for s in (sys.stdout, sys.stderr):
        if hasattr(s, "reconfigure"):
            s.reconfigure(encoding="utf-8", errors="replace")
    known = {"--bez-obrazku", "--plne-rozliseni", "--zijici", "--vystup", "--koren", "--prepsat", "--slozka",
             "--cp-v-miste", "--rozdil", "--se-zmenenymi"}
    out, root = None, None
    if "--vystup" in argv:
        i = argv.index("--vystup")
        if i + 1 >= len(argv):
            sys.exit("--vystup potřebuje cestu k souboru.")
        out = argv[i + 1]
    if "--koren" in argv:
        i = argv.index("--koren")
        if i + 1 >= len(argv) or not argv[i + 1].isdigit() or int(argv[i + 1]) < 1:
            sys.exit("--koren potřebuje číslo osoby z data/osoby.py (např. --koren 3).")
        root = int(argv[i + 1])
    diff = None
    if "--rozdil" in argv:
        i = argv.index("--rozdil")
        if i + 1 >= len(argv) or argv[i + 1].startswith("--"):
            sys.exit("--rozdil potřebuje původní strom, např. --rozdil dokumenty/strom.ged (GEDCOM z MyHeritage).")
        diff = os.path.abspath(argv[i + 1])
        if not os.path.isfile(diff):
            sys.exit(f"--rozdil: soubor {argv[i + 1]} neexistuje.")
    elif "--se-zmenenymi" in argv:
        sys.exit("--se-zmenenymi patří k --rozdil <strom.ged>.")
    bad = [a for a in argv if a.startswith("--") and a not in known]
    if bad:
        sys.exit(f"Neznámá volba {bad[0]}. Nápověda: --help")
    folder = "--slozka" in argv
    if folder and "--bez-obrazku" in argv:
        sys.exit("--slozka a --bez-obrazku nejdou spolu: složka je pro obrázky; samotný .ged dá --bez-obrazku.")
    ex = Export(with_images="--bez-obrazku" not in argv, full_res="--plne-rozliseni" in argv, living="--zijici" in argv,
                root=root, cp_in_place="--cp-v-miste" in argv)
    if diff:
        ex.diff_path, ex.with_changed = diff, "--se-zmenenymi" in argv
        if not any(p.get("ged") for p in load_people()["P"].values()):
            sys.exit(prikaz("--rozdil: žádná osoba v data/osoby.py nemá vazbu na strom (ged). Nejdřív "
                     "python3 -I tools/ged_import.py <strom.ged> \"Výchozí osoba\" --ged-id --zapsat."))
    ext = "" if folder else ".zip" if ex.with_images else ".ged"
    if out is None:
        out = os.path.join(ROOT, "pracovni", ("rozdil" if diff else "rodokmen") + (f"_koren{root}" if root else "") + ext)
    out = os.path.abspath(out)
    if folder and out.lower().endswith((".zip", ".ged")):
        sys.exit(f"--vystup {out}: s --slozka je výstup složka (bez přípony .zip/.ged).")
    if not folder and not out.lower().endswith(ext):
        why = "s obrázky je výstup ZIP; samotný .ged dá --bez-obrazku, rozbalenou složku --slozka" if ex.with_images \
            else "--bez-obrazku zapisuje samotný GEDCOM"
        sys.exit(f"--vystup {out}: soubor musí mít příponu {ext} ({why}).")
    web = os.path.abspath(os.path.join(ROOT, "web"))
    if os.path.normcase(out + os.sep).startswith(os.path.normcase(web + os.sep)):
        sys.exit(f"Výstup {out} je ve složce web/ – odtud by soubor šel s webem ven. Zvolte jiné místo "
                 "(výchozí je pracovni/).")
    if folder:
        if os.path.exists(out) and not os.path.isdir(out):
            sys.exit(f"{out} je soubor, ne složka. Zvolte jiný název přes --vystup.")
        taken = os.path.isdir(out) and os.listdir(out)
        if taken and "--prepsat" not in argv:
            sys.exit(f"Složka {out} už existuje a není prázdná. Přepsat export v ní jde volbou --prepsat "
                     "(nahradí se jen rodokmen.ged a media/), nebo zvolte jiný název přes --vystup.")
        if taken and set(os.listdir(out)) - {"rodokmen.ged", "media"}:
            sys.exit(f"Složka {out} obsahuje i jiné soubory než předchozí export – nic nepřepisuji. "
                     "Zvolte jinou složku přes --vystup.")
    elif os.path.exists(out) and "--prepsat" not in argv:
        sys.exit(f"Soubor {out} už existuje. Přepsat ho jde volbou --prepsat, nebo zvolte jiný název přes --vystup.")
    if folder:
        ex.file_base, ex.cutouts_on_person, ex.source_per_record, ex.prefer_full = out, True, True, True
        ex.personal_photo = True
    report = (out if folder else os.path.splitext(out)[0]) + "_zmeny.md" if diff else None
    if report and os.path.exists(report) and "--prepsat" not in argv:
        sys.exit(f"Přehled změn {report} už existuje. Přepsat ho (i s exportem) jde volbou --prepsat.")
    ged = ex.build()
    os.makedirs(out if folder else os.path.dirname(out), exist_ok=True)
    if folder:
        media = os.path.join(out, "media")
        if os.path.isdir(media):
            shutil.rmtree(media)
        # Jako export MyHeritage: UTF-8 s BOM a konce řádků CRLF. Bez BOM Family Tree Builder špatně přečte cestu
        # s diakritikou („Můj disk“) a obrázek nenačte („Failed to Load Image“), i když hlavička uvádí CHAR UTF-8.
        with open(os.path.join(out, "rodokmen.ged"), "w", encoding="utf-8-sig", newline="\r\n") as f:
            f.write(ged)
        for path, src in sorted(ex.media.items()):
            dst = os.path.join(out, *path.split("/"))
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            shutil.copy2(src, dst)
    elif ex.with_images:
        with zipfile.ZipFile(out, "w") as z:
            z.writestr("rodokmen.ged", ged.encode("utf-8"), compress_type=zipfile.ZIP_DEFLATED)
            for path, src in sorted(ex.media.items()):
                z.write(src, path, compress_type=zipfile.ZIP_STORED)
    else:
        with open(out, "w", encoding="utf-8", newline="\n") as f:
            f.write(ged)
    if report:
        with open(report, "w", encoding="utf-8", newline="\n") as f:
            f.write(ex.diff_report(os.path.join(out, "rodokmen.ged") if folder else out))
    st = ex.stats
    n_rec = sum(1 for line in ged.splitlines() if re.match(r"\d+ SOUR @S", line))
    print(f"GEDCOM: {out}")
    if ex.root is not None:
        print(f"  jen osoba č. {ex.root} ({ex.P[ex.root]['n']}) a její předci")
    if diff:
        dd = ex.diff
        print(f"  ROZDÍL proti {os.path.basename(diff)}: nových osob {len(dd['new'])}, kotev ke spojení "
              f"{sum(1 for k in dd['anchors'] if k in ex.persons)}, osob ve stromu s novými údaji {len(dd['changed'])} "
              + ("(v souboru)" if ex.with_changed else "(jen v přehledu; do souboru --se-zmenenymi)"))
        print(f"  Přehled změn a postup: {report}")
        if ex.tree_age_days > 7:
            print(f"  POZOR: strom {os.path.basename(diff)} je z {ex.tree_date:%d. %m. %Y} ({ex.tree_age_days} dní) – mezitím "
                  "mohly ve stromu přibýt osoby (Smart Match, ruční úpravy) a vznikly by duplicity. Stáhněte čerstvý GEDCOM "
                  "(FTB: synchronizovaný projekt → Sync → Soubor → Export GEDCOM), --ged-id --zapsat a export zopakujte.")
        if dd["similar"]:
            print(f"  POZOR: {len(dd['similar'])} nových osob možná už ve stromu je jinde (stejné jméno a rok): "
                  f"{', '.join(map(str, sorted(dd['similar'])))} – ověřte v přehledu změn.")
        if dd["occupied"]:
            print(f"  POZOR: {len(dd['occupied'])} nových osob je na místě, kde strom už někoho má (jiný předek, nebo "
                  f"nespárovaná tatáž osoba): {', '.join(map(str, sorted(dd['occupied'])))} – projděte s uživatelem "
                  "v přehledu změn, než soubor naimportuje.")
    print(f"  {len(ex.persons)} osob, {len(ex.fams)} rodin, {len(ex.sources)} pramenů ({'zápisů' if ex.source_per_record else 'svazků'}), {n_rec} citací zápisů, "
          f"{len(ex.media)} obrázků")
    print(f"  samostatné křty {ex.stats['krty']}, pohřby {ex.stats['pohrby']}, povolání {ex.stats['povolani']}, "
          f"zemřelí bez údaje o úmrtí {ex.stats['zemreli']}")
    if ex.not_occu:
        print(f"  Krátké údaje bez poznaného povolání, v GEDCOM jako poznámka ({len(ex.not_occu)}): "
              + ", ".join(ex.not_occu[:10]) + (" …" if len(ex.not_occu) > 10 else ""))
    if folder:
        print(f"  Jak dál: ve Family Tree Builderu importujte {os.path.join(out, 'rodokmen.ged')}, program restartujte "
              "(fotky jsou vidět až po restartu) a pak Sync "
              "(web MyHeritage bere jen .ged a obrázky z něj nenačte). Gramps: importujte týž .ged. Cesty k obrázkům jsou "
              "absolutní (Family Tree Builder relativní nenačte) – složku před importem nepřesouvejte ani "
              "nepřejmenovávejte; po přesunu export zopakujte.")
    elif ex.with_images:
        print("  Jak dál: ZIP rozbalte (rodokmen.ged a media/ vedle sebe), nebo exportujte rovnou s --slozka. Web "
              "MyHeritage bere jen .ged a obrázky z něj nenačte – s obrázky importujte rodokmen.ged ve Family Tree "
              "Builderu a pak Sync. Gramps: importujte .ged.")
    if ex.living:
        print("  POZOR: včetně žijících a nedávno zemřelých (--zijici) – jejich údaje dostane každá služba, kam soubor "
              "nahrajete; na web nepatří.")
        cloud = next((c for c in CLOUD if c.lower() in out.lower()), None)
        print("  Soubor leží " + (f"ve složce synchronizované do cloudu ({cloud}) – " if cloud else
                                  "ve složce projektu; synchronizuje-li ji cloud (Google Disk, OneDrive, Dropbox…), ")
              + "dostane ho i cloud. Po nahrání ho můžete smazat.")
    else:
        print(f"  chránění (žijící / zemřelí do {PROTECT_DEATH_YEARS} let): {st['protected']} osob jen jako „Žijící / Chráněná osoba“; "
              f"vynechané poznámky {st['notes_skipped']}, příčiny úmrtí {st['causes_skipped']}, "
              f"boční příbuzní {st['side_skipped']}, dokumenty s chráněnou osobou {st['docs_skipped']}")
        shared = sorted(r for r in st["rec_protected"]
                        if any(r in ex.records_of(k) for k in ex.persons if not ex.info[k]["protected"]))
        if shared:
            print("  Zápisy, ve kterých je i chráněná osoba (exportovány bez obrázku a přepisu) – zkontrolujte:")
            for r in shared:
                print("    -", r)
    for w in dict.fromkeys(ex.warn):
        print("  POZOR:", w)
    if ex.missing:
        miss = sorted(ex.missing)
        print(f"  Chybí {len(miss)} obrázků (zápis či dokument je v exportu bez obrázku), např.: "
              + ", ".join(miss[:5]) + (" …" if len(miss) > 5 else ""))
    if ex.unparsed:
        print("  Data, která nešla převést (jsou v GEDCOM jako text v závorkách):")
        for u in ex.unparsed:
            print("    -", u)
    if ex.maybe_cause:
        print(f"  Úmrtí s doplňkem nebo poznámkou, ale bez „příčina:“ ({len(ex.maybe_cause)}) – v GEDCOM jsou jako"
              " poznámka. Je-li v nich příčina úmrtí, označ ji v data/osoby.py „† datum obec, příčina: …“"
              " (ostatní nech) a export zopakuj:")
        for u in ex.maybe_cause:
            print("    -", u)
    if ex.unclear:
        print("  Sňatky bez místa – obec není v mista.json a před partnerem chybí čárka, takže nejde poznat, kde obec"
              " končí (text je v poznámce u sňatku). Oprav v data/osoby.py na „× datum obec, partner“"
              " (nebo obec přidej přes mista.py) a export zopakuj:")
        for u in ex.unclear:
            print("    -", u)


if __name__ == "__main__":
    main()
