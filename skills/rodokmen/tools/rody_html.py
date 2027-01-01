"""Společné pomůcky pro práci s textem hotových stránek: průchod textovými uzly mimo odkazy, nadpisy, skripty a hotové
značky rodů, načtení rodů z dat verze webu. Používá je znackuj_rody.py a kontrola_webu.py (Fáze B, ADR 0004). Nic nestahuje."""
import json
import os
import re

# Prvky, jejichž text se při značkování nemění: odkaz (značka už je odkaz), nadpis stránky, skripty, styly, formuláře, titulek
# a nadpis rozbalovací části (summary: odkaz uvnitř ovládacího prvku plete klávesnici i odečítač). HTML značka uvnitř svg by
# obrázek ukončila: jména z vějíře by vypadla pod něj.
SKIP_ZNACKOVANI = frozenset({"a", "script", "style", "title", "textarea", "option", "select", "button", "summary", "h1", "noscript", "template", "svg"})
PRIHLASENI = "prihlaseni.html"   # značky rodů nemá
SKIP_JEN_KOD = frozenset({"script", "style", "noscript", "template"})
ZNACKA_OTEVRENI = re.compile(r"<span\b[^>]*\bclass=\"[^\"]*\brod-znak\b[^\"]*\"", re.I)
# skript a styl jsou jeden kus: „(width<=760px)“ v nich není začátek značky
BLOK_KODU = r"<(?:script|style)\b[^>]*>.*?</(?:script|style)\s*>"
TOKENY = re.compile(rf"(<!--.*?-->|{BLOK_KODU}|<[^>]+>)", re.S | re.I)
JE_BLOK_KODU = re.compile(BLOK_KODU, re.S | re.I)
NAZEV_TAGU = re.compile(r"<(/?)\s*([a-zA-Z][\w:-]*)")


def nacti_rody(cesta):
    """[{k, slug, name, color}] z data verze webu (web/src/data/site.json), nejdelší názvy první."""
    with open(cesta, encoding="utf-8-sig") as f:
        lines = json.load(f).get("lines") or {}
    rody = [dict(k=l.get("k"), slug=l.get("slug") or s, name=l["name"], color=l.get("color", "")) for s, l in lines.items()
            if l.get("name")]
    return sorted(rody, key=lambda r: -len(r["name"]))


# „Hradec Králové“ a „Dvůr Králové“ jsou města, ne rod Králové
MESTO_PRED = "".join(rf"(?<!\b{m}\s)" for m in ("Hradec", "Hradce", "Hradci", "Hradcem", "Dvůr", "Dvora", "Dvoru", "Dvoře", "Dvorem"))


def regex_nazvu(rody):
    if not rody:
        return None
    return re.compile(r"(?<!\w)" + MESTO_PRED + "(?:" + "|".join(re.escape(r["name"]) for r in rody) + r")(?!\w)")


def krestni_jmena(cesta):
    """(křestní jména z dat webu, ženská v nepřímých pádech – „Anny“, „Anně“, „Marie“). Stojí-li takové slovo před názvem rodu, je to
    příjmení toho člověka („Jan Novák“, „bratr Anny Novákové“), ne rod."""
    with open(cesta, encoding="utf-8-sig") as f:
        lide = [p for p in (json.load(f).get("people") or {}).values() if p.get("name")]
    jmena = {p["name"].split()[0] for p in lide if p.get("sex") == "F"}
    out = {"paní", "slečny", "slečně", "vdovy", "vdově", "rozené", "roz.", "manželky", "manželce", "dcery", "dceři", "sestry", "sestře", "matky", "matce"}
    for j in jmena:
        if j.endswith("a"):
            k = j[:-1]
            out |= {k + x for x in ("y", "i", "ě", "e", "ie", "u", "ou")} | {k[:-1] + x + "e" for x in ("c", "ř", "z") if k[-1:] in "krh"}
        elif j.endswith(("e", "ě")):
            out |= {j, j[:-1] + "i", j[:-1] + "í"}
    return frozenset(x for p in lide for x in p["name"].split()[:-1]), frozenset(out)


ZENA_V_PADU = re.compile(r"[A-ZÁČĎÉÍŇÓŘŠŤÚŽ]\w+(?:y|ie)")   # i jméno, které v datech není („Theresie Novákové“)


def nazvy_rodu(rx, text, krestni=(frozenset(), frozenset())):
    """Shody názvu rodu v textu bez příjmení lidí (krestni = krestni_jmena()). Hodnota je seznam objektů shody (re.Match)."""
    def clovek(m):
        pred = (text[:m.start()].split() or [""])[-1].lstrip("(„")
        zenske = m.group(0).split()[0].endswith("ové")   # i „Novákové z Lhoty“
        return pred in krestni[0] or zenske and (pred in krestni[1] or bool(ZENA_V_PADU.fullmatch(pred)))
    return [m for m in rx.finditer(text) if not clovek(m)]


def projdi(html, fn_text, skip=SKIP_ZNACKOVANI, preskoc_znacku=True):
    """Vrátí html, v němž je každý textový uzel mimo přeskakované prvky nahrazen fn_text(text)."""
    out, pocty, znacka = [], {}, 0
    for i, cast in enumerate(TOKENY.split(html)):
        if i % 2:   # značka nebo komentář
            out.append(cast)
            if cast.startswith("<!--") or JE_BLOK_KODU.fullmatch(cast):
                continue
            m = NAZEV_TAGU.match(cast)
            if not m:
                continue
            zavirani, nazev = bool(m.group(1)), m.group(2).lower()
            if preskoc_znacku and nazev == "span":
                if znacka:
                    znacka += -1 if zavirani else (0 if cast.rstrip().endswith("/>") else 1)
                elif not zavirani and ZNACKA_OTEVRENI.match(cast):
                    znacka = 1
            if nazev in skip and not cast.rstrip().endswith("/>"):
                pocty[nazev] = max(0, pocty.get(nazev, 0) + (-1 if zavirani else 1))
        else:
            preskocit = znacka or any(pocty.get(n, 0) for n in skip)
            out.append(cast if preskocit or not cast.strip() else fn_text(cast))
    return "".join(out)


def html_soubory(slozka):
    for koren, _, soubory in os.walk(slozka):
        for f in sorted(soubory):
            if f.lower().endswith(".html"):
                yield os.path.join(koren, f)


def cti(cesta):
    with open(cesta, encoding="utf-8", newline="") as f:
        return f.read()
