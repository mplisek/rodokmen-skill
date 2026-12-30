#!/usr/bin/env python3
"""Rodinné vzorce (co se v rodině opakuje přes generace) a kontrola výběru zajímavostí na webu. Pravidla: reference/pribehy.md.

  python3 -I tools/vzorce.py [slovo]     co se opakuje v jedné linii a co napříč rodinami (jen to s tím slovem v názvu)
  python3 -I tools/vzorce.py kontrola    výběr v data/zajimavosti.md: počet, délka, řady lidí

Rodový vzorec = aspoň tři generace po sobě v jedné linii, nebo víc případů u jednoho páru. Stejný osud v různých rodinách je
„osud, který se opakoval“, o rodu nic neříká. Počítají se přímí předci, u dětí i vlastní sourozenci ze SIDE. Náhoda se srovnává
s lidmi ze stejné doby. Je to výpočet z dat: každý případ ověř v zápisu.
Potraty matriky nezapisovaly, dohledat jdou jen mrtvě narozené děti (většinou až od konce 18. století).
Podle forku mosladil (tools/zajimavosti.py), bez hledání neúplných rodin a přehledu linií.
"""
import os as _os, sys as _sys; _sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__))); from prikazy import prikaz  # noqa: E402 – příkazy podle systému (tools/prikazy.py)
__doc__ = prikaz(__doc__)
import json, os, re, sys

from chronologie import NEJISTE_STAVY, udalosti, zastupna  # noqa: E402
from datumy import MAX, MIN, fakt, najdi  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data")
NEJVIC_VYBER, NEJVIC_SLOV, NEJVIC_SLOV_VZOREC = 30, 45, 80
VZORCE, OSUDY = "Vzorce v rodině", "Osudy, které se opakovaly"   # témata, která jsou na webu první (export_web.py)
V = "A-ZÁČĎÉĚÍĽĹŇÓŘŠŤÚŮÝŽÄÖÜ"
NEJMIN_DOBA, NEJMIN_PRIPADU = 10, 5  # pod tím se srovnání s náhodou nepočítá
RODINNE = ("Mrtvě", "Nejméně dvě", "Víc nemanželských", "Dvojčata")   # případy u jednoho páru rodičů
MESICE = {m: i for i, m in enumerate("ledna února března dubna května června července srpna září října listopadu prosince".split(), 1)}
REMESLA = {"kovář": r"kovář", "mlynář": r"mlynář", "krejčí": r"krejč[ío]", "švec": r"švec|ševc|obuvník", "tkadlec": r"tkad|soukeník", "tesař": r"tesař",
           "truhlář": r"truhlář", "zedník": r"zedn", "učitel": r"učitel|kantor", "rychtář": r"rychtář", "pastýř a ovčák": r"pastýř|pastuch|ovčák|slouh",
           "řezník": r"řezn", "pekař": r"pekař", "bednář": r"bednář", "kolář": r"kolář", "hrnčíř": r"hrnčíř", "hostinský": r"hostinsk|šenkýř|krčmář",
           "myslivec a hajný": r"mysliv|hajný|lesník|fořt", "železničář": r"železni|dráh|strojvedouc", "horník": r"horník|havíř",
           "sedlák": r"sedlák|rolník|láník", "chalupník a domkář": r"chalupník|domkář", "podruh a nádeník": r"podruh|nádeník"}
PRICINY = {"tuberkulóza a souchotiny": r"tuberkul|souchot|úbyt[ěe]|phthis|lungens", "mrtvice": r"mrtvic|schlag", "srdce": r"srd[ce]|herz",
           "vodnatelnost": r"vodnatel|otok|wasser", "zápal plic": r"zápal\w* plic|zánět\w* plic|lungenentz", "porod": r"porod|šestineděl|omladnic",
           "rakovina": r"rakovin|karcinom|nádor", "cholera": r"choler", "neštovice": r"neštovic", "úraz": r"úraz|usmýk|spad[ln]|zabit|utopi|blesk"}
DRAMATA = {"násilná smrt nebo neštěstí": r"utopil|utonu|zabit|zabil|vražd|usmýk|usmrc|přeje[lt]|zmrzl[ao]?\b|blesk|postřel|zastřel|uhoře|otráv|smrteln\w* úraz|nešťastn\w* náhod|padl\w* (?:v bit|na front|u )",
           "sebevražda": r"sebevra|oběsil|vzal\w* si život", "vězení, soud a útěk": r"vězen|vězn|žalář|odsouzen|trestn|zločin|krádež|zběh|dezert|uprchl|hledán\w* polici",
           "požár a zkáza domu": r"vyhoře|požár|dražb|exekuc", "rozpad rodiny": r"rozveden|rozvod|rozluk|opustil\w* (?:rodin|žen|muž|dět|manžel)|nalezen[ec]c",
           "válka": r"zajat|zajet|raněn|legi[íeo]|koncentra|nezvěstn"}
MRTVE = re.compile(r"mrtvě\s+(?:se\s+)?naro|mrtvoroz|narozen\w* mrtv|potrat", re.I)
KRATCE = re.compile(r"(?:zemřel\w*|žil\w*|umřel\w*)[^.;]{0,25}?\b(\w+)\s+(hodin|dn[íiůy]|dní|týdn|neděl|měsíc)", re.I)
SOUROZENEC = re.compile(r"\b(sest[rř]|brat[rř]|sourozen|dvojč)", re.I)
NEVLASTNI = re.compile(r"nevlastn|polorod|nejspíš|pravděpodob|možn|otčím|bratranec|sestřenic|\(\?\)", re.I)


def nacti(data=DATA):
    ns = {}
    with open(os.path.join(data, "osoby.py"), encoding="utf-8-sig") as f:
        exec(f.read(), ns)
    return ns.get("P", {}), ns.get("SAME", {}), ns.get("SIDE", [])


def misto(f, jmena=(), obce=()):
    """Obec hned za datem faktu: „* 19. 1. 1861 Lhota č. 34, syn …“ → „Lhota“; „× 1807 fara Holice, Eva …“ → „Holice“."""
    m = re.match(rf"\s*[*×†][^,;{V}]*([{V}][^,;()/]*)", f)
    if not m:
        return ""
    obec = re.sub(r"\s+(?:č\.|čp\.|čís|dům|\d|–|-\s|v domě|ve? ).*$", "", m[1]).strip(" .–-")
    if obec not in obce:   # „Dobřany jako vdovec“ → „Dobřany“, ale „Ruda nad Moravou“ zůstane
        obec = re.split(r"\s+(?!(?:nad|pod|na|u|při|ve?) [" + V + r"])(?=[a-záčďéěíňóřšťúůýž])", obec)[0]
    prvni = obec.split(" ")[0]
    if obec not in obce and (obec.isupper() or prvni in jmena or prvni[:-1] in jmena):   # „× 1792 Jan Novák“ – bez obce
        return ""
    return obec


def cislem(t):
    """„5. ledna 1820“ → „5. 1. 1820“."""
    return re.sub(r"(\d{1,2}\.)\s*(%s)\s+(\d{4})" % "|".join(MESICE), lambda m: f"{m[1]} {MESICE[m[2]]}. {m[3]}", t)


def den(d):
    return d.od if d and d.od == d.do else None


def mezera(a, b):
    """Nejmenší a největší možný počet let mezi dvěma daty, nebo None."""
    if not a or not b or MIN in (a.od, b.od) or MAX in (a.do, b.do):
        return None
    return (b.od - a.do).days / 365.25, (b.do - a.od).days / 365.25


class Rodina:
    def __init__(self, P, SAME=None, SIDE=()):
        self.P, self.SAME = P, SAME or {}
        self.lide = [k for k in sorted(k for k in P if isinstance(k, int)) if k not in self.SAME and not zastupna(P[k])]
        self.u = {k: udalosti(P, k) for k in self.lide}
        self.deti, self.dvojcata = {k: [] for k in self.lide}, {}
        self.bok, self.mrtve, self.male, self.nemanz = {k: [] for k in self.lide}, {}, {}, {}
        for s in SIDE:
            k, t = self.SAME.get(s.get("k"), s.get("k")), cislem(str(s.get("t", "")))
            if k in self.bok:
                self.bok[k].append((s.get("n", "?"), t))
                if SOUROZENEC.search(t[:60]) and re.search(r"nemanžel|otce? (?:kněz |farář )?nezaps|syn (?:tehdy )?svobodné|dcera (?:tehdy )?svobodné", t, re.I):
                    self.nemanz.setdefault(k, []).append(s.get("n", "?"))
            if k not in self.deti or not SOUROZENEC.search(t[:60]) or NEVLASTNI.search(t[:90] + s.get("n", "")):
                continue
            m = re.search(r"(?:\*|\b[Kk]řest|\b[Pp]?o?křtěn\w*|\b[Nn]arozen\w*)\s*(?=\d)", t)
            d = najdi(t[m.end():m.end() + 14]) if m else najdi(s.get("n", ""))
            smrt = re.search(r"†\s*(?=\d)", t)
            um = najdi(t[smrt.end():smrt.end() + 14]) if smrt else None
            if MRTVE.search(t):
                self.mrtve.setdefault(k, []).append(s.get("n", "?"))
            elif KRATCE.search(t) or d and um and den(um) and den(d) and 0 <= (den(um) - den(d)).days < 366:
                self.male.setdefault(k, []).append(s.get("n", "?"))
            if d:
                self.deti[k].append((s.get("n", "?") + ("" if s.get("r") else " [bez zápisu]"), d))
            if re.search(r"\bdvojč", t[:200], re.I):
                self.dvojcata[k] = s.get("n", "?")

    def rok(self, k):
        """Rok narození i přibližný; neznámý se odhadne podle dítěte (o 30 let dřív)."""
        d = self.u[k]["narozeni"] if k in self.u else None
        if d and d.od != MIN and d.do != MAX and d.do.year - d.od.year <= 30:
            return (d.od.year + d.do.year) // 2
        return self.rok(k // 2) - 30 if k > 1 and k // 2 in self.u and self.rok(k // 2) else None

    def j(self, k):
        return self.SAME.get(k, k)

    def rodice(self, k):
        return [r for r in (self.j(2 * k), self.j(2 * k + 1)) if r in self.u]

    def jmeno(self, k):
        p = self.P[k]
        return f"{p['n']} ({k}{', ' + p['y'] if p.get('y') else ''})" + (" [vazba nejistá]" if p.get("st") in NEJISTE_STAVY else "")

    def snatek(self, k):
        """Den svatby rodičů osoby k, jen když je u jednoho z nich jediný sňatek nebo sedí příjmení partnera."""
        o, m = self.j(2 * k), self.j(2 * k + 1)
        for a, b in ((o, m), (m, o)):
            if a not in self.u:
                continue
            sn = [(f, x[1]) for f in self.P[a].get("f", []) for x in [fakt(f)] if x and x[0] == "×" and x[1]]
            prijmeni = (self.P.get(b, {}).get("n", "").split() or [""])[-1].strip("()?")[:4]
            sedi = [d for f, d in sn if len(prijmeni) == 4 and prijmeni in f] or ([sn[0][1]] if len(sn) == 1 else [])
            if sedi and den(sedi[0]):
                return den(sedi[0])
        return None


CIZI = re.compile(r"\([^)]*\)|„[^“”]*[“”]|\b(?:syn|dcer|manžel|vdov|otc|otec|matk|bratr|sestr|kmot|svěd|tchán|zeť|zet|švagr|soused|pán|u|od|po|s|se)\w{0,3}\b[^;]*", re.I)
BEZNE = ("sedlák", "chalupník", "podruh", "Narodili", "Jméno")   # běžný stav, výrazný až po pěti generacích


def svateb(p):
    """Kolik různých svateb má osoba. Táž svatba bývá ve faktech dvakrát (z matriky a z vývodu), proto podle roku a pořadí."""
    x = [f.strip() for f in p.get("f", []) if isinstance(f, str) and re.match(r"\s*(\d\.\s*)?×", f)]
    roky = {m[0] for f in x for m in [re.search(r"\b1[4-9]\d\d\b|\b20\d\d\b", f[:45])] if m}
    por = [int(m[1]) for f in x for m in [re.match(r"(\d)\.\s*×", f)] if m]
    return max([len(roky), 1 if x else 0, *por])


def fakty(p):
    """Fakta o osobě samé (ne okolnosti zápisu, rodiče, děti ani zmínky o jiných lidech)."""
    return [CIZI.sub(" ", f) for f in p.get("f", []) if isinstance(f, str) and not re.match(r"(okolnosti|v zápis|syn|dcera|děti|manžel|vdov|otec|matka|kmot|svěd|bratr|sestr|sourozen)", f.strip(), re.I)]


def drama(R, k, rx, jen_sourozenci=False):
    """[(kdo, úryvek)] z faktů osoby a jejích příbuzných v SIDE."""
    out = []
    for kdo, t in [("", f) for f in R.P[k].get("f", []) if isinstance(f, str) and not re.match(r"\s*(okolnosti|v zápis)", f)] + [
            b for b in R.bok[k] if not jen_sourozenci or SOUROZENEC.search(b[1][:60])]:
        m = re.search(rf"[^.;|]{{0,60}}(?:{rx})[^.;|]{{0,60}}", t, re.I)
        if m:
            out.append((kdo, (f"{kdo}: " if kdo else "") + " ".join(m[0].split())))
    return out


def vzorce(R):
    """[(název, {k: popis}, posuzovatelní | None, přenos)]; k je dítě nebo osoba. přenos = přes koho se řada počítá: „oba“, „stejné pohlaví“."""
    P, u, out = R.P, R.u, []

    def pridej(nazev, f, e=None, prenos="oba"):
        if len(f) >= 2:
            out.append((nazev, f, e, prenos))

    brzy, pred, e_sv = {}, {}, set()
    for k in R.lide:
        s = R.snatek(k)
        nar = [(P[k]["n"], u[k]["narozeni"])] + R.deti[k]
        dny = sorted((den(d), n) for n, d in nar if den(d))
        if s and dny:
            dni = (dny[0][0] - s).days
            if dni > -5000:
                e_sv.add(k)
                if 0 <= dni < 245:
                    brzy[k] = f"{dny[0][1]} {dni} dní po svatbě rodičů"
                elif dni < 0:
                    pred[k] = f"{dny[0][1]} {-dni} dní před svatbou rodičů"
        vlastni = " | ".join(f for f in P[k].get("f", []) if isinstance(f, str) and re.match(r"\s*(\*|nemanž|legitim)", f))
        if re.search(r"nemanž|legitim|otec neuveden", vlastni) or zastupna(P.get(2 * k, {"n": "x"})):
            pred.setdefault(k, "nemanželské dítě nebo otec nezapsán")
            e_sv.add(k)
    for k in R.lide:
        porod = next((f for r in R.rodice(k) for f in P[r].get("f", []) if isinstance(f, str) and re.search(r"porodil\w*[^;]*nemanžel|nemanželsk\w+ (?:dcer|syn|dět|dít)", f)
                      and not re.match(r"\s*(?:\*|nemanž|\d{4} kmot|kmot|okolnosti|křt)", f)), None)
        if k not in pred and (k in R.nemanz or porod):
            pred[k] = f"v rodině nemanželské dítě: {', '.join(R.nemanz.get(k, [])) or porod[:70]}"
    pridej("Dítě před svatbou, na cestě při svatbě nebo bez zapsaného otce", {**brzy, **pred}, e_sv)

    pohrobci, e_p = {}, set()
    for k in R.lide:
        o = R.j(2 * k)
        um = u[o]["umrti"] if o in u else None
        if um and den(um):
            e_p.add(k)
            po = [(n, (den(d) - den(um)).days) for n, d in [(P[k]["n"], u[k]["narozeni"])] + R.deti[k] if den(d) and 0 < (den(d) - den(um)).days <= 300]
            if po:
                pohrobci[k] = f"{po[0][0]} {po[0][1]} dní po smrti otce"
        if k not in pohrobci:
            t = [("", f) for f in P[k].get("f", []) if isinstance(f, str) and re.match(r"\s*(\*|naroz|pohrob)", f)] + [b for b in R.bok[k] if SOUROZENEC.search(b[1][:60])]
            slovo = next((n or P[k]["n"] for n, f in t if re.search(r"pohrob[ek]|posth?um|narozen\w* po smrti otce|po otcově smrti", f, re.I)), None)
            if slovo:
                pohrobci[k] = f"{slovo}: podle zápisu narozeno po smrti otce"
    pridej("Dítě narozené po smrti otce", pohrobci, e_p)

    ztrata, e_z, rozdil, e_r, mlada, stary, e_v = {}, set(), {}, set(), {}, {}, set()
    for k in R.lide:
        b, zname = u[k]["narozeni"], 0
        for r in R.rodice(k):
            m = mezera(b, u[r]["umrti"])
            zname += bool(m)
            if m and m[1] < 15 and m[0] > -1:
                co = "otce" if r % 2 == 0 else "matku"
                ztrata[k] = (ztrata[k] + " i " if k in ztrata else "ztratil " if k % 2 == 0 else "ztratila " if k > 1 else "přišel nebo přišla o rodiče: ") + (f"{co} před narozením" if m[1] <= 0 else f"{co} v prvním roce" if m[1] < 1.1 else f"{co} v {max(1, int(m[0]))} letech")
            v = mezera(u[r]["narozeni"], b)
            if v and v[0] > 0:
                e_v.add(k)
                if r % 2 and v[1] < 20.5:
                    mlada[k] = f"matce bylo {int(v[0])}"
                if not r % 2 and v[0] >= 50:
                    stary[k] = f"otci bylo {int(v[0])}"
        if zname == 2:
            e_z.add(k)
        if len(R.rodice(k)) == 2:
            o, m = R.rodice(k)
            v = mezera(u[o]["narozeni"], u[m]["narozeni"])
            if v:
                e_r.add(k)
                if min(abs(v[0]), abs(v[1])) >= 12 and v[0] * v[1] > 0:
                    rozdil[k] = f"{'otec' if v[0] > 0 else 'matka'} rodiny starší o {int(min(abs(v[0]), abs(v[1])))} let"
    pridej("Dítě, které brzy ztratilo rodiče (do 15 let)", ztrata, e_z)
    pridej("Velký věkový rozdíl rodičů (od 12 let)", rozdil, e_r)
    pridej("Matka do dvaceti let", mlada, e_v)
    pridej("Otec po padesátce", stary, e_v)

    pridej("Mrtvě narozené děti", {k: ", ".join(n) for k, n in R.mrtve.items()})
    pridej("Víc nemanželských dětí v jedné rodině", {k: ", ".join(n) for k, n in R.nemanz.items() if len(n) >= 2})
    pridej("Nejméně dvě děti zemřelé do roka", {k: f"{len(n)}: " + ", ".join(n)[:80] for k, n in R.male.items() if len(n) >= 2})
    for nazev, rx in DRAMATA.items():
        pridej(f"Drama: {nazev}", {k: d[0][1] for k in R.lide for d in [drama(R, k, rx, True)] if d})

    znovu = {}
    for k in R.lide:
        n = svateb(P[k])
        if n >= 2:
            znovu[k] = f"{n} svatby"
    pridej("Druhá a další svatba", znovu, {k for k in R.lide if svateb(P[k])})

    vek80, e80 = {}, set()
    for k in R.lide:
        m = mezera(u[k]["narozeni"], u[k]["umrti"])
        if m and m[0] > 0:
            e80.add(k)
            if m[0] >= 80:
                vek80[k] = f"{int(m[0])} let"
    pridej("Dožili se osmdesátky", vek80, e80)

    dvoj = {k: R.dvojcata[k] for k in R.dvojcata}
    for k in R.lide:
        dny = [den(d) for _, d in [("", u[k]["narozeni"])] + R.deti[k] if den(d)]
        if len(dny) > len(set(dny)) and R.deti[k]:
            dvoj.setdefault(k, "dvě děti narozené v jeden den (nebo totéž dítě zapsané dvakrát)")
    pridej("Dvojčata", dvoj)

    krestni = lambda k: P[k]["n"].split()[0]
    jm, e_j = {}, set()
    for k in R.lide:
        r = R.j(2 * k + (0 if k % 2 == 0 else 1))
        if k > 1 and r in u:
            e_j.add(k)
            if krestni(k) == krestni(r) and len(krestni(k)) > 2:
                jm[k] = f"{krestni(k)} po {'otci' if k % 2 == 0 else 'matce'}"
    pridej("Jméno po otci nebo matce", jm, e_j, "stejné pohlaví")

    obec = {}
    for k in R.lide:
        for f in P[k].get("f", []):
            if isinstance(f, str) and f.strip().startswith("*") and misto(f):
                obec[k] = misto(f)
                break
    ob, e_o = {}, set()
    for k in obec:
        r = [x for x in R.rodice(k) if x in obec]
        if r:
            e_o.add(k)
            if any(obec[x][:5] == obec[k][:5] for x in r):
                ob[k] = obec[k]
    pridej("Narodili se tam, kde rodič", ob, e_o)

    for nazev, rx in REMESLA.items():
        pridej(f"Řemeslo a stav: {nazev}", {k: nazev for k in R.lide if k % 2 == 0 and any(re.search(rx, f, re.I) for f in fakty(P[k]) if not re.match(r"\s*[*×]", f))},
               None, "stejné pohlaví")
    zemreli = {}
    for k in R.lide:
        t = " | ".join(f for f in P[k].get("f", []) if isinstance(f, str) and re.search(r"příčin", f))
        if t:
            zemreli[k] = t[t.index("příčin"):]
    for nazev, rx in PRICINY.items():
        pridej(f"Příčina smrti: {nazev}", {k: zemreli[k][:70] for k in zemreli if re.search(rx, zemreli[k], re.I)}, set(zemreli))
    return out


def rady(R, f, prenos):
    """Nepřerušené řady rodič → dítě, od nejstaršího, nejdelší první; kratší část delší řady se nevypisuje."""
    def cesty(k):
        kam = [r for r in (R.rodice(k) if prenos == "oba" else [R.j(2 * k + k % 2)]) if r in f]
        return [[k] + c for r in kam for c in cesty(r)] or [[k]]
    out = []
    for k in sorted(f):
        out += [r for r in cesty(k) if len(r) >= 2 and not any(set(r) <= set(x) for x in out)]
    return sorted((r[::-1] for r in out), key=len, reverse=True)


def sila(R, f, e, prenos):
    """(dvojic rodič–dítě, kolik by jich vyšlo náhodou | None = nelze posoudit). Každý se srovnává jen s lidmi narozenými do 40 let
    od něj: co bylo ve své době běžné, nemá vypadat jako rodinný vzorec."""
    par = lambda k: [r for r in (R.rodice(k) if prenos == "oba" else [R.j(2 * k + k % 2)])]
    if not e:
        return sum(1 for k in f for r in par(k) if r in f), None
    je = sum(1 for k in f for r in par(k) if r in f and k in e and r in e)
    podil = {}
    for k in e:
        doba = [x for x in e if R.rok(k) and R.rok(x) and abs(R.rok(x) - R.rok(k)) <= 40]
        if len(doba) >= NEJMIN_DOBA:
            podil[k] = sum(1 for x in doba if x in f) / len(doba)
    dvojic = [(k, r) for k in e for r in par(k) if r in e]
    zname = [podil[k] * podil[r] for k, r in dvojic if k in podil and r in podil]
    if len(set(f) & e) < NEJMIN_PRIPADU or len(zname) < .7 * len(dvojic) or not zname:
        return je, None
    return je, sum(zname) * len(dvojic) / len(zname)


def linie(R, r, e, f):
    """(„po otci“ | „po matce“ | „smíšená“, [lidé celé linie], u kolika údaj známe | None) pro řadu r od nejstaršího."""
    druhy = {k % 2 for k in r[:-1]}
    if len(druhy) > 1:
        return "smíšená (střídavě po otci a po matce)", list(r), None
    m, cela = druhy.pop(), list(r)
    while R.j(2 * cela[0] + m) in R.u:
        cela.insert(0, R.j(2 * cela[0] + m))
    while cela[-1] > 1 and cela[-1] % 2 == m and cela[-1] // 2 in R.u:
        cela.append(cela[-1] // 2)
    return "po matce" if m else "po otci", cela, sum(1 for k in cela if k in e or k in f) if e else None


def vetev(k):
    while k > 7:
        k //= 2
    return k if k > 3 else None


def vypis(R, hledej=""):
    """Tři oddíly: rodové vzorce (jedna linie, aspoň tři generace), případy v jedné rodině a u rodiče i dítěte, osudy napříč rodinami."""
    rodove, blizke, osudy = [], [], []
    for nazev, f, e, prenos in vzorce(R):
        if hledej.lower() not in nazev.lower():
            continue
        r, (je, nahoda) = rady(R, f, prenos), sila(R, f, e, prenos)
        dlouhe = [x for x in r if len(x) >= (5 if any(b in nazev for b in BEZNE) else 3)]
        if any(b in nazev for b in BEZNE) and nahoda is not None and je <= 1.2 * nahoda:
            dlouhe = []          # „narodili se tam, kde rodič“: běžné, žádný vzorec
        srovnani = "" if not e else (f"dvojic rodič–dítě {je}, podle doby by jich náhodou vyšlo {nahoda:.1f}" + (", tedy ne víc než běžně" if je <= 1.2 * nahoda else "")
                                     if nahoda is not None else f"dvojic rodič–dítě {je}, jestli je to víc než náhoda, nelze posoudit (málo údajů)")
        for x in dlouhe:
            druh, cela, zname = linie(R, x, e, f)
            v_linii = sum(1 for k in cela if k in f)
            rodove.append((nazev[:7] == "Řemeslo", -len(x), nazev, [f"linie {druh}: {len(x)} {'generace' if len(x) < 5 else 'generací'} po sobě"
                          + (f"; v celé linii {len(cela)} lidí, údaj známe u {zname}, platí u {v_linii}" if zname is not None else f"; v celé linii {len(cela)} lidí, platí u {v_linii}" if druh[:2] == "po" else "")]
                          + [f"  {R.jmeno(k)}: {f[k]}" for k in x] + ([srovnani] if srovnani else [])
                          + (["pozor, řada stojí na nejisté vazbě"] if any(R.P[k].get("st") in NEJISTE_STAVY for k in x) else [])))
        v_rade = {k for x in dlouhe for k in x}
        if nazev.startswith(RODINNE):
            blizke += [(nazev, f"jedna rodina: rodiče osoby {R.jmeno(k)}: {t}") for k, t in f.items() if k not in v_rade]
            continue
        if not nazev.startswith("Řemeslo") and not any(b in nazev for b in BEZNE):
            blizke += [(nazev, "rodič i dítě: " + " → ".join(f"{R.jmeno(k)}: {f[k]}" for k in x)) for x in r if len(x) == 2]
        sami = [k for k in f if k not in v_rade]
        if len(sami) >= 3:
            vetve = {}
            for k in sami:
                vetve[vetev(k)] = vetve.get(vetev(k), 0) + 1
            podil = f"{len(f)}×" + (f" z {len(e)} posouditelných ({100 * len(set(f) & e) // max(1, len(e))} %)" if e else "")
            osudy.append((nazev[:7] == "Řemeslo" or any(b in nazev for b in BEZNE), -len(f), f"{nazev}: {podil}",
                          "; ".join(f"{R.jmeno(k)}: {f[k][:70]}" for k in sorted(sami)[:4]) + ("; …" if len(sami) > 4 else "")
                          + "\n   podle prarodičů: " + ", ".join(f"{R.P[k]['n'] if k in R.P else '?'} {n}" for k, n in sorted(((k, n) for k, n in vetve.items() if k), key=lambda x: -x[1]))))
    if not (rodove or blizke or osudy):
        print("Žádný vzorec. Buď je dat zatím málo, nebo doplň data narození, sňatků a úmrtí a sourozence (SIDE).")
        return
    print("# RODOVÉ VZORCE – jedna linie, aspoň tři generace po sobě (téma „%s“)" % VZORCE)
    for _, _, nazev, radky in sorted(rodove, key=lambda x: x[:3]):
        print(f"\n## {nazev}\n" + "\n".join("   " + r for r in radky))
    if not rodove:
        print("\nZatím žádný.")
    print("\n\n# V JEDNÉ RODINĚ A U RODIČE I DÍTĚTE – víc případů u jednoho páru je také vzorec; dvě generace ještě ne")
    for nazev, t in blizke[:40]:
        print(f"   {nazev}: {t}")
    print("\n\n# OSUDY, KTERÉ SE OPAKOVALY – různé rodiny, o rodu nic neříkají (téma „%s“)" % OSUDY)
    for *_, nazev, t in sorted(osudy, key=lambda x: x[:3]):
        print(f"\n## {nazev}\n   {t}")
    if not R.mrtve and not hledej:
        print("\nMrtvě narozené děti v datech nejsou. To neznamená, že nebyly: projdi knihy zemřelých v letech, kdy páru chybí dítě,"
              " a doplň je do SIDE („Bratr …, mrtvě narozen …“).")
    print("\nKaždý případ ověř v zápisu. Řada po sobě nedokazuje dědičnost ani příčinu: napiš, co se opakovalo, ne proč. Větve s víc zápisy mají i víc nálezů.")


def oddily(text):
    """[(nadpis, téma, text, řádek řady)] ze zajimavosti.md. Bez řádku „Téma:“ není zajímavost ve výběru."""
    text = re.sub(r"<!--.*?-->", "", text.replace("\r\n", "\n"), flags=re.S)
    out = []
    for o in re.split(r"(?m)^## ", text)[1:]:
        nadpis, _, telo = o.partition("\n")
        tema, rada = (re.search(rf"(?m)^{k}:[ \t]*(\S.*?)[ \t]*$", telo) for k in ("Téma", "Řada"))
        out.append((nadpis.strip(), tema[1] if tema else "", re.sub(r"(?m)^(?:Téma|Řada|Rod|Zápisy|Zdroj):.*$", "", telo).strip(), rada[1] if rada else ""))
    return out


def lide_rady(rada):
    """„slug | co se stalo; slug | …“ → [(slug, text)]"""
    return [(s.strip(), t.strip()) for x in rada.split(";") if x.strip() for s, _, t in [x.partition("|")]]


def kontrola(zaj, deti=None):
    """Připomínky k výběru; deti = {slug: [slugy dětí]} ze site.json, None = export ještě neproběhl."""
    vyber, out = [z for z in zaj if z[1]], []
    if not vyber:
        return [f"{len(zaj)} zajímavostí a žádná nemá řádek „Téma:“, na webu jsou všechny pod sebou. Navrhni výběr nejvýš {NEJVIC_VYBER}."] if len(zaj) > NEJVIC_VYBER else []
    if len(vyber) > NEJVIC_VYBER:
        out.append(f"ve výběru je {len(vyber)} zajímavostí, nejvýš {NEJVIC_VYBER}: u slabších smaž řádek „Téma:“")
    for nadpis, tema, text, rada in vyber:
        slov = len(re.sub(r"\]\([^)]*\)|[\[*]", "", text).split())
        nej = NEJVIC_SLOV_VZOREC if tema in (VZORCE, OSUDY) else NEJVIC_SLOV
        if slov > nej:
            out.append(f"„{nadpis}“ má {slov} slov, zkrať na {nej}")
        lide = [s for s, _ in lide_rady(rada)]
        if deti is None:
            continue
        out += [f"„{nadpis}“: v řadě je neznámá osoba {s}" for s in lide if s not in deti]
        if tema == VZORCE and len(lide) != 1 and (len(lide) < 3 or any(b not in deti.get(a, []) for a, b in zip(lide, lide[1:]))):
            out.append(f"„{nadpis}“ není rodový vzorec: v „Řadě“ mají být aspoň tři generace po sobě, nebo jeden rodič, u kterého se to stalo víckrát. "
                       f"Různé rodiny patří do tématu „{OSUDY}“.")
    return out


def main(argv):
    for s in (sys.stdout, sys.stderr):
        if hasattr(s, "reconfigure"):
            s.reconfigure(encoding="utf-8", errors="replace")
    if argv[:1] in (["-h"], ["--help"]):
        print(__doc__.strip())
        return 0
    if argv[:1] != ["kontrola"]:
        P, SAME, SIDE = nacti()
        vypis(Rodina(P, SAME, SIDE), " ".join(argv))
        return 0

    def cti(*c):
        cesta = os.path.join(*c)
        return open(cesta, encoding="utf-8-sig").read() if os.path.exists(cesta) else ""
    zaj = oddily(cti(DATA, "zajimavosti.md"))
    lide = json.loads(cti(ROOT, "web", "src", "data", "site.json") or "{}").get("people")
    chyby = kontrola(zaj, {s: [d["slug"] for d in p.get("kids", [])] for s, p in lide.items()} if lide else None)
    for c in chyby:
        print("POZOR:", c)
    print(f"Zajímavostí {len(zaj)}, ve výběru {sum(1 for z in zaj if z[1])}, připomínek {len(chyby)}.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
