#!/usr/bin/env python3
"""Porovnání prvního a kontrolního čtení zápisu po pevných polích (reference/zapisy.md → Pevná pole pro kontrolní čtení).

Obě čtení vyplní tatáž pole podle druhu zápisu. Shoda pole po normalizaci = ověřeno; neshoda (i pole, které jedno čtení
nemá nebo nepřečetlo) = spor pro uživatele – nástroj ho připíše do dávky pracovni/sporna_cteni.json (klíč zápisu, výřez,
pole, obě čtení), ze které se udělá stránka s odpověďmi (SKILL.md → Spornou věc). Žádné třetí čtení. Nic v data/ nemění.

Použití (z kořene projektu):
  python3 -I tools/cteni.py vzor N|O|Z                         prázdný formulář čtení (křest, sňatek, úmrtí)
  python3 -I tools/cteni.py davka <klíč> [<klíč> …] | --od <commit>
      připraví kontrolní čtení naslepo v pracovni/cteni_davka/: očíslované kopie výřezů (a záhlaví stránky) a prázdné
      formuláře; vypíše jen číslo, druh, svazek, snímek a rámeček – klíč, název, shrnutí ani přepis ne.
      --od <commit> = zápisy od toho commitu nové nebo změněné a zatím neověřené
  python3 -I tools/cteni.py porovnej pracovni/cteni_<klic>_1.json pracovni/cteni_<klic>_2.json
      kód 0 = všechna pole se shodují (zápis smí být ověřený), 1 = spor nebo neověřené pole, 2 = chybný vstup
  python3 -I tools/cteni.py porovnej-davku [--denik RRRR-MM-DD | --nanecisto]
      porovná všechny vyplněné cteni_dNN_2.json poslední dávky; první čtení vezme z cteni_dNN_1.json, jinak
      z pracovni/cteni_prvni/<klíč>.json (nalez.py, pole „cteni“). --denik zapíše řádek deníku za každý zápis.
      --nanecisto nic nezapíše a u sporů vypíše obě hodnoty: rozdíly jen ve formě sjednoť ve formulářích a porovnej znovu.
  python3 -I tools/cteni.py spory                              přehled nerozhodnutých sporů po zápisech
Vstup: {"klic": "<klíč zápisu>", "druh": "N", "vyrez": "vyrezy/<klíč>.jpg", "pole": {"datum_krtu": "…", …}, "necitelne": ["kmotri"],
        "mimo_vyrez": ["datum_krtu"]}      mimo_vyrez = pole, které na výřezu není (měsíc v záhlaví): neověřené, ne spor

První čtení opsané ze staršího přepisu: přidej "z_prepisu": true a pole, která přepis nevede, vynech – vyjdou jako neověřená,
ne jako spor.

Normalizace: mezery a interpunkce, malá písmena, w = v, „č.“ = „čp.“; v datu měsíc slovem = číslem (i starý pravopis);
věk s jednotkou let = bez jednotky. Ve jménech platí latinské a německé tvary křestních jmen za české (jmena.py),
na pořadí slov a pořadí kmotrů či svědků nezáleží. Liší-li se jména jen háčky a čárkami, je to „shoda, nejisté“
(údaj s „(?)“, prob); jiné písmeno v příjmení je spor. Pole mimo výřez, jehož přečtené části si
odporují (jiný den, chybí jen rok), je spor. Pole prázdné v obou čteních = „nevede se“ (zápis údaj nemá), ne spor; liší-li se
hodnoty jen „(?)“, je to „shoda, nejisté“ (údaj zůstane s otazníkem, prob). Kratší přepis téhož pole (podmnožina slov) je spor, ne shoda.
"""
import os as _os, sys as _sys; _sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__))); from prikazy import prikaz  # noqa: E402 – příkazy podle systému (tools/prikazy.py)
__doc__ = prikaz(__doc__)
import json
import os
import re
import shutil
import subprocess
import sys
import unicodedata

import soubory  # noqa: E402 – zápis, který počká na zamčený soubor (tools/soubory.py)

for _s in (sys.stdout, sys.stderr):
    if hasattr(_s, "reconfigure"):
        _s.reconfigure(encoding="utf-8", errors="replace")

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SPORY = os.path.join(ROOT, "pracovni", "sporna_cteni.json")
DAVKA = os.path.join(ROOT, "pracovni", "cteni_davka")
ZAHLAVI = 0.15   # horní část stránky, kde bývá rok, měsíc a názvy sloupců (stejně jako vyrez.py)
PRVNI = os.path.join(ROOT, "pracovni", "cteni_prvni")   # první čtení po polích (nalez.py)
CISLA = os.path.join(ROOT, "pracovni", "cteni_klice.json")   # čísla formulářů všech dávek (čtenáři neukazovat)
JMENNA = ("dite", "otec_jmeno", "matka_jmeno", "matka_rodne", "matka_otec", "kmotri", "zenich_jmeno", "nevesta_jmeno",
          "zenich_rodice", "nevesta_rodice", "svedci", "jmeno")
SEZNAMY = ("kmotri", "svedci")

POLE = {
    "N": ("datum_narozeni", "datum_krtu", "dite", "otec_jmeno", "otec_stav", "otec_dum", "otec_obec", "matka_jmeno", "matka_rodne",
          "matka_otec", "kmotri"),
    "O": ("datum", "zenich_jmeno", "zenich_vek", "zenich_stav", "zenich_dum", "zenich_obec", "zenich_rodice", "nevesta_jmeno",
          "nevesta_vek", "nevesta_stav", "nevesta_dum", "nevesta_obec", "nevesta_rodice", "svedci"),
    "Z": ("datum_umrti", "datum_pohrbu", "jmeno", "stav", "dum", "obec", "vek", "pricina"),
}


def norm(t):
    return re.sub(r"[\s.,;:]+", " ", str(t)).strip().casefold().replace("w", "v")


def bez_diakritiky(t):
    return "".join(c for c in unicodedata.normalize("NFD", t) if not unicodedata.combining(c))


# pořadí je důležité (července před června, Martii před Maii)
MESICE = ((r"(7|sept?)b(e)?r", 9), (r"(8|oct|okt)b(e)?r", 10), (r"9b(e)?r", 11), (r"(x|10|dec)b(e)?r", 12),
          (r"jan|ledn|leden", 1), (r"feb|únor|února", 2), (r"mart|marz|mär|břez", 3), (r"ma[ijy]|květ", 5), (r"apr|dub", 4),
          (r"červenc|července", 7), (r"jun|červen|června", 6), (r"jul", 7), (r"aug|srp", 8), (r"sep|září", 9),
          (r"oct|okt|říj|října", 10), (r"nov|listop", 11), (r"dec|dez|prosin", 12))


def _mesic(slovo):
    if not re.fullmatch(r"[^\W\d_]{3,}|(7|8|9|10|x)b(e)?r\w*", slovo):
        return slovo
    holy = bez_diakritiky(slovo)
    for vzor, cislo in MESICE:
        if re.match(vzor, slovo) or re.match(bez_diakritiky(vzor), holy):
            return str(cislo)
    return slovo


def _krestni():
    """{tvar křestního jména (bez diakritiky, w = v): český tvar} z tools/jmena.py."""
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))   # -I nepřidává složku skriptu
    import jmena
    return {k.replace("w", "v"): v for k, v in jmena._KR.items()}


def norm_jmena(pole, t):
    """Křestní jména na český tvar a slova osoby seřazená; u kmotrů a svědků i osoby. Rodiče („syn A a B“) se neřadí –
    prohození by zaměnilo otce a matku."""
    tvary = _krestni()
    casti = re.split(r"[,;]|(?<!\w)(?:a|und|et)(?!\w)", str(t)) if pole in SEZNAMY else [str(t)]
    out = []
    for cast in casti:
        slova = [tvary.get(bez_diakritiky(s), s) for s in norm(cast.replace(",", " ")).split()]
        if not pole.endswith("rodice"):
            slova.sort()
        if slova:
            out.append(" ".join(slova))
    return " | ".join(sorted(out))


def norm_pole(pole, t):
    if pole in JMENNA:
        return norm_jmena(pole, t)
    n = re.sub(r"(?<!\w)(?:čp|č p|č|cp|c p)(?=\s+\d)", "č", norm(t))
    if pole.endswith("vek"):
        n = re.sub(r"(?<!\w)(\d+) (?:let|léta|roků|roku|rok|r|jahre?|jahr|ann(?:orum|os|i)?)(?!\w)", r"\1", n)
        n = re.sub(r"(?<!\w)(?:annorum|annos|anni|ann|aetatis) (\d+)(?!\w)", r"\1", n)
    if pole.startswith("datum") or re.search(r"(?<!\d)1[5-9]\d\d(?!\d)", n):
        n = " ".join(_mesic(s) for s in n.split())
    return n


def nacti(cesta):
    try:
        with open(cesta, encoding="utf-8-sig") as f:
            d = json.load(f)
    except (OSError, ValueError) as e:
        raise ValueError(f"{cesta}: {e}")
    if not isinstance(d, dict) or d.get("druh") not in POLE:
        raise ValueError(f"{cesta}: chybí „druh“ (N, O nebo Z)")
    cislo = str(d.get("klic", ""))
    d["klic"] = klice_davky().get(cislo, d.get("klic", ""))   # formulář z dávky nese jen číslo
    if re.fullmatch(r"d\d+", cislo) and d["klic"] == cislo:
        raise ValueError(f"{cesta}: číslo {cislo} žádná dávka nezná")
    if str(d.get("vyrez", "")).startswith("pracovni/cteni_davka/"):
        d["vyrez"] = f"vyrezy/{d['klic']}.jpg"
    if not re.fullmatch(r"[a-z0-9_]+", str(d.get("klic", ""))):
        raise ValueError(f"{cesta}: chybí „klic“ zápisu")
    pole = d.get("pole") or {}
    d["varovani"] = []
    for seznam in ("necitelne", "mimo_vyrez"):   # slovní popis místo názvu pole: vzít názvy, které v něm jsou
        jen = []
        for polozka in d.get(seznam) or []:
            nalezene = [p for p in POLE[d["druh"]] if re.search(rf"(?<![a-z_]){p}(?![a-z_])", str(polozka))]
            if str(polozka) not in nalezene:
                d["varovani"].append(f"{os.path.basename(cesta)}: {seznam} „{polozka}“ není název pole – "
                                     + (f"beru {', '.join(nalezene)}" if nalezene else "vynechávám, zápis nebude ověřený"))
            if not nalezene:
                d["neurcite"] = True
            jen += nalezene
        d[seznam] = jen
    cizi = sorted(set(pole) - set(POLE[d["druh"]]))
    if cizi:
        raise ValueError(f"{cesta}: pole {', '.join(cizi)} nejsou pevná pole druhu {d['druh']} ({', '.join(POLE[d['druh']])})")
    return d


SHODA = ("shoda", "shoda, nejisté", "nevede se")
MIMO = "neověřeno (mimo výřez)"   # není shoda ani spor
BEZ_PRVNIHO = "neověřeno (starší přepis údaj nevede)"   # první čtení se "z_prepisu": true a bez pole
NEOVERENE = (MIMO, BEZ_PRVNIHO)


def bez_jistoty(t):
    return re.sub(r"\s*\(\?\)", "", str(t))


def porovnej(a, b):
    """[(pole, vysledek, a, b)] pro pole, která má aspoň jedno čtení; vysledek „shoda“, nebo popis sporu."""
    if (a["klic"], a["druh"]) != (b["klic"], b["druh"]):
        raise ValueError("čtení nejsou ke stejnému zápisu a druhu")
    pa, pb = a.get("pole") or {}, b.get("pole") or {}
    na, nb = set(a.get("necitelne") or []), set(b.get("necitelne") or [])
    mimo = set(a.get("mimo_vyrez") or []) | set(b.get("mimo_vyrez") or [])
    out = []
    for p in POLE[a["druh"]]:
        if p not in pa and p not in pb and p not in na and p not in nb and p not in mimo:
            continue
        va, vb = pa.get(p), pb.get(p)
        prazdne = lambda v: v is None or not str(v).strip() or str(v).strip() in ("-", "–", "—")
        if p in mimo:
            vysl = MIMO
            if not prazdne(va) and not prazdne(vb):   # přečtené části si nesmějí odporovat
                ta, tb = (set(norm_pole(p, bez_jistoty(v)).split()) for v in (va, vb))
                if not (ta <= tb or tb <= ta):
                    vysl = "neshoda"
        elif p in na or p in nb:
            vysl = "nečitelné"
        elif prazdne(va) and prazdne(vb):
            vysl = "nevede se"                      # zápis údaj nevede (obě čtení prázdná) – shoda, ne spor
        elif p not in pa and a.get("z_prepisu") is True:
            vysl = BEZ_PRVNIHO
        elif prazdne(va):
            vysl = "první čtení neuvádí"
        elif prazdne(vb):
            vysl = "kontrolní čtení neuvádí"
        elif norm_pole(p, va) == norm_pole(p, vb):
            vysl = "shoda"
        elif norm_pole(p, bez_jistoty(va)) == norm_pole(p, bez_jistoty(vb)):
            vysl = "shoda, nejisté"                 # liší se jen „(?)“ – hodnota sedí, v datech zůstane s otazníkem (prob)
        elif p in JMENNA and bez_diakritiky(norm_pole(p, va)) == bez_diakritiky(norm_pole(p, vb)):
            vysl = "shoda, nejisté"                 # jen háčky a čárky
        else:
            vysl = "neshoda"
        out.append((p, vysl, va, vb))
    return out


def nacti_spory():
    try:
        with open(SPORY, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return []


def uloz_json(cesta, d):
    soubory.zapis_json(cesta, d)


def zapis_spory(a, radky):
    """(nově přidané, už vedené) spory zápisu; u vedeného se obnoví čtené možnosti."""
    d = nacti_spory()
    znam = {(s.get("klic"), s.get("pole")): s for s in d}
    nove = vedene = 0
    for p, vysl, va, vb in radky:
        if vysl in SHODA or vysl in NEOVERENE:
            continue
        moznosti = [x for x in (va, vb) if x is not None]
        if (a["klic"], p) in znam:
            znam[(a["klic"], p)].update(spor=vysl, moznosti=moznosti)
            vedene += 1
        else:
            d.append({"klic": a["klic"], "vyrez": a.get("vyrez") or f"vyrezy/{a['klic']}.jpg", "pole": p, "spor": vysl,
                      "moznosti": moznosti, "navrh": None})
            nove += 1
    uloz_json(SPORY, d)
    return nove, vedene


def vypis_spory():
    d = nacti_spory()
    if not d:
        return "žádné spory"
    out, po_klicich = [], {}
    for s in d:
        po_klicich.setdefault(s.get("klic"), []).append(s)
    for klic, spory in po_klicich.items():
        out.append(f"{klic}  ({spory[0].get('vyrez')})")
        out += [f"  {s.get('pole')}: {s.get('spor')} | " + " × ".join(str(x) for x in s.get("moznosti") or []) for s in spory]
    out.append(f"celkem {len(d)} sporných polí v {len(po_klicich)} zápisech")
    return "\n".join(out)


def klice_davky():
    """{číslo formuláře: klíč zápisu} všech dávek; čísla se neopakují (starší formulář nesmí ukázat na jiný zápis)."""
    out = {}
    for cesta in (os.path.join(DAVKA, "klice.json"), CISLA):   # klice.json: dávka ze starší verze nástroje
        try:
            with open(cesta, encoding="utf-8") as f:
                out.update(json.load(f))
        except (OSError, ValueError):
            pass
    return out


def _data(nazev, vychozi):
    try:
        with open(os.path.join(ROOT, "data", nazev), encoding="utf-8-sig") as f:
            return json.load(f)
    except (OSError, ValueError):
        return vychozi


def klice_od(commit):
    """Klíče zápisů od commitu nových nebo změněných, zatím neověřených."""
    r = subprocess.run(["git", "-C", ROOT, "show", f"{commit}:./data/zaznamy.json"], capture_output=True)
    if r.returncode:
        raise ValueError(f"--od {commit}: git soubor z toho commitu nepřečetl ({r.stderr.decode('utf-8', 'replace').strip()[:200]})")
    stare = {z.get("klic"): z for z in json.loads(r.stdout.decode("utf-8-sig"))}
    return [z["klic"] for z in _data("zaznamy.json", [])
            if z.get("klic") and not z.get("overeno") and not z.get("ukazka") and stare.get(z["klic"]) != z]


def zahlavi(klic, cil):
    """Horní pruh snímku stránky (rok, měsíc, názvy sloupců): uložený od nalez.py, jinak z uloženého celého snímku."""
    hotove = os.path.join(ROOT, "pracovni", "zahlavi", klic + ".jpg")
    if os.path.exists(hotove):
        shutil.copyfile(hotove, cil)
        return True
    zdroj = os.path.join(ROOT, "zdroje", klic + ".jpg")
    try:
        with open(os.path.join(ROOT, "pracovni", "vyrezy_oblasti.json"), encoding="utf-8") as f:
            oblast = json.load(f).get(klic)
    except (OSError, ValueError):
        oblast = None
    stranky = os.path.join(ROOT, "pracovni", "nalez")
    kandidati = []
    z = next((z for z in _data("zaznamy.json", []) if z.get("klic") == klic), {})
    if isinstance(z.get("snimek"), int) and os.path.isdir(stranky):   # celá stránka stažená nalez.py (ARON)
        kandidati = [os.path.join(stranky, f"{z.get('svazek')}_{z['snimek']:04d}.jpg")]
    if oblast == [0, 0, 1, 1]:
        kandidati.append(zdroj)
    zdroj_stranky = next((c for c in kandidati if os.path.exists(c)), None)
    if not zdroj_stranky:
        return False
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))   # -I nepřidává složku skriptu
    import obraz
    m = obraz.najdi_magick()
    if not m:
        return False
    r = subprocess.run([m, zdroj_stranky, "-crop", f"100%x{round(ZAHLAVI * 100)}%+0+0", "+repage",
                        "-resize", "2000x2000>", cil], capture_output=True)
    return r.returncode == 0 and os.path.exists(cil)


def plne_rozliseni(klic, cislo):
    """Výřez v plném rozlišení po částech nejvýš LIMIT_CTENI px (dNN.jpg je zmenšený – u dvoustran nečitelný).
    Vrací počet částí; 0 = není potřeba nebo to nejde."""
    zdroj = os.path.join(ROOT, "zdroje", klic + ".jpg")
    if not os.path.exists(zdroj):
        return 0
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))   # -I nepřidává složku skriptu
    import obraz
    import vyrez
    m = obraz.najdi_magick()
    if not m:
        return 0
    r = subprocess.run([m, zdroj, "-format", "%w %h", "info:"], capture_output=True, text=True)
    if r.returncode:
        return 0
    w, h = (int(x) for x in r.stdout.split())
    if max(w, h) <= 1800:
        return 0
    n = 0
    for y, vyska in vyrez.rozdel(h, vyrez.LIMIT_CTENI):
        for x, sirka in vyrez.rozdel(w, vyrez.LIMIT_CTENI):
            cil = os.path.join(DAVKA, f"{cislo}_plne_{chr(97 + n)}.jpg")
            subprocess.run([m, zdroj, "-crop", f"{sirka}x{vyska}+{x}+{y}", "+repage", "-quality", "92", cil], check=True)
            n += 1
    return n


def porovnej_davku(datum=None, nanecisto=False):
    """Porovná vyplněná kontrolní čtení poslední dávky; s datem zapíše řádky deníku (jednou). Kód 0 = všechno shodné."""
    mapa, zaznamy = klice_davky(), {z.get("klic"): z for z in _data("zaznamy.json", [])}
    formulare = sorted(f for f in (os.listdir(DAVKA) if os.path.isdir(DAVKA) else []) if re.fullmatch(r"cteni_d\d+_2\.json", f))
    if not formulare:
        print("CHYBA: žádná dávka (cteni.py davka)")
        return 2
    zapsane = os.path.join(DAVKA, "denik_zapsan.json")
    try:
        with open(zapsane, encoding="utf-8") as f:
            hotove = set(json.load(f))
    except (OSError, ValueError):
        hotove = set()
    kod = 0
    for jmeno in formulare:
        cislo = jmeno.split("_")[1]
        klic = mapa.get(cislo)
        prvni = os.path.join(DAVKA, f"cteni_{cislo}_1.json")
        if not os.path.exists(prvni):
            prvni = os.path.join(PRVNI, f"{klic}.json")
        try:
            if not os.path.exists(prvni):
                raise ValueError("chybí první čtení")
            x, y = nacti(prvni), nacti(os.path.join(DAVKA, jmeno))
            if not any(str(v or "").strip() for v in (y.get("pole") or {}).values()):
                raise ValueError("kontrolní čtení není vyplněné")
            radky = porovnej(x, y)
        except ValueError as e:
            print(f"{cislo} {klic}: přeskočeno – {e}")
            kod = 1
            continue
        if not nanecisto:
            zapis_spory(x, radky)
        shodna = [p for p, v, _, _ in radky if v in SHODA]
        nejista = [p for p, v, _, _ in radky if v == "shoda, nejisté"]
        sporna = [p for p, v, _, _ in radky if v not in SHODA and v not in NEOVERENE]
        bez_prvniho = [p for p, v, _, _ in radky if v == BEZ_PRVNIHO]
        mimo = [p for p, v, _, _ in radky if v == MIMO]
        cele = len(shodna) == len(radky) and not (x.get("neurcite") or y.get("neurcite"))
        kod = kod if cele else 1
        print(f"{cislo} {klic}: " + ("ověřený" if cele else "neověřený") + f" | shoda: {', '.join(shodna) or '–'}"
              + (f" | nejisté (?): {', '.join(nejista)}" if nejista else "")
              + (f" | spor: {', '.join(sporna)}" if sporna else "") + (f" | mimo výřez: {', '.join(mimo)}" if mimo else "")
              + (f" | starší přepis nevede: {', '.join(bez_prvniho)}" if bez_prvniho else ""))
        for p, v, va, vb in radky if nanecisto else []:
            if p in sporna:
                print(f"  {p}: {v} | první: {va} | kontrolní: {vb}")
        for v in x["varovani"] + y["varovani"]:
            print(f"  VAROVÁNÍ: {v}")
        if datum and klic not in hotove:
            z = zaznamy.get(klic) or {}
            kde = f"svazek {z.get('svazek') or '–'}, snímek {z.get('snimek') or '–'}"
            a = ["pridej", "--datum", datum, "--zdroj-typ", "archiv", "--zdroj", kde, "--hledano",
                 "Kontrolní čtení zápisu po polích.", "--odkaz", klic, "--rozsah", kde]
            a += (["--vysledek", "nalezeno", "--overeno", "--nalez", "Kontrolní čtení se shoduje ve všech polích."] if cele else
                  ["--vysledek", "částečně", "--nalez",
                   f"Kontrolní čtení: shoda v {len(shodna)} polích, spor v {len(sporna)}, mimo výřez {len(mimo)}"
                   + (f", bez prvního čtení {len(bez_prvniho)}." if bez_prvniho else ".")])
            r = subprocess.run([sys.executable, "-I", "-X", "utf8", os.path.join(ROOT, "tools", "denik.py"), *a], cwd=ROOT,
                               capture_output=True, text=True, encoding="utf-8")
            if r.returncode:
                print(f"  deník NEZAPSÁN: {(r.stderr or r.stdout).strip()}")
                kod = 1
            else:
                hotove.add(klic)
                uloz_json(zapsane, sorted(hotove))
    if nanecisto:
        print("(nanečisto: spory ani deník se nezapsaly)")
        return kod
    print("Plně shodné zapiš přes oprava.py (zaznamy → overeno: kontrolni-cteni); spory: cteni.py spory")
    return kod


def davka(klice):
    zaznamy = {z.get("klic"): z for z in _data("zaznamy.json", [])}
    chybi = [k for k in klice if k not in zaznamy]
    if chybi:
        raise ValueError(f"zápisy {', '.join(chybi)} v data/zaznamy.json nejsou")
    boxy = _data("zvyrazneni.json", {})
    vsechna = klice_davky()
    posledni = max((int(c[1:]) for c in vsechna if re.fullmatch(r"d\d+", c)), default=0)
    shutil.rmtree(DAVKA, ignore_errors=True)
    os.makedirs(DAVKA, exist_ok=True)
    mapa, out = {}, []
    for k in klice:
        z = zaznamy[k]
        vyrez = os.path.join(ROOT, "vyrezy", k + ".jpg")
        if z.get("druh") not in POLE or not os.path.exists(vyrez):
            out.append(f"přeskočen 1 zápis druhu {z.get('druh')}: " + ("bez pevných polí – rovnou k uživateli"
                       if z.get("druh") not in POLE else "chybí výřez"))
            continue
        c = f"d{posledni + len(mapa) + 1:02d}"
        mapa[c] = k
        shutil.copyfile(vyrez, os.path.join(DAVKA, c + ".jpg"))
        plne = plne_rozliseni(k, c)
        hlava = zahlavi(k, os.path.join(DAVKA, c + "_zahlavi.jpg"))
        uloz_json(os.path.join(DAVKA, f"cteni_{c}_2.json"),
                  {"klic": c, "druh": z["druh"], "vyrez": f"pracovni/cteni_davka/{c}.jpg",
                   "pole": {p: "" for p in POLE[z["druh"]]}, "necitelne": [], "mimo_vyrez": [],
                   "napoveda": "necitelne a mimo_vyrez: jen názvy polí z „pole“, bez popisu; obec v tvaru ze zápisu"})
        out.append(f"{c}  druh {z['druh']}  svazek {z.get('svazek') or '–'}  snímek {z.get('snimek') or '–'}  "
                   f"rámeček {(boxy.get(k) or {}).get('boxes') or '–'}  záhlaví {'ano' if hlava else 'ne'}"
                   + (f"  plné rozlišení {c}_plne_*.jpg ({plne})" if plne else ""))
    uloz_json(CISLA, {**vsechna, **mapa})
    out.append(f"{len(mapa)} zápisů v pracovni/cteni_davka/ (pracovni/cteni_klice.json čtenáři neukazuj). Čtenář vyplní cteni_dNN_2.json; "
               "první čtení ulož jako cteni_dNN_1.json se stejným klíčem dNN (není-li už z nalez.py).")
    out.append("Plné rozlišení čti jen, když v dNN.jpg něco přečíst nejde. Pak: cteni.py porovnej-davku")
    return "\n".join(out)


def main(argv=None):
    a = sys.argv[1:] if argv is None else argv
    if a[:1] == ["vzor"] and len(a) == 2 and a[1] in POLE:
        print(json.dumps({"klic": "<klíč zápisu>", "druh": a[1], "vyrez": "vyrezy/<klíč>.jpg",
                          "pole": {p: "" for p in POLE[a[1]]}, "necitelne": []}, ensure_ascii=False, indent=1))
        return 0
    if a == ["spory"]:
        print(vypis_spory())
        return 0
    if a[:1] == ["davka"] and len(a) > 1:
        try:
            if a[1] == "--od":
                if len(a) != 3:
                    raise ValueError("davka --od <commit>")
                klice = klice_od(a[2])
            else:
                klice = a[1:]
            if not klice:
                print("žádný zápis k ověření")
                return 0
            print(davka(klice))
        except ValueError as e:
            print(f"CHYBA: {e}")
            return 2
        return 0
    if a[:1] == ["porovnej-davku"] and (len(a) == 1 or len(a) == 3 and a[1] == "--denik"):
        return porovnej_davku(a[2] if len(a) == 3 else None)
    if a == ["porovnej-davku", "--nanecisto"]:
        return porovnej_davku(nanecisto=True)
    if a[:1] != ["porovnej"] or len(a) != 3:
        print(__doc__)
        return 2
    try:
        x, y = nacti(a[1]), nacti(a[2])
        radky = porovnej(x, y)
    except ValueError as e:
        print(f"CHYBA: {e}")
        return 2
    for v in x["varovani"] + y["varovani"]:
        print(f"VAROVÁNÍ: {v}")
    neurcite = x.get("neurcite") or y.get("neurcite")
    for p, vysl, va, vb in radky:
        print(f"  {p}: {vysl}" + ("" if vysl in SHODA else f" | první: {va} | kontrolní: {vb}"))
    nejista = [p for p, v, _, _ in radky if v == "shoda, nejisté"]
    if nejista:
        print(f"Nejisté (v datech nech „(?)“ a prob): {', '.join(nejista)}")
    if all(v in SHODA for _, v, _, _ in radky) and radky and not neurcite:
        print(f"{x['klic']}: všechna pole se shodují – zápis je ověřený. Zapiš výsledek:\n"
              f"  1. oprava.py: {{\"soubor\": \"zaznamy\", \"klic\": \"{x['klic']}\", \"pole\": {{\"overeno\": \"kontrolni-cteni\"}}}}"
              " a fakta osob z ověřených polí jako doc (fakta_nahrad)\n"
              "  2. denik.py pridej … --vysledek nalezeno --overeno (krátce: kontrolní čtení po polích, shoda)")
        return 0
    if not radky:
        print("CHYBA: žádné pole k porovnání")
        return 2
    nove, vedene = zapis_spory(x, radky)
    overena = [p for p, v, _, _ in radky if v in SHODA and v != "nevede se"]
    mimo = [p for p, v, _, _ in radky if v == MIMO]
    bez_prvniho = [p for p, v, _, _ in radky if v == BEZ_PRVNIHO]
    sporna = len(radky) - sum(v in SHODA for _, v, _, _ in radky) - len(mimo) - len(bez_prvniho)
    if sporna:
        print(f"{x['klic']}: spor v {sporna} polích, do pracovni/sporna_cteni.json přidáno {nove}, už vedeno {vedene} – "
              "rozhodne uživatel (SKILL.md → Spornou věc), do té doby prob (přehled: cteni.py spory)")
    if mimo:
        print(f"{x['klic']}: neověřeno, mimo výřez: {', '.join(mimo)} – udělej širší výřez (nebo záhlaví), jinak zůstane prob")
    if bez_prvniho:
        print(f"{x['klic']}: neověřeno, starší přepis nevede: {', '.join(bez_prvniho)} – zůstane prob, dokud je nepřečte i druhé čtení")
    if overena:
        print(f"Ověřená pole (částečně ověřený zápis): {', '.join(overena)} – fakta z nich smí být doc (oprava.py fakta_nahrad); "
              "u zápisu zatím žádné „overeno“, deník --vysledek částečně")
    return 1


if __name__ == "__main__":
    sys.exit(main())
