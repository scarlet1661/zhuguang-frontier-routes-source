"""Reopen the isolated folded-in nose guard and capture the original boarding view."""
import os
from pathlib import Path
import shutil
import sys

here = Path(__file__).resolve().parent
sys.path.insert(0, str(here.parent))
from K01NoseFold977 import client as previous
from K01Rail970.review import playable

out = previous.ev / here.name
base = Path(previous.game.read(previous.out / "selected-assets.json")["directory"])

if __name__ == "__main__":
    if shell := shutil.which("pwsh.exe"):
        os.environ.setdefault("WF_AUDIT_POWERSHELL", shell)
    previous.art.use_host_shell()
    with previous.art.background_scope(out, task="K-01 nose guard turned into belly / boarding side"):
        candidate = previous.assemble(out=out, base=base, here=here, layer="z"*151+"NoseReturn978_140_P")
        for height in (1080, 720):
            previous.capture(candidate, height, out=out, base=base, reference_case=previous.out)
        playable(out=out, sel=candidate, previous_out=previous.out, prefix="K01-NoseReturn978-")
