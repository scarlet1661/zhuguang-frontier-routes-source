"""Only photograph the new joint. MAIN844 already has the matched before views."""
import os
from pathlib import Path
import shutil
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from K01Boarding843 import client

art,game=client.art,client.game
out=client.evidence/HERE.name
prior=client.evidence/"K01Boarding844"
base=Path(game.read(prior/"selected-assets.json")["directory"])
assert game.digest(base/"mounted/files.json")==game.read(prior/"playable.json")["bundleSha256"]
if exe:=shutil.which("pwsh.exe"):
    os.environ.setdefault("WF_AUDIT_POWERSHELL",exe)
art.use_host_shell()
with art.background_scope(out,task="K01 boarding shoulder seam, isolated offscreen client"):
    dest=client.stage(flush=base,repair=True)
    client.shoot("after-r2",dest/"mounted",game.read(dest/"reopen.json"),output=out,
                 reference=prior/"shipping/after/1080")
    art.playable(dest,output=out,prior_case=prior,prefix="K01-Boarding-845-")
