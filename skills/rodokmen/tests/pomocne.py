"""Společné pomůcky testů: založení dočasného projektu ze šablony skillu a spuštění nástroje v něm (bez sítě)."""
import atexit
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

SKILL = Path(__file__).resolve().parents[1]
TOOLS = SKILL / "tools"


def spust(projekt, nastroj, *args, check=True):
    """Spustí tools/<nastroj> projektu (kopie ze šablony) a vrátí CompletedProcess s výstupem jako text."""
    env = dict(os.environ, PYTHONUTF8="1")
    r = subprocess.run([sys.executable, "-X", "utf8", str(Path(projekt) / "tools" / nastroj), *map(str, args)],
                       cwd=projekt, capture_output=True, text=True, encoding="utf-8", env=env)
    if check and r.returncode:
        raise AssertionError(f"{nastroj} {' '.join(map(str, args))} skončil kódem {r.returncode}:\n{r.stdout}\n{r.stderr}")
    return r


def novy_projekt_primo(cil, *args):
    """tools/novy_projekt.py ze skillu na složku cil (založení nebo aktualizace) – pro testy samotného zakládání."""
    env = dict(os.environ, PYTHONUTF8="1")
    return subprocess.run([sys.executable, "-X", "utf8", str(TOOLS / "novy_projekt.py"), str(cil), *args],
                          capture_output=True, text=True, encoding="utf-8", env=env)


def novy_projekt(cil, *args):
    """Jako novy_projekt_primo, ale prázdnou složku naplní kopií projektu založeného jednou pro celý běh testů
    (složka RODOKMEN_TEST_SABLONY od scripts/testy.py, jinak vlastní pro proces)."""
    cil = Path(cil)
    if args not in ((), ("--ukazka",)) or (cil.exists() and any(cil.iterdir())):
        return novy_projekt_primo(cil, *args)
    vzor = _vzory() / ("ukazka" if args else "prazdny")
    if not vzor.exists():
        docasny = Path(tempfile.mkdtemp(prefix="zaklada_", dir=vzor.parent))
        r = novy_projekt_primo(docasny / "p", *args)
        if r.returncode:
            return r
        try:
            os.rename(docasny / "p", vzor)
        except OSError:   # mezitím ho založil souběžný test
            if not vzor.exists():
                return novy_projekt_primo(cil, *args)
    shutil.copytree(vzor, cil, dirs_exist_ok=True)
    return subprocess.CompletedProcess(["novy_projekt.py", str(cil), *args], 0, "", "")


def _vzory():
    global _VZORY
    if _VZORY is None:
        spolecne = os.environ.get("RODOKMEN_TEST_SABLONY")
        if spolecne and os.path.isdir(spolecne):
            _VZORY = Path(spolecne)
        else:
            _VZORY = Path(tempfile.mkdtemp(prefix="rodokmen_vzory_"))
            atexit.register(shutil.rmtree, _VZORY, ignore_errors=True)
    return _VZORY


_VZORY = None
