#!/usr/bin/env python3
"""Vydání webu: co přibylo od posledního ostrého nasazení (stránka „Co je nového“). Opírá se o git projektu.

Co je venku, říká štítek web-RRRR-MM-DD na commitu, ze kterého se nasazovalo. Co přibylo, drží data/vydani/RRRR-MM-DD.json –
jen klíče; stránku z nich skládá export při každém sestavení znovu, podle dnešních dat a práv přístupu.

Použití (z kořene projektu):
  python3 -I tools/vydani.py prehled                 co přibylo od posledního vydání (jen výpis, i s žijícími)
  python3 -I tools/vydani.py oprava                  příští ostré nasazení je oprava: „Co je nového“ se nezmění a co přibylo,
                                                     ukáže až další vydání; zruší se příkazem  oprava --zrusit
  python3 -I tools/vydani.py stitek --commit <commit> --datum RRRR-MM-DD
                                                     zpětně označí dřívější ostré nasazení
Samo při nasazení (web/scripts):
  vydani.py pred      před sestavením: zastaví se na neuložených datech, připraví a uloží soupis novinek
  vydani.py stitek    po úspěšném nahrání: štítek na commit, který se sestavoval (u Apache až po nahrání uživatelem)
"""
import os as _os, sys as _sys; _sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__))); from prikazy import prikaz  # noqa: E402 – příkazy podle systému (tools/prikazy.py)
__doc__ = prikaz(__doc__)
import datetime, glob, io, json, os, re, shutil, subprocess, sys, tarfile, tempfile
from soubory import zapis_json  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SLOZKA = os.path.join(ROOT, "data", "vydani")
ZNACKA = os.path.join(ROOT, "pracovni", ".vydani_commit")   # commit, ze kterého se právě nasazuje
JMENO = re.compile(r"(\d{4}-\d\d-\d\d)(?:-(\d+))?")
SEZNAMY = ("osoby", "zapisy", "dokumenty", "pribehy", "zajimavosti", "otazky")
NAZVY = dict(osoby="nové osoby", dolozeno="osoby s nově doloženým údajem", zapisy="zápisy", dokumenty="dokumenty a fotky",
             pribehy="příběhy", zajimavosti="zajímavosti", otazky="vyřešené otázky")
# bádání, soupisy vydání a výstup exportu (mění se až při sestavení) nasazení nezdržují
BEZ_KONTROLY = ("data/STAV.md", "data/ukoly.md", "data/k_navratu.md", "data/poznamky_pro_skill.md", "data/vydani/", "data/domy/chybi.txt", "web/src/data/stavby.json")
UKAZAT = 3   # kolik vydání web ukazuje


# --- git ---

def git(*a, binarne=False):
    r = subprocess.run(["git", "-C", ROOT, "-c", "core.quotepath=off", *a], capture_output=True)
    if r.returncode:
        raise RuntimeError(r.stderr.decode("utf-8", "replace").strip() or f"git {a[0]} selhal")
    return r.stdout if binarne else r.stdout.decode("utf-8", "replace")


def ma_git():
    """Je projekt sám repozitářem? (Složka uvnitř cizího repozitáře se nepočítá.)"""
    if not shutil.which("git"):
        return False
    try:
        return os.path.samefile(git("rev-parse", "--show-toplevel").strip(), ROOT)
    except (RuntimeError, OSError):
        return False


def _poradi(jmeno):
    m = JMENO.fullmatch(jmeno)
    return (m[1], int(m[2] or 1))


def stitky():
    """[(jméno bez „web-“, druh)] od nejstaršího; druh = vydani / oprava (první slovo popisu štítku)."""
    out = []
    for r in git("for-each-ref", "refs/tags/web-*", "--format=%(refname:strip=2)%09%(contents:subject)").splitlines():
        stitek, _, popis = r.partition("\t")
        if JMENO.fullmatch(stitek[4:]):
            out.append((stitek[4:], "oprava" if popis.startswith("oprava") else "vydani"))
    return sorted(out, key=lambda x: _poradi(x[0]))


def soupisy():
    """[(jméno, soupis)] z data/vydani od nejstaršího."""
    out = []
    for p in glob.glob(os.path.join(SLOZKA, "*.json")):
        jmeno = os.path.basename(p)[:-5]
        if JMENO.fullmatch(jmeno):
            with open(p, encoding="utf-8-sig") as f:
                out.append((jmeno, json.load(f)))
    return sorted(out, key=lambda x: _poradi(x[0]))


# --- porovnání ---

def stav(data):
    """Co je v datech (složka data/): klíče osob, zápisů, dokumentů… Obě doby počítá tenhle kód, ne tehdejší nástroje."""
    import doklady, ucastnici
    import export_web as ew

    def nacti(jmeno, jinak):
        p = os.path.join(data, jmeno)
        if not os.path.exists(p):
            return jinak
        with open(p, encoding="utf-8-sig") as f:
            return f.read() if jmeno.endswith((".md", ".py")) else json.load(f)
    ns = {}
    exec(nacti("osoby.py", ""), ns)
    for n, d in (("P", {}), ("SAME", {}), ("RODINA", {}), ("SIDE", []), ("PARTNERI", []), ("ISSUES", [])):
        ns.setdefault(n, d)
    zaznamy = nacti("zaznamy.json", [])
    ucastnici.dopln_r(ns, zaznamy)
    zap = {z["klic"]: dict(key=z["klic"], kind=ew.druh_zapisu(z)[0], index=ew.druh_zapisu(z)[1], date=z.get("datum", "")) for z in zaznamy}
    osoby = {}
    for k, o in [*((k, o) for k, o in ns["P"].items() if k not in ns["SAME"] and not ew.placeholder(o)), *ns["RODINA"].items()]:
        r = [x for x in o.get("r", []) if x in zap]
        d = doklady.stav({"y": o.get("y", ""), "f": o.get("f", [])}, [zap[x] for x in r], o.get("_role"), rodina=True)
        osoby[str(k)] = dict(n=o.get("n", ""), y=o.get("y", ""), ged=o.get("uid") or o.get("ged"), r=set(r),
                             zije=ew.zijici(o.get("y"), o.get("note"), o.get("f", [])), ano=[x for x, s in d.items() if s == "ano"])
    pribehy = [os.path.basename(p)[:-3] for p in glob.glob(os.path.join(data, "pribehy", "*.md"))]
    return dict(osoby=osoby, zapisy=set(zap), dokumenty={d["img"] for d in nacti("dokumenty.json", []) if d.get("img")},
                pribehy=set(pribehy) or ({""} if nacti("pribeh.md", "").strip() else set()),
                zajimavosti=set(nadpisy(nacti("zajimavosti.md", ""))),
                otazky={i["title"] for i in ew.issue_rows(ns["ISSUES"], lambda k: None, lambda k: None) if i["stav"] == "vyřešeno"})


def nadpisy(md):
    return [n.strip() for n in re.findall(r"(?m)^## (.+)$", re.sub(r"<!--.*?-->", "", md, flags=re.S))]


def stav_stitku(jmeno):
    """Stav dat na commitu štítku."""
    with tempfile.TemporaryDirectory(prefix="vydani_") as d:
        with tarfile.open(fileobj=io.BytesIO(git("archive", "--format=tar", f"refs/tags/web-{jmeno}", "data", binarne=True))) as t:
            for m in t:
                if m.isfile() and re.fullmatch(r"data/(osoby\.py|(zaznamy|dokumenty)\.json|(zajimavosti|pribeh)\.md|pribehy/[^/\\]+\.md)", m.name):
                    cil = os.path.join(d, *m.name.split("/"))
                    os.makedirs(os.path.dirname(cil), exist_ok=True)
                    with open(cil, "wb") as f:
                        f.write(t.extractfile(m).read())
        return stav(os.path.join(d, "data"))


def rozdil(pred, po):
    """Soupis novinek: co je v „po“ a nebylo v „pred“. Osoba, která jen změnila číslo nebo zkratku, nová není."""
    stare, nove = pred["osoby"], po["osoby"]

    def tyz(a, b):   # stejný klíč: jiná osoba je to, jen když nesedí jméno, roky ani zápisy (nahrazený chybný předek)
        return a["n"] == b["n"] or a["y"] == b["y"] or bool(a["r"] & b["r"])

    def presunuty(a, b):
        return bool(a["ged"] and a["ged"] == b["ged"]) or a["n"] == b["n"] and (a["y"] == b["y"] or bool(a["r"] & b["r"]))
    protejsek = {k: k for k, o in nove.items() if k in stare and tyz(stare[k], o)}
    volne = [k for k in stare if k not in protejsek]
    for k, o in nove.items():
        if k not in protejsek:
            s = next((s for s in volne if presunuty(stare[s], o)), None)
            if s is not None:
                protejsek[k] = s
                volne.remove(s)
    dolozeno = {}
    for k, s in protejsek.items():
        if nova := [d for d in nove[k]["ano"] if d not in stare[s]["ano"]]:
            dolozeno[k] = nova
    out = dict(osoby=[k for k in nove if k not in protejsek], dolozeno=dolozeno)
    out.update({n: sorted(po[n] - pred[n]) for n in SEZNAMY[1:]})
    return out


def prazdny(s):
    return not any(s.get(n) for n in NAZVY)


def _obsah(s):
    return {n: s.get(n) or ({} if n == "dolozeno" else []) for n in NAZVY}


def situace():
    """dict(posledni, nepotvrzeny, hotove, novinky), nebo None bez gitu či bez štítku. nepotvrzeny = připravený soupis, který
    ještě nemá štítek; novinky = rozdíl dnešních dat proti poslednímu vydání (opravy se přeskakují)."""
    if not ma_git():
        return None
    st = stitky()
    vydani = [j for j, d in st if d == "vydani"]
    if not vydani:
        return None
    oznacene, vse = {j for j, _ in st}, soupisy()
    cekaji = [(j, s) for j, s in vse if j not in oznacene and _poradi(j) > _poradi(st[-1][0])]
    return dict(posledni=vydani[-1], nepotvrzeny=cekaji[-1] if cekaji else None,
                hotove=[(j, s) for j, s in vse if (j, s) not in cekaji and s.get("druh") != "oprava"],
                novinky=rozdil(stav_stitku(vydani[-1]), stav(os.path.join(ROOT, "data"))))


def pro_web():
    """Vydání pro export od nejnovějšího: [(jméno nebo None = připravované, soupis)], nejvýš UKAZAT."""
    try:
        s = situace()
    except (RuntimeError, OSError, tarfile.TarError) as e:
        print(f"POZOR: novinky pro web nejde spočítat ({e}); web ukáže jen dřívější vydání")
        s = None
    if s is None:   # bez štítků nejde poznat, co je venku: jen uložené soupisy
        return [(j, x) for j, x in reversed(soupisy()) if x.get("druh") != "oprava"][:UKAZAT]
    out = list(reversed(s["hotove"]))
    ceka = s["nepotvrzeny"]
    if not prazdny(s["novinky"]) and not (ceka and ceka[1].get("druh") == "oprava"):
        out.insert(0, (ceka[0] if ceka and _obsah(ceka[1]) == _obsah(s["novinky"]) else None, s["novinky"]))
    return out[:UKAZAT]


# --- příkazy ---

def datum_cesky(jmeno):
    r, m, d = JMENO.fullmatch(jmeno)[1].split("-")
    return f"{int(d)}. {int(m)}. {r}"


def _volne_jmeno(datum, obsazena):
    n, jmeno = 1, datum
    while jmeno in obsazena:
        n += 1
        jmeno = f"{datum}-{n}"
    return jmeno


def souhrn(s):
    return ", ".join(f"{NAZVY[n]}: {len(s[n])}" for n in NAZVY if s.get(n)) or "nic nového"


def cmd_prehled():
    s = situace()
    if s is None:
        sys.exit(prikaz("Ostré nasazení ještě nemá štítek (nebo projekt není v gitu), není s čím porovnat. Dřívější nasazení označíš "
                        "zpětně: python3 -I tools/vydani.py stitek --commit <commit> --datum RRRR-MM-DD"))
    ted = stav(os.path.join(ROOT, "data"))["osoby"]
    nov = s["novinky"]
    print(f"Od vydání {datum_cesky(s['posledni'])}: {souhrn(nov)}")
    popis = lambda k: f"{ted[k]['n']} {ted[k]['y']}".strip() + (" – žijící, na webu jen správci" if ted[k]["zije"] else "")
    for n in NAZVY:
        for k in list(nov[n])[:40]:
            print(f"  {NAZVY[n]}: " + (popis(k) if n in ("osoby", "dolozeno") else k or "příběh")
                  + (f" ({', '.join(nov[n][k])})" if n == "dolozeno" else ""))
        if len(nov[n]) > 40:
            print(f"  … a dalších {len(nov[n]) - 40}")
    if s["nepotvrzeny"] and s["nepotvrzeny"][1].get("druh") == "oprava":
        print("Příští nasazení je označené jako oprava: „Co je nového“ se nezmění.")


def _smaz_nepotvrzene(krome=None):
    oznacene = {j for j, _ in stitky()}
    for j, _ in soupisy():
        if j not in oznacene and j != krome:
            os.remove(os.path.join(SLOZKA, j + ".json"))


def _uloz_soupisy(zprava):
    if git("status", "--porcelain", "--", "data/vydani").strip():
        git("add", "-A", "--", "data/vydani")
        git("commit", "-q", "-m", zprava, "--", "data/vydani")


def _chybi_stitky(st):
    """Soupisy vydání bez jediného štítku = projekt z jiného počítače; bez štítků by se smazaly jako nepotvrzené."""
    if not st and soupisy():
        sys.exit("CHYBA: data/vydani má soupisy vydání, ale v gitu chybí štítky web-…  Přenes je z počítače, odkud se nasazovalo "
                 "(tam git push --tags, tady git fetch --tags), nebo poslední nasazení označ příkazem stitek --commit … --datum …")


def cmd_oprava(zrusit=False):
    st = stitky() if ma_git() else []
    _chybi_stitky(st)
    if not st:
        sys.exit("Ostré nasazení ještě nemá štítek, není co opravovat.")
    _smaz_nepotvrzene()
    if zrusit:
        print("Příští ostré nasazení bude řádné vydání s novinkami.")
        return
    jmeno = _volne_jmeno(datetime.date.today().isoformat(), {j for j, _ in st})
    os.makedirs(SLOZKA, exist_ok=True)
    zapis_json(os.path.join(SLOZKA, jmeno + ".json"), dict(datum=jmeno[:10], druh="oprava"))
    print("Příští ostré nasazení je oprava: „Co je nového“ zůstane, jak je.")


def cmd_pred():
    """Před sestavením ostrého webu."""
    if os.path.exists(ZNACKA):
        os.remove(ZNACKA)
    if not ma_git():
        print("vydání: projekt není v gitu, stránka „Co je nového“ se nepovede (nasazení to nebrání)")
        return
    st = stitky()
    _chybi_stitky(st)
    radky = [r[3:].strip('"') for r in git("status", "--porcelain", "--untracked-files=all", "--no-renames", "--", "data", "vyrezy", "zdroje", "web").splitlines()]
    neulozene = [p for p in radky if not p.startswith(BEZ_KONTROLY)]
    if neulozene:
        sys.exit("CHYBA: neuložené změny v tom, co jde na web – štítek vydání by ukazoval na něco jiného, než je venku. Ulož je do gitu "
                 "a nasaď znovu:\n  " + "\n  ".join(neulozene[:15]) + (f"\n  … a dalších {len(neulozene) - 15}" if len(neulozene) > 15 else ""))
    try:
        s = situace()
        if s is None:
            print("vydání: první nasazení se štítkem, „Co je nového“ se začne plnit příštím vydáním")
        elif s["nepotvrzeny"] and s["nepotvrzeny"][1].get("druh") == "oprava":
            _smaz_nepotvrzene(krome=s["nepotvrzeny"][0])
            print("vydání: oprava, „Co je nového“ se nemění")
        else:
            print(f"vydání: od {datum_cesky(s['posledni'])} {souhrn(s['novinky'])}")
            _smaz_nepotvrzene()
            if not prazdny(s["novinky"]):
                jmeno = _volne_jmeno(datetime.date.today().isoformat(), {j for j, _ in st})
                os.makedirs(SLOZKA, exist_ok=True)
                zapis_json(os.path.join(SLOZKA, jmeno + ".json"), dict(datum=jmeno[:10], druh="vydani", od=s["posledni"], **s["novinky"]))
        _uloz_soupisy("Vydání webu: soupis novinek")
        commit = git("rev-parse", "--verify", "HEAD").strip()
    except RuntimeError as e:
        sys.exit(f"CHYBA: přípravu vydání zastavil git: {e}")
    os.makedirs(os.path.dirname(ZNACKA), exist_ok=True)
    with open(ZNACKA, "w", encoding="utf-8") as f:
        f.write(commit)


def cmd_stitek(commit=None, datum=None):
    """Po nahrání: štítek na commit, ze kterého se sestavovalo; se zadaným commitem a datem zpětně."""
    if not ma_git():
        return
    st = stitky()
    obsazena = {j for j, _ in st}
    if commit:
        if not datum or not JMENO.fullmatch(datum) or datum > datetime.date.today().isoformat():
            sys.exit("Zpětný štítek potřebuje --datum RRRR-MM-DD, které už bylo.")
        jmeno, druh = _volne_jmeno(datum, obsazena), "vydani"
    else:
        if not os.path.exists(ZNACKA):
            sys.exit("Není co označit: žádné ostré nasazení neběželo (vydani.py pred), nebo už štítek má.")
        with open(ZNACKA, encoding="utf-8") as f:
            commit = f.read().strip()
        ceka = [(j, s) for j, s in soupisy() if j not in obsazena]
        jmeno = ceka[-1][0] if ceka else _volne_jmeno(datetime.date.today().isoformat(), obsazena)
        # bez novinek (nebo „oprava“) se nemění ani vydání, se kterým se příště porovnává; první štítek je vždy vydání
        druh = "vydani" if ceka and ceka[-1][1].get("druh") != "oprava" or not st else "oprava"
    try:
        git("-c", "tag.gpgSign=false", "tag", "-a", f"web-{jmeno}", "-m", f"{druh}: ostrý web {datum_cesky(jmeno)}", commit + "^{commit}")
    except RuntimeError as e:
        sys.exit(f"POZOR: web je venku, ale štítek web-{jmeno} se nepovedl: {e}")
    if os.path.exists(ZNACKA) and not datum:
        os.remove(ZNACKA)
    print(f"štítek web-{jmeno} ({druh})")


def main(a):
    for s in (sys.stdout, sys.stderr):
        if hasattr(s, "reconfigure"):
            s.reconfigure(encoding="utf-8", errors="replace")
    if a == ["prehled"]:
        cmd_prehled()
    elif a in (["oprava"], ["oprava", "--zrusit"]):
        cmd_oprava(len(a) == 2)
    elif a == ["pred"]:
        cmd_pred()
    elif a == ["stitek"]:
        cmd_stitek()
    elif len(a) == 5 and a[0] == "stitek" and {a[1], a[3]} == {"--commit", "--datum"}:
        v = {a[1]: a[2], a[3]: a[4]}
        cmd_stitek(v["--commit"], v["--datum"])
    else:
        print(__doc__)
        return 0 if a in (["-h"], ["--help"]) else 2
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
