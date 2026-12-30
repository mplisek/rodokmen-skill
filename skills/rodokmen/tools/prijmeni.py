"""Přehled příjmení v rodokmenu pro stránku webu /prijmeni/ (volá export_web.py): která příjmení se vyskytují, kdy, kde a u koho.

Mužský a ženský tvar patří k sobě (Hájek – Hájková, Novotný – Novotná), rozdíl jen v délce samohlásky nebo ve zdvojení je totéž
příjmení (Bláha – Blaha, Hofmann – Hofman). Jinak podobná příjmení (Kopecký × Kopečný, Žák × Žáček) zůstanou zvlášť; spojí je jen
web.json „prijmeni_spojit“. Proto ne volný klíč z jmena.py, ten hledá i tvary, které spolu nesouvisejí. Nic nestahuje."""
import re
from collections import Counter

from jmena import _KR, bez_diakritiky

NEZNAME = re.compile(r"příjmení\s+(?:\w+\s+)?nezn", re.I)   # „(příjmení neznámé)“ i „(rodné příjmení neznámé)“ = v n je příjmení po muži
PRIDOMEK = re.compile(r"\s+(?:st\.|ml\.|starší|mladší|z|ze|řečen\w*|psan\w*|zvan\w*|vulgo|alias)(?:\s.*)?$")
SLOVO = re.compile(r"\w+(?:-\w+)*")
DLOUHE = str.maketrans("áéíóúůý", "aeiouuy")


def prijmeni(jmeno, zena=False):
    """Příjmení ze jména osoby, nebo None: „Jan Novák st.“ → Novák; „Anna (příjmení neznámé)“, „Anna Marie“, „otec neuveden“ → None."""
    if NEZNAME.search(jmeno or ""):
        return None
    slova = PRIDOMEK.sub("", re.sub(r"\([^)]*\)", " ", jmeno or "").split(",")[0].strip()).split()
    p = slova[-1] if len(slova) > 1 else ""
    if not SLOVO.fullmatch(p) or not p[0].isupper() or p.isupper():
        return None
    if zena and not p.endswith("á") and bez_diakritiky(p) in _KR:   # „Anna Marie“: druhé křestní jméno
        return None
    return p


def _zaklad(p):
    return re.sub(r"(.)\1+", r"\1", p.lower().translate(DLOUHE))


def _kmen(p, zensky):
    """Společný kmen mužského tvaru a tvaru na -ová: Hájek, Hájková → hajk; Kouba, Koubová → koub; Krejčí, Krejčová → krejč."""
    k = _zaklad(p)
    if zensky:
        k = k[:-3]
    elif len(k) > 3 and k[-1] in "aoei":
        k = k[:-1]
    elif k.endswith(("dě", "tě", "ně")):   # Zdeně, Zdeňová
        k = k[:-2] + {"d": "ď", "t": "ť", "n": "ň"}[k[-2]]
    return re.sub(r"e([kcl])$", r"\1", k) if len(k) > 3 else k


def _na_ova(p):
    return p.lower().endswith("ová") and len(p) > 5 or p.lower().endswith("ových")


def skupiny(tvary, otec=None, spojit=()):
    """{(tvar, je žena): klíč příjmení}. Ženský tvar, ke kterému je víc mužských (Pešková: Pešek i Peška), zůstane zvlášť;
    rozhodne jen příjmení otce, otec = {(tvar, je žena): příjmení otce}."""
    out, podle_kmene = {}, {}
    for t, zena in tvary:
        if _na_ova(t):
            continue
        k = _zaklad(t[:-1] + "ý" if zena and t.endswith("á") else t)
        out[t, zena] = k
        podle_kmene.setdefault(_kmen(t, False), set()).add(k)
    for t, zena in tvary:
        if _na_ova(t):
            kmen = _kmen(t[:-3] + "á" if t.lower().endswith("ových") else t, True)
            muzske = podle_kmene.get(kmen, set())
            o = (otec or {}).get((t, zena))
            o = _zaklad(o) if o else None
            out[t, zena] = next(iter(muzske)) if len(muzske) == 1 else o if o in muzske else "ova:" + kmen
    for dvojice in spojit:
        klice = {k for (t, _), k in out.items() if t in dvojice}
        cil = next((out[x] for t in dvojice for x in ((t, False), (t, True)) if x in out), None)
        out = {x: cil if k in klice else k for x, k in out.items()}
    return out


def _roky(p):
    return [int(r) for r in re.findall(r"\b(?:1[2-9]|20)\d\d\b", p.get("y") or "")]


def _nejcastejsi(c):
    return sorted(c, key=lambda t: (-c[t], bez_diakritiky(t), t))


def prehled(people, lines, spojit=()):
    """Data stránky: {"seznam": [{nazev, tvary, puvodni, lide, predku, od, do, mista, rody, nejstarsi}], "bez": osob bez známého
    příjmení}. people a lines jsou z exportu daného přístupu, takže každý přístup vidí jen své; pořadí podle počtu osob."""
    osoby, bez = {}, 0
    for s, p in people.items():
        t = prijmeni(p.get("modern") or p["name"], p["sex"] == "F")
        if t:
            osoby[s] = (t, p["sex"] == "F")
        else:
            bez += 1
    # stejný tvar může mít každý jiného otce: klíč se určuje po dvojicích (tvar, otec)
    otcove = {}
    for s, x in osoby.items():
        o = next((osoby[r][0] for r in people[s].get("parents") or [] if r in osoby and not osoby[r][1]), None)
        otcove.setdefault(x, {})[s] = o
    spolecne = skupiny(list(otcove), spojit=spojit)
    podle = {}
    for x, deti in otcove.items():
        for s, o in deti.items():
            k = spolecne[x]
            if k.startswith("ova:") and o:
                k = skupiny(list(otcove), {x: o}, spojit)[x]
            podle.setdefault(k, []).append(s)
    seznam = []
    for clenove in podle.values():
        clenove.sort(key=lambda s: (min(_roky(people[s]), default=9999), people[s]["name"]))
        muzi, zeny = (Counter(osoby[s][0] for s in clenove if osoby[s][1] == z) for z in (False, True))
        tvary = _nejcastejsi(muzi) + [t for t in _nejcastejsi(zeny) if t not in muzi]
        for dvojice in spojit:   # název spojených určuje první tvar ve web.json
            if dvojice and dvojice[0] in tvary:
                tvary.sort(key=lambda t: t != dvojice[0])
        zname = {bez_diakritiky(t) for t in tvary}
        puvodni = Counter()
        for s in clenove:
            for z in () if people[s].get("skryto") else people[s].get("zap") or ():
                slova = re.sub(r"\([^)]*\)", " ", str(z)).split()
                if slova and SLOVO.fullmatch(slova[-1]) and bez_diakritiky(slova[-1]) not in zname:
                    puvodni[slova[-1]] += 1
        roky = [r for s in clenove for r in _roky(people[s])]
        mista = Counter((m["slug"], m["name"]) for s in clenove for m in people[s].get("places") or [])
        predci = [s for s in clenove if not people[s].get("extra")]
        # nejstarší předek: doložený má přednost před domněnkou
        dolozeni = [s for s in predci if people[s].get("st") == "doc" and _roky(people[s])]
        seznam.append(dict(
            nazev=tvary[0], tvary=tvary, puvodni=_nejcastejsi(puvodni), lide=clenove, predku=len(predci),
            od=min(roky, default=None), do=max(roky, default=None),
            mista=[dict(slug=a, name=b, pocet=n) for (a, b), n in sorted(mista.items(), key=lambda x: (-x[1], x[0]))],
            rody=[l["slug"] for l in sorted(lines.values(), key=lambda l: l["k"]) if set(clenove) & set(l["people"])],
            nejstarsi=next(iter(dolozeni or [s for s in predci if _roky(people[s])]), None)))
    seznam.sort(key=lambda x: (-len(x["lide"]), bez_diakritiky(x["nazev"])))
    return dict(seznam=seznam, bez=bez)
