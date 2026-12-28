"""Co je u osoby doložené zápisem a co zbývá: stav narození (N), sňatku (O) a úmrtí (Z) pro značky * × † na webu.

Volá ho export_web.py. Stav se jen odvozuje z údajů osoby a jejích zápisů, nic se nevyplňuje navíc:
  ano       zápis osoby toho druhu (role v zápisu, nebo u zápisu bez rolí stejný rok)
  hledat    údaj známe, zápis chybí
  pozadat   údaj známe, zápis nebude online: mladší kniha je ještě na matričním úřadě, nebo to říká údaj sám
  nezname   údaj neznáme, nebo je jen odhad
  neni      zápis se nedochoval (podle slov v údaji)
"""
import datetime, os, re, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))   # python -I nepřidává složku skriptu
from chronologie import udalosti  # noqa: E402
from datumy import datum  # noqa: E402

UDALOST = {"N": "narozeni", "O": "snatek", "Z": "umrti"}
ROLE = {"N": ("křtěnec",), "O": ("ženich", "nevěsta"), "Z": ("zemřelý",)}
SLOVA = {"N": r"^\*|narozen|křest|křtu|křtů|pokřt", "O": r"^×|sňat|oddac|oddán|svatb", "Z": r"^†|úmrt|zemřel|pohřb|pohřeb"}
LHUTA = {"N": 100, "O": 75, "Z": 75}   # jak dlouho je kniha na matričním úřadě (§ 23, reference/zadosti.md)
NEDOCHOVAL = re.compile(r"\bnedochova|\bshořel[ay]?\b.*\bmatri|\bmatri\w*\b.*\bshořel", re.I)
OFFLINE = re.compile(r"\bonline není|\bnení online|\bjen na matričním úřad", re.I)
BEZ_SNATKU = re.compile(r"\bsňatek nebyl|\bnesezdan|\bzemřel[a]? svobodn|\bsvobodn[ýá]\b", re.I)


def stav(osoba, zapisy, role=None, rodina=False, zijici=False, dnes=None):
    """{"N": stav, "O": stav, "Z": stav}; co se osoby netýká, chybí (sňatek bez rodiny, úmrtí žijícího).

    osoba = {"y", "f"}, zapisy = [{"key", "kind", "date", "index"}], role = {klíč zápisu: role osoby}."""
    rok_ted = (dnes or datetime.date.today()).year
    fakta = [str(f) for f in osoba.get("f") or []]
    ud = udalosti({0: dict(osoba, f=fakta)}, 0)
    out = {}
    for druh, jmeno in UDALOST.items():
        texty = [f for f in fakta if re.search(SLOVA[druh], f.strip(), re.I)]
        if druh == "Z" and zijici or druh == "O" and (any(map(BEZ_SNATKU.search, fakta)) or not (rodina or ud[jmeno])):
            continue
        d = ud[jmeno]
        # u sňatku každý fakt „×“: druhý sňatek má jiný rok
        data = [x for x in (datum(f) for f in texty if f.lstrip().startswith("×")) if x] if druh == "O" else []
        data = data or ([d] if d else [])
        if any(_dokazuje(z, druh, data, (role or {}).get(z["key"])) for z in zapisy):
            out[druh] = "ano"
        elif any(map(NEDOCHOVAL.search, texty)):
            out[druh] = "neni"
        elif d is None or d.approx or d.otevrene:
            out[druh] = "nezname"
        elif d.do.year > rok_ted - LHUTA[druh] or any(map(OFFLINE.search, texty)):
            out[druh] = "pozadat"
        else:
            out[druh] = "hledat"
    return out


def _dokazuje(z, druh, data, role):
    if z.get("kind") != druh or z.get("index"):   # položka rejstříku ještě není zápis
        return False
    if role:
        return role in ROLE[druh]
    r = re.search(r"\b1[4-9]\d\d\b|\b20\d\d\b", z.get("date") or "")
    # křest a pohřeb mohou být až v dalším roce (narozen 30. 12., pokřtěn 1. 1.)
    return bool(r) and any(not d.otevrene and d.od.year <= int(r[0]) <= d.do.year + (druh != "O") for d in data)


def uplnost(st, stavy):
    """„uplne“, „co-slo“ (chybí jen nedochovaný zápis), „castecne“; jen u osoby doložené matrikou, jinak None."""
    if st != "doc" or not stavy:
        return None
    s = set(stavy.values())
    return "uplne" if s == {"ano"} else "co-slo" if s <= {"ano", "neni"} else "castecne"
