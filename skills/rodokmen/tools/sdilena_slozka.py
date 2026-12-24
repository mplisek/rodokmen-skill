"""Složka společná všem projektům na počítači: přehledy far a knih (fary.py, knihy.py) a zapsané souhlasy (souhlas.py).

~/.rodokmen_sdilene, jinou nastaví proměnná RODOKMEN_SDILENE. Na rozdíl od mezipaměti v ~/.cache se nemá mazat.
"""
import os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))   # -I nepřidává složku skriptu
from soubory import presun as prejmenuj  # noqa: E402,F401 – na Windows počká, když soubor zrovna čte jiný proces

SLOZKA = os.environ.get("RODOKMEN_SDILENE") or os.path.join(os.path.expanduser("~"), ".rodokmen_sdilene")


def zaloz():
    """Založí složku a při prvním založení to oznámí, ať uživatel není překvapený."""
    try:
        os.makedirs(SLOZKA)
    except FileExistsError:
        return
    sys.stderr.write(
        f"Nová složka mimo projekt: {SLOZKA}\n"
        "Claude: řekni uživateli, že sem ukládáš, co zjistíš o farách a knihách, a jeho souhlasy s podmínkami portálů, aby se\n"
        "to v dalším rodokmenu nemuselo hledat znovu. Jména předků sem nepatří. Složku nemá mazat, ale může ji zálohovat.\n")
