#!/usr/bin/env python3
"""Co ještě najít: narození, sňatky a úmrtí předků, ke kterým chybí zápis, od nejsnazšího. Jen čte, bez sítě.

Použití (z kořene projektu):
  co_najit.py                    co jde hledat hned (známe rok i obec), kde je rozmezí do 15 let a oč požádat matriční úřad
  co_najit.py --vse              i události, u kterých máme jen hrubý odhad nebo nevíme nic
  co_najit.py <číslo | jméno>    všechno, co chybí jedné osobě

Co je doložené, určuje tools/doklady.py (stejně jako značky * × † na webu); žijící se vynechávají. Rozmezí let u neznámého data
je odhad podle dětí, svatby a úmrtí: říká, kde začít, není to údaj do dat. „asi“ u obce = odhad podle rodiny. „kniha“ je svazek
z data/svazky.json, který podle názvu pokrývá obec i roky. „deník“ = kde už se u osoby hledalo: než začneš, přečti to
(rejstrik.py denik <číslo>). Zápis, který se nedochoval, napiš k osobě do údajů nebo poznámky („matrika úmrtí se nedochovala“)
a ze seznamu zmizí. Stejný seznam ukazuje web na stránce Co ještě najít. Nápad z forku mosladil/rodokmen-skill (MIT).
"""
import os as _os, sys as _sys; _sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__))); from prikazy import prikaz  # noqa: E402 – příkazy podle systému (tools/prikazy.py)
__doc__ = prikaz(__doc__)
import datetime
import json
import os
import re
import sys

for _s in (sys.stdout, sys.stderr):   # UTF-8 výstup i na Windows bez -X utf8
    if hasattr(_s, "reconfigure"):
        _s.reconfigure(encoding="utf-8", errors="replace")

import doklady  # noqa: E402
from chronologie import udalosti  # noqa: E402
from datumy import MAX, MIN, zminka  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NAZEV = {"N": "narození", "O": "svatba", "Z": "úmrtí"}
ZNAK = {"N": "*", "O": "×", "Z": "†"}
V_KNIZE = {"N": r"\bN\b|(?i:naroz|křt|křest)", "O": r"\bO\b|(?i:oddan|svat|sňat)", "Z": r"\bZ\b|(?i:zemřel|úmrt|pohř)"}
UZKE = 15                                # rozmezí let, které jde ještě projít
SKUPINY = {1: "Známe rok i obec", 2: f"Rozmezí do {UZKE} let", 3: "Jen hrubý odhad", 4: "Požádat matriční úřad"}
_V = "A-ZÁČĎÉĚÍĽĹŇÓŘŠŤÚŮÝŽÄÖÜ"


def vzory_obci(mista):
    """[(název, výraz)] z data/mista.json; chybný výraz hlásí kontrola.py."""
    out = []
    for n, e in (mista or {}).items():
        try:
            out.append((n, re.compile((e.get("re") if isinstance(e, dict) else None) or re.escape(n))))
        except re.error:
            pass
    return out


def obec(fakta, druh, vzory):
    """Obec události z údaje osoby: „* 19. 1. 1861 Lhota č. 34, syn …“ → „Lhota“. Jen začátek údaje, dál jsou obce příbuzných."""
    for f in fakta:
        if not str(f).lstrip().startswith(ZNAK[druh]):
            continue
        zacatek = re.split(r"[,;(]", str(f))[0]
        nalezy = [(m.start(), -len(m[0]), n) for n, rx in vzory if (m := rx.search(zacatek))]
        if nalezy:
            return min(nalezy)[2]
        # obec, která na mapě ještě není: jen s číslem domu, jinak by to mohlo být jméno nevěsty
        if m := re.search(rf"\d\s+([{_V}][^\d]*?)\s+(?:č\.|čp\.)\s*\d", zacatek):
            return m[1]
    return ""


def _roky(d):
    return (None if not d or d.od == MIN else d.od.year, None if not d or d.do == MAX else d.do.year)


def _uzsi(*meze):
    """Průnik rozmezí (od, do), None = bez meze. Rozmezí, které odporuje dřívějším, se vynechá."""
    od = do = None
    for a, b in meze:
        n_od = max((x for x in (od, a) if x is not None), default=None)
        n_do = min((x for x in (do, b) if x is not None), default=None)
        if n_od is None or n_do is None or n_od <= n_do:
            od, do = n_od, n_do
    return od, do


def _knihy(svazky):
    """[(druh, text s obcí, od, do, id, svazek)] – knihy s roky v názvu; rejstříky ne."""
    out = []
    for i, s in (svazky or {}).items():
        nazev = str(s.get("svazek") or "") if isinstance(s, dict) else ""
        r = re.search(r"\b(1[4-9]\d\d|20\d\d)\s*[–-]\s*(1[4-9]\d\d|20\d\d)\b", nazev)
        if r and not re.search(r"rejstřík|index", nazev, re.I):
            out += [(d, f"{nazev} {s.get('popis') or ''}", int(r[1]), int(r[2]), i, s) for d, rx in V_KNIZE.items() if re.search(rx, nazev)]
    return out


def seznam(osoby, vzory=(), svazky=None, letos=None):
    """Chybějící události předků od nejsnazší.

    osoby = {klíč: {n, zena, y, f, doklady (doklady.stav), otec, matka, deti: [klíče], poradi, predek}}
    → [{k, partner, druh, od, do, obec, obec_asi, skupina (SKUPINY), urad, kniha}]"""
    letos = letos or datetime.date.today().year
    ud = {k: udalosti({0: {"y": o.get("y") or "", "f": [str(f) for f in o.get("f") or []]}}, 0) for k, o in osoby.items()}
    nar, sna, umr = ({k: _roky(u[x]) for k, u in ud.items()} for x in ("narozeni", "snatek", "umrti"))
    zil = {k: zminka((o.get("y") or "").strip()) for k, o in osoby.items()}
    kde = {k: {d: obec(o.get("f") or [], d, vzory) for d in NAZEV} for k, o in osoby.items()}
    knihy = _knihy(svazky)
    out = []

    def deti(k, s=None):
        return [d for d in osoby[k].get("deti") or [] if d in osoby and (s is None or s in (osoby[d].get("otec"), osoby[d].get("matka")))]

    def roky_deti(ks):
        r = [nar[d] for d in ks if nar[d] != (None, None)]
        return min((b for _, b in r if b), default=None), max((a for a, _ in r if a), default=None)

    def plus(rok, o):
        return None if rok is None else rok + o

    def kniha(druh, misto, od, do):
        if not misto or od is None or do is None:
            return None
        rx = re.compile(rf"(?<!\w){re.escape(misto)}(?!\w)")
        vhodne = [(b - a, str(i), s) for d, t, a, b, i, s in knihy if d == druh and a <= od and do <= b and rx.search(t)]
        if not vhodne:
            return None
        _, i, s = min(vhodne, key=lambda x: x[:2])
        return dict(id=i, nazev=str(s.get("svazek") or i), url=str(s.get("url") or ""))

    def pridej(k, druh, stav, zname, meze, obce, partner=None):
        od, do = zname if stav != "nezname" else _uzsi(zname, *meze)
        vlastni = kde[k][druh] or (kde[partner][druh] if partner is not None else "")
        misto = vlastni or next((o for o in obce if o), "")
        sire = do - od if od is not None and do is not None else None
        urad = stav == "pozadat" or do is not None and do > letos - doklady.LHUTA[druh]
        skupina = 4 if stav == "pozadat" else 1 if stav == "hledat" and vlastni and sire is not None and sire <= 2 \
            else 2 if sire is not None and sire <= UZKE and misto else 3
        out.append(dict(k=k, partner=partner, druh=druh, od=od, do=do, obec=misto, obec_asi=bool(misto) and not vlastni,
                        skupina=skupina, urad=urad, kniha=kniha(druh, misto, od, do)))

    pary = set()
    for k, o in osoby.items():
        stavy = o.get("doklady") or {}
        if not o.get("predek") or "Z" not in stavy:   # bez stavu úmrtí = žijící nebo skrytá
            continue
        prvni, posledni = roky_deti(deti(k))
        zena = o.get("zena")
        misto_deti = next((kde[d]["N"] for d in deti(k) if kde[d]["N"]), "")
        rodice = [r for r in (o.get("otec"), o.get("matka")) if r in osoby]
        if stavy.get("N") in ("hledat", "pozadat", "nezname"):
            pridej(k, "N", stavy["N"], nar[k],
                   [(None, umr[k][1]), (None, min(zil[k], default=None)), (plus(posledni, -50 if zena else -75), plus(prvni, -15)),
                    (plus(posledni, -45 if zena else -60), plus(prvni, -16 if zena else -18)), (plus(sna[k][0], -40), plus(sna[k][1], -16))],
                   [kde[d]["N"] for r in rodice for d in deti(r) if d != k] + [kde[r][d] for r in rodice for d in "ZO"] + [kde[k]["O"], misto_deti])
        if stavy["Z"] in ("hledat", "pozadat", "nezname"):
            pridej(k, "Z", stavy["Z"], umr[k],
                   [(nar[k][0], None), (posledni if zena else plus(posledni, -1), None), (sna[k][0], None), (max(zil[k], default=None), None),
                    (None, plus(nar[k][1], 95)), (None, plus(prvni, 75))],
                   [misto_deti, kde[k]["O"], kde[k]["N"]])
        if stavy.get("O") in ("hledat", "pozadat", "nezname"):
            # druhý z páru: rodič společných dětí; svatba patří do seznamu jednou
            druzi = {r for d in deti(k) for r in (osoby[d].get("otec"), osoby[d].get("matka")) if r in osoby and r != k}
            s = next(iter(druzi)) if len(druzi) == 1 else None
            if s is not None and (frozenset((k, s)) in pary or (osoby[s].get("doklady") or {}).get("O") == "ano"):
                continue
            pary.add(frozenset((k, s)))
            p1, _ = roky_deti(deti(k, s))
            zname, stav = sna[k], stavy["O"]
            if stav == "nezname" and s is not None and (osoby[s].get("doklady") or {}).get("O") in ("hledat", "pozadat"):
                zname, stav = sna[s], osoby[s]["doklady"]["O"]
            dva = [k] + ([s] if s is not None else [])
            nevesta = next((x for x in dva if osoby[x].get("zena")), None)
            pridej(k, "O", stav, zname,
                   [*((plus(nar[x][0], 16), umr[x][1]) for x in dva), (plus(p1, -20), plus(p1, 1))],
                   [kde[nevesta]["N"] if nevesta is not None else "", misto_deti], s)
    out.sort(key=lambda x: (x["skupina"], x["kniha"] is None, osoby[x["k"]].get("poradi", 0), "NOZ".index(x["druh"])))
    return out


def roky_text(x):
    od, do = x["od"], x["do"]
    if od is None and do is None:
        return "rok neznáme"
    if od is None or do is None:
        return f"nejpozději {do}" if od is None else f"nejdřív {od}"
    return str(od) if od == do else f"{od}–{do}"


def z_webu(people):
    """Osoby pro seznam() z dat webu (export_web.py) – každý přístup jen ze svých lidí a z toho, co o nich vidí."""
    return {s: dict(n=p["name"], zena=p["sex"] == "F", y=p.get("y"), f=p.get("facts"), doklady=p.get("doklady"), otec=p.get("father"), matka=p.get("mother"),
                    deti=[d["slug"] for d in p.get("kids") or []] + ([p["child"]] if p.get("child") else []),
                    poradi=p.get("k") or 0, predek=not p.get("extra") and (p.get("k") or 0) > 1 and p.get("st") != "unk")
            for s, p in people.items()}


def z_projektu(ns, zaznamy, svazky):
    """Osoby pro seznam() z data/osoby.py a data/zaznamy.json."""
    import ucastnici
    from export_web import placeholder, zijici
    ucastnici.dopln_r(ns, zaznamy)
    P, R, SAME = ns.get("P") or {}, ns.get("RODINA") or {}, ns.get("SAME") or {}
    zap = {z["klic"]: dict(key=z["klic"], kind=z.get("druh"), date=z.get("datum") or "", index=z.get("index"), summary=z.get("shrnuti") or "",
                           vdesc=(svazky.get(z.get("svazek")) or {}).get("popis") or "") for z in zaznamy if isinstance(z, dict) and z.get("klic")}
    cil = lambda k: SAME.get(k, k)   # noqa: E731
    ma = lambda k: k in P or k in R   # noqa: E731
    out, zapisy = {}, {}
    for k, o in [*((k, o) for k, o in P.items() if isinstance(k, int)), *R.items()]:
        c = cil(k)
        zapisy.setdefault(c, []).extend(o.get("r") or [])
        if k == c:
            muz = o.get("sex", "M") == "M" if k == 1 or isinstance(k, str) else k % 2 == 0
            out[k] = dict(n=o.get("n") or "", zena=not muz, y=o.get("y"), f=o.get("f"), otec=None, matka=None, deti=[],
                          poradi=k if isinstance(k, int) else 0, predek=isinstance(k, int) and k > 1 and o.get("st") != "unk")
    for k, o in [*((k, o) for k, o in P.items() if isinstance(k, int)), *R.items()]:
        for pole, r in (("otec", 2 * k), ("matka", 2 * k + 1)) if isinstance(k, int) else (("otec", o.get("otec")), ("matka", o.get("matka"))):
            if ma(r) and cil(r) in out:
                out[cil(k)][pole] = cil(r)
                if cil(k) not in out[cil(r)]["deti"]:
                    out[cil(r)]["deti"].append(cil(k))
    for k, x in out.items():
        o = P[k] if isinstance(k, int) else R[k]
        rodina = bool(o.get("partner")) or any(out[d]["otec"] is None or not placeholder(out[out[d]["otec"]]) for d in x["deti"])   # jako na webu: svobodná matka ne
        x["doklady"] = doklady.stav({"y": o.get("y"), "f": o.get("f"), "note": o.get("note")}, [zap[r] for r in dict.fromkeys(zapisy[k]) if r in zap],
                                    o.get("_role"), rodina=rodina, zijici=zijici(o.get("y"), o.get("note") or "", [str(f) for f in o.get("f") or []]))
    return out


def main(argv):
    if {"-h", "--help"} & set(argv):
        return print(__doc__.strip())

    def jload(jmeno, jinak):
        cesta = os.path.join(ROOT, "data", jmeno)
        if not os.path.exists(cesta):
            return jinak
        with open(cesta, encoding="utf-8-sig") as f:
            return json.load(f)
    ns = {}
    with open(os.path.join(ROOT, "data", "osoby.py"), encoding="utf-8-sig") as f:
        exec(f.read(), ns)
    import denik
    zaznamy, svazky = jload("zaznamy.json", []), jload("svazky.json", {})
    osoby = z_projektu(ns, zaznamy, svazky)
    vse = seznam(osoby, vzory_obci(jload("mista.json", {})), svazky)
    v_deniku = {}
    for z in denik.nacti_zaznamy()[0] if os.path.exists(denik.LOG) else []:
        for o in z.get("osoby") or []:
            v_deniku.setdefault(str(o), []).append(str(z.get("id")))
    kdo = " ".join(a for a in argv if a != "--vse").strip()
    if kdo:
        hledana = (ns.get("SAME") or {}).get(int(kdo), int(kdo)) if kdo.isdigit() else None
        vse = [x for x in vse if any(q == hledana if hledana is not None else kdo.lower() in osoby[q]["n"].lower()
                                     for q in (x["k"], x["partner"]) if q is not None)]
        if not vse:
            return print(f"„{kdo}“: nic nechybí, nebo taková osoba mezi předky není.")
    for skupina in (1, 2, 4, 3):
        cast = [x for x in vse if x["skupina"] == skupina]
        skryt = skupina == 3 and not kdo and "--vse" not in argv
        print(f"\n== {SKUPINY[skupina]}: {len(cast)}" + (" (vypíše --vse)" if skryt and cast else ""))
        for x in () if skryt else cast:
            jm = " a ".join(f"{osoby[q]['n']} ({q})" for q in (x["k"], x["partner"]) if q is not None)
            cisla = v_deniku.get(str(x["k"]), [])
            dal = [f"kniha {x['kniha']['id']}: {x['kniha']['nazev'][:60]}"] if x["kniha"] else []
            dal += ["možná ještě na matričním úřadě"] if x["urad"] and skupina != 4 else []
            dal += [f"deník {', '.join(cisla[-4:])}"] if cisla else []
            print(f"  {NAZEV[x['druh']]:<8} {jm}: {roky_text(x)}, {('asi ' if x['obec_asi'] else '') + x['obec'] if x['obec'] else 'obec neznáme'}"
                  + (f"  [{'; '.join(dal)}]" if dal else ""))


if __name__ == "__main__":
    main(sys.argv[1:])
