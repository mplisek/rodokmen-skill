#!/usr/bin/env python3
"""Časová návaznost v rodokmenu: data narození, sňatku a úmrtí z data/osoby.py jako intervaly.

Používá ho tools/kontrola.py (upozornění v terminálu), tools/export_web.py (stránka Časová osa na webu)
a tools/graf.py (stejná pravidla pro strom z GEDCOMu). Jediné místo s pravidly o věku rodičů.
Samostatně: `python -I -X utf8 tools/chronologie.py` vypíše jen tato upozornění. Jen standardní knihovna.

Data čte tools/datumy.py (společné pro všechny kontroly): každé datum je interval „nejdřív – nejpozději“ podle toho,
jak přesně je zapsané: „14. 2. 1890“ jeden den, „3/1867“ celý měsíc, „1890“ celý rok, „asi 1720“ ± ASI_ROKY let,
„před 1740“ cokoli do konce roku 1740, „po 1921“ cokoli od roku 1921, „asi 1760–64“ rozmezí. Hlásí se jen rozpor,
který platí pro všechna možná data. Ověřený neobvyklý údaj se odškrtne polem `overeno` u osoby (reference/data.md).
"""
import calendar, os, re, sys
from fractions import Fraction
from dataclasses import dataclass, replace

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))   # python -I nepřidává složku skriptu
from datumy import ASI_ROKY, MAX, MIN, ZNAKY, Datum, datum, fakt, vek as _vek, z_y as _z_y  # noqa: E402,F401


def zastupna(p):
    """Místo v rodokmenu bez skutečné osoby („otec neuveden“) – stejná podmínka jako export_web.placeholder."""
    n = p.get("n", "")
    return n.startswith(("otec neuveden", "matka neuvedena")) or n in ("", "?")


_NEJISTY_FAKT = re.compile(r"pravděpodobn|nejspíš|\bsnad\b|\(\?\)", re.I)
_ODKAZ = re.compile(r"\((\d+)\)")          # „Anna Malá (517)“ – číslo osoby v rodokmenu


def nejpresnejsi(fakty):
    """Z faktů o jedné události [(text, Datum)] to nejpřesnější datum, které se slučuje s prvním uvedeným.

    „† před 1766“ upřesní „† 12. 3. 1745 (pravděpodobně)“, zůstane ale nejisté. Údaj, který prvnímu odporuje
    („* asi 1754“ a „* 1. 5. 1761“), nerozhodne: platí první. Upřesňuje jen fakt se značkou, ne věta o křtu či pohřbu."""
    if not fakty:
        return None
    prvni = fakty[0][1]
    f, d = min([fakty[0]] + [(f, d) for f, d in fakty[1:] if f.lstrip()[:1] in ZNAKY and d.od <= prvni.do and d.do >= prvni.od],
               key=lambda x: x[1].do - x[1].od)
    return replace(d, approx=True) if d is not prvni and _NEJISTY_FAKT.search(f) else d


def _jmeno(P, k):
    return re.sub(r"\(.*?\)|\?", " ", (P.get(k) or {}).get("n") or "").split()


def _shoda(P, SAME, f, druhy):
    """Mluví fakt o sňatku f o osobě `druhy`? 3 = podle čísla v závorce, 2 = podle příjmení,
    1 = jen podle křestního jména, 0 = nepozná se, -1 = o někom jiném."""
    for m in _ODKAZ.finditer(f):
        n = SAME.get(int(m[1]), int(m[1]))
        if n == druhy:
            return 3
        if any(s[:4] in f[max(0, m.start() - 40):m.start()] for s in _jmeno(P, n)):   # jinak to může být letopočet
            return -1
    prijmeni = _jmeno(P, druhy)[-1:]
    if prijmeni and prijmeni[0][:5] in f:
        return 2
    krestni = re.match(r"\s*(\w+)(?:\s*\((\w+)\))?", P[druhy]["n"])   # „Marie (Marjana) Dvořáková“
    return int(any(j and re.search(rf"\b{j}\b", f) for j in krestni.groups())) if krestni else 0


def snatek_paru(P, k, druhy, SAME=None):
    """Datum sňatku osoby k s osobou `druhy` (hlavní čísla): z faktů obou, nejdřív podle čísla, pak podle příjmení a jména.

    Nenajde-li se, platí jediný sňatek uvedený u k, pokud není výslovně s někým jiným; z více sňatků se nehádá."""
    SAME = SAME or {}

    def snatky(x):
        return [f for celek in (P.get(x) or {}).get("f", []) if isinstance(celek, str)   # „× I. …; × II. …“ jsou dva sňatky
                for f in re.split(r";\s*(?=×)", celek) if f.lstrip()[:1] == "×"]

    vlastni = snatky(k)
    if not _jmeno(P, druhy) or zastupna(P[druhy]):
        return next((d for f in vlastni for d in [datum(f)] if d), None)
    nalez = {1: [], 2: [], 3: []}
    for ja, ten in ((k, druhy), (druhy, k)):
        for f in snatky(ja):
            sila, d = _shoda(P, SAME, f, ten), datum(f)
            if sila > 0 and d:
                nalez[sila].append((f, d))
    if d := nejpresnejsi(nalez[3] or nalez[2] or nalez[1]):
        return d
    return datum(vlastni[0]) if len(vlastni) == 1 and _shoda(P, SAME, vlastni[0], druhy) >= 0 else None


def udalosti(P, k, SAME=None):
    """Narození, sňatek s druhým rodičem z rodokmenu a úmrtí osoby k: {"narozeni", "snatek", "umrti"} → Datum | None.

    Fakta mají přednost před y; za narození se bere i „pokřtěn 4. 12. 1786“, za úmrtí „pohřben …“. Z více údajů
    platí nejpřesnější (nejpresnejsi), sňatek se hledá u obou rodičů (snatek_paru)."""
    p = P[k]
    fakty = [(f, x) for f in p.get("f", []) for x in [fakt(f)] if x and x[1]]

    def udaj(znak):
        return nejpresnejsi([(f, d) for f, (z, d) in fakty if z == znak])

    yb, yd = _z_y(p.get("y"))
    druhy = (SAME or {}).get(k ^ 1, k ^ 1) if k > 1 else None
    return {"narozeni": udaj("*") or yb, "snatek": snatek_paru(P, k, druhy, SAME), "umrti": udaj("†") or yd}


PRAVIDLA = ("umrti-pred-narozenim", "snatek-mlady", "snatek-po-umrti", "otec-zemrel", "matka-zemrela",
            "vek-matky", "vek-otce", "vysoky-vek", "snatek-po-diteti")
POHROBEK_DNI = 280                    # dítě se může narodit až ~9 měsíců po smrti otce
MATKA_VEK, OTEC_VEK = (15, 50), (15, 75)   # věk rodiče při narození dítěte, mimo rozsah = upozornění
SNATEK_VEK = 15
NEJVYSSI_VEK = 105
NEJISTE_STAVY = ("prob", "mh", "fam")
_JISTE, _NEJISTE = " – jeden z údajů asi nesedí.", " – údaje jsou nejisté, možná nesedí."


@dataclass(frozen=True)
class Varovani:
    k: int                  # osoba, u které se ukazuje ⚠ (u pravidel rodič–dítě dítě)
    pravidlo: str           # klíč z PRAVIDLA (do pole overeno)
    text: str               # neutrální věta pro web i terminál
    mozna: bool             # nejisté údaje („asi“, stav prob/mh/fam) – mírnější znění
    osoby: tuple            # dotčené osoby (hlavní čísla): k a případně rodič


# ---- pravidla nad dvojicí dat (sdílí kontrola() pro osoby.py i graf.py pro GEDCOM) -------------------------------

def vek_rodice(b, rb, zena):
    """Věk rodiče narozeného `rb` při narození dítěte `b`: None (možné), ("pred", None) – rodič se narodil až po
    dítěti, ("mlady", nejvýš let), ("stary", nejméně let). Hranice MATKA_VEK, OTEC_VEK."""
    lo, hi = MATKA_VEK if zena else OTEC_VEK
    if b.do < rb.od:
        return "pred", None
    if _vek(rb.od, b.do) < lo:
        return "mlady", _vek(rb.od, b.do)
    if _vek(rb.do, b.od) > hi:
        return "stary", _vek(rb.do, b.od)
    return None


def po_smrti_rodice(b, rd, zena):
    """Dní mezi úmrtím rodiče `rd` a narozením dítěte `b`, když je to víc, než jde (matka 0, otec POHROBEK_DNI)."""
    dni = (b.od - rd.do).days
    return dni if dni > (0 if zena else POHROBEK_DNI) else None


def zivot(b, d):
    """Rozpor narození × úmrtí jedné osoby: None, ("umrti-pred-narozenim", None), ("vysoky-vek", nejméně let)."""
    if d.do < b.od:
        return "umrti-pred-narozenim", None
    if _vek(b.do, d.od) > NEJVYSSI_VEK:
        return "vysoky-vek", _vek(b.do, d.od)
    return None


def _let(n):
    return f"{n} {'rok' if n == 1 else 'roky' if 2 <= n <= 4 else 'let'}"


def kontrola(P, SAME=None):
    """Rozpory v časové návaznosti, které platí pro všechna možná data v intervalech. Bez odškrtnutých (overeno)."""
    SAME = SAME or {}
    osoby = {k for k in P if isinstance(k, int) and k >= 1 and k not in SAME and not zastupna(P[k])}
    ud = {k: udalosti(P, k, SAME) for k in osoby}
    overeno = {}
    for k in P:
        o = P[k].get("overeno") if isinstance(P[k], dict) else None
        overeno.setdefault(SAME.get(k, k), set()).update(o if isinstance(o, dict) else ())

    def muz(k):
        return P[1].get("sex", "M") == "M" if k == 1 else k % 2 == 0

    def rodic(pozice):
        k = SAME.get(pozice, pozice)
        return k if k in osoby else None

    out = []

    def pridej(k, pravidlo, text, data, lide, zaver=None):
        if pravidlo in overeno.get(k, ()):
            return
        mozna = any(d.approx for d in data) or any(P[x].get("st") in NEJISTE_STAVY for x in lide)
        out.append(Varovani(k, pravidlo, text + (zaver or (_NEJISTE if mozna else _JISTE)), mozna or bool(zaver), tuple(lide)))

    for k in sorted(osoby):
        n, u = P[k]["n"], ud[k]
        b, m, d = u["narozeni"], u["snatek"], u["umrti"]
        jemu = "mu" if muz(k) else "jí"
        z = zivot(b, d) if b and d else None
        if z and z[0] == "umrti-pred-narozenim":
            pridej(k, z[0], f"{n}: úmrtí ({d.text}) je dřív než narození ({b.text})", (b, d), (k,))
        elif z:
            pridej(k, z[0], f"{n}: mezi narozením ({b.text}) a úmrtím ({d.text}) je nejméně {_let(z[1])}", (b, d), (k,))
        if b and m and _vek(b.od, m.do) < SNATEK_VEK:
            pridej(k, "snatek-mlady", f"{n}: sňatek ({m.text}) je dřív než narození ({b.text})" if m.do < b.od else
                   f"{n}: při sňatku ({m.text}) by {jemu} bylo nejvýš {_let(_vek(b.od, m.do))}", (b, m), (k,))
        if m and d and m.od > d.do:
            pridej(k, "snatek-po-umrti", f"{n}: sňatek ({m.text}) je až po úmrtí ({d.text})", (m, d), (k,))
        if not b:
            continue
        syn, syna, narodil = ("syn", "syna", "narodil") if muz(k) else ("dcera", "dcery", "narodila")
        otec, matka = rodic(2 * k), rodic(2 * k + 1)
        svatba = otec and matka and snatek_paru(P, otec, matka, SAME)
        if svatba and svatba.od > b.do:
            pridej(k, "snatek-po-diteti", f"{n}: narození ({b.text}) je dřív než sňatek rodičů ({svatba.text}; {P[otec]['n']} a {P[matka]['n']})",
                   (b, svatba), (k, otec, matka), " – možná se narodil%s před svatbou, nebo jeden z údajů nesedí." % ("" if muz(k) else "a"))
        for pozice, zena in ((2 * k, False), (2 * k + 1, True)):
            r = rodic(pozice)
            if not r:
                continue
            rb, rd, rn = ud[r]["narozeni"], ud[r]["umrti"], P[r]["n"]
            if rd and po_smrti_rodice(b, rd, zena):
                pridej(k, "matka-zemrela" if zena else "otec-zemrel",
                       f"{rn} {'zemřela' if zena else 'zemřel'} {rd.text}, {syn} {n} se {narodil} {b.text}", (b, rd), (k, r))
            v = vek_rodice(b, rb, zena) if rb else None
            if not v:
                continue
            pravidlo, jemu_r = ("vek-matky", "jí") if zena else ("vek-otce", "mu")
            if v[0] == "pred":
                text = (f"{rn} se podle údajů {'narodila' if zena else 'narodil'} ({rb.text}) až po narození "
                        f"{syna} ({n}, {b.text})")
            else:
                text = (f"{rn}: při narození {syna} ({n}, {b.text}) by {jemu_r} bylo "
                        f"{'nejvýš' if v[0] == 'mlady' else 'nejméně'} {_let(v[1])}")
            pridej(k, pravidlo, text, (b, rb), (k, r))
    return out


def radky(P, SAME=None):
    """Řádky časové osy [(pozice, hlavní číslo)]: otec nad dítětem, matka pod ním (průchod stromem in-order).

    Předek v rodokmenu vícekrát (SAME = {alias: hlavní}) se na místě aliasu zopakuje i s celou větví předků
    – stejně jako ve vějíři (fan_chart.py, #31). Zástupné osoby („otec neuveden“) řádek nemají.
    """
    SAME = SAME or {}
    mapa = {k: k for k in P if isinstance(k, int) and k >= 1 and k not in SAME}
    vlastni = sorted(mapa)
    for a, c in sorted(SAME.items()):
        for k in vlastni:
            d = k.bit_length() - c.bit_length()
            if d >= 0 and k >> d == c:
                mapa.setdefault((a << d) | (k - (c << d)), k)

    def poradi(k):   # pořadí uzlu k v nekonečném binárním stromu při průchodu in-order (mezery ve stromu nevadí)
        g = k.bit_length() - 1
        return Fraction(2 * (k - (1 << g)) + 1, 1 << (g + 1))
    return [(k, mapa[k]) for k in sorted(mapa, key=poradi) if not zastupna(P[mapa[k]])]


def rok(d):
    """Desetinný rok pro kreslení osy (2. 7. 1890 ≈ 1890,5)."""
    return d.year + (d.timetuple().tm_yday - 1) / (366 if calendar.isleap(d.year) else 365)


def zije(p, ud, dnes):
    """Žijící: poznámka „Žijící…“ (reference/soukromi.md), nebo bez úmrtí a narozen v posledních 100 letech."""
    if (p.get("note") or "").startswith("Žijící"):
        return True
    b = ud.get("narozeni")
    return ud.get("umrti") is None and b is not None and b.od != MIN and b.od.year >= dnes.year - 100


def main():
    if sys.argv[1:2] in (["-h"], ["--help"]):
        sys.exit(__doc__.strip())
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    ns = {}
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    exec(open(os.path.join(root, "data", "osoby.py"), encoding="utf-8-sig").read(), ns)
    v = kontrola(ns.get("P", {}), ns.get("SAME", {}))
    for x in v:
        print(f"upozornění: časová návaznost u osoby {x.k}: {x.text} Pokud údaj platí, přidej k osobě {x.k} "
              f"do overeno: \"{x.pravidlo}\": \"proč údaj platí\"")
    print(f"{len(v)} upozornění" if v else "Časová návaznost bez nálezů.")


if __name__ == "__main__":
    main()
