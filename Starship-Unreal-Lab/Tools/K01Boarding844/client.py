from pathlib import Path
import os
import shutil
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from K01Boarding843 import client as previous

art,game=previous.art,previous.game
out=previous.evidence/HERE.name
baseline=Path(game.read(previous.OUT/"selected-assets.json")["directory"])
assert game.digest(baseline/"mounted/files.json")==game.read(previous.OUT/"playable.json")["bundleSha256"]
if exe:=shutil.which("pwsh.exe"):
    os.environ.setdefault("WF_AUDIT_POWERSHELL",exe)
art.use_host_shell()
with art.background_scope(out,task="K01 integrated boarding frame, isolated client inspection"):
    dest=previous.stage(flush=baseline)
    previous.shoot("after",dest/"mounted",game.read(dest/"reopen.json"),output=out,
                   reference=previous.OUT/"shipping/after-r2/1080")
    art.playable(dest,output=out,prior_case=previous.OUT,prefix="K01-Boarding-844-")
    print(out,flush=True)
