"""Ukázkový web od založení po sestavení: bez přístupů a s více přístupy (samostatná verze pro každý). Potřebuje Node a npm.

Z kořene repozitáře: python -X utf8 tests/web/ukazkovy_web.py zaklad|pristupy
Pouští ho scripts/testy.py (i na GitHubu), obě části souběžně, každou ve vlastním projektu. Část „pristupy“ zároveň hlídá jednotnost webu (ADR 0004): název rodu v textech
deníku a otázek je vždy značka a vztahy jsou vidět z obou stran.
"""
import json, os, re, shutil, subprocess, sys, tempfile, time
from html import unescape
from pathlib import Path

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SKILL = os.path.join(REPO, "skills", "rodokmen")
NPM = shutil.which("npm.cmd" if os.name == "nt" else "npm") or sys.exit("chybí npm (Node ≥ 22)")
PY = [sys.executable, "-X", "utf8"]
START = time.time()


def beh(*cmd, cwd, tise=False):
    r = subprocess.run([str(c) for c in cmd], cwd=cwd, capture_output=True, text=True, encoding="utf-8", errors="replace",
                       env=dict(os.environ, PYTHONUTF8="1"))
    popis = " ".join(os.path.basename(str(c)) for c in cmd if c not in PY)[:90]
    if r.returncode:
        sys.exit(f"CHYBA {popis}\n{r.stdout[-3000:]}\n{r.stderr[-3000:]}")
    if not tise:
        print(f"[{time.time() - START:4.0f} s] OK {popis}", flush=True)
    return r.stdout


def over(podminka, veta):
    if not podminka:
        sys.exit("CHYBA " + veta)
    print("OK", veta)


def cti(*cesta):
    with open(os.path.join(*cesta), encoding="utf-8") as f:
        return f.read()


def main(tmp, cast):
    projekt = os.path.join(tmp, "ukazka")
    web, dist = os.path.join(projekt, "web"), os.path.join(projekt, "web", "dist")
    site = os.path.join(web, "src", "data", "site.json")
    nastroj = lambda n, *a: beh(*PY, os.path.join(projekt, "tools", n), *a, cwd=projekt)
    kontrola_webu = lambda slozka, *a: beh(*PY, os.path.join(projekt, "tools", "kontrola_webu.py"), slozka, *a, cwd=web)
    odkazy = lambda: beh(*PY, os.path.join(SKILL, "tests", "over_odkazy.py"), "dist", cwd=web)

    beh(*PY, os.path.join(SKILL, "tools", "novy_projekt.py"), projekt, "--ukazka", cwd=REPO)
    nastroj("kontrola.py")
    beh(NPM, "ci", "--no-audit", "--no-fund", cwd=web)
    if cast == "zaklad":
        for prikaz in ("test", "data", "build"):
            beh(NPM, "run", prikaz, cwd=web)
        beh("node", "scripts/over_css.mjs", cwd=web)
        odkazy()
        kontrola_webu("dist", "--site", site)   # jednotná značka rodu, žádný procesní text
        data = json.loads(cti(site))
        na_ose, osa = {r["slug"] for r in data["timeline"]["rows"]}, cti(dist, "osa", "index.html")
        over(all(osa.count(f'id="{s}"') == 1 for s in na_ose), f"časová osa: kotva u každé osoby ({len(na_ose)})")
        lista, telo = (re.search(rf'<svg class="{c}".*?</svg>', re.sub(r' data-astro-[^ >]+', "", osa), re.S)[0] for c in ("osa-axis", "osa"))
        lx = lambda svg, trida="": re.findall(rf'<line{trida} x1="([^"]+)"', svg)
        sirka = lambda svg: re.search(r'width="(\d+)"', svg)[1]
        styly = osa + "".join(cti(dist, "_astro", x) for x in os.listdir(os.path.join(dist, "_astro")) if x.endswith(".css"))
        over(lx(lista) and lx(lista) == lx(telo, ' class="osa-grid"') and sirka(lista) == sirka(telo)
             and re.search(r"\.osa-axis\s*\{[^}]*box-sizing:\s*content-box", styly), "časová osa: letopočty v liště sedí na svislé čáry")
        over('class="osa-nastroje"' in osa and osa.count('aria-pressed="false"') > 1 and "jen-tisk" in osa, "časová osa: hledání, výběr rodu a náhrada pro tisk")
        zle = [s for s in data["people"] if (f'href="/osa/#{s}"' in cti(dist, "osoba", s, "index.html")) != (s in na_ose)]
        over(na_ose and not zle, f"odkaz na časovou osu mají právě osoby, které na ní jsou {zle[:3]}")
        lide = data["people"].values()
        over(any(p.get("dolozeno") for p in lide) and not any("doklady" in p for p in lide if p.get("skryto")),
             "značky doložení: počítají se a skryté osoby je nemají")
        predci = cti(dist, "predci", "index.html")
        over("dk-hledat" in predci and 'id="legenda"' in predci, "Předci: značky doložení s legendou")
        zle = [s for s in data["lines"] if 'id="legenda"' not in cti(dist, "rod", s, "index.html")]
        over(data["lines"] and not zle, f"stránky rodů: legenda značek {zle[:3]}")
        prijmeni, p = cti(dist, "prijmeni", "index.html"), data["prijmeni"]
        v_seznamu = [s for x in p["seznam"] for s in x["lide"]]
        over(len(v_seznamu) == len(set(v_seznamu)) and len(v_seznamu) + p["bez"] == len(data["people"]), "Příjmení: každá osoba právě jednou")
        over(v_seznamu and all(f'href="/osoba/{s}/"' in prijmeni for s in v_seznamu) and 'href="/prijmeni/"' in cti(dist, "index.html"),
             "Příjmení: odkazy na osoby a položka v menu")
        najit = cti(dist, "co-najit", "index.html")
        over(data["najit"]["polozky"] and all(f'href="/osoba/{x["slug"]}/"' in najit for x in data["najit"]["polozky"]) and 'href="/co-najit/"' in cti(dist, "index.html"),
             "Co ještě najít: odkazy na osoby a položka v menu")
        mapky = [s for s, x in data["people"].items() if x.get("pins")]
        over(mapky and all(("data-pmap" in cti(dist, "osoba", s, "index.html")) == (s in mapky) for s in data["people"])
             and not any(data["people"][s].get("skryto") for s in mapky), f"mapka míst života ({len(mapky)} osob, skryté ne)")
        seznam = json.loads(cti(dist, "hledat.json"))
        over({x["u"] for x in seznam if x["t"] == "lide"} == {f"/osoba/{s}/" for s in data["people"]} and {x["t"] for x in seznam} == {"lide", "rody", "mista", "pribehy", "dokumenty"},
             f"hledání: v seznamu je každá osoba, rody, místa i příběhy ({len(seznam)})")
        pribeh, kdo = cti(dist, "pribehy", "index.html"), cti(dist, "osoba", "jan-novak-1890", "index.html")
        over("Zdroje (3)" in pribeh and "/zdroj/holice_snatek_vaclav_novak_katerina_rysava_1786/" in pribeh and "Zápisy:" not in pribeh, "příběh: zdroje pod textem")
        over('Píše se o něm' in kdo and 'href="/pribehy/"' in kdo.split("Píše se o něm")[1][:200], "osoba: odkaz na příběh, který ji zmiňuje")
        zle = [s for s in data["people"] for h in [cti(dist, "osoba", s, "index.html")] if any(f'id="{k}"' not in h for k in re.findall(r'class="chip" href="#([^"]+)"', h) or ["-"])]
        over(not zle, f"osoba: odkazy „na této stránce“ vedou na existující oddíly {zle[:3]}")
        zaj = cti(dist, "zajimavosti", "index.html")
        over(zaj.count('class="zaj-tema"') == 3 and zaj.index("Vzorce v rodině") < zaj.index("Nemoci a války") < zaj.index("Další drobnosti")
             and "Téma:" not in zaj and "Řada:" not in zaj and re.search(r'<li><a href="/osoba/jan-novak-1824/">', zaj), "Zajímavosti: výběr po tématech, řada lidí a zbytek na konci")
        over(zaj.count("<div data-polozka ") == len(re.findall(r"(?m)^## ", cti(web, "..", "data", "zajimavosti.md"))), "Zajímavosti: na stránce jsou všechny")
        dok = cti(dist, "dokumenty", "index.html")
        over([dok.index(x) for x in ("Dopisy a vzpomínky", "Úřední doklady", "Kroniky a paměti")] == sorted(dok.index(x) for x in ("Dopisy a vzpomínky", "Úřední doklady", "Kroniky a paměti"))
             and dok.count('class="dok"') == 3 and all(f'id="dok-{d["img"]}"' in dok for d in data["docs"]), "Dokumenty: po druzích, strany v jedné kartě, každý s kotvou")
        over(all(os.path.exists(os.path.join(dist, "img", d["img"] + x + ".jpg")) for d in data["docs"] for x in ("", ".nahled")), "Dokumenty: obrázky i malé náhledy")
        kotvy = [k for k in re.findall(r'href="/zajimavosti/#([^"]+)"', kdo) if f'id="{k}"' not in zaj]
        over(not kotvy and "/zajimavosti/#" in kdo, "osoba: odkaz na zajímavost má kotvu")
        over('id="doba"' in kdo and "Začala první světová válka" in kdo and 'id="doba"' not in cti(dist, "osoba", "petr-novak-1980", "index.html"),
             "osoba: doba, ve které žila; bez úmrtí ne")
        over('class="lpo"' in re.sub(r' data-astro-[^ >]+', "", cti(dist, "index.html")) and "Jakub Novák" in cti(dist, "index.html"), "úvod: linie po otci")
        domy = cti(dist, "domy", "index.html")
        dejiny = json.loads(cti(web, "src", "data", "stavby.json"))["stavby"]
        over('class="filtr"' in domy and all(f'id="{d}"' in domy for d in ("holice-112", "holice-41", "slatinany-5", "dolni-roven-7"))
             and set(re.findall(r'href="/domy/([^/"#]+)/"', domy)) == set(dejiny) == {x for x in os.listdir(os.path.join(dist, "domy")) if os.path.isfile(os.path.join(dist, "domy", x, "index.html"))} and len(dejiny) == 3,
             "Domy: filtr, domy ukázky a odkaz na dějiny u tří z nich")
        umisteni = json.loads(cti(web, "src", "data", "domy.json"))["domy"]
        karty = {d["id"]: domy.split(f'id="{d["id"]}"', 1)[1].split('class="akce"')[0] for d in umisteni}
        zle = [d["id"] for d in umisteni if not all(f'/osoba/{p["slug"]}/' in karty[d["id"]] for p in d["predci"]) or not all(f'/zdroj/{z["key"]}/' in karty[d["id"]] for z in d["zapisy"])
               or (d["zapisy"] and karty[d["id"]].index("/zdroj/") < karty[d["id"]].index("<details"))]
        over(not zle, f"Domy: karta má všechny lidi i zápisy, zápisy sbalené {zle[:3]}")
        dum = {k: re.sub(r' data-astro-[^ >]+', "", cti(dist, "domy", k, "index.html").split("<main", 1)[1].split("</main>")[0]) for k in dejiny}
        text = {k: unescape(h) for k, h in dum.items()}
        zle = [(k, x) for k, s in dejiny.items() for u in s["drzitele"] + s["obyvatele"] + s["udalosti"]
               for x in [u.get("zdroj"), u.get("text"), u.get("name"), u.get("jak"), u.get("role"), u.get("note"), *(f"/zdroj/{z['key']}/" for z in u["zapisy"])] if x and x not in text[k]]
        over(not zle, f"dům: každý člověk, událost, pramen i zápis z dat je na stránce {zle[:3]}")
        over(not any(re.search(r"\b(od|do) (před|po)\b", h) or re.search(r"<h[23][^>]*>\s*</h", h) for h in text.values()), "dům: období slovy a žádný prázdný nadpis")
        over(all(x in text["holice-112"] for x in ("1771–1805", "čp. 96", "Tomáš Vzorek", "Kdo kovárnu postavil?")) and any("Památkově chráněno" in h for h in text.values())
             and all(any(f">{x}</span>" in h for h in text.values()) for x in ("od rodiny", "z literatury", "neznámé")), "dům: čísla v čase, lidé mimo rodokmen, památka, otázky a stavy")
        over('href="/domy/holice-112/"' in cti(dist, "osoba", "jan-novak-1824", "index.html") and "/domy/holice-112/" in {x["u"] for x in seznam}, "osoba a hledání: odkaz na dějiny domu")
        over(all(f"/domy/{k}" in cti(dist, "dum", k, "index.html") for k in dejiny), "dům: stará adresa /dum/ přesměruje")
        over("Ve vsi hořelo" in cti(dist, "osoba", "jan-novak-1824", "index.html"), "osoba: místní událost z web.json")
        zapisy, s_obrazkem = cti(dist, "zapisy", "index.html"), next(r["key"] for r in data["records"] if r["img"])
        prepisy = json.loads(cti(dist, "prepisy.json"))
        over(set(prepisy) == {r["key"] for r in data["records"] if r.get("orig")} and not any(x[0] in zapisy for x in prepisy.values()), "Zápisy: přepisy jsou zvlášť, ne v HTML")
        over(zapisy.count("data-filtr=") == len(data["records"]) and 'class="filtr"' in zapisy, "Zápisy: filtr a každý zápis v něm")
        over("data-prohlizec" in cti(dist, "zdroj", s_obrazkem, "index.html") and 'class="pz"' in cti(dist, "zdroj", s_obrazkem, "index.html"), "zápis: prohlížeč snímku")
        over("/strom/" not in cti(dist, "index.html") and not os.path.exists(os.path.join(dist, "strom")), "stránka Strom není")
        return

    # více přístupů a texty, ve kterých autor napsal název rodu holý
    cesta = os.path.join(projekt, "data", "web.json")
    cfg = json.loads(cti(cesta))
    cfg["pristupy"] = [{"nazev": "Matčina rodina", "odpoved": "eva-ci", "koren": [3]},
                       {"nazev": "Marie", "odpoved": "marie-ci", "koren": ["marie-novakova"]}]
    with open(cesta, "w", encoding="utf-8") as f:
        json.dump(cfg, f, ensure_ascii=False)
    beh(NPM, "run", "data", cwd=web)
    rod = sorted(json.loads(cti(site))["lines"].values(), key=lambda l: l["k"])[0]
    n = rod["name"]
    nastroj("denik.py", "pridej", "--datum", "2026-11-14", "--zdroj-typ", "archiv", "--zdroj", "ARON, Dolní Lhota, sign. 1",
            "--rozsah", "sn. 1–5", "--hledano", f"křest v rodu {n}", "--vysledek", "nalezeno", "--nalez", f"Rod {n} v Holicích.")
    nastroj("otazky.py", "pridej", "--druh", "rodina", "--rod", rod["k"], "--otazka", f"Je doma oddací list rodu {n}?", "--proc", "Pomohl by.")
    nastroj("otazky.py", "potvrd", "1", "--kdo", "správce webu")
    # „Co je nového“: dvě vydání se vším, co v ukázce je (projekt bez gitu ukáže uložené soupisy)
    soupis = json.loads(beh(*PY, "-c", "import sys, json; sys.path.insert(0, 'tools'); import vydani; s = vydani.stav('data'); "
                            "print(json.dumps(vydani.rozdil(dict(s, osoby={}, zapisy=set(), dokumenty=set(), otazky=set(), zajimavosti=set()), s)))", cwd=projekt))
    os.makedirs(os.path.join(projekt, "data", "vydani"))
    for den in ("2026-01-02", "2026-02-03"):
        with open(os.path.join(projekt, "data", "vydani", den + ".json"), "w", encoding="utf-8") as f:
            json.dump(dict(soupis, datum=den, druh="vydani"), f)
    beh(NPM, "run", "build", cwd=web)
    over(os.path.isfile(os.path.join(dist, "prihlaseni.html")), "přihlašovací stránka")
    verze = sorted(os.listdir(os.path.join(dist, "_p")))
    over({"vse", "matcina-rodina", "marie"} <= set(verze), f"verze přístupů: {', '.join(verze)}")
    for v in ("vse", "matcina-rodina", "marie"):
        over(os.path.isfile(os.path.join(dist, "_p", v, "index.html")), f"{v}: úvodní stránka")
    beh("node", "scripts/over_css.mjs", cwd=web)
    odkazy()
    cizi = [os.path.join(d, f) for d, _, fs in os.walk(os.path.join(dist, "_p", "matcina-rodina")) for f in fs
            if f.endswith(".html") and "Václav Novák" in cti(d, f)]
    over(not cizi, "otcova větev ve verzi matky není")
    matka = cti(dist, "_p", "matcina-rodina", "domy", "index.html")
    dum_matky = os.path.join(dist, "_p", "matcina-rodina", "domy")
    domy_matky = [d for d in os.listdir(dum_matky) if os.path.isfile(os.path.join(dum_matky, d, "index.html"))]
    over("dolni-roven-7" not in domy_matky + os.listdir(os.path.join(dist, "_p", "matcina-rodina", "dum")) and "slatinany-5" in domy_matky
         and not any(x in cti(dum_matky, d, "index.html") for d in domy_matky for x in ("Ryšav", "Smrtí Jana", "Tomáš Vzorek")), "dům: verze matky nemá stránky, lidi ani texty z otcovy strany")
    over(not any(x in matka for x in ("Ryšav", "Smrtí Jana", "Tomáš Vzorek", "dolni-roven-7")) and "Mlýn Kučerových" in matka, "Domy: verze matky nemá domy, lidi ani texty z otcovy strany")
    lide = {v: {x["u"] for x in json.loads(cti(dist, "_p", v, "hledat.json")) if x["t"] == "lide"} for v in ("vse", "matcina-rodina")}
    over(lide["matcina-rodina"] < lide["vse"] and "Václav Novák" not in cti(dist, "_p", "matcina-rodina", "hledat.json"), "seznam pro hledání má jen osoby přístupu")
    over(all(cti(dist, "_p", v, "index.html").count("rod-znak") == len(re.findall("rod-znak", re.sub(r"<svg.*?</svg>", "", cti(dist, "_p", v, "index.html"), flags=re.S))) for v in lide),
         "úvod přístupu: vějíř bez značek rodů uvnitř obrázku")
    cizi_zapis = "holice_snatek_vaclav_novak_katerina_rysava_1786"   # ve zdrojích příběhu, ale z otcovy větve
    over(not any(cizi_zapis in x.read_text(encoding="utf-8") for x in (Path(dist) / "_p" / "matcina-rodina").rglob("*") if x.suffix in (".html", ".json")),
         "zápis cizí větve ze zdrojů příběhu se do verze matky nedostane")
    over('href="/prijmeni/"' in cti(dist, "_p", "matcina-rodina", "index.html"), "Příjmení jsou i ve verzi přístupu")
    for v in verze:   # názvy rodů přístupu mají jiná data, proto jim --site chybí
        out = kontrola_webu(os.path.join(dist, "_p", v), "--site", site if v == "vse" else os.path.join(tmp, "neni.json"),
                            "--data", os.path.join(projekt, "data"))
        if v == "vse":
            m = re.search(r"(\d+) vztahů a účastí v zápisech ověřeno z obou stran", out)
            over(m and int(m[1]) > 50, "vztahy a účasti v zápisech jsou na webu z obou stran")
    for stranka in ("denik", "hledame"):
        html = cti(dist, "_p", "vse", stranka, "index.html")
        over(f'<a href="/rod/{rod["slug"]}/">{n}</a>' in html, f"{stranka}: název rodu je značka")
        over(not re.search(rf"rodu\s+{re.escape(n)}\b(?![^<]*</a>)", html), f"{stranka}: holý název rodu nikde")
    over(f'style="background:{rod["color"]}"' in cti(dist, "_p", "vse", "denik", "index.html"), "značka má barvu rodu")
    html = cti(dist, "_p", "marie", "denik", "index.html")
    over("Dolní Lhota, sign. 1" in cti(dist, "_p", "vse", "denik", "index.html") and "Dolní Lhota, sign. 1" not in html
         and "Deník v této verzi webu není" in html and "/denik/" not in cti(dist, "_p", "marie", "hledame", "index.html"),
         "deník vidí jen správce, přístup bez práva denik ani odkaz na něj")
    nove = {v: cti(dist, "_p", v, "novinky", "index.html") for v in verze}
    zapisu = {v: nove[v].count('href="/zdroj/') for v in verze}
    over("3. 2. 2026" in nove["vse"] and 'href="/novinky/2026-01-02/"' in nove["vse"] and 'href="/novinky/"' in cti(dist, "_p", "vse", "index.html")
         and "2. 1. 2026" in cti(dist, "_p", "vse", "novinky", "2026-01-02", "index.html"), "Co je nového: nejnovější vydání, odkaz na předchozí a menu")
    over(0 < zapisu["matcina-rodina"] < zapisu["vse"], f"Co je nového: přístup vidí jen své zápisy ({zapisu})")
    for v in ("vse", "matcina-rodina"):
        kotvy = re.findall(r'href="/zajimavosti/#([^"]+)"[^>]*>([^<]+)</a>', nove[v])
        html = cti(dist, "_p", v, "zajimavosti", "index.html")
        over(kotvy and "/zajimavosti/\"" not in nove[v].split("<main", 1)[-1].split("</main>")[0]
             and all(re.search(rf'<h2 id="{re.escape(k)}">{re.escape(t)}', html) for k, t in kotvy),
             f"Co je nového ({v}): odkaz vede na svou zajímavost ({len(kotvy)})")
    over(os.path.isdir(os.path.join(dist, "_p", "vse", "pagefind")), "vyhledávání (pagefind)")


if __name__ == "__main__":
    if sys.argv[1:] not in (["zaklad"], ["pristupy"]):
        sys.exit(__doc__)
    tmp = tempfile.mkdtemp(prefix="ukazkovy_web_")
    try:
        main(tmp, sys.argv[1])
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
