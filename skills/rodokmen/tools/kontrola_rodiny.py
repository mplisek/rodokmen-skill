"""Rodiče a obce předků proti zápisům (volá kontrola.py): křest jmenuje jinou matku, zápis jmenuje rodiče, který ve stromu
chybí, a obec daleko od zbytku rodiny. Vše je jen námět k ověření na snímku. Nápad i první podoba z forku ochaloup/rodokmen-skill (MIT).

Rodiče bere z účastníků zápisu (role otec, matka), jinak ze shrnutí a překladu: „syn sedláka Jana Nováka a jeho ženy Anny“.
"""
import re

import chronologie
import ucastnici
from jmena import KRESTNI, _KR, bez_diakritiky, prijmeni_klic

PRAVIDLA = ("matka-ve-krtu", "nezalozeni-rodice")   # klíče do pole overeno
DALEKO_KM = 40

# Domácké a staré tvary, které v KRESTNI nejsou. Začátek slova stačí: v textu jsou jména ve všech pádech.
_DALSI = {"marie": "mari marj mary magdal majdal mandal mand", "magdalena": "mari mary magdal majdal mandal mand", "katerina": "kater katrin kath cath kac",
          "alzbeta": "alzb elzb elisab elizab betk liz", "zofie": "zof sof", "sofie": "zof sof", "rozalie": "rozal rosal rozin rosin",
          "rozina": "rozin rosin rozal rosal", "zuzana": "zuz sus zus", "vorsila": "vors ors urs", "terezie": "terez teres theres",
          "barbora": "barb barus", "eva": "eva evy evu evo eve ewa", "judita": "judit jitk", "dorota": "dorot doroth", "anna": "ann andul",
          "johana": "johan joan jan", "frantiska": "frantisk francis franz", "anezka": "anez agn", "viktorie": "vikt vict",
          "veronika": "veron", "marketa": "market margar margr", "ludmila": "ludm lidm"}
_ZENY = {k for k in KRESTNI if k[-1] in "ae"} | set(_DALSI)
_MUZI = set(KRESTNI) - _ZENY
_S = r"[^\W\d_]"
_MALA = r"(?:(?:†|[a-záčďéěíňóřšťúůýž]+\.?)\s+)"
_ZA_LIDMI = re.compile(r"\b(?:kmot[rř]|svěd|družb|porodní b|bába|křtil|oddáv)", re.I)


def _zacatky(jmeno):
    """Začátky, kterými může jméno v textu začínat (všechny pády, latinské a německé tvary)."""
    j = _KR.get(jmeno, jmeno)
    out = set(_DALSI.get(j, "").split())
    for t in [j, *KRESTNI.get(j, "").split()]:
        out |= {t[:-1] if len(t) > 4 and t[-1] in "aeiy" else t} if len(t) > 2 else set()
        out |= {t[:-2] + t[-1]} if re.search(r"[^aeiouy]e[klc]$", t) else set()   # Františka, Vavřince, Pavla
    return out


_ZENSKE, _MUZSKE = (tuple({z for j in s for z in _zacatky(j)}) for s in (_ZENY, _MUZI))


def _zena(slovo):
    """Je skloněné křestní jméno ženské? None = neznámé jméno."""
    s = bez_diakritiky(slovo)
    m, z = (max((len(x) for x in seznam if s.startswith(x)), default=0) for seznam in (_MUZSKE, _ZENSKE))
    if m == z:   # „Jana“, „Františka“ je 2. pád mužského jména, „Františky“ a „Antonie“ jen ženského
        return bool(re.search("(y|ie|ou)$", s)) if m else None
    return z > m


def _prvni_pad(slovo, dalsi=""):
    """Jméno v 1. pádě není rodič („syn Josef * 1792“ je dítě, „…, a Anna, dcera Marka“ nevěsta). „Marie“ má oba pády stejné:
    druhý pozná až příjmení („Marie Malé“) nebo, že za ním věta nepokračuje čárkou."""
    s = bez_diakritiky(slovo)
    if s in _KR and s[-1] not in "ae":
        return True
    if s[-1] == "a":
        return bool(_zena(slovo))
    return s.endswith("e") and bool(_zena(slovo)) and not re.match(r"\s+\w+é\b|\s*(?:$|[.;)]|a\s)", dalsi)


def _krestni(jmeno):
    """Všechna křestní jména z „Marie Magdalena Nováková (?)“ bez příjmení; samotné jedno slovo je křestní."""
    slova = re.findall(rf"{_S}{{3,}}", re.sub(r"\(.*?\)|\broz\..*", "", jmeno or ""))
    return [bez_diakritiky(s) for s in (slova[:-1] or slova)]


def stejna_zena(ve_stromu, v_zapisu):
    """Může být žena ze zápisu žena ze stromu? Stačí shoda kteréhokoli křestního jména; neznámé jméno = ano."""
    a = _krestni(ve_stromu)
    b = [bez_diakritiky(s) for s in re.findall(rf"{_S}{{3,}}", re.sub(r"\(.*?\)|\broz\..*", "", v_zapisu or ""))]
    if not a or not b or re.search(r"neuveden|neznám", re.sub(r"\((?:rodné )?příjmení neznámé\)", "", ve_stromu + v_zapisu)):
        return True
    return any(y.startswith(z) for x in a for z in _zacatky(x) for y in b) or any(x[:3] == y[:3] for x in a for y in b[:1])


def rodice_v_textu(text, zena, jmeno=""):
    """(otec, matka) za „syn“ / „dcera“, jak stojí v textu; co nejde bezpečně poznat, je None."""
    text = _ZA_LIDMI.split(text or "")[0]
    m = re.search((r"\b(?:dcera|dcery|dceru|dcerou)" if zena else r"\b(?:syn|syna|synem|synu)") + rf"\s+{_MALA}{{0,4}}({_S}+)([^.;]*)", text)
    otec = matka = None
    if m and m[1][0].isupper() and not _prvni_pad(m[1], m[2]):
        prvni, zbytek = m[1], m[2]
        druhe = (re.match(rf"\s+({_S}+)", zbytek) or [None, ""])[1]
        vlastni = bez_diakritiky(prvni) in {*(_krestni(jmeno)[:1])}   # „dcera Marie Jana Nováka“: jméno dítěte, ne rodiče
        if not (vlastni and not druhe.endswith("é")):
            if _zena(prvni) or druhe.endswith("ové"):
                matka = f"{prvni} {druhe}".strip()   # „syn svobodné Anny Novákové“
            elif _zena(prvni) is False:
                otec = f"{prvni} {druhe if druhe[:1].isupper() else ''}".strip()
        if otec:
            for n in re.finditer(rf"\ba\s+{_MALA}{{0,4}}({_S}+)(?:\s+({_S}+))?", zbytek):
                if n[1][0].isupper() and (_zena(n[1]) or (n[2] or "").endswith("ové")) and not _prvni_pad(n[1], zbytek[n.end(1):] or ""):
                    matka = f"{n[1]} {n[2] if (n[2] or '')[:1].isupper() else ''}".strip()
                    break
    if not matka and (n := re.search(rf"\b[Mm]atka:?\s+{_MALA}{{0,3}}({_S}+)", text)) and n[1][0].isupper() and _zena(n[1]):
        matka = n[1]
    return otec, matka


def _druh(z):
    d = str(z.get("druh") or "")
    return d if d in ucastnici.HLAVNI else ""


class Rodina:
    """Osoby z data/osoby.py a jejich vlastní zápisy (křest, sňatek, úmrtí osoby samé, ne jejích dětí)."""

    def __init__(self, ns, zaz, prep):
        self.ns, self.P, self.R, self.SAME = ns, ns.get("P") or {}, ns.get("RODINA") or {}, ns.get("SAME") or {}
        self.zaz, self.prep = {z.get("klic"): z for z in zaz if isinstance(z, dict)}, prep
        self.mista = {}
        for a, c in self.SAME.items():
            if isinstance(a, int):
                self.mista.setdefault(self.SAME.get(c, c), []).append(a)

    def osoby(self):
        return [(k, o) for k, o in [*sorted((k, p) for k, p in self.P.items() if isinstance(k, int)), *self.R.items()]
                if k not in self.SAME and isinstance(o, dict)]

    def o(self, k):
        return (self.P if isinstance(k, int) else self.R).get(self.SAME.get(k, k))

    def zena(self, k, o):
        return o.get("sex", "M") == "F" if k == 1 or isinstance(k, str) else k % 2 == 1

    def rodic(self, k, o, matka):
        """Klíč otce nebo matky ve stromu (u předka i z druhého místa podle SAME), jinak None."""
        if isinstance(k, str):
            r = o.get("matka" if matka else "otec")
            return self.SAME.get(r, r)
        return next((self.SAME.get(r, r) for m in [k, *self.mista.get(k, [])] for r in [2 * m + matka] if self.o(r)), None)

    def role(self, z):
        """{role: [účastník]} zápisu."""
        out = {}
        for u in z.get("ucastnici") or []:
            if isinstance(u, dict):
                out.setdefault(u.get("role"), []).append(u)
        return out

    def vlastni(self, k, o):
        """[(zápis, druh)] vlastních událostí osoby: podle role, bez účastníků podle data a křestního jména v názvu."""
        ud = None
        for r in dict.fromkeys(o.get("r") or []):
            z = self.zaz.get(r)
            if not z or not (druh := _druh(z)) or z.get("index"):
                continue
            role = self.role(z)
            if role:
                if any(ucastnici.klic_osoby(u.get("osoba", ""), self.ns) == k for h in ucastnici.HLAVNI[druh] for u in role.get(h, [])):
                    yield z, druh
                continue
            ud = ud or chronologie.udalosti({3 if self.zena(k, o) else 2: o}, 3 if self.zena(k, o) else 2)
            d = ud[{"N": "narozeni", "O": "snatek", "Z": "umrti"}[druh]]
            rok = re.search(r"\b1[4-9]\d\d\b|\b20\d\d\b", str(z.get("datum") or ""))
            jmeno = _krestni(o.get("n"))[:1]
            nazev = re.findall(rf"{_S}+", str(z.get("nazev") or ""))
            if not jmeno or not any(bez_diakritiky(s).startswith(x) for s in nazev for x in _zacatky(jmeno[0])):
                continue
            if d and rok and not d.otevrene:
                if d.od.year <= int(rok[0]) <= d.do.year + (druh != "O"):
                    yield z, druh
            elif isinstance(k, int) and not d:   # událost bez data: jméno i příjmení v názvu, a není to zápis dítěte téhož jména
                prijmeni = prijmeni_klic((re.findall(rf"{_S}{{2,}}", re.sub(r"\(.*?\)", "", o.get("n") or "")) or [""])[-1])
                cizi = {r2 for m in [k, *self.mista.get(k, [])] for x in ([m // 2] + ([] if druh == "O" else [m ^ 1]))
                        for r2 in (self.o(x) or {}).get("r") or []}
                if prijmeni in map(prijmeni_klic, nazev) and r not in cizi:
                    yield z, druh

    def rodice_ze_zapisu(self, k, o, z, druh):
        """(otec, matka) hlavní osoby zápisu: u křtu z účastníků – (klíč nebo None, jméno), jinak z textu."""
        out = [None, None]
        if druh == "N":
            for i, r in enumerate(("otec", "matka")):
                u = self.role(z).get(r, [])
                if len(u) == 1:
                    kdo = ucastnici.klic_osoby(u[0].get("osoba", ""), self.ns)
                    jm = (self.o(kdo) or {}).get("n") if kdo is not None else u[0].get("jmeno")
                    out[i] = (kdo, jm) if jm else None
        for text in (z.get("shrnuti"), (self.prep.get(z.get("klic")) or {}).get("cs") if isinstance(self.prep.get(z.get("klic")), dict) else ""):
            for i, jm in enumerate(rodice_v_textu(text, self.zena(k, o), o.get("n") or "")):
                out[i] = out[i] or ((None, jm) if jm else None)
        return out


def _overeno(o, pravidlo):
    return isinstance(o.get("overeno"), dict) and pravidlo in o["overeno"]


def jina_matka(rod):
    """[(osoba, klíč zápisu, matka ve stromu, matka v křtu)] – bývá to křest jmenovce."""
    out = []
    for k, o in rod.osoby():
        km = rod.rodic(k, o, 1)
        m = rod.o(km) if km is not None else None
        if not m or _overeno(o, "matka-ve-krtu"):
            continue
        for z, druh in rod.vlastni(k, o):
            v = rod.rodice_ze_zapisu(k, o, z, druh)[1] if druh == "N" else None
            if v and (v[0] != km if v[0] is not None else not stejna_zena(m.get("n") or "", v[1])):
                out.append((k, z["klic"], m.get("n"), v[1]))
    return out


def nezalozeni(rod, neznamy):
    """[(předek, "otec" / "matka", jméno, kde)] – rodiče, které jmenuje údaj nebo vlastní zápis předka, ale ve stromu chybí."""
    out = []
    for k, o in rod.osoby():
        if not isinstance(k, int) or neznamy(o) or _overeno(o, "nezalozeni-rodice"):
            continue
        chybi = [i for i in (0, 1) if (r := rod.rodic(k, o, i)) is None or neznamy(rod.o(r))]
        if not chybi:
            continue
        zdroje = [("údaj", rodice_v_textu(f, rod.zena(k, o), o.get("n") or "")) for f in o.get("f") or []
                  if isinstance(f, str) and re.match(r"(?:nemanželsk[ýá]\s+)?(?:syn|dcera)\s", f)]
        zdroje = [(kde, [(None, j) if j else None for j in r]) for kde, r in zdroje]
        for z, druh in rod.vlastni(k, o) if chybi else ():
            zdroje.append((z["klic"], rod.rodice_ze_zapisu(k, o, z, druh)))
        for i in chybi:
            nalez = next(((r[i][1], kde) for kde, r in zdroje if r[i] and "neuveden" not in r[i][1] and "neznám" not in r[i][1]), None)
            if nalez:
                out.append((k, ("otec", "matka")[i], *nalez))
    return out


def vzdalene_obce(P, SAME, obce_osoby, bod, km):
    """{obec: [(předek, vzdálenost)]} – obce předků od čísla 8 dál než DALEKO_KM od všech ostatních obcí předka, jeho
    rodičů, partnera a dítěte. obce_osoby = {číslo: množina obcí}, bod = {obec: (lat, lon)}."""
    out = {}
    for k in sorted(k for k in obce_osoby if k >= 8 and k not in SAME):
        rodina = set().union(*(obce_osoby.get(SAME.get(x, x), set()) for x in (k // 2, k ^ 1, 2 * k, 2 * k + 1)))
        for n in sorted(obce_osoby[k] - rodina):
            jine = (obce_osoby[k] | rodina) - {n}
            d = min((km(bod[n], bod[x]) for x in jine), default=0)
            if d > DALEKO_KM:
                out.setdefault(n, []).append((k, round(d)))
    return out
