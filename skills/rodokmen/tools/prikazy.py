#!/usr/bin/env python3
"""Příkazy v nápovědách a hláškách podle systému: na Windows je `python3` nefunkční zástupce z Microsoft Store."""
import os, re


def prikaz(text):
    """Na Windows „python3 -I tools/x.py“ → „python -I -X utf8 tools/x.py“, jinde text beze změny."""
    return re.sub(r"\bpython3( -I)?(?: -X utf8)?(?= )", r"python\1 -X utf8", text) if os.name == "nt" and text else text
