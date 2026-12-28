#!/usr/bin/env python3
"""Hlídač síťových příkazů (volitelný hook PreToolUse v .claude/settings.json projektu).

Zapíná se příkazem `novy_projekt.py <projekt> --hlidac`, vypíná `--bez-hlidace`.
Než Claude spustí příkaz v Bash nebo PowerShellu, hlídač zkontroluje, jestli nejde na web archivu mimo brzdu
(tools/slusne.py): curl/wget s adresou, Python skript se síťovým importem, shellový skript s curl, v PowerShellu
Invoke-WebRequest a podobně. Takový příkaz zamítne a Claudovi napíše, jak ho spustit přes brzdu.
Zamítne i WebFetch na web archivu (jiné weby, např. Wikipedii, pustí) – brzda ho nehlídá.
Sám nic nestahuje a nikam nic neposílá. Je to textová heuristika, ne neprůstřelná ochrana.
Při jakékoli vlastní chybě příkaz pustí – rozbitý hlídač nesmí zablokovat práci.
"""
import json, os, re, sys

CMD = r"(?:^|[;&|(\n`]|\$\(|\b(?:then|do|else|exec|env|time|nohup|xargs|sudo)\s|\b(?:bash|sh|zsh)\s+-l?c\s+[\"']|\bcmd(?:\.exe)?\s+/c\s+[\"']?|\beval\s+[\"']?)\s*"
SHELLY = r"(?:bash|sh|zsh)"


def _program(jmeno):
    """Vzor programu podle jména, i s celou cestou, .exe a v uvozovkách („"C:\\Program Files\\…\\python.exe"“)."""
    return (rf"""(?:"(?:[^"\n]*[/\\])?{jmeno}(?:\.exe)?"|'(?:[^'\n]*[/\\])?{jmeno}(?:\.exe)?'"""
            rf"""|(?:[^\s"';&|()<>`]*[/\\])?{jmeno}(?:\.exe)?)(?=\s|$)""")


CURL = re.compile(CMD + _program("(?:curl|wget)"), re.I)
PYTHON = re.compile(CMD + _program(r"(?:python(?:3(?:\.\d+)?)?|py)") + r"(?:\s+-3(?:\.\d+)?(?=\s|$))?", re.I)   # i python3.11
VOLBY = r"(?:\s+-(?!l?c\b|[a-z]*n)\S+)*"   # „bash -n x.sh“ jen zkontroluje zápis, nic nespustí
SHELL = re.compile(CMD + r"(?:" + _program(SHELLY) + VOLBY + r"""\s+|\./)("[^"\n]+\.sh"|'[^'\n]+\.sh'|[^\s"';&|]+\.sh\b)""", re.I)
SIT_MOD = r"(?:requests|httpx|aiohttp|urllib3|pycurl|socket|urllib\.request|http\.client)\b"
ZAC = r"(?:^|[;\"'])\s*"   # začátek řádku, příkazu za středníkem nebo kódu v python -c "…"


def _sit_py(zac):
    return re.compile(zac + r"from\s+" + SIT_MOD +
                      "|" + zac + r"import\s+(?:[\w.]+(?:\s+as\s+\w+)?\s*,\s*)*" + SIT_MOD +   # i „import json, urllib.request“
                      "|" + zac + r"from\s+urllib\s+import\s+.*\brequest\b|urllib\.request\.|urlopen\(", re.M)


SIT_PY = _sit_py(ZAC)
SIT_PY_RADEK = _sit_py(r"(?:^|;)\s*")   # kód v heredocu: import jen na začátku řádku, ne „import http.client“ v řetězci
HEREDOC = re.compile(r"<<-?\s*['\"]?\w+|@['\"]\s*\n")   # bash <<EOF, PowerShell @' … '@
PS = re.compile(r"\b(Invoke-WebRequest|Invoke-RestMethod|iwr|irm|curl\.exe|wget|Start-BitsTransfer|Net\.WebClient|"
                r"HttpClient|DownloadString|DownloadFile)\b", re.I)
URL = re.compile(r"https?://([^/\s\"'`:;)]+)", re.I)
# Vlastní web a jeho nasazení (Netlify, Cloudflare Workers a Pages), localhost a běžné zdroje balíčků se nehlídají: testovat vlastní
# práci a nasazený web hlídač nikdy nebrání. Vlastní domény (jiné než *.netlify.app, *.workers.dev, *.pages.dev) uvádí projekt
# v data/web.json v poli "domeny" (seznam jmen serverů).
VOLNE = ("localhost", "127.0.0.1", "0.0.0.0", "netlify.app", "netlify.com", "workers.dev", "pages.dev", "cloudflare.com",
         "github.com", "githubusercontent.com", "npmjs.org", "pypi.org", "pythonhosted.org")
DOMENY = []   # vlastní domény projektu z data/web.json (naplní main())
RADA = ("Síť na weby archivů jen přes brzdu proti zablokování (tools/slusne.py), i u pomocníků:\n"
        "  python3 -I tools/slusne.py curl …            místo curl/wget\n"
        "  python3 -I tools/slusne.py pracovni/x.py …   místo python3 pracovni/x.py (skript se síťí)\n"
        "  python3 -I tools/slusne.py bash pracovni/x.sh …\n"
        "Nástroje v tools/ brzdu mají samy, spouštěj je normálně. Brzdu neobcházej (jiný příkaz, prohlížeč).")
PY3 = "python -I -X utf8" if os.name == "nt" else "python3 -I"   # hlídač nic z tools/ nenačítá: chyba importu by ho vypnula
RADA = RADA.replace("python3 -I", PY3)


def vlastni_domeny(*slozky):
    """Jména serverů z pole "domeny" v data/web.json projektu (hledá v cwd a v CLAUDE_PROJECT_DIR). Bez souboru nebo při
    chybě vrátí prázdný seznam – domény se nikdy nepřidávají obecně, jen podle toho, co si projekt sám uvede."""
    out = []
    for slozka in slozky:
        try:
            with open(os.path.join(slozka, "data", "web.json"), encoding="utf-8-sig") as f:
                for d in json.load(f).get("domeny") or []:
                    d = re.sub(r"^https?://", "", str(d).strip().lower()).split("/")[0].rstrip(".")
                    if re.fullmatch(r"[a-z0-9.-]+\.[a-z]{2,}", d):
                        out.append(d)
        except (OSError, ValueError, AttributeError):
            continue
    return out


# Weby archivů pro WebFetch (ten nejde přes brzdu ani prohlížeč – jiné weby, např. Wikipedii, pustí). Doplní se weby,
# které brzda tools/slusne.py zná (LIMITY, ZAKAZ), aby nový archiv stačilo přidat tam.
ARCHIVY = ["mza.cz", "actapublica.eu", "archives.cz", "ceskearchivy.cz", "soapraha.cz", "portafontium.eu",
           "soalitomerice.cz", "vychodoceskearchivy.cz", "ahmp.cz", "nacr.cz", "matricula-online.eu", "familysearch.org"]
RADA_WEBFETCH = ("Weby archivů nečti přes WebFetch – jde mimo brzdu proti zablokování a některé archivy automatické "
                 "stahování zakazují. Použij nástroj v tools/ (přes brzdu), nebo prohlížeč podle reference/portaly.md "
                 "(tempo aspoň 10 s, SKILL.md – Šetrně k archivům). Brzdu neobcházej.")


def archiv(host):
    vse = list(ARCHIVY)
    try:   # až tady – načtení brzdy trvá ~0,1 s a hlídač běží před každým příkazem
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import slusne
        vse += [h for h in (*slusne.LIMITY, *slusne.ZAKAZ) if "openstreetmap" not in h]
    except Exception:   # bez brzdy stačí seznam výše
        pass
    host = host.lower().rstrip(".")
    return any(host == a or host.endswith("." + a) for a in vse)


def volny(host):
    host = host.lower().rstrip(".")
    return any(host == v or host.endswith("." + v) for v in VOLNE + tuple(DOMENY))


def jen_volne(text):
    hosts = URL.findall(text)
    return bool(hosts) and all(volny(h) for h in hosts)


def cist(path, cwd):
    try:
        with open(os.path.join(cwd, os.path.expanduser(path)), encoding="utf-8", errors="replace") as f:
            return f.read(500_000)
    except OSError:
        return ""


# Komentář a znak za \\ (v PowerShellu `) jsou ve vzorech první: apostrof v „# don't“ nesmí začít text
RETEZEC = re.compile(r'(?<![^\s;&|()])#[^\n]*|\\.|"(?:[^"\\]|\\.)*"|\'[^\']*\'', re.S)
RETEZEC_PS = re.compile(r'<#.*?#>|(?<![^\s;&|(){}])#[^\n]*|`.|@"[^\S\n]*\n.*?\n"@|@\'[^\S\n]*\n.*?\n\'@'
                        r'|"(?:[^"`]|`.|"")*"|\'(?:[^\']|\'\')*\'', re.S)   # PowerShell: „\\“ nic neuvozuje, „`“ ano
_PARAMETRY = r"(?:\s+-(?!Arg)\w+(?:\s+[^\s\"'-][^\s\"']*)?)*"   # „-NoProfile -ExecutionPolicy Bypass“
SPUSTI_RETEZEC = re.compile(r"(?:-l?c|-Command|\bcmd(?:\.exe)?\s+/c|\beval|\biex|\bInvoke-Expression|\bNew-Object(?:\s+-TypeName)?"
                            r"|\b(?:Start-Process|saps|start|(?:powershell|pwsh)(?:\.exe)?)" + _PARAMETRY + r")\s*$", re.I)
MISTO_PRIKAZU = re.compile(CMD + "$", re.I)
PRED = 600   # kolik znaků před textem stačí k rozhodnutí; hledat od začátku by u dlouhého příkazu trvalo desítky sekund
PROGRAM = re.compile(_program(r"(?:curl|wget|python(?:3(?:\.\d+)?)?|py|bash|sh|zsh)"), re.I)
PRED_SKRIPTEM = re.compile(CMD + _program(SHELLY) + VOLBY + r"\s+$", re.I)
SLOVO = re.compile(r"""[^\S\n]*((?:"[^"]*"|'[^']*'|[^\s"';&|])+)""")
HEREDOC_TELO = re.compile(r"<<-?\s*['\"]?(\w+)['\"]?[^\n]*\n(.*?)^\s*\1\s*$", re.S | re.M)
PY_C = re.compile(r"""^((?:\s+-[IuBEsSOqvbdx]+|\s+-X\s+\S+|\s+-W\s+\S+)*)\s+-c\s*("(?:[^"\\]|\\.)*"|'[^']*'|\S+)""")


def slova(text):
    """Argumenty jednoho příkazu bez uvozovek („"moje síť.py" x“ → „moje síť.py“, „x“); končí na ; & | a konci řádku."""
    out, i = [], 0
    m = SLOVO.match(text)
    while m:
        out.append(re.sub(r"[\"']", "", m.group(1)))
        i = m.end()
        m = SLOVO.match(text, i)
    return out


def bez_textu(cmd, ps=False):
    """Příkaz s vymazaným obsahem textů v uvozovkách („git commit -m "…; curl …"“ nic nespouští) – kromě textů,
    které se opravdu spustí: za `-c` (bash/sh -c) či `eval`, s `$(…)` nebo `…` uvnitř uvozovek, program na místě
    příkazu („"C:\\…\\python.exe" x.py“) a skript za shellem („bash "x.sh"“). ps=True: uvozovky PowerShellu."""
    def nahrad(m):
        t, i = m.group(0), m.start()
        pred = lambda vzor: vzor.search(cmd, max(0, i - PRED), i)   # „^“ platí jen na skutečném začátku příkazu nebo řádku
        if t[0] in "#<":              # komentář
            return re.sub(r"[^\n]", " ", t)
        if t[0] in "\\`":            # jeden znak zbavený zvláštního významu
            return t
        if pred(SPUSTI_RETEZEC) or (t[0] == '"' or t[:2] == '@"') and ("$(" in t or "`" in t and not ps):
            return t
        if PROGRAM.fullmatch(t) and pred(MISTO_PRIKAZU) or pred(PRED_SKRIPTEM):
            return t
        return t[0] + re.sub(r"[^\n]", " ", t[1:-1]) + t[-1] if t[0] == "@" else t[0] + " " * (len(t) - 2) + t[-1]
    return (RETEZEC_PS if ps else RETEZEC).sub(nahrad, cmd)


def python_kod(cmd, od):
    """Kód, který Python spuštěný na pozici `od` opravdu vykoná: text za -c (jen přepínače Pythonu před ním)
    a těla heredoců v příkazu (i heredoc, který skript teprve zapisuje – soubor ještě neexistuje)."""
    m = PY_C.match(cmd[od:])
    return ([m.group(2).strip("\"'")] if m else []), [t for _, t in HEREDOC_TELO.findall(cmd)]


try:   # portály, kam skript nesmí (ZAKAZ v slusne.py): tam jen vlastní prohlížeč přes tools/prohlizec.py
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import slusne as _slusne
    ZAKAZ_HOSTY = tuple(_slusne.ZAKAZ)
except Exception:
    ZAKAZ_HOSTY = ("mza.cz", "actapublica.eu", "digi.ceskearchivy.cz", "soapraha.cz", "archives.cz")
PROHLIZEC = re.compile(r"(?:\b(?:msedge|chrome|chromium|firefox|brave)(?:\.exe)?\b|\bstart-process\b|\bxdg-open\b|\bopen\s+https?://)", re.I)
DEBUG_PORT = re.compile(r"--remote-debugging-port", re.I)


def prohlizec_duvod(cmd):
    """Prohlížeč spuštěný mimo tools/prohlizec.py: s ladicím portem, nebo s adresou portálu ze ZAKAZ. Jinak None."""
    if "prohlizec.py" in cmd or not PROHLIZEC.search(cmd):
        return None
    if DEBUG_PORT.search(cmd):
        return "prohlížeč s ladicím portem jen přes tools/prohlizec.py (vlastní instance, pauzy, stop při 403/429)"
    for h in URL.findall(cmd):
        if any(h.lower() == z or h.lower().endswith("." + z) for z in ZAKAZ_HOSTY):
            return f"portál {h} nepovoluje skripty – prohlížeč na něj jen přes tools/prohlizec.py (vlastní instance, pauzy, stop při 403/429)"
    return None


def posoudit(tool, cmd, cwd, url=""):
    """Vrátí důvod zamítnutí, nebo None (pustit)."""
    if tool == "WebFetch":
        m = URL.match(url.strip())
        return f"WebFetch na web archivu ({m.group(1)})" if m and archiv(m.group(1)) else None
    if tool == "Monitor":   # spouští příkaz v bashi stejně jako Bash
        tool = "Bash"
    if tool in ("Bash", "PowerShell") and (d := prohlizec_duvod(cmd)):
        return d
    ps = tool == "PowerShell"
    holy = bez_textu(cmd, ps)   # stahování jen tam, kde se opravdu spouští, ne v textu v uvozovkách
    if ps:
        do_shellu = re.search(r"\|\s*(?:&\s*)?(?:pwsh|powershell|iex|Invoke-Expression)\b", cmd, re.I)   # text jde rourou do PowerShellu
        if PS.search(cmd if do_shellu else holy) and "slusne.py" not in cmd and not jen_volne(cmd):
            return "PowerShell stahuje z webu mimo brzdu"
        tool = "Bash"   # python a curl.exe v PowerShellu posoudit stejně
    if tool != "Bash":
        return None
    for m in CURL.finditer(holy):
        zbytek = re.split(r"[;&|\n]", cmd[m.end():], maxsplit=1)[0]
        if (URL.search(zbytek) or "$" in zbytek) and not jen_volne(zbytek):
            return "curl nebo wget přímo na web"
    for m in PYTHON.finditer(holy):   # ne v komentáři a textu; argumenty z původního příkazu, délka je stejná
        args = [a for a in slova(cmd[m.end():]) if a not in ("-I", "-u", "-X", "utf8", "-B", "-E", "-s")]
        if args and args[0].endswith("slusne.py"):
            continue
        if args and args[0] == "-m":
            continue
        if args and args[0].endswith(".py"):
            obsah = cist(args[0], cwd)
            if "import slusne" in obsah:          # nástroje v tools/ se brzdí samy
                continue
            if SIT_PY.search(obsah) and not jen_volne(obsah):   # síť jen na povolené weby (verze.py → GitHub) projde
                return f"Python skript {args[0]} používá síť"
        c_kod, heredocy = python_kod(cmd, m.end())   # jen kód, který Python opravdu spustí, ne zbytek příkazu
        if args and args[0] == "-" and not heredocy:   # kód na standardním vstupu z roury (python -): posoudit celý příkaz
            c_kod.append(cmd)
        if any(SIT_PY.search(k) and not jen_volne(k) for k in c_kod) or \
                any(SIT_PY_RADEK.search(t) and not jen_volne(t) for t in heredocy):
            return "Python se síťovým importem přímo v příkazu"
    for m in SHELL.finditer(holy):
        obsah = cist(m.group(1).strip("\"'"), cwd)
        if "slusne.py" not in obsah and CURL.search(obsah) and not jen_volne(obsah):
            return f"shellový skript {m.group(1)} volá curl/wget"
    return None


NASAZENI = re.compile(
    r"(?:\bnetlify(?:-cli)?(?:@[\w.]+)?\s+deploy\b|\bwrangler(?:@[\w.]+)?\s+(?:pages\s+)?(?:deploy|versions\s+upload)\b"
    r"|\bnpm\s+run\s+(?:nasadit(?:-cloudflare)?|deploy-caprover)\b|\bnasadit(?:_cloudflare)?\.mjs\b|\bcaprover\s+deploy\b)", re.I)


def koren_projektu(cwd):
    """Nejbližší složka nad cwd s data/ a tools/ (kořen projektu), nebo None."""
    d = os.path.abspath(cwd)
    while True:
        if os.path.isdir(os.path.join(d, "data")) and os.path.isdir(os.path.join(d, "tools")):
            return d
        nad = os.path.dirname(d)
        if nad == d:
            return None
        d = nad


def zmeny_od_brany(kor, znacka):
    """Co se od zelené brány změnilo (data, zdroje webu, sestavený web); prázdný seznam = nic. Otisky počítá tools/brana.py projektu."""
    import importlib.util
    try:
        spec = importlib.util.spec_from_file_location("_brana_projektu", os.path.join(kor, "tools", "brana.py"))
        brana = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(brana)
        brana.ROOT = kor
        ted = brana.otisky()
    except Exception:   # noqa: BLE001 – bez nástroje nejde čerstvost ověřit: raději bránu pustit znovu
        return ["nástroj brány (tools/brana.py nejde načíst)"]
    nazvy = {"otisk_dat": "data", "otisk_webu": "šablony a zdroje webu (web/src)", "otisk_dist": "sestavený web (web/dist)"}
    return [n for k, n in nazvy.items() if znacka.get(k) != ted.get(k)]


def brana_duvod(tool, cmd, cwd):
    """Důvod zamítnutí nasazení (testovacího i ostrého), dokud pracovni/brana.json není zelený pro verzi projektu; jinak None.
    Projekt bez .skill_verze a příkazy mimo projekt se nehlídají."""
    if tool not in ("Bash", "PowerShell", "Monitor") or not NASAZENI.search(bez_textu(cmd)):
        return None
    kor = koren_projektu(cwd)
    if not kor:
        return None
    try:
        with open(os.path.join(kor, ".skill_verze"), encoding="utf-8") as f:
            verze = f.read().strip()
    except OSError:
        return None
    try:
        with open(os.path.join(kor, "pracovni", "brana.json"), encoding="utf-8-sig") as f:
            znacka = json.load(f)
        if znacka.get("vysledek") == "zelena" and znacka.get("verze") == verze:
            zmeny = zmeny_od_brany(kor, znacka)
            if not zmeny:
                return None
            stav = "od zelené brány se změnilo: " + ", ".join(zmeny) + " (web by neodpovídal tomu, co brána zkontrolovala)"
        else:
            stav = f"výsledek brány je „{znacka.get('vysledek')}“ pro verzi {znacka.get('verze')}, projekt je ve verzi {verze}"
    except (OSError, ValueError, AttributeError):
        stav = "brána ještě neběžela (chybí nebo je poškozený pracovni/brana.json)"
    return (f"Hlídač nasazení: {stav}. Před nasazením (i testovacím) musí být brána zelená pro aktuální verzi:\n"
            f"  {PY3} tools/brana.py        (po sestavení webu: cd web && npm run build)")


def main():
    try:
        if hasattr(sys.stdin, "reconfigure"):   # Claude Code posílá UTF-8; na Windows by se četl v cp1250
            sys.stdin.reconfigure(encoding="utf-8-sig")
        vstup = json.load(sys.stdin)
        tool = vstup.get("tool_name", "")
        ti = vstup.get("tool_input") or {}
        cmd = ti.get("command", "") or ""
        cwd = vstup.get("cwd") or os.getcwd()
        DOMENY[:] = vlastni_domeny(cwd, os.environ.get("CLAUDE_PROJECT_DIR") or cwd)
        duvod = posoudit(tool, cmd, cwd, ti.get("url", "") or "")
        brana = None if duvod else brana_duvod(tool, cmd, cwd)
    except Exception:          # rozbitý hlídač příkaz pustí
        return 0
    if duvod:
        print(json.dumps({"hookSpecificOutput": {
            "hookEventName": "PreToolUse", "permissionDecision": "deny",
            "permissionDecisionReason": f"Hlídač sítě: {duvod}.\n{RADA_WEBFETCH if tool == 'WebFetch' else RADA}"}}))
        # json.dumps píše \uXXXX: čeština projde i v cp1250
    elif brana:
        print(json.dumps({"hookSpecificOutput": {
            "hookEventName": "PreToolUse", "permissionDecision": "deny", "permissionDecisionReason": brana}}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
