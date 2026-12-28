#!/usr/bin/env python3
"""Všechny testy skillu jedním příkazem, výchozí běh paralelně (doma i na GitHubu). Bez sítě kromě npm ci ukázkového webu.

  python -X utf8 scripts/testy.py               všechno
  python -X utf8 scripts/testy.py --zmenene     jen testy dotčené neodeslanými změnami (rychlá kontrola, ne místo celé sady)
  python -X utf8 scripts/testy.py --od=COMMIT   (GitHub) od otestovaného commitu změny jen v návodech = jen testy, které je čtou; jinak vše
  python -X utf8 scripts/testy.py mapa zapis    jen části, které mají v názvu některé ze slov
      --postupne     po jednom (hledání chyby, která závisí na souběhu)
      --vlaken N     kolik částí najednou (výchozí polovina jader, nejvýš 8; na GitHubu všechna jádra)
      --seznam       jen vypíše části

Části: každý skills/rodokmen/tests/test_*.py (unittest) se najde sám, skripty z tests/ jsou v SKRIPTY níže – soubor, který
tam chybí, je chyba. Části z NA_CAS měří skutečné rozestupy dotazů, proto běží po jedné až po ostatních (od 8 jader smí
zároveň dobíhat sestavení webu).
"""
import concurrent.futures as cf
import glob, json, os, re, shutil, signal, subprocess, sys, tempfile, time

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
S, T = "skills/rodokmen", "skills/rodokmen/tools"
SKRIPTY = {   # skript → argumenty
    "chronologie/test_chronologie": [], "datumy/test_datumy": [], "web/test_uvod": [], "web/test_chrono": [f"{T}/export_web.py"],
    "rodiny/test_rodiny": [f"{T}/rodiny.py"], "rejstrik/test_rejstrik": [], "kontrola/test_cisla": [f"{T}/kontrola.py"],
    "kontrola/test_pohlavi": [f"{T}/kontrola.py"], "mista/test_mista": [T], "brzda/test_brzda": [f"{T}/slusne.py"],
    "brzda/test_mezipamet": [T], "brzda/test_hlidac": [S], "brzda/test_hook_windows": [S], "brzda/test_prohlizec": [T],
    "brzda/test_curl": [f"{T}/slusne.py"], "brzda/test_stav": [T], "aktualizace/test_aktualizace": [S], "anno/test_ztraty": [T], "portafontium/test_obec": [T],
    "portafontium/test_scitani": [T], "portafontium/test_amtsbuch": [T], "mapa/test_sloupce": [T], "mapa/test_mapa": [],
    "verze/test_verze": [S], "folio/test_folio": [T], "gedcom/test_ged_export": [T], "gedcom/test_ged_vazba": [T],
    "web/test_overit": [S], "web/test_apache": [S], "web/test_cloudflare": [S], "web/test_nginx": [S], "web/test_ramecky": [],
    "graf/test_graf": [f"{T}/graf.py"], "drobne/test_drobne": [], "ahmp_odkaz/test_ahmp_odkaz": [],
    "aron/test_aron_link": [S], "cintoriny/test_cintoriny": [], "ebadatelna/test_ebadatelna": [], "fary/test_fary": [],
    "ged_import/test_ged_import": [], "knihy/test_knihy": [], "kontrola/test_denik": [], "kontrola/test_retez": [f"{T}/kontrola.py"],
    "kramerius/test_kramerius": [], "roky/test_roky": [], "zayt/test_zayt": [], "pozvanky/test_pozvanky": [],
    "pozvanky/test_prihlaseni": [], "brno/test_brno_encyklopedie": [T], "mauthausen/test_mauthausen": [T], "obeti/test_obeti": [T],
    "souhlas/test_souhlas": [T], "arolsen/test_arolsen": [T], "smoke/test_smoke_test": [T], "zapis/test_svazek": [T],
    "zadosti/test_mailto": [T], "vyrez/test_kontrast": [T],
}
PRES_BRZDU = ("brzda/test_brzda", "brzda/test_mezipamet", "brzda/test_hlidac")   # pouští se obalem slusne.py
BEZ_I = ("chronologie/test_chronologie",)
WEB = {"web/ukazkovy_web zaklad": "zaklad", "web/ukazkovy_web pristupy": "pristupy"}   # npm ci a sestavení, minuty
MAGICK = ("web/test_ramecky", "vyrez/test_kontrast")   # skripty, které bez ImageMagicku nejdou (unittesty se přeskočí samy)
NA_CAS = ("brzda/test_brzda", "brzda/test_stav", "test_slusne")
NAVODY = ("test_agenti", "test_kompatibilita", "test_prohlizec", "test_reference_metodika", "test_skill_md")   # čtou návody repozitáře
NAVOD_RE = re.compile(rf"[^/]+\.md|(analyza|docs|agents|{S}/reference|tests/[^/]+)/[^/]+\.md|{S}/SKILL\.md")   # ne template/: to je obsah projektu
DLOUHE = (*WEB, "test_pristupy", "brzda/test_hlidac", "test_oprava", "test_brana_zapojeni", "test_brana")   # první, než jsou změřené časy
CASY = os.path.join(tempfile.gettempdir(), "rodokmen_testy_casy.json")
LIMIT = 900   # s na jednu část


def magick():
    return shutil.which("magick") or glob.glob(r"C:\Program Files\ImageMagick*\magick.exe") or (os.name != "nt" and shutil.which("convert"))


def casti():
    """{název: (příkaz, soubor testu)}; chyba, když skript z tests/ v seznamu chybí nebo přebývá."""
    py = [sys.executable, "-X", "utf8"]
    out = {}
    for n, arg in SKRIPTY.items():
        obal = [f"{T}/slusne.py"] if n in PRES_BRZDU else []
        out[n] = (py + ([] if n in BEZ_I else ["-I"]) + obal + [f"tests/{n}.py"] + arg, f"tests/{n}.py")
    for n, cast in WEB.items():
        out[n] = (py + ["tests/web/ukazkovy_web.py", cast], "tests/web/ukazkovy_web.py")
    for p in sorted(glob.glob("tests/*/*.test.mjs")):
        p = p.replace("\\", "/")
        out[p[6:-4]] = (["node", "--test", p], p)
    for p in sorted(glob.glob(f"{S}/tests/test_*.py")):
        m = os.path.basename(p)[:-3]
        out[m] = (py + ["-W", "ignore", "-m", "unittest", "discover", "-s", f"{S}/tests", "-p", m + ".py"], f"{S}/tests/{m}.py")
    na_disku = {p.replace("\\", "/")[6:-3] for p in glob.glob("tests/*/test_*.py")}
    if rozdil := sorted(na_disku ^ set(SKRIPTY)):
        sys.exit("CHYBA: SKRIPTY ve scripts/testy.py nesedí se soubory v tests/: " + ", ".join(rozdil))
    return out


def git(*a):
    r = subprocess.run(["git", "-c", "core.quotepath=off", *a], capture_output=True, text=True, encoding="utf-8")
    return r.stdout.splitlines() if r.returncode == 0 else []


def zmenene(vse):
    """Části dotčené změnami proti origin/main: změněné testy a testy, které zmiňují změněný soubor. Šablona, pomůcky testů
    a spouštěč se týkají všeho."""
    soubory = set(git("diff", "--name-only", "origin/main")) | set(git("ls-files", "--others", "--exclude-standard"))
    if siroke := [p for p in soubory if p.startswith((f"{S}/template/", "scripts/testy.py")) or p.endswith("tests/pomocne.py")]:
        print(f"změna se týká všech testů ({siroke[0]})")
        return set(vse)
    jmena = {os.path.basename(p) for p in soubory if p.startswith(f"{S}/")}
    jmena |= {j[:-3] for j in jmena if j.endswith(".py")}
    vzor = re.compile(r"\b(" + "|".join(map(re.escape, sorted(jmena, key=len, reverse=True))) + r")\b") if jmena else None
    out = set()
    for n, (_, soubor) in vse.items():
        with open(soubor, encoding="utf-8") as f:
            if soubor in soubory or vzor and vzor.search(f.read()):
                out.add(n)
    return out


def jen_navody(commit):
    """Změnily se od otestovaného commitu jen návody? Neznámý commit (nebo žádný) = ne, ať běží všechno."""
    if not re.fullmatch(r"[0-9a-f]{40}", commit):
        return False
    r = subprocess.run(["git", "-c", "core.quotepath=off", "diff", "--name-only", "--no-renames", commit, "HEAD"],
                       capture_output=True, text=True, encoding="utf-8")
    return r.returncode == 0 and all(NAVOD_RE.fullmatch(p) for p in r.stdout.splitlines())


def ukonci(p):
    """Zastaví část i s procesy, které spustila."""
    if os.name == "nt":
        subprocess.run(["taskkill", "/PID", str(p.pid), "/T", "/F"], capture_output=True)
    else:
        try:
            os.killpg(p.pid, signal.SIGKILL)
        except OSError:
            pass


def pust(nazev, prikaz, env):
    """(název, v pořádku, výstup, sekundy)"""
    kw = {"start_new_session": True} if os.name != "nt" else {}
    if os.name == "nt" and not os.environ.get("CI") and nazev not in NA_CAS:
        kw["creationflags"] = subprocess.BELOW_NORMAL_PRIORITY_CLASS   # počítač zůstane použitelný; měření času má přednost před sestavením webu vedle něj
    t = time.time()
    p = subprocess.Popen(prikaz, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL, env=env, **kw)
    try:
        out, _ = p.communicate(timeout=LIMIT)
    except subprocess.TimeoutExpired:
        ukonci(p)
        out = p.communicate()[0] + f"\nčást neskončila do {LIMIT} s".encode()
    text = out.decode("utf-8", "replace")
    ok = p.returncode == 0 and not re.search(r"^Ran 0 tests", text, re.M)
    return nazev, ok, text, time.time() - t


def nacti_casy():
    try:
        with open(CASY, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def main(a):
    for s in (sys.stdout, sys.stderr):
        if hasattr(s, "reconfigure"):
            s.reconfigure(encoding="utf-8", errors="replace")
    os.chdir(REPO)
    if {"-h", "--help"} & set(a):
        print(__doc__)
        return 0
    jader = os.cpu_count() or 2
    vlaken = jader if os.environ.get("CI") else max(2, min(8, jader // 2))
    if "--vlaken" in a:
        i = a.index("--vlaken")
        vlaken, a = max(1, int(a[i + 1])), a[:i] + a[i + 2:]
    postupne = "--postupne" in a
    od = next((x[5:] for x in a if x.startswith("--od=")), None)
    a = [x for x in a if not x.startswith("--od=")]
    neznam = [x for x in a if x.startswith("-") and x not in ("--postupne", "--zmenene", "--seznam")]
    if neznam:
        sys.exit(f"neznámá volba {' '.join(neznam)} (--help)")
    vse = casti()
    vyber = zmenene(vse) if "--zmenene" in a else set(vse)
    if od is not None:
        if jen_navody(od):
            print(f"od otestovaného {od[:7]} se změnily jen návody: běží testy, které je čtou")
            vyber &= set(NAVODY)
        else:
            print("běží všechno" + (f" (od {od[:7]} se změnily i nástroje, šablona nebo testy)" if od else ""))
    if slova := [x for x in a if not x.startswith("-")]:
        vyber = {n for n in vyber if any(s in n for s in slova)}
    preskocene = [n for n in MAGICK if n in vyber] if not magick() else []
    vyber -= set(preskocene)
    if not vyber:
        print("žádná část neodpovídá výběru")
        return 0 if "--zmenene" in a else 1
    casy = nacti_casy()
    poradi = sorted(vyber, key=lambda n: (-casy.get(n, 1000 if n in DLOUHE else 5), n))
    if "--seznam" in a:
        print("\n".join(poradi))
        return 0
    t0, vysledky, testu = time.time(), [], 0
    sablony = tempfile.mkdtemp(prefix="rodokmen_testy_")
    env = dict(os.environ, PYTHONUTF8="1", RODOKMEN_TEST_SABLONY=sablony)

    def hotovo(v):
        nonlocal testu
        nazev, ok, text, s = v
        vysledky.append(v)
        testu += sum(int(x) for x in re.findall(r"^Ran (\d+) test", text, re.M))
        print(f"{'ok   ' if ok else 'CHYBA'} {s:5.0f} s  {nazev}", flush=True)
        if not ok:
            print("    " + text[-6000:].replace("\n", "\n    "), flush=True)

    try:
        najednou = [] if postupne else [n for n in poradi if n not in NA_CAS]
        potom = [n for n in poradi if n not in najednou]
        with cf.ThreadPoolExecutor(vlaken) as ex:
            bezi = {ex.submit(pust, n, vse[n][0], env): n for n in najednou}
            for f in cf.as_completed(list(bezi)):
                del bezi[f]
                hotovo(f.result())
                while potom and bezi and jader >= 8 and set(bezi.values()) <= set(WEB):
                    hotovo(pust(n := potom.pop(0), vse[n][0], env))
        for n in potom:
            hotovo(pust(n, vse[n][0], env))
    finally:
        shutil.rmtree(sablony, ignore_errors=True)
    casy.update({n: round(s, 1) for n, ok, _, s in vysledky if ok})
    try:
        with open(CASY, "w", encoding="utf-8") as f:
            json.dump(casy, f)
    except OSError:
        pass
    zle = [v[0] for v in vysledky if not v[1]]
    print("\nnejdelší: " + ", ".join(f"{n} {s:.0f} s" for n, _, _, s in sorted(vysledky, key=lambda v: -v[3])[:6]))
    if preskocene:
        print("přeskočeno, chybí ImageMagick: " + ", ".join(preskocene))
    print(f"částí {len(vysledky)}, unittestů {testu}, selhalo {len(zle)}, {time.time() - t0:.0f} s"
          + (f" ({vlaken} najednou)" if not postupne else ""))
    if zle:
        print("SELHALO: " + ", ".join(zle))
    return 1 if zle else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
