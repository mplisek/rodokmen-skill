#!/usr/bin/env python3
"""Export dat rodokmenu (data/*) do webu ve složce web/.

Čte data/osoby.py, data/zaznamy.json, data/svazky.json, data/prepisy.json, data/zvyrazneni.json,
data/mista.json, data/web.json, data/dokumenty.json, data/pozvanky.json a markdownové poznámky. Zapisuje
web/src/data/site.json, web/src/generated/*, web/public/{img,zdroje}, web/public/prihlaseni.html,
web/nginx.conf, web/apache.htaccess a web/netlify/edge-functions/brana.js.

Spouští se z web/ příkazem `npm run data` (nebo přímo `python3 -I tools/export_web.py`, na Windows `python -I -X utf8 …`).
"""
import os as _os, sys as _sys; _sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__))); from prikazy import prikaz  # noqa: E402 – příkazy podle systému (tools/prikazy.py)
import datetime, glob, hashlib, html, json, os, re, shutil, subprocess, sys, tempfile, unicodedata
import concurrent.futures as cf
if __name__ == "__main__" and sys.argv[1:2] in (["-h"], ["--help"]):   # nápověda místo pádu (ne při importu z kontrola.py)
    sys.exit(__doc__.strip())
for _s in (sys.stdout, sys.stderr):   # UTF-8 výstup i na Windows bez -X utf8 (cp1250 neumí třeba „→“)
    if hasattr(_s, "reconfigure"):
        _s.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))   # python -I nepřidává složku skriptu do cesty
import datumy  # noqa: E402 – čtení dat (tools/datumy.py)
import chronologie  # noqa: E402 – data a pravidla časové osy (tools/chronologie.py)
import doklady  # noqa: E402 – co je doložené a co zbývá (tools/doklady.py)
import osobnosti  # noqa: E402 – výběr na stránku Osobnosti (tools/osobnosti.py)
import vzorce  # noqa: E402 – témata výběru zajímavostí (tools/vzorce.py)
import ucastnici  # noqa: E402 – vazba zápis ↔ osoba z účastníků zápisu (tools/ucastnici.py)

TOOLS = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(TOOLS)
DATA = os.path.join(ROOT, "data")
WEB = os.path.join(ROOT, "web")
VYREZY = os.path.join(ROOT, "vyrezy")      # výřezy zápisů a dokumentů (asi 1800 px) – zobrazují se na webu
ZDROJE = os.path.join(ROOT, "zdroje")      # tytéž výřezy v plném rozlišení (proklik)
# Obrázky pro web se při exportu zmenší a překódují (méně přenesených dat – na Netlify se platí za GB). Upravené verze
# se ukládají do pracovni/.web_obrazky/, aby je další export (i každý přístup zvlášť) nemusel kódovat znovu.
WEB_OBRAZKY = os.path.join(ROOT, "pracovni", ".web_obrazky")
ADRESY_OSOB = os.path.join(ROOT, "pracovni", ".adresy_osob.json")   # komu patřila která adresa /osoba/…/ při minulém exportu
ZDROJE_MAX = 3000   # nejdelší strana zdroje (proklik) na webu; originál v zdroje/ zůstává v plném rozlišení
UPRAVA_OBRAZKU = f"2: img max 1400 px (s plným rozlišením) q80, zdroje max {ZDROJE_MAX} px q82, progresivní JPEG bez metadat"   # změna = vše znovu
# Web s přístupy: obrázky jsou na serveru jednou (dist/_o/), brána pustí přístupu jen jeho klíče. Seznam klíčů každého
# přístupu zapíše jeho export (--sdilene-obrazky), z nich se skládá brána a dist/_o/ (--obrazky-do).
SEZNAMY_OBRAZKU = os.path.join(WEB_OBRAZKY, "pristupy")
KLIC_OBRAZKU = re.compile(r"[\w.\-]+")   # klíč, který se smí objevit v adrese a v nastavení brány
JPEG_WEB = ["+profile", "!icc,*", "+set", "comment", "-interlace", "JPEG", "-sampling-factor", "4:2:0"]

LINE_COLORS = {8: "#EFB45F", 9: "#F09A78", 10: "#E58AA6", 11: "#B99AE0",
               12: "#86B8E8", 13: "#6FCBB9", 14: "#9CD17A", 15: "#D3D46A"}
STATUS = {"doc": "doloženo matrikou", "prob": "pravděpodobné", "fam": "údaj od rodiny",
          "mh": "jen z cizího rodokmenu", "unk": "neznámé"}
SIDE_KIND = {"bratr": "sib", "sestra": "sib", "manžel": "spouse", "manželka": "spouse", "syn": "child", "dcera": "child"}
SIB_STATUS = {"hotovo": "done", "částečně": "partial"}
KINDS = {"N": "křest / narození", "O": "sňatek", "Z": "úmrtí", "B": "biřmování", "S": "soupis obyvatel", "J": "jiný pramen"}


def druh_zapisu(z):
    """(druh události, jen rejstřík?) – rejstřík není druh, ale forma: položka rejstříku křtů je křest jen bez
    podrobností. Starší data mají druh „I“: událost se pozná z klíče nebo názvu (křtů/narozených, oddaných, zemřelých)."""
    druh, index = z.get("druh", "J"), bool(z.get("rejstrik"))
    if druh == "I":
        index, t = True, (z.get("klic", "") + " " + z.get("nazev", "")).lower()
        druh = ("Z" if re.search(r"zem[řr]|[úu]mrt|umrti|poh[řr]", t) else "O" if re.search(r"odda|s[ňn]at|snatek", t)
                else "N" if re.search(r"k[řr]t|naroz|krest", t) else "J")   # úmrtí dřív: „mrtvě narozené dítě“
    return (druh if druh in KINDS else "J"), index


def jload(name, default):
    path = os.path.join(DATA, name)
    if not os.path.exists(path):
        return default
    with open(path, encoding="utf-8-sig") as f:
        return json.load(f)


def load_people():
    ns = {}
    exec(open(os.path.join(DATA, "osoby.py"), encoding="utf-8-sig").read(), ns)
    for name, default in (("P", {}), ("SIDE", []), ("LINES", {}), ("ISSUES", []), ("HYPOTEZY", []), ("SAME", {}), ("RODINA", {}), ("PARTNERI", [])):
        ns.setdefault(name, default)
    # Účastníci zápisů (zaznamy.json → ucastnici): zápis patří všem svým účastníkům, i když ho v `r` má jen jeden z nich (tools/ucastnici.py).
    ns["_role_v_zapisech"] = ucastnici.dopln_r(ns, jload("zaznamy.json", []))
    return ns


def record_rows():
    svazky = jload("svazky.json", {})
    rows = []
    for z in jload("zaznamy.json", []):
        sv = svazky.get(z.get("svazek", ""), {})
        key = z["klic"]
        rows.append(dict(
            key=key, kind=druh_zapisu(z)[0], index=druh_zapisu(z)[1], date=z.get("datum", ""), title=z.get("nazev", key),
            summary=z.get("shrnuti", ""), scan=z.get("snimek", ""), cause=z.get("pricina_umrti"),
            archive=sv.get("archiv", ""), volume=sv.get("svazek", ""), vdesc=sv.get("popis", ""),
            portal=sv.get("portal", "archivu"), url=z.get("odkaz") or sv.get("url", ""),
            ucastnici=[u for u in z.get("ucastnici") or [] if isinstance(u, dict)],
            img=os.path.exists(os.path.join(VYREZY, key + ".jpg")),
            full=os.path.exists(os.path.join(ZDROJE, key + ".jpg")),
        ))
    return rows


def strip_comments(md):
    """Poznámky <!-- … --> v markdownu jsou pro Clauda, ne pro web."""
    return re.sub(r"<!--.*?-->\n?", "", md, flags=re.S)


def rody_dokumentu(osoby, R, vsechny_rody):
    """Rody dokumentu = rody jeho osob (rody_osoby). Pokrývají-li všechny rody webu (např. u přístupu s kořenem v mladší
    generaci), nic nerozlišují: dokument je pak bez rodu – stránka Dokumenty ho vypíše bez štítků a příběhy ho ukážou všude."""
    rody = set().union(set(), *(rody_osoby(o, R) for o in osoby))
    return [] if vsechny_rody and rody >= set(vsechny_rody) else sorted(rody)


def hvezdicky_narozeni(md):
    """„* 1890“ (narozen) uprostřed řádku markdown bere jako začátek kurzívy – uvnitř tučného „**Jan (* 1890):**“
    pak rozbije formát. Hvězdičku před číslem (ne na začátku řádku, ne u **) ošetří zpětným lomítkem."""
    return re.sub(r"(?m)(?<!^)(?<![*\\])\*(?!\*)(?= ?\d)", r"\\*", md)


MESICE_2P = "ledna|února|března|dubna|května|června|července|srpna|září|října|listopadu|prosince"
DATUM_NA_ZACATKU = re.compile(rf"(?m)^([ \t]{{0,3}}\d{{1,2}})\.(?=[ \t]+(?:(?:{MESICE_2P})\b|\d{{1,2}}\.[ \t]*\d{{3,4}}))")


def data_na_zacatku(md):
    """Odstavec začínající datem („4. května 1760 …“, „4. 5. 1760 …“) by markdown vykreslil jako číslovaný seznam –
    tečku za dnem ošetří zpětným lomítkem."""
    return DATUM_NA_ZACATKU.sub(r"\1\\.", md)


STAVY_OTAZEK = ("otevřené", "hypotéza", "vyřešeno")


def rody_osoby(ref, R, _videno=None, _po_meci=False):
    """Rody (8–15), ke kterým osoba patří: předek k ≥ 8 svému rodu, bližší předek (1–7) rodům, které z něj vycházejí,
    osoba z RODINA rodům svých rodičů (bez rodičů rodům partnera). Bližší předek jako rodič osoby z RODINA dává jen
    svůj rod po meči (dítě kořene → rod 8, sourozenec kořene → 8 a 12), jinak by parte dětí a sourozenců spadlo do
    všech rodů. Podle toho se rodinné dokumenty ukážou u příběhu rodu."""
    if isinstance(ref, bool) or ref is None:
        return set()
    if isinstance(ref, int):
        g = gen(ref)
        if g >= 3:
            return {ref >> (g - 3)}
        return {ref << (3 - g)} if _po_meci else {r for r in range(8, 16) if r >> (3 - g) == ref}
    videno = _videno if _videno is not None else set()
    if ref in videno or ref not in R:
        return set()
    videno.add(ref)
    o = R[ref]
    out = set().union(*(rody_osoby(o.get(x), R, videno, True) for x in ("otec", "matka")))
    return out or set().union(set(), *(rody_osoby(p, R, videno) for p in o.get("partner", [])))


def stranky_s_daty(site, generovane, texty):
    """Které stránky mají v této verzi webu data (menu ukáže jen je): stránka → True/False."""
    lide = site["people"].values()
    predci = [p for p in lide if not p.get("extra") and p["k"] > 1]
    domy_path = os.path.join(WEB, "src", "data", "domy.json")
    try:
        domy = bool(json.load(open(domy_path, encoding="utf-8")).get("domy")) if os.path.exists(domy_path) else False
    except ValueError:
        domy = False
    return dict(
        pribeh=bool(site["config"].get("maPribeh")), zajimavosti=generovane.get("zajimavosti.md", False),
        statistiky=bool(predci), osobnosti=bool(predci), rody=bool(site["lines"]), mapa=bool(site["places"]),
        domy=domy, vejir=bool(predci), osa=bool(site.get("timeline")), predci=bool(predci), jmena=bool(predci), prijmeni=bool((site.get("prijmeni") or {}).get("seznam")),
        zapisy=bool(site["records"]), dokumenty=bool(site["docs"]),
        hledame=bool([i for i in site["issues"] if i.get("stav") != "vyřešeno"]) or generovane.get("otazky.md", False)
        or generovane.get("dotazy.md", False),
        novinky=bool(site.get("novinky")), najit=bool((site.get("najit") or {}).get("polozky")), denik=generovane.get("denik.md", False), poznamky=bool(site["config"].get("poznamky")))


def text_pro_misto(text):
    """Údaj osoby bez poznámek, podle kterých by se osoba přiřadila k obci, kde nežila: text v závorkách
    („(kniha narozených Libice 727)“, „(Libice nad Doubravou)“, „(rok potvrzuje náhrobek v Libici)“) a okres
    („okres Kutná Hora“, „okr. Havlíčkův Brod“); u sňatku původ partnera, u „rodiče …“ celý údaj."""
    for _ in range(2):   # i vnořené závorky
        text = re.sub(r"\([^()]*\)", " ", text)
    if text.lstrip().startswith("×"):   # sňatek: místo svatby ano, původ partnera („× Marie Nová z Chlumu“) ne
        text = re.sub(r"\s(?:z|ze)\s.*$", " ", text)
    if re.match(r"\s*rodiče\b", text):   # „rodiče podle schématu: … ze Stružince“ – obec rodičů, ne osoby
        return ""
    return re.sub(r"\b(?:okres|okr\.|okresu|okresní)\s+\w+(?:\s+(?:Brod|Hora|Mýto|Králové|Labem|Boleslav|Kostelec|Město|Ves))?", " ", text)


_CESKY = {c: i for i, c in enumerate("a b c č d e f g h ch i j k l m n o p q r ř s š t u v w x y z ž".split(), 1)}


def cesky_klic(text):
    """Klíč pro řazení podle české abecedy: č, ř, š, ž a ch jsou samostatná písmena, čárky a kroužky rozhodnou až při shodě."""
    t = unicodedata.normalize("NFC", text).lower()
    out = []
    for z in re.findall(r"ch|\d+|\w", t):
        zaklad = z if z in _CESKY else unicodedata.normalize("NFD", z)[0]
        out.append((1, _CESKY[zaklad]) if zaklad in _CESKY else (2, int(z)) if z.isdecimal() else (3, ord(zaklad)))
    return out, t


def udalosti_mist(udalosti, mista):
    """Místní události z web.json („Doba, ve které žil“): jen s rokem, textem, pramenem a obcí, kterou tato verze webu má."""
    out = []
    for u in udalosti or []:
        obce = [o for o in u.get("obce") or [] if o in mista] if isinstance(u, dict) else []
        if not isinstance(u, dict) or not (isinstance(u.get("rok"), int) and u.get("text") and u.get("zdroj") and u.get("obce")):
            print(f"POZOR: web.json → udalosti: {u} – chybí rok (číslo), text, obce nebo zdroj, na web nejde")
        elif obce:
            zdroj = u["zdroj"] if isinstance(u["zdroj"], dict) else dict(nazev=str(u["zdroj"]))
            out.append(dict(rok=u["rok"], text=u["text"], obce=obce, zdroj={k: zdroj[k] for k in ("nazev", "url") if zdroj.get(k)}))
    return out


def denik_pro_web(text, recs):
    """Tabulka deníku pro web: datum česky, klíč zápisu, který na webu je, jako odkaz s jeho názvem."""
    text = re.sub(r"(?m)^(\|[^|\n]*\| )(\d{4})-(\d\d)-(\d\d)(?= )", lambda m: f"{m[1]}{int(m[4])}. {int(m[3])}. {m[2]}", text)
    nazev = lambda k: re.sub(r"[\[\]|]", " ", str(recs[k].get("title") or "zápis"))   # noqa: E731
    return re.sub(r"(?<![\w/\[(.-])[a-z0-9]+(?:_[a-z0-9]+)+(?![\w/.-])", lambda m: f"[{nazev(m[0])}](/zdroj/{m[0]}/)" if m[0] in recs else m[0], text)


def rok_zajimavosti(telo, rok=""):
    """Rok pro řazení zajímavosti: řádek „Rok:“, jinak první letopočet v textu; 0 = bez data."""
    m = re.search(r"\b(1[0-9]\d\d|20\d\d)\b", rok) or re.search(r"\b(1[4-9]\d\d|20\d\d)\b", re.sub(r"\]\([^)]*\)|<[^>]+>", " ", telo))
    return int(m.group(1)) if m else 0


def vyber_zajimavosti(oddily):
    """[(téma, Markdown oddílu[, rok, (číslo rodu, název rodu)])] → text stránky: oddíly po tématech (vzorce, osudy, další v pořadí
    souboru; bez tématu na konci jako Další drobnosti), bez témat po rodech, uvnitř od nejstaršího roku, bez data na konec. Vždy jsou tu všechny."""
    oddily = [(*o, 0, (99, ""))[:4] if len(o) == 2 else o for o in oddily]
    podle_roku = lambda o: o[2] or 9999   # noqa: E731 – řazení je stabilní, shoda = pořadí souboru
    temata = list(dict.fromkeys(o[0] for o in oddily if o[0]))
    temata.sort(key=lambda t: {vzorce.VZORCE: 0, vzorce.OSUDY: 1}.get(t, 2))

    def polozka(tema, md, rok, rod):
        sk = {"tema": f"{temata.index(tema) if tema else 98}|{tema or 'Další drobnosti'}", "rod": f"{rod[0]}|{rod[1] or 'Celý rodokmen'}",
              "rody": rod[2] if len(rod) > 2 else "", "rok": rok or "", "cas": f"{-(-rok // 100)}|{-(-rok // 100)}. století" if rok else "99|Bez data"}
        return "<div data-polozka data-filtr " + " ".join(f'data-{k}="{html.escape(str(v))}"' for k, v in sk.items()) + f">\n\n{md}</div>\n\n"

    if temata:
        skupiny = [(t or "Další drobnosti", [o for o in oddily if o[0] == t]) for t in [*temata, ""] if any(o[0] == t for o in oddily)]
    elif any(o[3][1] for o in oddily):
        skupiny = [(n or "Celý rodokmen", [o for o in oddily if o[3][:2] == (k, n)]) for k, n in sorted({o[3][:2] for o in oddily})]
    else:
        return "".join(o[1] for o in oddily)
    return "".join(f'<section class="sb-oddil" id="oddil-{i}" data-filtr-oddil>\n\n<div class="zaj-tema" role="heading" aria-level="2">{html.escape(n)}</div>\n\n'
                  + "".join(polozka(*o) for o in sorted(clenove, key=podle_roku)) + "</section>\n\n" for i, (n, clenove) in enumerate(skupiny, 1))


def zajimavosti_oddily(md):
    """Oddíly zajímavostí v pořadí stránky: nadpis → rody (slugy) ze značek rodů, které k nim dal export."""
    casti = re.split(r"(?m)^## (.+)$", re.sub(r"<!--.*?-->", "", md, flags=re.S))
    return {n.strip(): list(dict.fromkeys(re.findall(r'<span class="rod-znak">.*?href="/rod/([^/"]+)/?"', telo, flags=re.S)))
            for n, telo in zip(casti[1::2], casti[2::2])}


def novinky_pro_web(vydani, site, adresa, rody, nadpisy, spravce):
    """„Co je nového“: soupisy z tools/vydani.py (klíče z rodokmenu správce) převedené na to, co je v této verzi webu.
    Co přístup nevidí, vypadne; žijící jen správci. adresa(klíč) → stránka osoby nebo None, rody(klíč) → čísla rodů 8–15,
    nadpisy = zajimavosti_oddily(). Pořadí: rody podle čísla; přímí předci podle čísla, pak příbuzní podle narození; zápisy
    podle data (bez roku na konec); zajímavosti jako na jejich stránce; příběhy a otázky podle abecedy."""
    people, zapisy = site["people"], {r["key"]: r for r in site["records"]}
    dokumenty, pribehy = {d["img"] for d in site["docs"]}, site["pribehy"]
    otazky = {i["title"]: i for i in site["issues"] if i["stav"] == "vyřešeno"}
    slug_rodu = {l["k"]: s for s, l in site["lines"].items()}
    den = lambda d: d.od.toordinal() if d else 10 ** 9   # noqa: E731

    def poradi_osoby(slug):
        p = people[slug]
        jmeno = cesky_klic(p.get("name", ""))
        return (0, p["k"], jmeno) if p.get("k") else (1, den(datumy.z_y(p["y"])[0]), jmeno)

    def poradi_zapisu(z):
        return den(datumy.najdi(zapisy[z].get("date"))), cesky_klic(zapisy[z].get("title") or z)

    def rod(klic):   # osoba s víc rody (rodiče, prarodiče) = společný oddíl
        r = [slug_rodu[x] for x in rody(klic) if x in slug_rodu]
        return r[0] if len(r) == 1 else None

    def vidi(slug):
        p = people.get(slug)
        return bool(p) and (spravce or not (p.get("skryto") or zijici(p["y"], p["note"], p["facts"])))
    out = []
    for jmeno, v in vydani:
        oddily = {}
        oddil = lambda r: oddily.setdefault(r, dict(rod=r, zajimavosti=[], osoby=[], dolozeno=[], zapisy=[]))   # noqa: E731
        rod_osoby = {}
        for k in dict.fromkeys([*v.get("osoby", []), *v.get("dolozeno", {})]):
            s = adresa(k)
            if not vidi(s):
                continue
            rod_osoby[s] = rod(k)
            if k in v.get("osoby", []):
                oddil(rod_osoby[s])["osoby"].append(s)
            elif co := [d for d in v["dolozeno"][k] if (people[s].get("doklady") or {}).get(d) == "ano"]:
                oddil(rod_osoby[s])["dolozeno"].append(dict(slug=s, co=co))
        for z in v.get("zapisy", []):
            if z in zapisy:
                rr = [site["rody_osob"].get(s) for s in zapisy[z]["people"]]
                oddil(next((r for r in rr if r), None))["zapisy"].append(z)
        nove_zajimavosti = [n for n in nadpisy if n in v.get("zajimavosti", [])]
        for i, n in enumerate(nadpisy):   # i = kolikátý oddíl stránky Zajímavosti, podle něj stránka najde kotvu
            if n in nove_zajimavosti:
                for r in [x for x in nadpisy[n] if x in site["lines"]] or [None]:
                    oddil(r)["zajimavosti"].append(dict(title=n, i=i))
        for o in oddily.values():
            o["osoby"].sort(key=poradi_osoby)
            o["dolozeno"].sort(key=lambda d: poradi_osoby(d["slug"]))
            o["zapisy"].sort(key=poradi_zapisu)
        poradi = {s: l["k"] for s, l in site["lines"].items()}
        nove = dict(jmeno=jmeno, oddily=sorted(oddily.values(), key=lambda o: poradi.get(o["rod"], 99)),
                    dokumenty=[d for d in v.get("dokumenty", []) if d in dokumenty],
                    pribehy=[dict(slug=p, title=pribehy[p]) for p in sorted(v.get("pribehy", []), key=lambda p: cesky_klic(pribehy.get(p) or ""))
                             if p in pribehy],
                    zajimavosti=nove_zajimavosti,
                    # bez odpovědi: psala se s tím, že na web nejde
                    otazky=[dict(title=o, person=otazky[o]["person"]) for o in sorted(v.get("otazky", []), key=cesky_klic) if o in otazky])
        if any(nove[x] for x in ("oddily", "dokumenty", "pribehy", "zajimavosti", "otazky")):
            out.append(nove)
    return out


def issue_rows(issues, slug_of, rod_of):
    """ISSUES pro stránku „Co hledáme“. Položka je dict(k=<číslo předka nebo zkratka z RODINA>, otazka="…",
    stav="otevřené|hypotéza|vyřešeno", text="…"), nebo starší dvojice (otázka, „Otevřené: …“ / „Hypotéza: …“ /
    „Vyřešeno: …“). slug_of(k) → stránka osoby, rod_of(k) → slug rodu (nebo None)."""
    out = []
    for i in issues:
        if isinstance(i, dict):
            d = dict(i)
        elif isinstance(i, str):
            d = dict(otazka=i)
        else:
            d = dict(otazka=i[0], text=i[1] if len(i) > 1 else "")
        text, stav = (d.get("text") or "").strip(), (d.get("stav") or "").strip().lower()
        m = re.match(r"(Vyřešeno|Hypotéza|Otevřené)\s*:\s*", text, re.I)
        if m:   # stav na začátku textu (starší tvar)
            stav, text = stav or m.group(1).lower(), text[m.end():]
        k = d.get("k")
        out.append(dict(title=d.get("otazka") or "", text=text, stav=stav if stav in STAVY_OTAZEK else "otevřené",
                        person=slug_of(k) if k is not None else None, rod=rod_of(k) if k is not None else None))
    return out


def _bez_diakritiky(t):
    return unicodedata.normalize("NFKD", t).encode("ascii", "ignore").decode().lower()


def rod_nadpisu(nadpis, lines):
    """Rod (dict z lines), ke kterému patří nadpis oddílu („Novákové (Horní Roveň)“, „Královi“), nebo None."""
    slova = re.findall(r"\w+", _bez_diakritiky(nadpis))
    for l in sorted(lines.values(), key=lambda l: l["k"]):
        jmeno = re.findall(r"\w+", _bez_diakritiky(l["name"]))
        if jmeno and slova and slova[0][:5] == jmeno[0][:5]:   # stejný kmen příjmení: Králové / Královi
            return l
    return None


def podle_rodu(md, lines):
    """Markdown s oddíly „## <rod>“: oddíly rodů seřadí podle čísla rodu (8–15), ostatní (dokumenty doma, obecné)
    nechá na začátku v původním pořadí. Úvod před prvním oddílem zůstane nahoře."""
    casti = re.split(r"(?m)^(?=## )", md)
    uvod, oddily = ("", casti) if casti[0].startswith("## ") else (casti[0], casti[1:])
    rod = lambda o: rod_nadpisu(o.splitlines()[0][3:], lines)
    ostatni = [o for o in oddily if not rod(o)]
    rody = sorted((o for o in oddily if rod(o)), key=lambda o: rod(o)["k"])
    return uvod + "".join(o if o.endswith("\n") else o + "\n" for o in ostatni + rody)


def story_frontmatter(path, slug, require_rod=True):
    """Načte omezené skalární frontmatter pro příběhy bez další Python závislosti."""
    text = open(path, encoding="utf-8-sig").read()
    match = re.match(r"\A---\r?\n(.*?)\r?\n---(?:\r?\n|\Z)", text, re.S)
    if not match:
        sys.exit(f"CHYBA: {path}: chybí YAML frontmatter.")
    fields = {}
    for line in match.group(1).splitlines():
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        item = re.fullmatch(r"(title|lead|rod|rody):\s*(.*?)\s*", line)
        if not item:
            sys.exit(f"CHYBA: {path}: očekávám pouze skalární pole title, lead, rod a rody.")
        key, value = item.groups()
        if key in fields:
            sys.exit(f"CHYBA: {path}: pole {key} je uvedené vícekrát.")
        if value.startswith('"'):
            try:
                value = json.loads(value)
            except json.JSONDecodeError as ex:
                sys.exit(f"CHYBA: {path}: neplatná hodnota {key}: {ex}")
            if not isinstance(value, str):
                sys.exit(f"CHYBA: {path}: {key} musí být text.")
        elif value.startswith("'"):
            if len(value) < 2 or not value.endswith("'"):
                sys.exit(f"CHYBA: {path}: neuzavřená hodnota {key}.")
            value = value[1:-1].replace("''", "'")
        fields[key] = value
    rody = [int(x) for x in re.findall(r"\d+", fields.get("rody", ""))]   # rody: 8, 10 – zakladatelé rodů (víc rodů)
    if "rody" in fields and not rody:
        sys.exit(f"CHYBA: {path}: rody má být seznam čísel osob (zakladatelů rodů), např. „rody: 8, 10“.")
    for key in ("title", "lead"):   # rod nepovinný: příběh bez rodu = obecný text (jen s právem texty)
        if key not in fields:
            sys.exit(f"CHYBA: {path}: ve frontmatter chybí pole {key}.")
    if not fields["title"].strip():
        sys.exit(f"CHYBA: {path}: title nesmí být prázdný.")
    rod = fields.get("rod") or (str(rody[0]) if rody else None)
    if require_rod and fields.get("rod") is not None and not re.fullmatch(r"(?:[8-9]|1[0-5])", fields["rod"]):
        sys.exit(f"CHYBA: {path}: rod musí být číslo 8 až 15.")
    if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", slug):
        sys.exit(f"CHYBA: {path}: název souboru musí být bezpečný slug z malých písmen, číslic a pomlček.")
    return dict(slug=slug, title=fields["title"], lead=fields["lead"],
                rod=int(rod) if require_rod and rod else None, zakladatele=rody or ([int(rod)] if require_rod and rod else []), text=text)


RODY_KOMENTAR = re.compile(r"<!--\s*rody?\s*:\s*([\d,\s]+?)\s*-->")


def zakladatele_v_textu(text):
    """Čísla zakladatelů rodů z komentáře <!-- rody: 8, 10 --> v textu."""
    return [int(x) for m in RODY_KOMENTAR.finditer(text) for x in re.findall(r"\d+", m.group(1))]


def oddily_md(md):
    """Markdown → (úvod před prvním oddílem „## “, [oddíly včetně nadpisu])."""
    casti = re.split(r"(?m)^(?=## )", md)
    return ("", casti) if casti[0].startswith("## ") else (casti[0], casti[1:])


def polozky_oddilu(telo):
    """Tělo oddílu → bloky: odrážka („- “/„* “) i s odsazeným pokračováním, jinak jednotlivé řádky."""
    bloky, prazdny = [], False
    for radek in telo.splitlines(keepends=True):
        nova = re.match(r"\s{0,3}[-*] ", radek)
        if bloky and bloky[-1][0] == "odrazka" and not nova and not radek.startswith("#") and (
                not radek.strip()                                   # prázdný řádek: odrážka může pokračovat
                or radek[:1] in (" ", "\t")                         # odsazené pokračování (i za prázdným řádkem)
                or not prazdny):                                    # líné pokračování hned pod odrážkou
            bloky[-1][1] += radek
        else:
            bloky.append(["odrazka" if nova else "radek", radek])
        prazdny = not radek.strip()
    return bloky



def slugify(text):
    t = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "-", t).strip("-")


ODKAZ_OSOBA = re.compile(r"/osoba/([^/\s)\"'#?<>\]]+)")


def adresy_podle_jmena(cil, jmena_adres):
    """Adresy osob, jejichž jméno nese neexistující adresa `cil` (mění se třeba doplněním roku).
    jmena_adres: jméno bez roku (slug) → adresy osob toho jména."""
    j = max((j for j in jmena_adres if j and (cil == j or cil.startswith(j + "-"))), key=len, default=None)
    return sorted(jmena_adres.get(j, []))


def presunute_adresy(texty, adresy, jmena, soubor):
    """Odkazy /osoba/…/, které po změně údajů tiše vedou na jmenovce: [(text, adresa, původní osoba, teď, nová adresa)].
    adresy: osoba → adresa, jmena: osoba → jméno. Komu adresa patřila, drží `soubor`; dokud na ni text odkazuje, zůstává
    v něm původní osoba, aby upozornění nezmizelo dřív než chyba. Přečíslovaná nebo smazaná osoba se nehlásí."""
    try:
        with open(soubor, encoding="utf-8") as fh:
            drive = json.load(fh)
    except (OSError, ValueError):
        drive = {}
    odkazy = {}
    for f, t in texty.items():
        for a in ODKAZ_OSOBA.findall(t):
            odkazy.setdefault(a, []).append(f)
    majitel = {a: k for k, a in adresy.items()}
    out, ted = [], {a: [k, jmena[k]] for a, k in majitel.items()}
    for a, (k, jmeno) in drive.items():
        if a in odkazy and a in majitel and majitel[a] != k and jmena.get(k) == jmeno and k in adresy:
            out += [(f, a, k, majitel[a], adresy[k]) for f in dict.fromkeys(odkazy[a])]
            ted[a] = [k, jmeno]
        elif a in odkazy and a not in majitel:   # nefunkční odkaz (hlásí se zvlášť): adresu může jmenovec dostat později
            ted[a] = [k, jmeno]
    os.makedirs(os.path.dirname(soubor), exist_ok=True)
    with open(soubor, "w", encoding="utf-8", newline="\n") as fh:
        json.dump(ted, fh, ensure_ascii=False, indent=0, sort_keys=True)
    return out


def norm_answer(text):
    """Stejná normalizace jako v prihlaseni.html: bez diakritiky, malá písmena, jen a-z0-9.
    Kdyby z odpovědi nezbylo nic (např. „***“ nebo azbuka), použije se malými písmeny bez mezer – jinak by byla prázdná."""
    t = unicodedata.normalize("NFD", str(text))   # číselná odpověď (1926) je v JSON číslo
    t = "".join(c for c in t if not unicodedata.combining(c)).lower()
    return re.sub(r"[^a-z0-9]", "", t) or re.sub(r"\s+", "", t)


def life(y):
    """Roky narození a úmrtí pro časovou osu obce („1820–1886“ i „* 1820 – † 1886“ → (1820, 1886), „* 1955“ → (1955, None)).
    „po 1921“ úmrtí není, jen poslední rok, kdy osoba žila (zmínky)."""
    nar, umr = datumy.z_y(y)
    rok = lambda d: None if d is None or d.do == datumy.MAX else d.rok or d.od.year   # noqa: E731
    return rok(nar), rok(umr)


def zminky(y):
    """Roky, kdy osoba prokazatelně žila, i když narození ani úmrtí neznáme („doložen 1724–1728“, „– po 1921“)."""
    return datumy.zminka(y) or [int(r) for r in re.findall(r"\bpo\s+(\d{4})", y or "")]


def place_event(fact):
    """Událost z údaje osoby: značka (* × † nebo ·), rok a text."""
    yr = re.search(r"\b1[4-9]\d\d\b|\b20[0-2]\d\b", fact)
    return dict(sign=fact[0] if fact[:1] in "*×†" else "·", year=int(yr.group()) if yr else None, text=fact)


def years(y):
    ODHAD = r"^(asi|≈|~|nejspíš|snad|kolem)"   # odhad nesmí vypadat jako doložený rok
    y = (y or "").strip()
    ys = re.findall(r"\d{4}", y)
    if not ys:
        return ""
    if zminka := datumy.zminka(y):   # „doložen 1724–1728“ není narození a úmrtí
        a, b = min(zminka), max(zminka)
        return ("žila " if re.match(r"(?i)(?:jen\s+)?\w+a\b", y) else "žil ") + (f"{a}–{b}" if b > a else str(a))
    if re.match(r"\*\s*\?", y):   # „* ? – po 1750“: rok patří úmrtí nebo životu, narození neznáme
        y = y[1:].strip()
    # „* 1754 (?), † 1835“, „* 1754 † 1835“, „* asi 1650–1655, † 1700“: úmrtí začíná křížkem, ať je před ním cokoli
    zivot = None if y.startswith("†") else re.match(r"(.*\d.*?)[\s,;–-]*†(.*\d{4}.*)$", y)
    if zivot:
        y = zivot[1].lstrip("* ")
    elif y.startswith("*"):
        # „* 1826“, „* asi 1700“, „* asi 1652–1657“ (rozmezí narození) → jen narození, odhad se značkou ≈;
        # „* asi 1633 – † 1716“ (za pomlčkou úmrtí) → celý život jako „≈1633–1716“
        body = y[1:].strip()
        h, d, t = body.partition("–")
        if not (d and "†" in t and re.search(r"\d{4}", t)):   # „† ?“ bez roku úmrtí = jen narození
            return "* " + ("≈" if re.match(ODHAD, body) else "") + ys[0] + ("?" if "(?)" in body else "")
        y = (h + "–" + t.replace("†", "")).strip()
    approx = "≈" if re.match(ODHAD, y) else ("před " if re.match(r"před\b", y) else "")
    head, dash, tail = (y, "–", zivot[2]) if zivot else y.partition("–")
    rozmezi = re.search(r"(\d{4})\s*(?:–|-|/|nebo|až)\s*(\d{4})\D*$", y if y.startswith("†") else tail)
    umrti = "/".join(rozmezi.groups()) if rozmezi else ys[-1]   # „† 1822–1825“ → „† 1822/1825“, ne jistý rok 1825
    if y.startswith(("?", "†")) or (dash and not re.search(r"\d", head)) or re.match(r"po\b", y):
        # neznámé narození: ukázat jen úmrtí („? – před 1743“ → „† před 1743“, „– po 1921“ → „žil 1921“)
        if re.search(r"\bpo\b", tail or y):
            return "žil " + ys[-1]
        return "† " + ("před " if "před" in (tail or y) else "") + umrti
    jiste = "?" if "(?)" in head else ""   # „1750 (?) – 1820“ → „1750?–1820“
    if len(ys) == 1:
        return approx + ys[0] + jiste
    # „1889 – před 1936“ → „1889–před 1936“ (ne „1889–?“, horní odhad úmrtí se neztratí), „1849 (?)“ → „1849?“
    second = ("před " if "před" in tail else ("po " if re.search(r"\bpo\b", tail) else "") +
              ("≈" if re.search(r"(asi|≈)", tail) else "")) + umrti + ("?" if "(?)" in tail else "")
    return f"{approx}{ys[0]}{jiste}–{second}"


HRANICE_ZIJICI = datetime.date.today().year - 100   # stejná hranice jako u citlivých údajů v kontrola.py
ZIJICI_POZN = "Žijící – údaje jen základní."
SOUKROME_POZN = "Údaje jsou soukromé."
SOUKROMY_UDAJ = "(soukromé)"   # údaj osoby „(soukromé) …“ vidí jen ten, kdo smí soukromé údaje dané osoby


def soukromy_udaj(f):
    return isinstance(f, str) and f.lstrip().lower().startswith(SOUKROMY_UDAJ)


def bez_znacky(f):
    return f.lstrip()[len(SOUKROMY_UDAJ):].lstrip() if soukromy_udaj(f) else f


def ma_souhlas(o):
    """Souhlas žijící osoby se zveřejněním jejích údajů (zadání kap. 7): souhlas={"kdo": …, "datum": …, "rozsah": [...]}
    s datem; rozsah, je-li uvedený, musí obsahovat „udaje“."""
    sh = o.get("souhlas")
    if not isinstance(sh, dict) or not str(sh.get("datum") or "").strip() or not str(sh.get("kdo") or "").strip():
        return False
    rozsah = sh.get("rozsah")
    return rozsah is None or "udaje" in rozsah


def souhlas_doklady(o):
    """Souhlas i s doklady (rozsah vynechaný = vše)."""
    return ma_souhlas(o) and (o["souhlas"].get("rozsah") is None or "doklady" in o["souhlas"]["rozsah"])


def rc_zverejnit(d, docs, osoba, same=None):
    """Doklad s rodnými čísly (pole rc = osoby, jejichž RČ na něm je) jde na web, až je každá z nich doloženě mrtvá
    (dokument s "druh": "umrtni_list" a touto osobou) nebo má RČ v obrázku začerněné (pole zacerneno, vyrez.py --zacernit).
    osoba(ref) → záznam z osoby.py nebo None; reference v původním číslování (same = aliasy SAME)."""
    kan = lambda r: (same or {}).get(r, r) if isinstance(r, int) else r   # noqa: E731
    zacerneno = {kan(r) for r in d.get("zacerneno") or []} if d.get("zacerneni") else set()   # oblasti z vyrez.py
    for r in map(kan, d.get("rc") or []):
        if r in zacerneno:
            continue
        o = osoba(r)
        mrtva = o is not None and not zijici(o.get("y"), o.get("note"), o.get("f", []))
        if not (mrtva and any(x.get("druh") == "umrtni_list" and r in {kan(y) for y in x.get("osoby", [])} for x in docs)):
            return False
    return True


def dokument_pro_pristup(d, pid, viditelne, same=None):
    """Doklad ve verzi webu přístupu pid: jen když ho správce přidělil (pole pristupy), nebo – bez výběru – když přístup
    vidí všechny osoby na dokladu (jinak by obrázek prozradil cizí větev). viditelne(ref) v původním číslování."""
    if "pristupy" in d:
        return isinstance(d["pristupy"], list) and pid in d["pristupy"]
    kan = lambda r: (same or {}).get(r, r) if isinstance(r, int) else r   # noqa: E731
    return all(viditelne(kan(r)) for r in list(d.get("osoby", [])) + list(d.get("rc") or []))   # i jména z RČ


CISLO_OSOBY = re.compile(r"\s?\((\d{1,4})\)")


def bez_cisel_osob(o, cisla):
    """Osoba bez interních čísel jiných osob v textech („syn Josefa Vzorného (33)“ → „syn Josefa Vzorného“): čísla jsou
    z hlavního rodokmenu, rodině nic neříkají a v přístupu s jiným kořenem matou. Letopočty v závorkách zůstanou."""
    def ven(t):
        if not isinstance(t, str) or "(" not in t:
            return t
        return CISLO_OSOBY.sub(lambda m: "" if int(m.group(1)) in cisla and not 1500 <= int(m.group(1)) <= 2100 else m.group(0), t)
    zmeny = {k: ([ven(x) for x in o[k]] if isinstance(o[k], list) else ven(o[k])) for k in ("note", "f", "rel", "v") if o.get(k)}
    return dict(o, **zmeny) if any(zmeny[k] != o[k] for k in zmeny) else o


def ocisti_osobu(o, smi):
    """Osoba bez údajů „(soukromé) …“, které daný přístup nesmí (smi = smí soukromé údaje této osoby); povolené bez značky."""
    f = o.get("f", [])
    if not any(soukromy_udaj(x) for x in f):
        return o
    return dict(o, f=[bez_znacky(x) for x in f if not soukromy_udaj(x) or smi])


def skryt_osobu(o, smi, spravce=False):
    """Osoba (už očištěná ocisti_osobu) jen jménem a roky: žijící bez práva / vlastní větve / souhlasu, nebo ručně
    soukrome=True a nesmí. Správce (přístup vse ve webu s přístupy) vidí vše."""
    if spravce:
        return False
    if zijici(o.get("y"), o.get("note"), o.get("f", [])):
        return not (smi and ma_souhlas(o))
    return bool(o.get("soukrome")) and not smi


def davno_mrtvy(y, facts=()):
    """Data dokládají, že osoba nežije: známé úmrtí, nebo všechny roky starší než 120 let. Bez roků False."""
    y = (y or "").strip()
    if "†" in y or any(str(f).lstrip().startswith("†") for f in facts):
        return True
    if not y.startswith("*") and not datumy.zminka(y) and re.search(r"[–-]\s*(asi\s+|≈\s*)?\d{4}", y):   # „1892–1970“
        return True
    rok = max([int(r) for r in re.findall(r"\d{4}", y)] + [rok_z_faktu({"f": facts})])
    return 0 < rok < datetime.date.today().year - 120


def zijici(y, note="", facts=()):
    """Žijící nebo možná žijící: poznámka označená „Žijící…“, nebo narozen v posledních 100 letech bez známého úmrtí.
    Slovo „žijící“ jinde v poznámce může být o někom jiném: neplatí jen u toho, kdo podle dat určitě nežije."""
    if ZNACKA_ZIJICI.search(note or ""):
        return True
    if re.search(r"\bžij[íiú]c", f"{note or ''} {y or ''}".lower()) and not davno_mrtvy(y, facts):
        return True
    y = (y or "").strip()
    if y.startswith(("?", "†", "–", "-", "po ")) or "†" in y or any(str(f).lstrip().startswith("†") for f in facts):
        return False
    narozeni = y.startswith("*")   # „* 1950–1955“ = narození mezi roky, ne život; platí pozdější rok
    if not narozeni and not datumy.zminka(y) and re.search(r"[–-]\s*(asi\s+|≈\s*)?\d{4}", y):   # rok úmrtí známý („1892–1970“)
        return False
    ys = [int(r) for r in re.findall(r"\d{4}", re.split(r"\bpo\b", y)[0] if narozeni else y)]
    rok = max((max(ys) if narozeni else ys[0]) if ys else 0, rok_z_faktu({"f": facts}))   # rok může být jen ve faktu „* …“
    return rok >= HRANICE_ZIJICI


# Na mapu jen obce, kde osoba sama žila. Údaje zmiňují i cizí obce: faru („fara Prčice“), okres, přívlastek
# („Chlum u Hořic“), rodnou obec matky („roz. Nováková z Bašnic“, „a Juliany z Hovězí“, „a Rosiny, dcery sedláka
# z Hovězí“) a u muže obec nevěsty („× 1758 Hořice Kateřina z Bašnic“). U ženy obec muže zůstává – po svatbě
# obvykle žila u něj. Nejisté jméno „(?)“ vzor nepřeruší („a Marie Josífkové (?) z Humpolce“).
MISTO_CIZI = re.compile(r"(?:\bu|\bfara|\bokres|\boddíl|\bsňatků|\brodu z)\s+$")
FARA = re.compile(r"\b(?:fara|farnost[ií]?)\s+$")
_Q = r"(?:\s*\(\?\))?"
_JMENO = r"[A-ZÁČĎÉĚÍŇÓŘŠŤÚŮÝŽ]\w+"
# Rodná obec matky jen ve větě o rodičích („syn Jana a Marie roz. Nováková z Bašnic“, „matka Marie z Bašnic“); vlastní
# původ osoby („roz. Nováková z Bašnic“ u ženy, „rodem z Hořic“, „rozený v Hořicích“) na mapě zůstává.
RODINA = re.compile(rf"\b(?:a|matka)\s+{_JMENO}(?:\s+{_JMENO}){{0,3}}{_Q}(?:\s+roz\.\s+\w+{_Q})?\s+ze?\s+[^,;()]+"
                    rf"|\ba\s+{_JMENO}{_Q},\s+dcery\b[^;]*?\bze?\s+[^,;()]+")


NEVESTA = re.compile(rf"(^×[^,;()]*\(ze?\s+[^()]+\)(?=\s+{_JMENO}))|(?<!ženich )\bze?\s+[^,;()]+")


# „panství X“, „mimo X“, „poddaný pánů z X“, „domovská příslušnost do X“ – osoba tam nežila (originál #357)
VRCHNOST = re.compile(r"\b(?:mimo|panství|vrchnost\w*|poddan\w+(?:\s+(?:k|do))?|(?:pán[ůa]|hraběte|hrabat|knížete|knížat)\s+ze?"
                      r"|(?:domovsk\w+\s+(?:obec|obce|obci|list\w*|práv\w*|přísluš\w*)|příslušn\w+)(?:\s+(?:do|k|v|ve|z|ze))?)[\s:]+$", re.I)
# Název knihy, ze které údaj je: „(Hořice 12 sn. 34)“, „zapsáno v matrice Hořic“, „podle rejstříku Hořice 7“
CITACE = re.compile(r"\w*\s+(?:sign\.|(?:[A-Z]{1,3}\s?)?\d[\d/]*(?:\s+[NOZ]\b|(?:\s+[NOZ])?,?\s+(?:sn|pag|fol|str)\.))")
CITACE_PRED = re.compile(r"\b(?:matri(?:k|c)(?!ář)\w*|rejstřík\w*|knih\w*\s+(?:narozen|křt|pokřt|oddan|sňat|zemřel|úmrt)\w*)\s+$", re.I)
# „* 3. 2. 1775 Bašnice, pokřtěn v Hořicích“ – obec narození známe, za „pokřtěn“ je jen fara (s mapa_fary se počítá)
KREST_JINDE = re.compile(r"^\s*\*.*?\d{4}\s+(?:ve?\s+)?[A-ZÁČĎÉĚÍŇÓŘŠŤÚŮÝŽ].*\b(?:pokřtěna?|křtěna?|křest)\b[^,;)]*$")


# Kde se událost stala osobě, poví začátek věty; co následuje o lidech kolem zápisu (kmotři, svědci, oddávající, vrchnost,
# u muže nevěsta), jsou cizí obce: „kmotr Jan Kolář z Lhoty“, „svědci … z Dolan“, „poddaní lhotského panství“.
OKOLNOSTI = re.compile(r"^\s*(?:\w+\s+)?okolnosti zápisu\s*:")
KOLEM_ZAPISU = (r"\b(?:kmot[rř]|svěd[ek]|svědc|družb|družič|řečník|factor|oddáv|oddal|křtil|pokřtil|zaopat[rř]|porodní b|bába|souhlas|svolil|"
                r"přítomn|poddan(?![ýá]\s+ve?\s)|ohlášk|na rukou ho držel{})[^;]*")
KOLEM_MUZ, KOLEM_ZENA = re.compile(KOLEM_ZAPISU.format("|nevěst")), re.compile(KOLEM_ZAPISU.format(""))


def vlastni_text(fakty, muz):
    """Údaje osoby bez rodných obcí matky (a u muže bez obce nevěsty ve sňatku) – z toho se hledají obce na mapu."""
    out = []
    for f in fakty:
        if OKOLNOSTI.match(f):
            continue
        f = RODINA.sub("", f)
        if not f.lstrip().startswith("×"):   # sňatek řeší NEVESTA níž
            f = (KOLEM_MUZ if muz else KOLEM_ZENA).sub("", f)
        if muz:   # jen sňatek až do středníku; „ženich ze …“ je muž sám
            # a „× 1653 Rakovník (ze Šanova) Justýna“ – závorka před jménem nevěsty – je také původ ženicha
            f = re.sub(r"×[^;]*", lambda m: NEVESTA.sub(lambda n: n.group(1) or "", m.group()), f)
        out.append(f)
    return "\n".join(out)   # údaj na řádek: konec jednoho („…, poddaný“) nesmí ovlivnit obec na začátku dalšího


def zil_v(text, rx, fary=False):
    """Obec `rx` je ve vlastním textu osoby jinde než za „fara“, „okres“, „u“ (Chlum u Hořic)…, za „panství“
    nebo v názvu knihy. S `fary` (web.json: mapa_fary) se počítá i obec za „fara“ – místo křtu nebo sňatku."""
    def plati(udaj, a, b):
        pred = udaj[:a]
        if VRCHNOST.search(pred) or CITACE.match(udaj, b) or CITACE_PRED.search(pred):
            return False
        if FARA.search(pred) or KREST_JINDE.search(pred):
            return fary
        return not MISTO_CIZI.search(pred)
    return any(plati(udaj, *m.span()) for udaj in text.split("\n") for m in rx.finditer(udaj))


def full_dates(p):
    """Data narození a úmrtí pro výpis předků: přesná („* 16. 7. 1903“, „† 10. 4. 1989“), měsíc („† 9/1855“)
    i přibližná („* asi 1820“, „† před 9/1855“, „* 1810“). Bez „*“ vezme datum křtu („pokřtěn 2. 7. 1777“ i „* (křest) …“
    z importu GEDCOM → „pokř. …“). Nejisté datum („16. (?) 4. 1882“, „(?)“ hned za ním, „nepotvrzeno“, „pravděpodobně * …“)
    dostane značku „(?)“. Co ve faktech chybí, doplní zvlášť narození a zvlášť úmrtí z pole y ve stejném tvaru
    („asi 1665 – 1729“ → „* asi 1665“ / „† 1729“; „? – před 1743“ → „† před 1743“; „– po 1921“ → „žil 1921“ jako years()).
    Skryté osoby (žijící bez práva, soukromé) dostanou `dates` prázdné v `skryj()` – jen jméno a rok."""
    q = r"(?:\s*\(\?\))?"   # otazník vložený do data
    datum = (r"(?:\d{1,2}\." + q + r"\s*\d{1,2}\." + q + r"\s*\d{4}|\d{1,2}/\d{4}|\d{4})")
    kvalif = r"(?:(?:asi|kolem|cca|před|po)\s+)?"
    def najdi(znak):
        for f in p.get("f", []):
            m = re.match(r"\s*(pravděpodobně\s+)?" + znak + r"\s*(" + kvalif + datum + r")(?![\d./])", f)
            if m:
                d = re.sub(r"\s+", " ", m.group(2))
                nejiste = "(?)" in d or m.group(1) or "nepotvrz" in f or f[m.end():].lstrip().startswith("(?)")
                return re.sub(r"\s*\(\?\)", "", d) + (" (?)" if nejiste else "")
        return None
    nar = najdi(r"\*(?:\s*a\s+pokřtěn[a]?)?(?!\s*\(křest\))")
    nar = f"* {nar}" if nar else None
    if not nar:
        krest = najdi(r"(?:(?:a\s+)?pokřtěn[a]?(?:\s+jako\s+\S+)?|\*\s*\(křest\))")
        nar = f"pokř. {krest}" if krest else None
    umr = najdi("†")
    umr = f"† {umr}" if umr else None
    if not (nar and umr):   # chybějící část doplnit z pole y („asi 1764“, „1752–1786“, „? – před 1743“, „– po 1921“)
        y = re.sub(r"\s+", " ", str(p.get("y") or "")).strip()
        m = re.match(r"^(.*?)\s*[–-]\s*(.*)$", y) if re.search(r"(?:^|\s|\d|\?)[–-]", y) else None
        zivot = None if y.startswith("†") else re.match(r"(.*\d.*?)[\s,;–-]*†\s*(.*\d{4}.*)$", y)   # „* 1754 (?), † 1835“ jako years()
        if datumy.zminka(y):   # „doložen 1724–1728“: jen když o osobě nic přesnějšího není
            return nar or umr or years(y)
        if zivot:
            od, do = zivot[1].strip(), "† " + zivot[2]
        elif m:
            od, do = m.group(1).strip(), m.group(2).strip()
        elif y.startswith("†") or re.match(r"po\b", y):
            od, do = "", y
        else:
            od, do = y, ""
        if not nar and re.search(r"\d", od) and od.strip("? ") :
            nar = od if od[0] in "*†" else f"* {od}"
        if not umr and re.search(r"\d", do):
            if re.match(r"po\b", do):
                umr = "žil " + re.findall(r"\d{4}", do)[-1]
            else:
                umr = do if do[0] in "*†" else f"† {do}"
    return " – ".join(x for x in (nar, umr) if x)


def gen(k):
    return k.bit_length() - 1


def relation(k):
    g, male = gen(k), (k % 2 == 0)
    if g == 0:
        return "výchozí osoba rodokmenu"
    if g == 1:
        return "otec" if male else "matka"
    base = "dědeček" if male else "babička"
    if g <= 5:
        return "pra" * (g - 2) + base
    return f"{'předek' if male else 'předkyně'} v {g}. generaci ({'pra' * (g - 2)}{base})"


def adresy_osob(P, SAME, R):
    """Adresy stránek osob: P (předci) → slug, RODINA → slug. Stejnojmenné odliší rok, jinak číslo / zkratka osoby."""
    slugs, rslug, used = {}, {}, set()
    for k in sorted(P):
        p = P[k]
        if placeholder(p) or k in SAME:
            continue
        yv = (p.get("y") or "").strip()
        ys = [] if yv.startswith(("?", "†")) else re.findall(r"\d{4}", yv)   # rok úmrtí do adresy nedávat
        s = slugify(p["n"] + (" " + ys[0] if ys else ""))
        if s in used or not s:
            s = f"{s}-{k}"
        used.add(s)
        slugs[k] = s
    for oid, o in R.items():   # u příbuzných bývá jen úmrtí (zemřelé dítě „† 1879“) – rok odliší stejnojmenné
        yv = (o.get("y") or "").strip()
        ys = [] if yv.startswith("?") else re.findall(r"\d{4}", yv)
        s = slugify(o["n"] + (" " + ys[0] if ys else ""))
        if s in used or not s:
            s = f"{s}-{slugify(oid)}"
        used.add(s)
        rslug[oid] = s
    return slugs, rslug


def placeholder(p):
    return chronologie.zastupna(p)


_CISLA_ZAPISU = re.compile(r"\(\d+\)|\b(?:čp|č|sn|str|fol|id|kn|sign|matriky?)\.?\s*\d+", re.I)


def roky_ve_faktech(fakta):
    """[první, poslední] rok zmíněný ve faktech osoby bez narození, sňatku a úmrtí, nebo None. Číslo osoby, domu ani snímku rok není."""
    roky = [int(r) for f in fakta for r in re.findall(r"(?<![\d/])1[3-9]\d\d(?!\d)", _CISLA_ZAPISU.sub(" ", str(f)))]
    return [min(roky), max(roky)] if roky else None


def timeline_data(P, SAME, slugs, people, line_of, skryti=None):
    """Časová osa: řádky v pořadí otec – dítě – matka, události jako intervaly v desetinných letech, varování."""
    dnes = datetime.date.today()

    def ev(d):
        if d is None:
            return None
        return {"from": None if d.od == chronologie.MIN else round(chronologie.rok(d.od), 3),
                "to": None if d.do == chronologie.MAX else round(chronologie.rok(d.do), 3), "text": d.text}
    # Soukromí: u žijících (viz skryj() v main) jen rok narození, bez data sňatku a bez varování o jejich datech
    if skryti is None:
        skryti = {k for k in slugs if k not in SAME and zijici(P[k].get("y"), P[k].get("note"), P[k].get("f", []))}
    warns = [v for v in chronologie.kontrola(P, SAME) if not ({v.k, *v.osoby} & skryti)
             and not (v.pravidlo.startswith("snatek") and SAME.get(v.k ^ 1, v.k ^ 1) in skryti)]   # datum sňatku žijícího ani přes druhého z páru
    s_varovanim = {v.k for v in warns}
    ud = {k: chronologie.udalosti(P, k, SAME) for k in slugs if k not in SAME}
    rows = []
    radky = chronologie.radky(P, SAME)
    na_pozici = dict(radky)   # předek na víc místech může mít na každém jiného druhého rodiče
    for pos, k in radky:
        if k not in ud:
            continue
        p, u = P[k], ud[k]
        b = ev(u["narozeni"])
        if k in skryti and b:   # jen rok – ani from/to nesmí prozradit den
            rok_b = int(b["from"]) if b["from"] is not None else None
            b.update({"from": rok_b, "to": rok_b, "text": str(rok_b) if rok_b is not None else ""})
        druhy = na_pozici.get(pos ^ 1) if pos > 1 else None
        snatek = chronologie.snatek_paru(P, k, druhy, SAME) if druhy else u["snatek"]
        manzel = {k, druhy, k ^ 1 if k > 1 else k} & skryti   # sňatek žijícího ani jeho druhého rodiče dítěte
        rows.append(dict(k=pos, slug=slugs[k], name=p["n"], line=line_of(pos), years=people[slugs[k]]["years"],
                         birth=b, marriage=None if manzel else ev(snatek), death=None if k in skryti else ev(u["umrti"]),
                         living=chronologie.zije(p, u, dnes),
                         uncertain=p.get("st") in ("prob", "mh") or any(d and d.approx for d in u.values()),
                         warn=k in s_varovanim))
        r = rows[-1]
        if k not in skryti and not (r["birth"] or r["marriage"] or r["death"]):
            r["seen"] = roky_ve_faktech(people[slugs[k]].get("facts") or [])
    roky = [x for r in rows for e in (r["birth"], r["marriage"], r["death"]) if e for x in (e["from"], e["to"]) if x is not None]
    return {"from": int(min(roky)) // 10 * 10 if roky else dnes.year - 100, "to": dnes.year, "rows": rows,
            "warnings": [dict(k=v.k, slug=slugs[v.k], rule=v.pravidlo, text=v.text, maybe=v.mozna,
                              people=[slugs[x] for x in v.osoby if x in slugs]) for v in warns]}


sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))   # -I nepřidává složku skriptu
from obraz import najdi_magick   # společný hledač ImageMagicku (tools/obraz.py)
from ged_export import ZIJICI as ZNACKA_ZIJICI, rok_z_faktu   # noqa: E402 – značka „Žijící…“ v poznámce, rok narození jen ve faktu
from pohled import nacti_pristupy, pohled, _slug as slug_pristupu   # noqa: E402 – přístupy k webu a pohled od jiné výchozí osoby (tools/pohled.py)


def magick_bin():
    return najdi_magick()


def size(path):
    w, h = subprocess.run([magick_bin(), path + "[0]", "-format", "%w %h", "info:"],
                          capture_output=True, text=True, check=True).stdout.split()
    return int(w), int(h)


def draw_boxes(src, dst, boxes, small):
    """Kopie výřezu v plném rozlišení s nakreslenými rámečky (pokud má stejný poměr stran jako webový výřez,
    na kterém se rámečky měřily). Vrací False, pak se kopíruje bez rámečků."""
    if not os.path.exists(small) or not magick_bin():
        return False
    (W, H), (w, h) = size(src), size(small)
    if abs(W / H - w / h) > 0.015 * (w / h):
        return False
    sw = max(4, round(W / 450))
    cmd = [magick_bin(), src, "-fill", "none", "-stroke", "#d7302a", "-strokewidth", str(sw)]
    for x0, y0, x1, y1 in boxes:
        cmd += ["-draw", f"rectangle {x0 * W:.0f},{y0 * H:.0f},{x1 * W:.0f},{y1 * H:.0f}"]
    subprocess.run(cmd + ["-resize", f"{ZDROJE_MAX}x{ZDROJE_MAX}>"] + JPEG_WEB + ["-quality", "82", dst], check=True)
    return True


NAHLED, NAHLED_MAX = ".nahled", 560   # malý obrázek do seznamu dokumentů: img/<klíč>.nahled.jpg, pro bránu přístupů samostatný klíč


def dokument_webu(d):
    """Dokument pro web. Jen vyjmenovaná pole: rc, zacerneno, soukrome, pristupy a autor (může žít) z dat ven nesmí."""
    out = dict(img=d["img"], caption=d.get("popis", ""), nahled=True)
    out.update({k: d[k] for k in ("druh", "datum", "nazev", "skupina", "strana") if d.get(k) not in (None, "")})
    if os.path.exists(os.path.join(ZDROJE, d["img"] + ".jpg")):
        out["plne"] = True
    return out


def obrazek_pro_web(src, dst, sub, zmensit):
    """Obrázek do webu: img (na stránce) nejvýš 1400 px, když je k němu plné rozlišení (`zmensit`), jinak jen překódovat;
    zdroje (proklik) nejvýš ZDROJE_MAX px. Bez ImageMagicku, nebo když by byl výsledek větší, kopie originálu."""
    m = magick_bin()
    if not m:
        shutil.copy2(src, dst)
        return
    zmenseni = ["-resize", f"{NAHLED_MAX}x{NAHLED_MAX}>"] if sub == "nahled" else ["-resize", f"{ZDROJE_MAX}x{ZDROJE_MAX}>"] if sub == "zdroje" else ["-resize", "1400x1400>"] if zmensit else []
    cmd = [m, src] + zmenseni + JPEG_WEB + ["-quality", "82" if sub == "zdroje" else "80", dst]
    if subprocess.run(cmd, capture_output=True).returncode or not os.path.exists(dst) \
            or os.path.getsize(dst) >= os.path.getsize(src):
        shutil.copy2(src, dst)


def zapis_seznam_obrazku(pid, klice):
    """Klíče obrázků, které přístup vidí (jen ty, co mají upravenou verzi v cache), do pracovni/.web_obrazky/pristupy/<id>.json."""
    mam = sorted({k for k in klice if os.path.exists(os.path.join(WEB_OBRAZKY, "img", k + ".jpg"))
                  or os.path.exists(os.path.join(WEB_OBRAZKY, "zdroje", k + ".jpg"))})
    for k in mam:
        if not KLIC_OBRAZKU.fullmatch(k):
            sys.exit(f"CHYBA: klíč obrázku „{k}“ obsahuje znaky, které se nesmí objevit v adrese (povolena jsou písmena, číslice, _ . -).")
    os.makedirs(SEZNAMY_OBRAZKU, exist_ok=True)
    with open(os.path.join(SEZNAMY_OBRAZKU, pid + ".json"), "w", encoding="utf-8", newline="\n") as f:
        json.dump(mam, f, ensure_ascii=False)


def seznamy_obrazku(pristupy, hlasit=True):
    """{id přístupu: [klíče]} ze seznamů, které zapsal export přístupu. Chybějící seznam = přístup žádné obrázky nedostane
    (brána pouští jen vyjmenované), proto na to upozorní."""
    out = {}
    for p in pristupy:
        cesta = os.path.join(SEZNAMY_OBRAZKU, p["id"] + ".json")
        if os.path.exists(cesta):
            out[p["id"]] = json.load(open(cesta, encoding="utf-8-sig"))
        else:
            out[p["id"]] = []
            if hlasit:
                print(f"POZOR: chybí seznam obrázků přístupu „{p['id']}“ – jeho verze webu zatím obrázky nedostane. "
                      "Sestav web celý: npm run build.")
    return out


def sdilene_obrazky(cil, pristupy):
    """dist/_o/{img,zdroje}/: obrázky všech přístupů jednou (ze sdílené cache), bez ohledu na počet přístupů."""
    seznamy = seznamy_obrazku(pristupy)
    klice = sorted({k for v in seznamy.values() for k in v})
    shutil.rmtree(cil, ignore_errors=True)
    n = 0
    for sub in ("img", "zdroje"):
        os.makedirs(os.path.join(cil, sub), exist_ok=True)
        for k in klice:
            zdroj = os.path.join(WEB_OBRAZKY, sub, k + ".jpg")
            if os.path.exists(zdroj):
                shutil.copy2(zdroj, os.path.join(cil, sub, k + ".jpg"))
                n += 1
    print(f"společné obrázky: {len(klice)} klíčů, {n} souborů v {cil} (jednou pro {len(pristupy)} přístupů)")


def write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)


def poznamky_files(otisky, klice=None):
    """Funkce Netlify /api/poznamky (netlify/functions/poznamky.mjs) s otisky přístupů, které smí poznámky číst a psát,
    a s otisky klíčů z osobních odkazů (`klice`, otisk klíče → přístup). Když je nemá žádný, funkce se smaže
    (na webu pak není ani tlačítko)."""
    klice = klice or {}
    out = os.path.join(WEB, "netlify", "functions", "poznamky.mjs")
    if not any(v["poznamky"] for v in list(otisky.values()) + list(klice.values())):
        if os.path.exists(out):
            os.remove(out)
        return
    tpl = os.path.join(WEB, "netlify", "poznamky.sablona.mjs")
    if not os.path.exists(tpl):
        sys.exit("CHYBA: web/ nemá šablonu poznámek. " + AKTUALIZUJTE)
    text = open(tpl, encoding="utf-8-sig").read()
    if klice and "{{KLICE}}" not in text:
        sys.exit("CHYBA: šablona poznámek ve web/ ještě neumí osobní odkazy. " + AKTUALIZUJTE)
    # stránky každé verze webu (scripts/build.mjs po sestavení přístupu): poznámky jiných větví jen k nim
    stranky = {}
    for f in glob.glob(os.path.join(WEB, "netlify", "stranky", "*.json")):
        try:
            stranky[os.path.splitext(os.path.basename(f))[0]] = json.load(open(f, encoding="utf-8"))
        except (OSError, ValueError):
            pass
    write(out, text.replace("{{PRISTUPY}}", json.dumps(otisky, indent=2)).replace("{{KLICE}}", json.dumps(klice, indent=2, sort_keys=True))
          .replace("{{STRANKY}}", json.dumps(stranky, sort_keys=True)))


AKTUALIZUJTE = prikaz("Aktualizujte projekt: python3 -I <skill>/tools/novy_projekt.py <složka projektu>")


def _odkazy_web(cfg):
    """Osobní odkazy přístupů z web.json (pristupy[].odkazy): [(záznam, id přístupu)], jen platné (bez „zruseno“)."""
    out = []
    for i, p in enumerate((cfg or {}).get("pristupy") or [], 1):
        if isinstance(p, dict):
            pid = slug_pristupu(p.get("nazev") or "") or f"pristup-{i}"   # stejné id jako tools/pohled.py
            out += [(o, pid) for o in p.get("odkazy") or [] if isinstance(o, dict) and "zruseno" not in o and o.get("otisk")]
    return out


def load_otisky(cfg=None):
    """Otisky klíčů osobních odkazů z web.json (pristupy[].odkazy) a starší data/pozvanky.json; klíče se nikam neukládají."""
    otisky = [o["otisk"] for o, _ in _odkazy_web(cfg)]
    for z in jload("pozvanky.json", []):
        if "zruseno" in z:   # zrušený odkaz: záznam zůstává jen kvůli id
            continue
        if not re.fullmatch(r"[0-9a-f]{64}", str(z.get("otisk", ""))):
            sys.exit(prikaz(f"CHYBA: v data/pozvanky.json má odkaz {z.get('id', '?')} neplatný otisk. "
                     f"Vytvořte mu nový: python3 -I tools/pozvanky.py nova {z.get('id', '<id>')}"))
        otisky.append(z["otisk"])
    return otisky


def load_klice(cfg=None):
    """Platné osobní odkazy: otisk klíče → {"id": "p1", "pristup": <id přístupu nebo None = celý web>}
    – z web.json (pristupy[].odkazy) i ze staršího data/pozvanky.json."""
    klice = {z["otisk"]: dict(id=z.get("id", "?"), pristup=z.get("pristup"))
             for z in jload("pozvanky.json", []) if "zruseno" not in z and z.get("otisk")}
    klice.update({o["otisk"]: dict(id=o.get("id", "?"), pristup=pid) for o, pid in _odkazy_web(cfg)})
    return klice


def ma_pozvanky(cfg=None):
    """Má projekt osobní odkazy zavedené (web.json nebo data/pozvanky.json s aspoň jedním záznamem, i zrušeným)?"""
    return bool(jload("pozvanky.json", [])) or any(isinstance(p, dict) and p.get("odkazy") for p in (cfg or {}).get("pristupy") or [])


def section(tpl, name, keep):
    """Část šablony mezi <!--name--> a <!--/name-->: buď nechá (bez značek), nebo vyřízne."""
    pattern = rf"<!--{name}-->\n?(.*?)<!--/{name}-->\n?"
    return re.sub(pattern, (lambda m: m.group(1)) if keep else "", tpl, flags=re.S)


def link_hint(contact):
    """Věta pro přihlašovací stránku, jak získat nový osobní odkaz. `jmeno` je ve 3. pádě („Petrovi“)."""
    who, email = html.escape(contact.get("jmeno") or ""), html.escape(contact.get("email") or "")
    if email:
        link = f'<a href="mailto:{email}">{email}</a>'
        return f"Napište {who} na {link}, pošle vám nový." if who else f"Napište na {link}, pošleme vám nový."
    return f"Řekněte si o nový {who}." if who else "Řekněte si o nový tomu, kdo vám o webu řekl."


def login_files(cfg, otisky, odkazy=None, pristupy=None, klice=None, hotovy_pristup=False):
    """Přihlašovací brána: rodinná otázka, osobní odkazy (tools/pozvanky.py), nebo obojí. Na serveru je jen otisk
    odpovědi (SHA-256, stejný spočítá přihlašovací stránka a uloží do cookie) a otisky klíčů z odkazů – samotná
    odpověď ani klíče se nikam neukládají. nginx (Docker/CapRover) otisk klíče spočítat neumí, pustí jen otázku.
    `odkazy` = projekt má osobní odkazy zavedené (i když jsou všechny zrušené: pak brána nepustí nikoho, ne každého).
    S přístupy (web.json → pristupy, fork) brána podle otisku odpovědi nebo klíče pošle jen verzi webu pro ten přístup
    (dist/_p/<id>/); osobní odkaz patří k přístupu z pozvanky.json („pristup“, bez něj „vse“ = celý web).
    `klice` = load_klice() (u kterého odkazu jaký přístup). Vrací True, když je brána zapnutá."""
    odkazy = bool(otisky) if odkazy is None else bool(odkazy or otisky)
    klice = klice if klice is not None else {o: dict(id="?", pristup=None) for o in otisky}
    login = cfg.get("prihlaseni") or {}
    answer = norm_answer(str(login.get("odpoved", "")))   # i číslo („1923“ bez uvozovek)
    tpl = open(os.path.join(WEB, "prihlaseni.sablona.html"), encoding="utf-8-sig").read()
    if "rodokmen:" not in tpl:   # stará šablona (do 0.4.0) ukládá do cookie odpověď – s novou bránou by se nikdo nepřihlásil
        sys.exit("CHYBA: web/ má starou šablonu přihlášení. " + AKTUALIZUJTE)
    gate_tpl = open(os.path.join(WEB, "netlify", "brana.sablona.js"), encoding="utf-8-sig").read()
    if odkazy and ("<!--odkazy-->" not in tpl or "{{OTISKY}}" not in gate_tpl):
        sys.exit("CHYBA: šablona přihlášení ve web/ ještě neumí osobní odkazy (data/pozvanky.json). " + AKTUALIZUJTE)
    contact = cfg.get("kontakt") or {}
    hint = ""
    if contact.get("email"):
        hint = (f'Neznáte odpověď? Napište {html.escape(contact.get("jmeno") or "")} na '
                f'<a href="mailto:{html.escape(contact["email"])}">{html.escape(contact["email"])}</a>.')
    # otázka, jen když na ni má kdo odpovědět (správce nebo přístup s odpovědí); bez otázky i odkazů stránka jako dřív
    question = bool(answer) or any(norm_answer(p.get("odpoved", "") or "") for p in pristupy or []) or not odkazy
    tpl = section(section(section(tpl, "odkaz", bool(otisky)), "otazka", question), "odkazy", not question)
    page = (tpl.replace("{{NAZEV}}", html.escape(cfg.get("nazev", "Rodokmen")))
               .replace("{{UVOD}}", html.escape(login.get("uvod", "Tenhle web je jen pro rodinu a příbuzné.")))
               .replace("{{OTAZKA}}", html.escape(login.get("otazka", "Odpověď na rodinnou otázku")))
               .replace("{{NAPOVEDA}}", hint)
               .replace("{{KDO}}", html.escape(contact.get("kdo") or "správce rodokmenu"))
               .replace("{{NAPOVEDA_ODKAZ}}", link_hint(contact)))
    write(os.path.join(WEB, "public", "prihlaseni.html"), page)

    edge = os.path.join(WEB, "netlify", "edge-functions", "brana.js")
    if pristupy:
        sablony = [os.path.join(WEB, "netlify", "brana.pristupy.sablona.js"), os.path.join(WEB, "nginx.pristupy.sablona.conf")]
        if not all(os.path.exists(x) for x in sablony):
            sys.exit("CHYBA: web/ nemá šablony brány pro přístupy. " + AKTUALIZUJTE)
        brana_p = open(sablony[0], encoding="utf-8-sig").read()
        if odkazy and "{{KLICE}}" not in brana_p:
            sys.exit("CHYBA: brána pro přístupy ve web/ ještě neumí osobní odkazy (data/pozvanky.json). " + AKTUALIZUJTE)
        odpovedi = {hashlib.sha256(("rodokmen:" + norm_answer(p["odpoved"])).encode()).hexdigest(): p["id"]
                    for p in pristupy if norm_answer(p.get("odpoved", "") or "")}   # přístup jen s odkazy nemá odpověď
        ids = {p["id"]: p for p in pristupy}
        klice_p = {}
        for o in otisky:
            k = klice.get(o) or dict(id="?", pristup=None)
            pid = k["pristup"] or "vse"
            if pid not in ids:
                sys.exit(prikaz(f"CHYBA: osobní odkaz {k['id']} patří k přístupu „{pid}“, který ve web.json → pristupy není "
                         f"(jsou: {', '.join(ids)}). Změňte ho: python3 -I tools/pozvanky.py pristup {k['id']} <přístup>"))
            klice_p[o] = pid
        poznamky_files({h: dict(id=i, poznamky=ids[i]["poznamky"]) for h, i in odpovedi.items()},
                       {o: dict(id=i, poznamky=ids[i]["poznamky"]) for o, i in klice_p.items()})
        nginx_p = open(sablony[1], encoding="utf-8-sig").read()
        if "{{OBRAZKY}}" not in brana_p or "{{OBRAZKY}}" not in nginx_p:
            sys.exit("CHYBA: brána ve web/ ještě neumí společné obrázky přístupů (dist/_o/). " + AKTUALIZUJTE)
        seznamy = seznamy_obrazku(pristupy, hlasit=not hotovy_pristup)
        sdilene_klice = sorted({k for v in seznamy.values() for k in v})
        poradi = {k: i for i, k in enumerate(sdilene_klice)}
        obrazky = {"klice": sdilene_klice, "pristupy": {i: [poradi[k] for k in v] for i, v in seznamy.items()}}
        write(edge, brana_p.replace("{{PRISTUPY}}", json.dumps(odpovedi, indent=2))
                           .replace("{{KLICE}}", json.dumps(klice_p, indent=2, sort_keys=True))
                           .replace("{{OBRAZKY}}", json.dumps(obrazky, ensure_ascii=False, separators=(",", ":"))))
        mapa = "\n".join(f'  "{h}" "{i}";' for h, i in odpovedi.items())
        mapa_obr = "\n".join(f'  "{i}:/{druh}/{k}.jpg" 1;' for i, v in seznamy.items() for k in v for druh in ("img", "zdroje"))
        write(os.path.join(WEB, "nginx.conf"), nginx_p.replace("{{PRISTUPY}}", mapa).replace("{{OBRAZKY}}", mapa_obr))
        if odkazy:
            print("POZOR: nginx.conf (Docker/CapRover) osobní odkazy neumí – pustí jen přes odpovědi přístupů. "
                  "Osobní odkazy fungují na Netlify (npm run nasadit).")
        cloudflare_files(cfg, "", False, "přístupy")
        apache_files("", False, "přístupy")
        return True
    for k in klice.values():
        if k["pristup"] not in (None, "vse"):
            print(f"POZOR: osobní odkaz {k['id']} patří k přístupu „{k['pristup']}“, ale web.json přístupy nemá – pustí na celý web.")
    gated = bool(answer or odkazy) and login.get("otevreny") is not True   # jen JSON true otevře web, ne "true", 1 ani "ano"
    digest = hashlib.sha256(("rodokmen:" + answer).encode()).hexdigest() if answer else ""
    if gated:
        write(edge, gate_tpl.replace("{{HASH}}", digest).replace("{{OTISKY}}", json.dumps(sorted(otisky))))
        poz = dict(id="vse", poznamky=bool(cfg.get("poznamky")))
        poznamky_files({digest: poz} if digest else {}, {o: poz for o in otisky})
        nginx_map = f'  "{digest}" 1;' if digest else ""   # default 0 (nepustit) je v šabloně
        if odkazy and not otisky and not digest:
            print("POZOR: všechny osobní odkazy jsou zrušené a otázka není nastavená – na web se nedostane nikdo.")
        if odkazy:
            print("POZOR: nginx.conf (Docker/CapRover) osobní odkazy neumí – "
                  + ("pustí jen přes rodinnou otázku." if digest else "nepustí nikoho.")
                  + " Osobní odkazy fungují na Netlify (npm run nasadit).")
    else:   # bez přihlášení – web je otevřený
        poznamky_files({})   # poznámky jen pro přihlášené
        nginx_map = "  default 1;"
        if os.path.exists(edge):
            os.remove(edge)
    nginx_tpl = open(os.path.join(WEB, "nginx.sablona.conf"), encoding="utf-8-sig").read()
    pred, _, za = nginx_tpl.replace("{{ODPOVED}}", nginx_map).partition("map $cookie_rodokmen")
    mapa, _, zbytek = za.partition("}")   # jen mapa $cookie_rodokmen, jiné mapy v šabloně zůstanou, jak jsou
    if not gated:   # default 0 ze šablony nahradí default 1
        mapa = re.sub(r"^[ \t]*default[ \t]+0;[ \t]*(#.*)?\n", "", mapa, flags=re.M)
    nginx = pred + "map $cookie_rodokmen" + mapa + "}" + zbytek
    if not za or re.findall(r"^[ \t]*default[ \t]+(\S+);", mapa, flags=re.M) != ["0" if gated else "1"]:
        sys.exit("CHYBA: web/nginx.sablona.conf má v mapě $cookie_rodokmen jiný default než jediné „default 0;“. "
                 + AKTUALIZUJTE)
    write(os.path.join(WEB, "nginx.conf"), nginx)
    apache_files(digest, not gated, "osobní odkazy" if odkazy else "")
    cloudflare_files(cfg, digest, not gated, "osobní odkazy" if odkazy else "")
    return gated


def deploy_error(cfg, otisky, odkazy=False):
    """Text chyby, když by nasazený web byl otevřený komukoli bez výslovného prihlaseni.otevreny: true; jinak None."""
    login = cfg.get("prihlaseni") or {}
    if norm_answer(login.get("odpoved", "")) or otisky or odkazy or login.get("otevreny") is True:
        return None
    return (prikaz("CHYBA: v data/web.json není odpověď na přihlašovací otázku a v data/pozvanky.json žádný osobní odkaz – "
            "web by byl otevřený komukoli.\n"
            "Nastavte prihlaseni.odpoved, nebo přidejte odkaz: python3 -I tools/pozvanky.py pridej \"Jméno\". "
            "Otevřený web jen výslovně (když to opravdu chcete) přes prihlaseni.otevreny: true."))


def apache_files(digest, otevreny, duvod_ne=""):
    """Brána pro běžný hosting s Apache (web/apache.htaccess pro `npm run pripravit-apache`). Stejně jako Cloudflare umí
    jen jednu rodinnou otázku: s přístupy nebo osobními odkazy (`duvod_ne`) se soubor nevyrobí (a starý se smaže),
    aby nahraný web nebyl otevřený ani s jinou bránou, než jakou projekt má."""
    tpl = os.path.join(WEB, "apache.sablona.htaccess")
    cil = os.path.join(WEB, "apache.htaccess")
    if duvod_ne or not (otevreny or digest):
        if os.path.exists(cil):
            os.remove(cil)
        return
    if not os.path.exists(tpl):   # projekt ze starší šablony ho nemá – vznikne po aktualizaci projektu
        return
    brana = ("# otevřený web (prihlaseni.otevreny) – bez brány" if otevreny else
             "# bez cookie s otiskem odpovědi → 401 a přihlašovací stránka\n"
             f"RewriteCond %{{HTTP_COOKIE}} !(?:^|;\\s*)rodokmen={digest}(?:;|$)\n"
             "RewriteRule ^ - [R=401,L]")
    write(cil, open(tpl, encoding="utf-8-sig").read().replace("{{BRANA}}", brana))


def cloudflare_files(cfg, digest, otevreny, duvod_ne=""):
    """Brána pro Cloudflare (web/cloudflare/worker.js) a web/wrangler.jsonc pro `npm run nasadit-cloudflare`.
    `otevreny` = web bez přihlášení. Brána pro Cloudflare umí jen jednu rodinnou otázku: s přístupy nebo osobními odkazy
    (`duvod_ne`) se nevyrobí a nasazení na Cloudflare skončí chybou – jinak by pustila jen jednu odpověď, nebo (bez otázky)
    dokonce web otevřela. Přístupy, odkazy a poznámky jsou zatím jen na Netlify."""
    tpl = os.path.join(WEB, "cloudflare", "worker.sablona.js")
    if duvod_ne:
        for f in (os.path.join(WEB, "cloudflare", "worker.js"), os.path.join(WEB, "wrangler.jsonc")):
            if os.path.exists(f):
                os.remove(f)
        if cfg.get("cloudflare"):
            print(f"POZOR: Cloudflare (npm run nasadit-cloudflare) zatím neumí {duvod_ne} – nasazuj na Netlify (npm run nasadit).")
        return
    if not os.path.exists(tpl):
        return
    # Adresa https://<web>.<nazev>.workers.dev: cloudflare.nazev = subdoména účtu (jedna na účet, zakládá ji
    # nasadit_cloudflare.mjs), cloudflare.web = název webu na účtu (výchozí „rodokmen“; druhý projekt na stejném
    # účtu musí mít jiný, jinak by první web přepsal).
    cf = cfg.get("cloudflare") or {}
    for pole, priklad in (("nazev", "novakovi"), ("web", "rodokmen-dvorakovi")):
        hodnota = (cf.get(pole) or "").strip()
        if hodnota and not re.fullmatch(r"[a-z0-9](?:[a-z0-9-]{0,48}[a-z0-9])?", hodnota):
            sys.exit(f"CHYBA: cloudflare.{pole} v data/web.json „{hodnota}“ nejde použít – jen malá písmena bez diakritiky, "
                     f"číslice a pomlčky (nejvýš 50 znaků), např. „{priklad}“.")
    web_nazev = (cf.get("web") or "").strip() or "rodokmen"
    worker = (open(tpl, encoding="utf-8-sig").read().replace("{{HASH}}", digest)
              .replace("{{OTEVRENY}}", "true" if otevreny else "false"))
    write(os.path.join(WEB, "cloudflare", "worker.js"), worker)
    wrangler = {
        "name": web_nazev,
        "main": "cloudflare/worker.js",
        "compatibility_date": "2026-10-01",
        "workers_dev": True,      # adresa https://<web>.<subdoména>.workers.dev
        "preview_urls": False,    # bez zvláštních adres pro jednotlivé verze
        "assets": {"directory": "./dist", "binding": "ASSETS", "run_worker_first": True,
                   "not_found_handling": "404-page"},
    }
    write(os.path.join(WEB, "wrangler.jsonc"),
          "// Vyrábí tools/export_web.py – ručně neupravovat. Nasazení: npm run nasadit-cloudflare.\n"
          + json.dumps(wrangler, ensure_ascii=False, indent=2) + "\n")


def dopln_uvod(uvod, ns):
    """Značky v nadpisu a odstavcích úvodu: {pocet_rodu}, {rody} (názvy) a {koren} (jméno výchozí osoby) podle toho,
    co přístup vidí – společný úvod pak nelže u přístupu, který má jiné rody."""
    nazvy = [str(v[0]) for _, v in sorted(ns.get("LINES", {}).items())]
    znacky = {"{pocet_rodu}": str(len(nazvy)), "{rody}": ", ".join(nazvy), "{koren}": ns["P"][1].get("n", "")}

    def dopln(t):
        for z, v in znacky.items():
            t = t.replace(z, v)
        return t
    novy = dict(uvod)
    if novy.get("nadpis"):
        novy["nadpis"] = dopln(novy["nadpis"])
    if novy.get("odstavce"):
        novy["odstavce"] = [dopln(t) for t in novy["odstavce"]]
    return novy


def main():
    ns = ns_spravce = load_people()
    if 1 not in ns["P"]:
        sys.exit("V data/osoby.py chybí výchozí osoba (číslo 1).")
    cfg = cfg_puvodni = jload("web.json", {})
    # Přístupy (web.json → pristupy, tools/pohled.py): --seznam-pristupu vypíše jejich id pro scripts/build.mjs,
    # --pristup <id> exportuje web jen pro ten přístup – od jeho výchozí osoby, jen jeho větve.
    pristupy = nacti_pristupy(cfg)
    if "--seznam-pristupu" in sys.argv:
        print(json.dumps([p["id"] for p in pristupy or []]))
        return
    if "--obrazky-do" in sys.argv:   # po sestavení všech přístupů (scripts/build.mjs): společné obrázky do dist/_o/
        if not pristupy:
            sys.exit("CHYBA: --obrazky-do má smysl jen u webu s přístupy.")
        sdilene_obrazky(os.path.abspath((sys.argv[sys.argv.index("--obrazky-do") + 1:] or [""])[0]), pristupy)
        return
    pristup, prevod = None, None
    if "--pristup" in sys.argv:
        pid = (sys.argv[sys.argv.index("--pristup") + 1:] or [""])[0]
        pristup = next((p for p in pristupy or [] if p["id"] == pid), None)
        if not pristup:
            sys.exit(f"CHYBA: přístup „{pid}“ není ve web.json → pristupy (jsou: {', '.join(p['id'] for p in pristupy or []) or 'žádné'}).")
    texty = not pristup or pristup["texty"]   # příběh, zajímavosti, „Co hledáme“ (píšou o celé rodině)
    vidi_denik = not pristup or pristup["prava"]["denik"]   # deník jmenuje osoby ze všech větví: vlastní právo
    puvodni_same = ns["SAME"]
    R_spravce = ns["RODINA"]   # původní RODINA (před pohledem přístupu): rody dokumentů mimo přímé předky
    lines_spravce = dict(ns["LINES"])   # rody v rodokmenu správce: na ně (zakladatelé, adresy /rod/…) odkazují texty
    cisla = set(ns["P"]) | set(ns["SAME"])   # čísla osob v textech webu nepatří (data pro bádání je mají dál)
    ns = dict(ns, P={k: bez_cisel_osob(o, cisla) for k, o in ns["P"].items()},
              RODINA={oid: bez_cisel_osob(o, cisla) for oid, o in ns["RODINA"].items()})
    if pristup and pristup["koren"]:
        ns, prevod = pohled(ns, pristup["koren"], texty, pristup.get("rody"))
        cfg = dict(cfg, nazev=pristup.get("nazev_webu", cfg.get("nazev")))
        # úvod = společný (web.json uvod, jen s právem texty) a za ním vlastní text přístupu (pristupy[].uvod)
        spolecny = dict(cfg.get("uvod") or {}) if texty else {}
        vlastni = dict(pristup.get("uvod") or {})
        uvod = dict(spolecny, **{k: v for k, v in vlastni.items() if k != "odstavce"})
        uvod["odstavce"] = list(spolecny.get("odstavce") or []) + list(vlastni.get("odstavce") or [])
        if uvod.get("nadpis") or uvod["odstavce"]:
            cfg["uvod"] = uvod
        else:
            cfg.pop("uvod", None)
    if cfg.get("uvod"):
        cfg = dict(cfg, uvod=dopln_uvod(cfg["uvod"], ns))
    # Soukromí osob (zadání kap. 4, 7): o žijících jen jméno a rok narození. Plné údaje jen tomu, kdo má právo soukrome
    # (správce ho má), u osoby z vlastní větve přístupu (správce: všichni) a se zapsaným souhlasem (pole souhlas).
    # Ručně: soukrome=True u osoby (i zemřelé – jen jméno a roky) a údaj „(soukromé) …“ – obojí jen pro toho, kdo smí
    # soukromé údaje dané osoby (právo soukrome + vlastní větev).
    # Správce = přístup vse ve webu s přístupy (jeho odpověď zná jen správce): vidí vše, i žijící bez souhlasu.
    # Web bez přístupů čte celá rodina pod jednou odpovědí – tam platí souhlas jako u ostatních.
    spravce = bool(pristup) and pristup["id"] == "vse"
    pravo_soukrome = pristup["prava"]["soukrome"] if pristup else True
    vlastni_set = ns.get("_vlastni")

    def smi_soukrome(ref):
        return pravo_soukrome and (vlastni_set is None or ref in vlastni_set)

    kanon = lambda k: ns["SAME"].get(k, k) if isinstance(k, int) else k   # noqa: E731
    ns = dict(ns, P={k: ocisti_osobu(o, smi_soukrome(kanon(k))) for k, o in ns["P"].items()},
              RODINA={oid: ocisti_osobu(o, smi_soukrome(oid)) for oid, o in ns["RODINA"].items()})
    skryti_p = {k for k, o in ns["P"].items() if k not in ns["SAME"] and skryt_osobu(o, smi_soukrome(k), spravce)}
    skryti_p |= {kanon(a) for a, o in ns["P"].items() if a in ns["SAME"] and o.get("soukrome") and not smi_soukrome(kanon(a))
                 and not spravce}
    skryti_r = {oid for oid, o in ns["RODINA"].items() if skryt_osobu(o, smi_soukrome(oid), spravce)}
    # doklady: osoba skrytá, nebo viditelná žijící bez souhlasu s doklady → doklad s ní se neukáže (soukromý)
    bez_dokladu = skryti_p | skryti_r | {
        r for r, o in list(ns["P"].items()) + list(ns["RODINA"].items())
        if r not in ns["SAME"] and zijici(o.get("y"), o.get("note"), o.get("f", [])) and not souhlas_doklady(o)
        and not spravce}

    skryte_side = set()   # zápisy bočních příbuzných, kteří se neukážou

    def side_zaznam(s):   # boční příbuzný (SIDE): u skryté osoby nic, žijící jen jménem, „(soukromé) …“ podle osoby
        if kanon(s.get("k")) in skryti_p:
            skryte_side.update(s.get("r", []))
            return None
        t = s.get("t", "")
        if soukromy_udaj(t):
            t = bez_znacky(t) if smi_soukrome(kanon(s.get("k"))) else ""
        if zijici(s.get("y"), t) and not spravce:
            skryte_side.update(s.get("r", []))
            return dict(s, t="", r=[])
        return dict(s, t=t)
    ns["SIDE"] = [x for x in map(side_zaznam, ns["SIDE"]) if x is not None]
    skryte_zapisy = {r for k, o in ns["P"].items() if kanon(k) in skryti_p for r in o.get("r", [])} | \
        {r for oid in skryti_r for r in ns["RODINA"][oid].get("r", [])} | skryte_side
    pozn_skryti = lambda o: ZIJICI_POZN if zijici(o.get("y"), o.get("note"), o.get("f", [])) else SOUKROME_POZN
    P, LINES, SIDE, ISSUES = ns["P"], ns["LINES"], ns["SIDE"], ns["ISSUES"]
    SAME = ns["SAME"]                       # alias Kekulé → kanonické Kekulé (předek v rodokmenu vícekrát)
    # web.json "puvodni_jmena": true → jméno osoby v původních tvarech ze zápisů (pole zap v osoby.py, „Nowakin / Nováková“);
    # jinak dnešní podoba n. Adresa stránky (slug) je vždy podle n.
    puvodni = lambda p: " / ".join(p["zap"]) if cfg.get("puvodni_jmena") and p.get("zap") else p["n"]
    otisky, odkazy = load_otisky(cfg_puvodni), ma_pozvanky(cfg_puvodni)
    if "--nasazeni" in sys.argv and not pristupy and deploy_error(cfg, otisky, odkazy):
        sys.exit(deploy_error(cfg, otisky, odkazy))
    docs_cfg = jload("dokumenty.json", [])
    # Doklady (zadání kap. 7): s rodným číslem až po úmrtním listu nebo začernění (pro všechny, i správce); ve verzi
    # přístupu jen přidělené (pristupy) nebo s osobami, které přístup vidí celé; soukrome jen tomu, kdo smí.
    najdi = lambda r: ns_spravce["P"].get(r) if isinstance(r, int) else ns_spravce["RODINA"].get(r)   # noqa: E731
    bez_rc = [d["img"] for d in docs_cfg if not rc_zverejnit(d, docs_cfg, najdi, puvodni_same)]
    if bez_rc:
        print(f"doklady s rodným číslem žijícího (bez úmrtního listu / začernění) se nezveřejní: {', '.join(bez_rc)}")
    docs_cfg = [d for d in docs_cfg if d["img"] not in bez_rc]
    if pristup and pristup["koren"]:
        docs_cfg = [d for d in docs_cfg if dokument_pro_pristup(d, pristup["id"], lambda r: r in prevod, puvodni_same)]

        def soukroma_mimo(d):   # přidělený doklad s osobou mimo přístup, která je žijící bez souhlasu nebo soukromá
            for r in d.get("osoby", []):
                r = puvodni_same.get(r, r) if isinstance(r, int) else r
                o = najdi(r)
                if r not in prevod and o and (o.get("soukrome") or (zijici(o.get("y"), o.get("note"), o.get("f", []))
                                                                    and not souhlas_doklady(o))):
                    return True
            return False
        mimo = [d["img"] for d in docs_cfg if "pristupy" in d and soukroma_mimo(d)]
        if mimo:
            print(f"POZOR: přístup {pristup['id']}: přidělené doklady {', '.join(mimo)} mají osobu z jiné větve, která je žijící "
                  "bez souhlasu s doklady nebo soukromá – nezveřejní se")
        docs_cfg = [d for d in docs_cfg if d["img"] not in mimo]
    docs_cfg = [d for d in docs_cfg if not d.get("soukrome") or all(
        smi_soukrome(prevod.get(puvodni_same.get(o, o) if isinstance(o, int) else o) if prevod is not None else o)
        for o in d.get("osoby", []))]
    recs = {r["key"]: r for r in record_rows()}
    vsechny_zapisy = recs   # i nezveřejněné: doložený údaj nesmí vypadat, že jeho zápis zbývá dohledat
    if prevod is not None:   # jen zápisy a dokumenty viditelných osob
        recs = {k: v for k, v in recs.items() if k in ns["_zapisy"]}
        docs_cfg = [dict(d, rodiny=[lines_spravce[k][0] for k in sorted(set().union(set(), *(rody_osoby(puvodni_same.get(x, x) if isinstance(x, int) else x, R_spravce)
                                                                                                for x in d.get("osoby", [])))) if k in lines_spravce],
                         osoby=[prevod[o] for o in (puvodni_same.get(x, x) if isinstance(x, int) else x
                                                       for x in d.get("osoby", [])) if o in prevod]) for d in docs_cfg]
        docs_cfg = [d for d in docs_cfg if d["osoby"]]
    recs = {k: v for k, v in recs.items() if k not in skryte_zapisy}   # zápisy skrytých osob (i sdílený sňatek) ne
    docs_cfg = [d for d in docs_cfg if not any(kanon(o) in bez_dokladu for o in d.get("osoby", []))]

    slugs, rslug_vse = adresy_osob(P, SAME, ns["RODINA"])
    if prevod is not None:   # adresa osoby stejná ve všech verzích webu (odkazy v textech): podle rodokmenu správce
        s_p, s_r = adresy_osob(ns_spravce["P"], ns_spravce["SAME"], ns_spravce["RODINA"])
        puv, zpet = {**s_p, **s_r}, {v: k for k, v in prevod.items()}
        slugs = {k: puv.get(zpet.get(k), s_) for k, s_ in slugs.items()}
        rslug_vse = {o: puv.get(zpet.get(o), s_) for o, s_ in rslug_vse.items()}
    used = set(slugs.values()) | set(rslug_vse.values())
    for a, c in list(SAME.items()):
        if c not in slugs:   # hlavní osoba je zástupná (bez jména) nebo chybí – alias nemá kam ukazovat
            print(f"POZOR: SAME {a} -> {c} – osoba {c} je zástupná nebo chybí, alias vynechávám (oprav data/osoby.py)")
            del SAME[a]
            continue
        slugs[a] = slugs[c]
    aliases_of = {}
    for a, c in SAME.items():
        aliases_of.setdefault(c, []).append(a)

    def line_of(k):
        """Rod (8–15) = zakladatel v 3. generaci. Rod začíná u prarodiče po mužské linii (děd k = 4, 6 patří do rodu svého
        otce, 8 resp. 12), u prarodičů ženského pohlaví (5, 7) rod začíná až u jejich rodičů (10, 11, 14, 15)."""
        g = gen(k)
        if g == 2 and k % 2 == 0:
            return 2 * k
        return k >> (g - 3) if g >= 3 else None

    def chrono_facts(facts):
        """Údaje o osobě chronologicky: narození/křest první, úmrtí/pohřeb poslední,
        ostatní podle prvního data v textu; údaj bez data zůstane za údajem, za kterým byl."""
        def date_key(t):
            m = re.search(r"(?:(\d{1,2})\.\s*(?:(\d{1,2})\.|([IVX]{1,4})\.?)\s*)?\b(1[4-9]\d\d|20\d\d)\b", t)   # první datum, i jen rok
            if not m:
                return None
            rom = ["I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X", "XI", "XII"]
            return (int(m[4]), int(m[2] or 0) or (rom.index(m[3]) + 1 if m[3] in rom else 0), int(m[1] or 0))

        def cat(t):
            s = t.lstrip()
            if s.startswith(("*", "~")):
                return 0
            if s.startswith("†") or s.lower().startswith(("pohřben", "zemřel")):
                return 2
            return 1

        keyed, prev = [], (0, 0, 0)
        for i, t in enumerate(facts):
            dk = date_key(t)
            if dk is None:
                dk = prev
            else:
                prev = dk
            keyed.append(((cat(t), dk if cat(t) == 1 else (0, 0, 0), i), t))
        return [t for _, t in sorted(keyed, key=lambda x: x[0])]

    people = {}
    for k, p in sorted(P.items()):
        if k not in slugs or k in SAME:
            continue
        path, c = [], k
        while c >= 1:
            path.append(slugs.get(c))
            c //= 2
        people[slugs[k]] = dict(
            k=k, slug=slugs[k], name=puvodni(p), modern=p["n"], zap=p.get("zap", []), y=p.get("y", ""), years=years(p.get("y")), dates=full_dates(p), st=p.get("st", "unk"),
            status=STATUS.get(p.get("st"), ""), gen=gen(k), sex="M" if k == 1 and p.get("sex", "M") == "M" or k > 1 and k % 2 == 0 else "F",
            rel=relation(k), line=line_of(k), facts=chrono_facts(p.get("f", [])), note=p.get("note", ""), vyz=p.get("vyz", ""), records=[r for r in p.get("r", []) if r in recs], recRoles=dict(p.get("_role") or {}),
            father=slugs.get(2 * k), mother=slugs.get(2 * k + 1),
            fatherUnknown=(2 * k in P and placeholder(P[2 * k])), motherUnknown=(2 * k + 1 in P and placeholder(P[2 * k + 1])),
            child=slugs.get(k // 2) if k > 1 else None, spouse=slugs.get(k ^ 1) if k > 1 else None,
            family=None, ownFamily=None, path=path,
            side=[dict(name=s["n"], text=s.get("t", ""), records=[r for r in s.get("r", []) if r in recs], rel=s.get("v") or "příbuzný",
                       years=years(s.get("y")), kind=SIDE_KIND.get((s.get("v") or "").lower(), "other")) for s in SIDE if s["k"] == k],
            sibStatus=SIB_STATUS.get(p.get("sour"), "none"),
            docs=[dokument_webu(d) for d in docs_cfg if k in d.get("osoby", [])],
            children=[slugs[c] for c in [k // 2] + [a // 2 for a in aliases_of.get(k, [])] if k > 1 and c in slugs],
            also=[dict(k=a, rel=relation(a), line=line_of(a), child=slugs.get(a // 2)) for a in aliases_of.get(k, [])],
        )
        if aliases_of.get(k):
            for a in aliases_of[k]:
                people[slugs[k]]["records"] = list(dict.fromkeys(people[slugs[k]]["records"] + [r for r in P.get(a, {}).get("r", []) if r in recs]))
            people[slugs[k]]["facts"] = [f for f in people[slugs[k]]["facts"] if not f.startswith("TÁŽ OSOBA")]

    # Soukromí: žijící (a narození v posledních 100 letech bez známého úmrtí) jen jménem, rokem narození a vazbami –
    # bez míst, dat, poznámek a zápisů. Na mapu, do Domů ani do Statistik se tak nedostanou (počítají se z faktů).
    def skryj(p, pozn=ZIJICI_POZN):
        p["facts"], p["records"], p["note"], p["docs"], p["side"] = [], [], pozn, [], []
        p["vyz"], p["skryto"], p["dates"] = "", True, ""   # celá data žijících se nikdy nedostanou na web
    skryto = 0
    for k, p in P.items():
        if k in slugs and k in skryti_p:
            skryj(people[slugs[k]], pozn_skryti(p))
            skryto += 1

    def fakta(k):   # fakta a zápisy osoby už po skrytí žijících (pro stránky rodin)
        return people[slugs[k]] if k in slugs and slugs[k] in people else {"facts": [], "records": []}

    # RODINA: osoby mimo přímou linii. Odkazy: "k12" = přímý předek, "o:zkratka" = osoba z RODINA,
    # "?12" = neznámý předek na místě 12 (sourozenci se tak poznají i bez známých rodičů).
    R = ns["RODINA"]
    rslug = rslug_vse   # klíč z RODINA → adresa stránky osoby (adresy_osob)

    def ref(v):
        if isinstance(v, int):
            v = SAME.get(v, v)
            return f"k{v}" if v in slugs else f"?{v}"
        return f"o:{v}" if isinstance(v, str) and v in R else None

    others = []
    for oid, o in R.items():
        others.append(dict(id=f"o:{oid}", name=o["n"], y=o.get("y", ""), years=years(o.get("y")), sex=o.get("sex", ""),
                           st=o.get("st", ""), status=STATUS.get(o.get("st"), ""), father=ref(o.get("otec")),
                           mother=ref(o.get("matka")), partners=[x for x in map(ref, o.get("partner", [])) if x],
                           facts=chrono_facts(o.get("f", [])), note=o.get("note", ""), records=[r for r in o.get("r", []) if r in recs], recRoles=dict(o.get("_role") or {})))
        if oid in skryti_r:
            others[-1].update(facts=[], records=[], note=pozn_skryti(o))
            skryto += 1
    # na stránce osoby a rodiny je ukázat jako příbuzné (dřív byli jen v SIDE)
    for pp in people.values():
        me, k = f"k{pp['k']}", pp["k"]
        birth = (ref(2 * k), ref(2 * k + 1))
        for o in others:
            if (o["father"], o["mother"]) == birth:
                rel = "bratr" if o["sex"] == "M" else "sestra"
            elif o["father"] == me or o["mother"] == me:
                rel = "syn" if o["sex"] == "M" else "dcera"
            elif me in o["partners"] or any(me in (c["father"], c["mother"]) and o["id"] in (c["father"], c["mother"]) for c in others):
                rel = "manžel" if o["sex"] == "M" else "manželka"
            elif birth[0] in (o["father"], o["mother"]) and not birth[0].startswith("?") or                     birth[1] in (o["father"], o["mother"]) and not birth[1].startswith("?"):
                rel = "nevlastní bratr" if o["sex"] == "M" else "nevlastní sestra"
            else:
                continue
            pp["side"].append(dict(name=o["name"], text=o["note"] or "; ".join(o["facts"]), records=o["records"], rel=rel,
                                   years=o["years"], kind=SIDE_KIND.get(rel, "other"), id=o["id"], slug=rslug[o["id"][2:]]))
            if not o.get("rel"):
                o["rel"] = f"{rel} osoby jménem {pp['name']}"

    # RODINA dostane vlastní stránky (k=0, extra=True); děti, sourozenci a partneři se pak počítají u KAŽDÉ osoby
    # stejně – z toho, kdo je čí otec a matka. Neznámý předek na místě n je „?n“, aby se sourozenci poznali i bez něj.
    def pkey(v):
        if isinstance(v, bool) or v is None:
            return None
        if isinstance(v, int):
            v = SAME.get(v, v)
            return slugs[v] if slugs.get(v) in people else f"?{v}"
        return rslug.get(v)

    for o in others:
        oid = o["id"][2:]
        s, src = rslug[oid], R[oid]
        o["slug"] = s
        people[s] = dict(
            k=0, slug=s, name=o["name"], modern=o["name"], zap=[], y=o["y"], years=o["years"], st=src.get("st", "fam"),
            status=o["status"], gen=0, sex=o["sex"], rel=src.get("v") or src.get("rel") or o.get("rel") or "příbuzný mimo přímou linii", line=None,
            facts=o["facts"], note=o["note"], vyz="", records=o["records"], recRoles=o.get("recRoles", {}), father=None, mother=None,
            fatherUnknown=False, motherUnknown=False, child=None, spouse=None, family=None, ownFamily=None, path=[s],
            side=[], sibStatus="none", docs=[dokument_webu(d) for d in docs_cfg if oid in d.get("osoby", [])],
            children=[], also=[], extra=True)
    rodice = {}   # slug → (klíč otce, klíč matky); klíč = slug nebo „?n“
    for k, p in P.items():
        if k in slugs and k not in SAME and slugs[k] in people:
            rodice[slugs[k]] = (pkey(2 * k), pkey(2 * k + 1))
    for oid, o in R.items():
        rodice[rslug[oid]] = (pkey(o.get("otec")), pkey(o.get("matka")))
    for s, (f_, m_) in rodice.items():
        if people[s].get("extra"):
            people[s]["father"] = f_ if f_ in people else None
            people[s]["mother"] = m_ if m_ in people else None
    for s, p in people.items():   # rodiče podle odkazů (ne podle čísla) – graf předků i u osob z RODINA
        p["parents"] = [x if x in people else None for x in rodice.get(s, (None, None))]
    by_parent = {}
    for s, par in rodice.items():
        for x in par:
            if x:
                by_parent.setdefault(x, []).append(s)

    def ykey(s):
        m_ = re.findall(r"\d{4}", people[s].get("y") or "")
        return (int(m_[0]) if m_ else 9999, people[s]["name"])

    for s, p in people.items():
        par = rodice.get(s, (None, None))
        p["kids"] = [dict(slug=c, other=next((x for x in rodice[c] if x != s and x in people), None), line=people[c]["k"] > 0)
                     for c in sorted(set(by_parent.get(s, [])), key=ykey)]
        sib = {c for x in par if x for c in by_parent.get(x, [])} - {s}
        p["siblings"] = [dict(slug=c, half=bool(all(par) and all(rodice[c]) and rodice[c] != par)) for c in sorted(sib, key=ykey)]
        p["partners"] = []

    def partneri(a, b, text=""):
        if not (a in people and b in people) or a == b:
            return
        if any(people[x]["note"] in (ZIJICI_POZN, SOUKROME_POZN) for x in (a, b)):
            text = ""   # u žijících ani rok a místo sňatku
        for x, y_ in ((a, b), (b, a)):
            hit = next((z for z in people[x]["partners"] if z["slug"] == y_), None)
            if hit is None:
                people[x]["partners"].append(dict(slug=y_, text=text))
            elif text and not hit["text"]:
                hit["text"] = text
    for pr in ns["PARTNERI"]:   # dict(a=<číslo předka nebo klíč z RODINA>, b=…, rok=…, misto="…", konec="rozvod 1950")
        partneri(pkey(pr.get("a")), pkey(pr.get("b")), ", ".join(x for x in (
            f"sňatek {pr['rok']}" if pr.get("rok") else "", pr.get("misto", ""), pr.get("konec", "")) if x))
    for oid, o in R.items():
        for v in o.get("partner", []):
            partneri(rslug[oid], pkey(v))
    for s, (f_, m_) in rodice.items():   # společné dítě = partneři
        partneri(f_, m_)
    # vztah u vzdálenějších příbuzných: přes partnera, rodiče nebo dítě, který už vztah má („manžel osoby Marie Nováková“)
    VYCHOZI_REL = "příbuzný mimo přímou linii"
    for _ in range(3):
        for p in people.values():
            if not p.get("extra") or p["rel"] != VYCHOZI_REL:
                continue
            zena = p["sex"] == "F"
            kdo = next(((("manželka" if zena else "manžel"), x["slug"]) for x in p["partners"] if people[x["slug"]]["rel"] != VYCHOZI_REL), None)                 or next(((("dcera" if zena else "syn"), x) for x in (p["father"], p["mother"]) if x and people[x]["rel"] != VYCHOZI_REL), None)                 or next(((("matka" if zena else "otec"), c["slug"]) for c in p["kids"] if people[c["slug"]]["rel"] != VYCHOZI_REL), None)
            if kdo:
                p["rel"] = f"{kdo[0]} osoby jménem {people[kdo[1]]['name']}"
    for p in people.values():   # příbuzní z RODINA mají vlastní stránku a jsou v Dětech / Sourozencích / Manželství
        p["side"] = [e for e in p["side"] if not e.get("slug")]
        p["tree"] = f"k{p['k']}" if not p.get("extra") else next(o["id"] for o in others if o["slug"] == p["slug"])
    # Další děti předka zapsané jen v SIDE (děti z RODINA už jsou v p["kids"]): u předka jako syn/dcera,
    # u jeho dítěte v linii jako bratr/sestra. Nevlastní sourozence vynechá – nevíme, po kterém rodiči jsou.
    for p in people.values():
        p["sideKids"] = []
        if p.get("extra"):
            continue
        for owner, kind in [(p["slug"], "child")] + [(c, "sib") for c in p["children"]]:
            for i, e in enumerate(people[owner]["side"]):
                if e["kind"] == kind and not any(x["name"] == e["name"] for x in p["sideKids"]):
                    p["sideKids"].append(dict(name=e["name"], years=e["years"], slug=owner, anchor=f"pribuzny-{i}"))

    families = {}
    for k in sorted(P):
        f, m = 2 * k, 2 * k + 1
        if k not in slugs or k in SAME or (f not in slugs and m not in slugs):
            continue
        fs, ms = slugs.get(f), slugs.get(m)
        fid = "-a-".join(x for x in (fs, ms) if x) if fs and ms else (fs or ms) + "-rodina"
        surname = ((P[m]["n"].split() or [""])[-1] if m in P else "").strip("()?")
        mfacts = [x for x in fakta(f)["facts"] + fakta(m)["facts"] if x.startswith("×")]
        marriage = [x for x in mfacts if surname and surname[:5] in x] or mfacts
        if SAME.get(f, f) in skryti_p or SAME.get(m, m) in skryti_p:
            marriage = []   # sňatek skryté osoby (žijící, soukromá) ani z údajů manžela
        frec = fakta(f)["records"] + fakta(m)["records"]
        child_rec = [r for r in fakta(k)["records"] if r in recs and recs[r]["kind"] == "N"]
        rlist = [r for r in dict.fromkeys(frec) if r in recs and recs[r]["kind"] == "O"] + child_rec
        if fid in families:   # stejný pár potkán dvakrát (předek v rodokmenu vícekrát) – jedna rodina, víc dětí
            fam = families[fid]
            fam["children"].append(slugs[k])
            fam["records"] = list(dict.fromkeys(fam["records"] + rlist))
            fam["side"] += people[slugs[k]]["side"]
        else:
            families[fid] = dict(id=fid, father=fs, mother=ms, fatherUnknown=f in P and placeholder(P[f]),
                                 child=slugs[k], children=[slugs[k]], marriage=marriage, records=rlist,
                                 line=line_of(f) if f in P else line_of(m), gen=gen(f), side=list(people[slugs[k]]["side"]))
        people[slugs[k]]["family"] = fid
        for x in (fs, ms):
            if x:
                people[x]["ownFamily"] = fid
    for fam in families.values():   # v rodině jsou všechny děti páru, i ty z RODINA (mají vlastní stránku)
        par = rodice[fam["child"]]
        deti = [c for c in by_parent.get(par[0] or par[1], []) if rodice.get(c) == par]
        fam["children"] = sorted(set(fam["children"]) | set(deti), key=ykey)
        fam["side"] = [e for e in fam["side"] if e.get("slug") not in fam["children"]]
        for c in deti:
            if people[c].get("extra"):
                people[c]["family"] = fam["id"]

    refs = {}
    for s, p in people.items():
        for r in p["records"] + [r for e in p["side"] if not e.get("slug") for r in e["records"]]:
            refs.setdefault(r, []).append(s)
    hl = jload("zvyrazneni.json", {})
    prep = jload("prepisy.json", {})
    records = []
    for key, r in recs.items():
        r = dict(r)
        r["boxes"] = hl.get(key, {}).get("boxes", [])
        tr = prep.get(key, {})
        r["orig"], r["cs"] = tr.get("orig", ""), tr.get("cs", "")
        r["kindName"] = KINDS.get(r["kind"], r["kind"])
        r["people"] = list(dict.fromkeys(refs.get(key, [])))
        r["roles"] = {s: people[s].get("recRoles", {}).get(key) for s in r["people"] if people[s].get("recRoles", {}).get(key)}
        # účastníci, kteří v rodokmenu nejsou (kmotr, svědek jen jménem): na stránce zápisu jako text
        r["others"] = [dict(name=u["jmeno"], role=u.get("role", "")) for u in r.pop("ucastnici", []) if u.get("jmeno") and "osoba" not in u]
        records.append(r)

    lines = {}
    for k, (name, desc) in sorted(LINES.items()):
        if k not in LINE_COLORS:
            continue
        members = [(p["k"], p) for p in people.values() if p["line"] == k]
        members += [(a["k"], p) for p in people.values() for a in p["also"] if a["line"] == k]
        members.sort(key=lambda x: x[0])
        ls = slugify(name)
        if ls in lines:   # dva rody stejného jména (např. Novákové z obou stran) – jinak by jeden tiše zmizel
            print(f"POZOR: rody {lines[ls]['k']} a {k} mají stejný název „{name}“ – rozliš je v LINES (data/osoby.py)")
            ls = f"{ls}-{k}"
        lines[ls] = dict(k=k, slug=ls, name=name, desc=desc, color=LINE_COLORS[k],
                                    root=slugs.get(k >> 1 if k % 4 == 0 and (k >> 1) in slugs else k), people=[p["slug"] for _, p in members],
                                    gens={p["slug"]: gen(kk) for kk, p in members},
                                    ks={p["slug"]: kk for kk, p in members})   # číslo výskytu v rodu (alias ze SAME má jiné než hlavní osoba)
    lines = {s: l for s, l in lines.items() if l["root"]}
    rod_k = {l["k"]: l for l in lines.values()}
    # rody správce (adresa /rod/<slug>/ a název v nadpisech) → číslo rodu správce = zakladatel
    rody_spravce, videno_s = {}, set()
    for k_, (jm, _) in sorted(lines_spravce.items()):
        ls_ = slugify(jm)
        ls_ = f"{ls_}-{k_}" if ls_ in videno_s else ls_
        videno_s.add(ls_)
        rody_spravce[ls_] = dict(k=k_, slug=ls_, name=jm)

    def rody_zakladatelu(zakladatele):
        """Zakladatelé rodů (čísla osob z rodokmenu správce) → (vidí přístup obsah?, čísla rodů přístupu 8–15).
        Vidí, když je některý zakladatel v přímé linii přístupu (kořen nebo předek)."""
        vidi, out = False, set()
        for z in zakladatele:
            z = puvodni_same.get(z, z)
            n = z if prevod is None else prevod.get(z)
            if prevod is None and z not in P:
                vidi = True   # celý web: obsah zůstane, jen bez znaku rodu
                continue
            if isinstance(n, int):
                vidi = True
                r = n >> (gen(n) - 3) if n >= 8 else n
                while r < 8:   # bližší předek přístupu: jeho rod pokračuje po otci (otec otce…)
                    r *= 2
                if r in rod_k:
                    out.add(r)
            elif n is not None and (ns.get("_linie") or {}).get(n) == "prima":
                vidi = True   # předek dalšího kořene: obsah ano, rod prvního kořene žádný
        return vidi, sorted(out)

    def znak_rodu(k):
        l = rod_k.get(k)
        return (f'<span class="rod-znak"><span class="dot" style="background:{l["color"]}"></span>'
                f'<a href="/rod/{l["slug"]}/">{html.escape(l["name"])}</a></span>') if l else ""

    def prepis_odkazy_rodu(md):
        """Odkazy /rod/<slug správce>/ → rod přístupu; rod, který přístup nemá, jen jako text."""
        def nahrad(m):
            l = rody_spravce.get(m.group(2))
            if not l or prevod is None:
                return m.group(0)
            vidi, rr = rody_zakladatelu([l["k"]])
            text = rod_k[rr[0]]["name"] if vidi and rr and m.group(1).strip() == l["name"] else m.group(1)   # název rodu správce → přístupu
            return f"[{text}](/rod/{rod_k[rr[0]]['slug']}/)" if vidi and rr else text
        return re.sub(r"\[([^\]]*)\]\(/rod/([^/)\s]+)/?\)", nahrad, md)

    def filtr_pribehu(text):
        """Podmíněné části příběhu: odstavec nebo odrážka s <!-- rody: 8 --> jen přístupu se zakladatelem v přímé linii,
        značka na řádku s nadpisem „## “ platí pro celou kapitolu. Část bez značky zůstane."""
        m = re.match(r"\A---\r?\n.*?\r?\n---(?:\r?\n|\Z)", text, re.S)
        hlava, telo = (m.group(0), text[m.end():]) if m else ("", text)
        if not RODY_KOMENTAR.search(telo):
            return text

        def vidi(cast):
            zakl = zakladatele_v_textu(cast)
            return not zakl or rody_zakladatelu(zakl)[0]
        uvod, kapitoly = oddily_md(telo)
        out = []
        for cast in [uvod, *(k for k in kapitoly if vidi(k.partition("\n")[0]))]:
            for odstavec in re.split(r"(\n[ \t]*\n)", cast):   # i s oddělovači
                if re.match(r"\s{0,3}[-*] ", odstavec):
                    odstavec = "".join(b for _, b in polozky_oddilu(odstavec) if vidi(b))
                elif not odstavec.lstrip().startswith("## ") and not vidi(odstavec):
                    odstavec = ""
                out.append(odstavec)
        return hlava + RODY_KOMENTAR.sub("", "".join(out))

    def prepis_frontmatter_rodu(text, rod):
        m = re.match(r"\A(---\r?\n)(.*?)(\r?\n---)", text, re.S)
        if not m:
            return text
        fm = [x for x in m.group(2).splitlines() if not re.match(r"(rod|rody):", x)]
        if rod:
            fm.append(f"rod: {rod}")
        return m.group(1) + "\n".join(fm) + m.group(3) + text[m.end():]

    def filtr_zajimavosti(md):
        """Oddíly zajímavostí: bez rodu vidí všichni; s rodem (řádek „Rod: [..](/rod/<slug>/)“ nebo <!-- rody: 8 -->)
        jen přístup se zakladatelem v přímé linii – řádek Rod se přepíše na rody přístupu. Úvod jen s právem texty."""
        uvod, oddily = oddily_md(md)
        hotove = []
        for o in oddily:
            tema = re.search(r"(?m)^Téma:[ \t]*(\S.*?)[ \t]*$", o)
            tema = tema.group(1) if tema else ""
            o = re.sub(r"(?m)^Téma:.*\n?", "", o)
            rok = re.search(r"(?m)^Rok:(.*)\n?", o)
            o = re.sub(r"(?m)^Rok:.*\n?", "", o)
            rok = rok_zajimavosti(o.partition("\n")[2], rok.group(1) if rok else "")
            rada = re.search(r"(?m)^Řada:(.*)\n?", o)   # lidé se ukážou pod textem
            if rada:
                o = o[:rada.start()] + o[rada.end():].rstrip() + "\n" + rada_lidi(rada.group(1))
            rod_radek = re.search(r"(?m)^Rod:\s*(.*)$", o)
            zakl = zakladatele_v_textu(o)
            if rod_radek:
                zakl += [rody_spravce[x]["k"] for x in re.findall(r"/rod/([^/)\s]+)", rod_radek.group(1)) if x in rody_spravce]
            if not zakl and not rod_radek:
                hotove.append((tema, kontejner_rodu(o, []), rok, (99, "")))
                continue
            if not zakl:   # řádek Rod: bez platného odkazu na rod (překlep, chybí odkaz)
                print(f"POZOR: zajímavost „{o.splitlines()[0][3:].strip()}“: řádek Rod: neodkazuje na rod (/rod/<slug>/ "
                      "z LINES)" + (" – v přístupu se neukáže" if prevod is not None else ""))
                if prevod is None:
                    hotove.append((tema, kontejner_rodu(o, []), rok, (99, "")))
                continue
            vidi, rr = rody_zakladatelu(zakl)
            if not vidi:
                continue
            znaky = " ".join(znak_rodu(k) for k in rr)
            if rod_radek:
                o = o[:rod_radek.start()] + (f"Rod: {znaky}" if znaky else "") + o[rod_radek.end():]
            elif znaky:
                hlava, _, telo = o.partition("\n")
                o = f"{hlava}\n\n{znaky}\n{telo}"
            l = [rod_k[k] for k in rr if k in rod_k]
            hotove.append((tema, kontejner_rodu(o, rr), rok, (l[0]["k"], l[0]["name"], " ".join(x["slug"] for x in l)) if l else (99, "")))
        return (uvod if texty else "") + vyber_zajimavosti(hotove)

    def rada_lidi(rada):
        """„slug | co se stalo; …“ → číslovaný seznam s odkazy; koho tato verze webu nemá, ten v řadě není, u skrytého jen jméno."""
        lide = [(people[s], s, t) for s, t in vzorce.lide_rady(rada) if s in people]
        return "\n" + "".join(f"{i}. [{p['name']}](/osoba/{s}/) {p.get('years') or ''}" + (f" – {t}" if t and not p.get("skryto") else "") + "\n"
                              for i, (p, s, t) in enumerate(lide, 1)) + "\n"

    def kontejner_rodu(md, rr):
        """Oddíl Markdownu v kontejneru rodu (barva rodu jako na /rody/); víc rodů nebo žádný = obecný (neutrální) kontejner.
        Prázdné řádky kolem obsahu: Markdown uvnitř HTML bloku se vykreslí."""
        l = rod_k.get(rr[0]) if len(rr) == 1 else None
        hlava = (f'<div class="card rod-box" data-rod="{l["slug"]}" style="--c:{l["color"]}">' if l
                 else '<div class="card rod-box" data-rod="">')
        return f"{hlava}\n\n{md.strip()}\n\n</div>\n\n"

    ZNAK_ODKAZ = re.compile(r'<span class="rod-znak">.*?href="/rod/([^/"]+)/?".*?</a></span>', re.S)

    def md_radek(t):
        """Odrážka otázky → krátké HTML: odkazy a tučné písmo, značky rodů zůstanou; komentáře pryč."""
        t = strip_comments(prepis_odkazy_rodu(t)).strip()
        t = re.sub(r"^\s{0,3}[-*]\s+", "", t)
        out = []
        for i, c in enumerate(re.split(r'(<span class="rod-znak">.*?</a></span>)', t, flags=re.S)):
            if i % 2:
                out.append(c)
                continue
            c = html.escape(c, quote=False)
            c = re.sub(r"\[([^\]]+)\]\(((?:/|https://)[^)\s]*)\)", lambda m: f'<a href="{html.escape(m.group(2))}">{m.group(1)}</a>', c)
            out.append(re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", c))
        return " ".join("".join(out).split())

    def hledame_struktura(md_rodina, md_prameny, issues):
        """Stránka Co hledáme (uživatel 20. 11. 2026): otázky pro rodinu a otevřené otázky seskupené po rodech
        (Obecné první, pak rody podle čísla; stránka dá každé otázce vlastní kontejner), prameny jako archivy s rodem u položky. Vstup je Markdown
        už filtrovaný podle přístupu (filtr_oddilu), takže přístup vidí jen své rody."""
        poradi = lambda r: -1 if r is None else lines[r]["k"]
        rodina = {}
        for o in oddily_md(md_rodina)[1]:
            hlava, _, telo = o.partition("\n")
            z = ZNAK_ODKAZ.search(hlava)
            rod = z.group(1) if z and z.group(1) in lines else None
            polozky = [md_radek(b) for druh, b in polozky_oddilu(telo) if druh == "odrazka" and md_radek(b)]
            if not polozky:
                continue
            c = rodina.setdefault(rod, {"rod": rod, "skupiny": []})
            nadpis = None if rod else strip_comments(hlava[3:]).strip()
            skup = next((s for s in c["skupiny"] if s["nadpis"] == nadpis), None)
            if skup is None:
                c["skupiny"].append({"nadpis": nadpis, "polozky": polozky})
            else:
                skup["polozky"] += polozky
        prameny = []
        for o in oddily_md(md_prameny)[1]:
            hlava, _, telo = o.partition("\n")
            polozky = []
            for druh, b in polozky_oddilu(telo):
                if druh != "odrazka" or not md_radek(b):
                    continue
                zakl = zakladatele_v_textu(b)
                rr = rody_zakladatelu(zakl)[1] if zakl else []
                rod = rod_k[rr[0]]["slug"] if rr and rr[0] in rod_k else None
                if rod is None and not zakl:   # starší tvar bez <!-- rody -->: rod z předpony „**Rod – osoba:**“
                    m = re.match(r"\s*[-*]\s+\*\*(.+?)(?:\s+–\s+.*?)?:\*\*", b)
                    l = rod_nadpisu(m.group(1), lines) if m else None
                    rod = l["slug"] if l else None
                if rod:   # název rodu je v záhlaví karty – v předponě „**Rod – osoba:**“ by se opakoval
                    m = re.match(r"(\s*[-*]\s+\*\*)(.+?)(?:\s+–\s+(.*?))?:\*\*\s*", b)
                    l = rod_nadpisu(m.group(2), lines) if m else None
                    if l and l["slug"] == rod:
                        b = m.group(1) + m.group(3) + ":** " + b[m.end():] if m.group(3) else "- " + b[m.end():]
                polozky.append({"rod": rod, "html": md_radek(b), "ceka": "<!-- ceka -->" in b})
            if polozky:
                prameny.append({"archiv": strip_comments(hlava[3:]).strip(), "polozky": polozky})
        otevrene = {}
        for i in issues:
            if i.get("stav") == "vyřešeno":
                continue
            rod = i.get("rod") if i.get("rod") in lines else None
            otevrene.setdefault(rod, {"rod": rod, "polozky": []})["polozky"].append(i)
        return {"rodina": sorted(rodina.values(), key=lambda c: poradi(c["rod"])), "prameny": prameny,
                "otevrene": sorted(otevrene.values(), key=lambda c: poradi(c["rod"]))}

    def filtr_oddilu(md, razeni_rodu):
        """Otázky pro rodinu / prameny: oddíl „## <rod správce>“ jen přístupu se zakladatelem v přímé linii (nadpis = rod
        přístupu), odrážka s <!-- rody: N --> podle zakladatele; oddíly a odrážky bez rodu jen s právem texty."""
        uvod, oddily = oddily_md(md)
        ostatni, rodove = [], []
        for o in oddily:
            hlava, _, telo = o.partition("\n")
            l = rod_nadpisu(hlava[3:], rody_spravce)
            vidi_oddil, rr = rody_zakladatelu([l["k"]]) if l else (texty, [])
            if l and not vidi_oddil:
                continue
            zbyle = []
            for druh, blok in polozky_oddilu(telo):
                zakl = zakladatele_v_textu(blok)
                if zakl:
                    if rody_zakladatelu(zakl)[0]:
                        zbyle.append(blok)
                elif vidi_oddil:
                    zbyle.append(blok)
            if not any(b.strip() and not RODY_KOMENTAR.fullmatch(b.strip()) for b in zbyle):
                continue
            if l and rr:
                hlava = "## " + " ".join(znak_rodu(k) for k in rr)
            cast = hlava + "\n" + "".join(zbyle)
            (rodove if l and rr and razeni_rodu else ostatni).append((rr[0] if rr else 0, cast))
        rodove.sort(key=lambda x: x[0])
        return (uvod if texty else "") + "".join(c if c.endswith("\n") else c + "\n" for _, c in ostatni + rodove)

    # názvy rodů přístupu: bez nich web použije odvozené (příjmení) – správce je má doplnit (pristupy[].rody)
    if pristup and pristup["koren"] and pristup["koren"][0] != 1:
        chybi = [f"{l['k']} ({l['name']})" for l in sorted(lines.values(), key=lambda l: l["k"])
                 if str(l["k"]) not in (pristup.get("rody") or {})]
        if chybi:
            print(f"POZOR: přístup {pristup['id']}: rody {', '.join(chybi)} nemají název ve web.json → "
                  f"pristupy[].rody (názvy z pohledu této větve, např. \"8\": [\"Novákové\", \"popis\"])")
    for p in people.values():
        p["lineSlug"] = next((l["slug"] for l in lines.values() if l["k"] == p["line"]), None)

    # předci dalších výchozích osob přístupu (v RODINA, linie „prima“) patří na mapu taky – sjednocení kořenů
    prima_extra = {rslug[o] for o, l in (ns.get("_linie") or {}).items() if l == "prima" and isinstance(o, str) and o in rslug}
    places = []
    for name, e in jload("mista.json", {}).items():
        if "lat" not in e:
            continue
        rx = re.compile(e.get("re") or re.escape(name))
        hits = [p for p in people.values() if (not p.get("extra") or p["slug"] in prima_extra) and zil_v(vlastni_text([text_pro_misto(f) for f in p["facts"]], p["sex"] == "M"), rx, cfg.get("mapa_fary") is True)]
        byline = {}
        for p in sorted(hits, key=lambda p: p["k"]):
            byline.setdefault(p["line"] or 0, []).append(p["slug"])
        if e.get("hypoteza"):   # hypotéza = text; u přístupu jen s právem texty a jen v rodu, který přístup má
            rod_h = e.get("rod", 0)
            if pristup and not texty:
                continue
            if prevod is not None:
                rod_h = prevod.get(rod_h) if isinstance(rod_h, int) else None
                if not isinstance(rod_h, int) or not 8 <= rod_h <= 15:
                    continue
            byline = {rod_h: []}
        if not byline:
            continue
        yrs = [int(y) for p in hits for y in re.findall(r"\b1[4-9]\d\d\b", p["y"] or "")]
        slug = slugify(name)
        timeline = [] if e.get("hypoteza") else [
            dict(slug=p["slug"], line=p["line"] or 0, life=life(p["y"]), zminky=zminky(p["y"]), events=[place_event(f) for f in p["facts"] if rx.search(text_pro_misto(f))])
            for p in hits]
        for p in hits + [p for p in people.values() if p.get("extra") and any(rx.search(text_pro_misto(f)) for f in p["facts"])]:
            p.setdefault("places", []).append(dict(slug=slug, name=name))   # příbuzní mimo linii: jen odkaz, mapa beze změny
        places.append(dict(name=name, slug=slug, lat=e["lat"], lon=e["lon"], lines=[dict(k=k, people=v) for k, v in sorted(byline.items())],
                           years=[min(yrs), max(yrs)] if yrs else None, hypothesis=bool(e.get("hypoteza")), house=bool(e.get("dum")), timeline=timeline))

    # mapka míst života na stránce osoby; skryté osoby fakta nemají, tedy ani mapku
    import mapka
    geo = [(dict(name=n, slug=slugify(n), lat=e["lat"], lon=e["lon"]), re.compile(e.get("re") or re.escape(n)))
           for n, e in jload("mista.json", {}).items() if "lat" in e and not e.get("hypoteza")]
    for p in people.values():
        p["pins"] = mapka.mapka_osoby(p["facts"], p["sex"] == "M", geo, vlastni_text, MISTO_CIZI)

    known = [p for p in people.values() if p["k"] > 1]
    zapisy_osoby = {rslug[oid]: o.get("r", []) for oid, o in R.items()}
    for k in P:
        if k in slugs:   # slugs[alias] = stránka hlavní osoby
            zapisy_osoby[slugs[k]] = zapisy_osoby.get(slugs[k], []) + list(P[k].get("r", []))
    for s_, p in people.items():   # značky * × †; skrytá (žijící, soukromá) osoba je nemá
        if not p.get("skryto"):
            deti = [c for c in [p["child"], *(d["slug"] for d in p["kids"])] if c in people]
            rodina = bool(p["partners"] or p["spouse"]) or any(not people[c]["fatherUnknown"] for c in deti)   # svobodná matka ne
            p["doklady"] = doklady.stav({"y": p["y"], "f": p["facts"], "note": p["note"]}, [vsechny_zapisy[r] for r in zapisy_osoby.get(s_, []) if r in vsechny_zapisy],
                                        p["recRoles"], rodina=rodina, zijici=zijici(p["y"], p["note"], p["facts"]))
            p["dolozeno"] = doklady.uplnost(p["st"], p["doklady"])
    stats = dict(ancestors=len(known), documented=sum(p["st"] == "doc" for p in known), uplne=sum(p.get("dolozeno") == "uplne" for p in known), records=len(records),
                 generations=max(p["gen"] for p in people.values()) + 1,
                 updated=(lambda d: f"{d.day}. {d.month}. {d.year} {d.hour}:{d.minute:02d}")(datetime.datetime.now()))
    hypotheses = [dict(line=h.get("rod"), title=h.get("nadpis", "Hypotéza"), text=h.get("text", ""),
                       items=[dict(name=x[0], text=x[1]) for x in h.get("polozky", [])
                              if isinstance(x, (tuple, list)) and len(x) == 2],
                       records=[r for r in h.get("zaznamy", []) if r in recs])
                  for h in ns["HYPOTEZY"] if isinstance(h, dict)]   # jiný zápis hlásí kontrola.py

    story_dir = os.path.join(DATA, "pribehy")
    story_files = sorted(
        os.path.join(story_dir, name) for name in os.listdir(story_dir)
        if name.endswith(".md")
    ) if os.path.isdir(story_dir) else []
    stories = [story_frontmatter(path, os.path.splitext(os.path.basename(path))[0])
               for path in story_files]
    multi_stories = bool(stories)
    configured_order = cfg.get("pribehy", [])
    if not isinstance(configured_order, list) or any(not isinstance(slug, str) for slug in configured_order):
        sys.exit("CHYBA: web.json → pribehy musí být seznam slugů příběhů.")
    if multi_stories:
        slugs_in_files = [story["slug"] for story in stories]
        if len(set(slugs_in_files)) != len(slugs_in_files):
            sys.exit("CHYBA: názvy souborů příběhů se po převodu na slug opakují.")
        if configured_order:
            if len(set(configured_order)) != len(configured_order) or set(configured_order) != set(slugs_in_files):
                sys.exit("CHYBA: web.json → pribehy musí obsahovat každý slug v data/pribehy/ právě jednou.")
            by_slug = {story["slug"]: story for story in stories}
            stories = [by_slug[slug] for slug in configured_order]
    elif configured_order:
        sys.exit("CHYBA: web.json → pribehy odkazuje na příběhy, ale data/pribehy/ neobsahuje žádné Markdown soubory.")
    legacy_story = os.path.join(DATA, "pribeh.md")
    if not multi_stories and os.path.exists(legacy_story):
        legacy_text = open(legacy_story, encoding="utf-8-sig").read()
        legacy_match = re.match(r"\A---\r?\n(.*?)\r?\n---(?:\r?\n|\Z)", legacy_text, re.S)
        legacy_fields = {}
        if legacy_match:
            for line in legacy_match.group(1).splitlines():
                item = re.fullmatch(r"(title|lead):\s*(.*?)\s*", line)
                if item:
                    legacy_fields[item.group(1)] = item.group(2)
        rod_l = (cfg.get("pribeh") or {}).get("rod")
        rody_l = [int(x) for x in re.findall(r"\d+", re.search(r"(?m)^rody:(.*)$", legacy_match.group(1)).group(1))] \
            if legacy_match and re.search(r"(?m)^rody:(.*)$", legacy_match.group(1)) else []
        stories = [dict(slug="", title=legacy_fields.get("title", "Příběh"),
                        lead=legacy_fields.get("lead", ""), rod=rod_l,
                        zakladatele=rody_l or ([int(rod_l)] if isinstance(rod_l, int) or str(rod_l or "").isdigit() else []),
                        text=legacy_text)]
    # příběh s rodem vidí přístup se zakladatelem v přímé linii (i bez práva texty), příběh bez rodu jen s právem texty
    vidi_story = []
    for story in stories:
        vidi, rody_story = rody_zakladatelu(story.get("zakladatele") or [])
        if (vidi if story.get("zakladatele") else texty):
            story = dict(story, rody=rody_story, rod=rody_story[0] if rody_story else None)
            story["text"] = prepis_frontmatter_rodu(filtr_pribehu(story["text"]), story["rod"])
            vidi_story.append(story)
    stories = vidi_story
    # zdroje pod příběhem: až z textu, který přístup vidí
    import zdroje_pribehu
    zdroje_pribehu_web = {}
    for story in stories:
        story["text"], zdroje = zdroje_pribehu.rozeber(strip_comments(story["text"]))
        zdroje_pribehu_web[story["slug"]] = [z for z in zdroje if "text" in z or z["zapis"] in recs]
        if prevod is None and not zdroje:
            print(f"INFO: příběh „{story['title']}“ nemá žádný zdroj – doplň na konec řádek „Zápisy: klíč, klíč“ nebo „Zdroj: kniha, strana“")
        for z in zdroje:
            if prevod is None and "zapis" in z and z["zapis"] not in recs:
                print(f"POZOR: příběh „{story['title']}“: zápis {z['zapis']} ve zdrojích není v data/zaznamy.json (nebo se nezveřejňuje)")
    multi_stories = multi_stories and bool(stories)
    has_story = bool(stories)
    public_cfg = {k: v for k, v in cfg.items() if k not in ("prihlaseni", "pristupy", "prijmeni_spojit", "mapa_daleko_schvaleno")}   # odpovědi nikdy na web
    # poznámky ke stránkám (tlačítko „Připomínka“, /poznamky/): podle přístupu, jinak web.json „poznamky“
    vse = next((p for p in pristupy or [] if p["id"] == "vse"), None)
    public_cfg["poznamky"] = bool(pristup["poznamky"] if pristup else vse["poznamky"] if vse else cfg.get("poznamky"))
    public_cfg["maPribeh"] = has_story
    if stories and isinstance(public_cfg.get("pribeh"), dict):
        public_cfg["pribeh"] = dict(public_cfg["pribeh"], rod=stories[0]["rod"])   # číslo rodu z pohledu přístupu
    # karty na úvodu: s rody (zakladatelé) jen přístupům, které je mají v přímé linii; ve výstupu slugy rodů přístupu
    karty = []
    for karta in public_cfg.get("zajimavosti_na_uvodu") or []:
        zakl = [int(x) for x in karta.get("rody") or [] if str(x).isdigit()] if isinstance(karta, dict) else []
        vidi, rody_karty = rody_zakladatelu(zakl)
        if not (vidi if zakl else texty):   # karta bez rodu = obecný text (jen s právem texty)
            continue
        karty.append(dict(karta, rody=[rod_k[k]["slug"] for k in rody_karty]) if zakl else karta)
    if "udalosti" in public_cfg:
        public_cfg["udalosti"] = udalosti_mist(public_cfg["udalosti"], {m["name"] for m in places})
    if "zajimavosti_na_uvodu" in public_cfg:
        public_cfg["zajimavosti_na_uvodu"] = karty
    public_cfg["maVicePribehu"] = multi_stories
    public_cfg["pribehy"] = [story["slug"] for story in stories] if multi_stories else []
    # Vějíře pro web: hlavní (výchozí osoba, /vejir/) a vějíř předků každé další osoby, která má aspoň jednoho známého
    # rodiče (/vejir/<adresa osoby>/). fan_hrefs.json: číslo předka nebo zkratka z RODINA → stránka osoby.
    gen_dir = os.path.join(WEB, "src", "generated")
    os.makedirs(gen_dir, exist_ok=True)
    hrefs = os.path.join(gen_dir, "fan_hrefs.json")
    with open(hrefs, "w", encoding="utf-8", newline="\n") as fh:
        json.dump({**{str(k): f"/osoba/{s}/" for k, s in slugs.items()}, **{oid: f"/osoba/{s}/" for oid, s in rslug.items()}}, fh)
    for old in glob.glob(os.path.join(gen_dir, "fan_*.svg")):
        os.remove(old)
    for p in people.values():
        p["fan"] = None
    people[slugs[1]]["fan"] = "/vejir/"
    ukoly = [(os.path.join(gen_dir, "fan.svg"), None)]
    for k in sorted(P):
        if k > 1 and k in slugs and k not in SAME and slugs[k] in people and (2 * k in slugs or 2 * k + 1 in slugs):
            ukoly.append((os.path.join(gen_dir, f"fan_{slugs[k]}.svg"), k))
            people[slugs[k]]["fan"] = f"/vejir/{slugs[k]}/"
    for oid, o in R.items():
        if any(pkey(o.get(x)) in people for x in ("otec", "matka")):
            ukoly.append((os.path.join(gen_dir, f"fan_{rslug[oid]}.svg"), oid))
            people[rslug[oid]]["fan"] = f"/vejir/{rslug[oid]}/"
    env = None
    if prevod is not None:   # fan_chart.py čte osoby ze souboru – pro přístup jen jeho pohled
        fd, osoby_pohled = tempfile.mkstemp(prefix="rodokmen_pohled_", suffix=".py")
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as fh:
            fh.write("\n".join(f"{x} = {ns[x]!r}" for x in ("P", "RODINA", "LINES", "SAME")) + "\n")
        env = dict(os.environ, RODOKMEN_OSOBY=osoby_pohled)

    def vejire(davka):
        fd, soubor = tempfile.mkstemp(prefix="rodokmen_vejire_", suffix=".json")
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as fh:
                json.dump(davka, fh)
            r = subprocess.run([sys.executable, "-I", "-X", "utf8", os.path.join(TOOLS, "fan_chart.py"), "--davka", soubor, "--web", hrefs],
                               capture_output=True, text=True, encoding="utf-8", errors="replace", env=env)
        finally:
            os.remove(soubor)
        if r.returncode:
            sys.exit(f"CHYBA: vějíře předků se nevykreslily (tools/fan_chart.py): {r.stderr.strip()[-1500:]}")
    procesu = max(1, min(4, os.cpu_count() or 1, len(ukoly) // 150))   # jeden proces kreslí mnoho vějířů, velký rodokmen až čtyři
    try:
        with cf.ThreadPoolExecutor(procesu) as ex:
            list(ex.map(vejire, [ukoly[i::procesu] for i in range(procesu)]))
    finally:
        if env:
            os.remove(env["RODOKMEN_OSOBY"])
    shutil.copyfile(os.path.join(gen_dir, "fan.svg"), os.path.join(gen_dir, f"fan_{slugs[1]}.svg"))   # i /vejir/<výchozí osoba>/

    rody_k = {l["k"]: l["slug"] for l in lines.values()}

    def slug_otazky(k):   # stránka osoby u otázky (číslo předka, i alias ze SAME, nebo zkratka z RODINA)
        k = SAME.get(k, k) if isinstance(k, int) else k
        return slugs.get(k) if isinstance(k, int) else rslug.get(k)

    def rod_otazky(k):    # rod (8–15) předka u otázky; u bližších předků a příbuzných z RODINA žádný
        k = SAME.get(k, k) if isinstance(k, int) else k
        return rody_k.get(line_of(k)) if isinstance(k, int) and k >= 4 else None

    # linie („prima“ = výchozí osoby a předci, „rozsirena“ = ostatní) a vlastní větev (tools/pohled.py); celý web
    # (správce, projekt bez přístupů): předci = přímá, RODINA = rozšířená, všichni ve vlastní větvi
    linie_ns, vlastni_ns = ns.get("_linie"), ns.get("_vlastni")
    oid_slug = {s_: o_ for o_, s_ in rslug.items()}
    for s_, p_ in people.items():
        ref_ = oid_slug.get(s_) if p_.get("extra") else p_["k"]
        p_["linie"] = (linie_ns or {}).get(ref_, "rozsirena" if p_.get("extra") else "prima") if linie_ns is not None \
            else ("rozsirena" if p_.get("extra") else "prima")
        p_["vlastni"] = (ref_ in vlastni_ns) if vlastni_ns is not None else True
    prava_pristupu = dict(pristup["prava"]) if pristup else dict(soukrome=True, texty=True, denik=True, poznamky=bool(public_cfg.get("poznamky")))
    koreny_slugy = [slugs[1]]
    if pristup and prevod is not None:
        for k_ in pristup["koren"][1:]:
            n_ = prevod.get(puvodni_same.get(k_, k_) if isinstance(k_, int) else k_)   # k_ je v původním číslování
            s_ = slugs.get(n_) if isinstance(n_, int) else rslug.get(n_)
            if s_ and s_ not in koreny_slugy:
                koreny_slugy.append(s_)
    site_pristup = dict(id=pristup["id"] if pristup else "vse", nazev=pristup["nazev"] if pristup else "všechno",
                        koreny=koreny_slugy, prava=prava_pristupu)

    for p in people.values():   # až z údajů, které v této verzi webu zůstaly
        shoda = None if p.get("extra") or p.get("vyz") else osobnosti.obor(p["facts"])
        if shoda:
            p["obor"] = dict(nazev=shoda[0], popis=shoda[1])
    site = dict(config=public_cfg, pristup=site_pristup, places=places, root=slugs[1], aliases={a: slugs[a] for a in SAME}, people=people,
                families=families, others=others, records=records, lines=lines,
                issues=issue_rows(ISSUES, slug_otazky, rod_otazky), stats=stats, hypotheses=hypotheses,
                docs=[dict(dokument_webu(d), families=d.get("rodiny", []), people=[slugs.get(k) or rslug[k] for k in d.get("osoby", []) if k in slugs or k in rslug],
                           rods=rody_dokumentu([SAME.get(k, k) if isinstance(k, int) else k for k in d.get("osoby", [])], R,
                                               {l["k"] for l in lines.values()}))
                      for d in docs_cfg if os.path.exists(os.path.join(VYREZY, d["img"] + ".jpg"))],
                timeline=timeline_data(P, SAME, slugs, people, line_of, {k for k in skryti_p if k in slugs}))

    import prijmeni
    spojit = cfg.get("prijmeni_spojit") or []
    if not isinstance(spojit, list) or any(not isinstance(x, list) or any(not isinstance(t, str) for t in x) for x in spojit):
        sys.exit('CHYBA: web.json → prijmeni_spojit má být seznam skupin, např. [["Kolár", "Kolář"]].')
    site["prijmeni"] = prijmeni.prehled(people, lines, spojit)
    site["zdrojePribehu"] = zdroje_pribehu_web
    # Co ještě najít: pracovní seznam pro toho, kdo bádá – vidí ho správce a přístup s právem denik, a jen své lidi
    site["najit"] = dict(polozky=[], zbytek=0)
    if vidi_denik:
        import co_najit
        misto_slug = {x["name"]: x["slug"] for x in places}
        chybi = co_najit.seznam(co_najit.z_webu(people), co_najit.vzory_obci(jload("mista.json", {})), jload("svazky.json", {}))
        site["najit"] = dict(polozky=[dict(slug=x["k"], partner=x["partner"], druh=x["druh"], roky=co_najit.roky_text(x), obec=x["obec"], obecAsi=x["obec_asi"],
                                           misto=misto_slug.get(x["obec"]), skupina=x["skupina"], urad=x["urad"], kniha=x["kniha"]) for x in chybi if x["skupina"] != 3],
                             zbytek=sum(x["skupina"] == 3 for x in chybi))
    import vydani
    generovane, hledame_md, nadpisy_zajimavosti = {}, {}, {}
    # Zdroje textů pro web (ADR 0002, 0003): deník z data/denik.jsonl a veřejné otázky z data/verejne_otazky.json; dokud nejsou,
    # platí dosavadní soubory (archivni_dotazy.md, otazky_pro_rodinu.md, research_log.md). Plán bádání (data/ukoly.md) se sem NIKDY nečte.
    import denik as denik_mod
    import otazky as otazky_mod
    nazvy_rodu = {v["k"]: v["name"] for v in rody_spravce.values()}
    for src, dst in (("archivni_dotazy.md", "dotazy.md"), ("otazky_pro_rodinu.md", "otazky.md"),
                     ("research_log.md", "denik.md"), ("zajimavosti.md", "zajimavosti.md")):
        path = os.path.join(DATA, src)
        zaznamy_d = denik_mod.nacti_zaznamy() if dst == "denik.md" and os.path.exists(denik_mod.LOG) else ([], [])
        d_o = otazky_mod.nacti() if dst in ("otazky.md", "dotazy.md") and os.path.exists(otazky_mod.SOUBOR) else {"otazky": []}
        if zaznamy_d[0] or zaznamy_d[1]:   # nové úložiště má záznamy (nebo chyby): čte se z něj; prázdné nic nepřebije
            if zaznamy_d[1]:
                sys.exit("CHYBA: data/denik.jsonl nesplňuje pravidla formy (denik.py over):\n  " + "\n  ".join(zaznamy_d[1][:15]))
            text = denik_mod.vykresli(zaznamy_d[0])
        elif d_o["otazky"]:
            chyby_o = [f"záznam {z.get('id')}: {x}" for z in d_o["otazky"] for x in otazky_mod.over_zaznam(z)
                       if "potvrzeno" in z]
            if chyby_o:
                sys.exit("CHYBA: data/verejne_otazky.json nesplňuje pravidla formy (otazky.py over):\n  " + "\n  ".join(chyby_o[:15]))
            text = otazky_mod.vykresli(d_o["otazky"], "rodina" if dst == "otazky.md" else "pramen", nazvy_rodu)
        else:
            text = open(path, encoding="utf-8-sig").read() if os.path.exists(path) else ""
            if text.strip() and dst == "denik.md":
                print(prikaz("POZOR: deník se čte ze starého research_log.md; převeď ho na strukturovaná data: "
                      "python3 -I tools/denik.py migruj (pak denik.py overit-migraci)"))
            elif text.strip() and dst in ("otazky.md", "dotazy.md"):
                print(prikaz(f"POZOR: {src} jde na web celý; vybrané a potvrzené otázky: python3 -I tools/otazky.py ze-souboru "
                      "(data/verejne_otazky.json, na web jde jen potvrzené)"))
        text = re.sub(r"^# .*\n", "", text, count=1)
        # rody (zakladatelé) se čtou z komentářů – filtrovat před jejich odstraněním
        if dst == "zajimavosti.md":
            text = filtr_zajimavosti(text)
        elif dst in ("otazky.md", "dotazy.md"):   # otázky podle rodů (8–15), obecné nahoře
            text = filtr_oddilu(text, dst == "otazky.md")
        elif not vidi_denik:   # zbývá denik.md
            text = ""
        else:
            text = denik_pro_web(text, recs)
        if dst in ("otazky.md", "dotazy.md"):
            hledame_md[dst] = text   # filtrovaný podle přístupu, ještě s komentáři <!-- rody --> a <!-- ceka -->
        if dst == "zajimavosti.md":
            nadpisy_zajimavosti = zajimavosti_oddily(prepis_odkazy_rodu(text))
        text = data_na_zacatku(hvezdicky_narozeni(strip_comments(prepis_odkazy_rodu(text))))
        write(os.path.join(gen_dir, dst), text)
        generovane[dst] = bool(text.strip())
    site["hledame"] = hledame_struktura(hledame_md.get("otazky.md", ""), hledame_md.get("dotazy.md", ""), site["issues"])
    # „Co je nového“: klíče vydání jsou z rodokmenu správce → osoba v této verzi webu
    def osoba_vydani(klic):
        k = klic if klic in R_spravce else int(klic) if klic.isdigit() else klic
        k = puvodni_same.get(k, k)
        return k if prevod is None else prevod.get(k)

    def adresa_vydani(klic):
        k = osoba_vydani(klic)
        return slugs.get(k) if isinstance(k, int) else rslug.get(k)
    slug_rodu = {l["k"]: s_ for s_, l in lines.items()}
    rody_osob = {}
    for ref_, s_ in [*slugs.items(), *rslug.items()]:
        r_ = [slug_rodu[x] for x in rody_osoby(SAME.get(ref_, ref_), R) if x in slug_rodu]
        if len(r_) == 1:
            rody_osob[s_] = r_[0]
    site["novinky"] = novinky_pro_web(vydani.pro_web(), dict(site, rody_osob=rody_osob, pribehy={s["slug"]: s["title"] for s in stories}),
                                      adresa_vydani, lambda k: rody_osoby(osoba_vydani(k), R), nadpisy_zajimavosti, spravce)
    site["stranky"] = stranky_s_daty(site, generovane, texty)
    write(os.path.join(WEB, "src", "data", "site.json"), json.dumps(site, ensure_ascii=False, indent=1))
    shutil.rmtree(os.path.join(gen_dir, "pribehy"), ignore_errors=True)
    if multi_stories:
        for story in stories:
            write(os.path.join(gen_dir, "pribehy", story["slug"] + ".md"), data_na_zacatku(strip_comments(prepis_odkazy_rodu(story["text"]))))
    write(os.path.join(gen_dir, "pribehy.json"), json.dumps(
        [{key: story.get(key) for key in ("slug", "title", "lead", "rod", "rody")} for story in stories if story["slug"]],
        ensure_ascii=False, indent=1))
    story = stories[0]["text"] if stories else "---\ntitle: Příběh\nlead: ''\n---\n"
    write(os.path.join(gen_dir, "pribeh.md"), data_na_zacatku(strip_comments(prepis_odkazy_rodu(story))))

    gated = login_files(cfg_puvodni, otisky, odkazy, pristupy, load_klice(cfg_puvodni), hotovy_pristup=bool(pristup))
    question = bool(norm_answer((cfg_puvodni.get("prihlaseni") or {}).get("odpoved", ""))) or \
        any(norm_answer(p.get("odpoved", "") or "") for p in pristupy or [])
    login_state = (f"zapnuté (otázka {'ano' if question else 'ne'}, osobních odkazů {len(otisky)})" if gated
                   else "VYPNUTÉ (web je otevřený)")
    if pristupy and not pristup:   # jednou za sestavení (správcovská data na konci build.mjs)
        na_vse = sorted(z["id"] for z in load_klice(cfg_puvodni).values() if not z.get("pristup"))
        if na_vse:
            print(prikaz(f"POZOR: osobní odkazy {', '.join(na_vse)} vedou na celý web (přístup vse = správce: vidí i žijící "
                  "a soukromé údaje). Příbuzným dej odkaz k přístupu: python3 -I tools/pozvanky.py pristup <id> <přístup>"))

    copied = 0
    sdilene = bool(pristup) and "--sdilene-obrazky" in sys.argv   # obrázky jen do cache, na server je vyrobí --obrazky-do (dist/_o/)
    # rámečky už nakreslené do mezipaměti upravených obrázků (klíč → rámečky): překreslit jen snímky, jejichž rámečky se změnily.
    # Dřív se po každé změně data/zvyrazneni.json (každý ramecek.py) překreslovaly všechny plné snímky s rámečky
    # (stovky velkých skenů přes ImageMagick, export trval minuty). Mezipaměť je společná všem přístupům, evidence leží v ní.
    nakresleno_json = os.path.join(WEB_OBRAZKY, ".ramecky_zdroju.json")
    try:
        nakresleno = json.load(open(nakresleno_json, encoding="utf-8"))
    except (OSError, ValueError):
        nakresleno = None
    if not isinstance(nakresleno, dict):
        nakresleno = None   # evidence chybí, je poškozená nebo cizí: první běh, rozhoduje čas změny zvyrazneni.json
    prvni_evidence = nakresleno is None
    nakresleno = nakresleno or {}
    zv = os.path.join(DATA, "zvyrazneni.json")
    hl_mtime = os.path.getmtime(zv) if os.path.exists(zv) else 0
    try:
        for sub, src_dir in (("img", VYREZY), ("zdroje", ZDROJE)):
            dst_dir = os.path.join(WEB, "public", sub)
            cache_dir = os.path.join(WEB_OBRAZKY, sub)
            if pristup:   # web pro jeden přístup: jen jeho obrázky (ze sestavení jiného přístupu nic nezůstane)
                shutil.rmtree(dst_dir, ignore_errors=True)
            znacka = os.path.join(cache_dir, ".uprava")
            nova_uprava = not os.path.exists(znacka) or open(znacka, encoding="utf-8-sig").read() != UPRAVA_OBRAZKU
            if nova_uprava:   # jiné nastavení úpravy (nebo první export s úpravou): staré verze pryč
                shutil.rmtree(cache_dir, ignore_errors=True)
                shutil.rmtree(dst_dir, ignore_errors=True)
            os.makedirs(cache_dir, exist_ok=True)
            if not sdilene:
                os.makedirs(dst_dir, exist_ok=True)
            if nova_uprava:
                with open(znacka, "w", encoding="utf-8") as f:
                    f.write(UPRAVA_OBRAZKU)
            klice_obr = list(recs) + [d["img"] + x for d in docs_cfg for x in ("", NAHLED)] + ([cfg["uvod"]["foto"]] if cfg.get("uvod", {}).get("foto") else [])
            for f in os.listdir(dst_dir) if os.path.isdir(dst_dir) else ():   # obrázek, který už na web nepatří (doklad s RČ, skrytá osoba), pryč
                if f.lower().endswith(".jpg") and f[:-4] not in klice_obr:
                    os.remove(os.path.join(dst_dir, f))
            for key in klice_obr:
                nahled = sub == "img" and key.endswith(NAHLED)
                src = os.path.join(src_dir, (key.removesuffix(NAHLED) if nahled else key) + ".jpg")
                dst = os.path.join(dst_dir, key + ".jpg")
                hotovy = os.path.join(cache_dir, key + ".jpg")   # upravená verze v pracovni/.web_obrazky/
                if not os.path.exists(src):
                    continue
                boxes = hl.get(key, {}).get("boxes", []) if sub == "zdroje" else []
                stale = not os.path.exists(hotovy) or os.path.getmtime(src) > os.path.getmtime(hotovy)
                if sub == "zdroje" and not stale:
                    # bez evidence nevíme, co je nakresleno: jako dřív rozhoduje, zda se zvyrazneni.json změnilo po snímku
                    stale = (bool(boxes) and hl_mtime > os.path.getmtime(hotovy)) if prvni_evidence \
                        else nakresleno.get(key, []) != boxes
                if stale:
                    if not (sub == "zdroje" and boxes and draw_boxes(src, hotovy, boxes, os.path.join(VYREZY, key + ".jpg"))):
                        obrazek_pro_web(src, hotovy, "nahled" if nahled else sub, sub == "img" and os.path.exists(os.path.join(ZDROJE, key + ".jpg")))
                    copied += 1
                if sub == "zdroje":
                    nakresleno[key] = boxes   # až po úspěšném nakreslení nebo zkopírování
                if not sdilene and (stale or not os.path.exists(dst) or os.path.getmtime(hotovy) > os.path.getmtime(dst)):
                    shutil.copy2(hotovy, dst)
    finally:   # i po pádu uložit, co už je hotové; zápis přes dočasný soubor, aby nezůstala půlka
        tmp = nakresleno_json + ".tmp"
        write(tmp, json.dumps(nakresleno, ensure_ascii=False, sort_keys=True))
        os.replace(tmp, nakresleno_json)
    if sdilene:
        zapis_seznam_obrazku(pristup["id"], klice_obr)
    if pristup:
        print(f"přístup {pristup['id']} ({pristup['nazev']}): " + (f"výchozí osoba {people[slugs[1]]['name']}" if prevod is not None else "vše"))
    print(f"{len(people)} osob, {len(families)} rodin, {len(records)} zápisů, {len(lines)} rodů, {len(places)} míst; "
          f"zkopírováno {copied} obrázků; přihlášení {login_state}")
    if skryto:
        print(f"soukromí: {skryto} žijících (nebo narozených od {HRANICE_ZIJICI} bez známého úmrtí) jen se jménem a rokem narození")

    # odkazy v textech, které nikam nevedou (adresa osoby se změní třeba doplněním roku narození: jan-novak → jan-novak-1798)
    targets = dict(osoba=people, zdroj=recs, rod=lines, rodina=families)
    texts = {f: open(os.path.join(gen_dir, f), encoding="utf-8-sig").read()
             for f in ("pribeh.md", "zajimavosti.md", "otazky.md", "dotazy.md", "denik.md")}
    if multi_stories:
        texts.update({f"pribehy/{story['slug']}.md": open(os.path.join(gen_dir, "pribehy", story["slug"] + ".md"),
                                                          encoding="utf-8-sig").read() for story in stories})
    texts["web.json"] = json.dumps(public_cfg, ensure_ascii=False)   # jen to, co jde do site.json
    texts["osoby.py (hypotézy)"] = json.dumps(hypotheses, ensure_ascii=False)
    targets["pribehy"] = {story["slug"] for story in stories if story["slug"]}
    broken = [(f, m.group(0)) for f, t in texts.items()
              for m in re.finditer(r"/(osoba|zdroj|rod|rodina|pribehy)/([^/\s)\"'#?<>\]]+)", t)
              if m.group(2) not in targets[m.group(1)]]
    if prevod is None:   # jen celý rodokmen: přístupy mají stejné adresy, ale jen část osob
        adr = {str(k): s_ for d_ in adresy_osob(P, SAME, ns["RODINA"]) for k, s_ in d_.items()}
        jm = {str(k): o_["n"] for d_ in (P, ns["RODINA"]) for k, o_ in d_.items() if o_.get("n")}
        for f, a, k_, ted, nova in presunute_adresy(texts, adr, jm, ADRESY_OSOB):
            print(f"POZOR: odkaz /osoba/{a}/ v {f} dřív vedl na osobu {k_} ({jm[k_]}), teď vede na jmenovce {ted} – oprav ho na "
                  f"/osoba/{nova}/. Má-li vést na osobu {ted}, smaž řádek „{a}“ z pracovni/.adresy_osob.json")
    v_pristupu = bool(pristup) and bool(pristup["koren"])
    # cíl ve webu správce existuje (osoba, zápis) → jde o jinou větev / skrytou osobu, ne o překlep
    adr_p, adr_r = adresy_osob(ns_spravce["P"], ns_spravce["SAME"], ns_spravce["RODINA"])
    jmena_adres = {}   # jméno bez roku → adresy osob toho jména ve webu správce
    for osoby_, adr in ((ns_spravce["P"], adr_p), (ns_spravce["RODINA"], adr_r)):
        for k_, s_ in adr.items():
            jmena_adres.setdefault(slugify(osoby_[k_].get("n", "")), []).append(s_)
    adresy_spravce = set(adr_p.values()) | set(adr_r.values())
    zapisy_spravce = {r["key"] for r in record_rows()}

    def stejneho_jmena(link):
        """Adresy osob, jejichž jméno odkaz na neexistující adresu nese (adresa se mění třeba doplněním roku)."""
        druh, cil = link.strip("/").split("/", 1)
        if druh != "osoba" or cil in adresy_spravce:
            return []
        return adresy_podle_jmena(cil, jmena_adres)

    def cizi(link):
        druh, cil = link.strip("/").split("/", 1)
        if druh == "osoba":   # zastaralá adresa: prozradí jméno jen tehdy, když někdo toho jména v přístupu vidět není
            return cil in adresy_spravce or any(s_ not in people for s_ in stejneho_jmena(link))
        return druh in ("zdroj", "rodina") and (druh == "rodina" or cil in zapisy_spravce)
    broken_cizi = [(f, link) for f, link in broken if v_pristupu and cizi(link)]
    for f, link in dict.fromkeys(broken):
        navrh = stejneho_jmena(link)
        navrh = f" – adresa neexistuje, správně asi {' nebo '.join(f'/osoba/{s_}/' for s_ in navrh[:3])}" if navrh else ""
        if (f, link) in broken_cizi:
            print(f"CHYBA: přístup {pristup['id']}: odkaz {link}/ v {f} vede na stránku, kterou tento přístup nevidí "
                  "(jiná větev nebo skrytá osoba) – text by prozradil jméno; vyřaď ho pro tento přístup "
                  "(rod u zajímavosti / příběhu, <!-- rody: N --> u odrážky) nebo odkaz oprav" + navrh)
        else:
            print(f"POZOR: nefunkční odkaz {link}/ v {f} – oprav ho (adresy stránek jsou ve web/src/data/site.json)" + navrh)
    if broken_cizi:
        sys.exit(1)

    # stránky Statistiky a Domy se počítají z hotového site.json
    sys.path.insert(0, TOOLS)
    import statistiky, domy_export, stavby
    statistiky.main()
    domy_export.main()
    upoz, n_staveb = stavby.export(prevod=prevod, same=puvodni_same)   # data/stavby.py → web/src/data/stavby.json (u Domů: držitelé, obyvatelé, události)
    stavby.tisk_upozorneni(upoz)
    if n_staveb:
        print(f"stavby: {n_staveb} staveb s dějinami na stránce Domy")


if __name__ == "__main__":
    main()
