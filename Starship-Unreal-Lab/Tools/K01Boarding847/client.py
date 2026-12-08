"""Isolate the mounted boarding-frame asset and photograph its visible surface."""
import os
from pathlib import Path
import shutil
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from K01Boarding843 import client

art,game=client.art,client.game
shallow="--shallow" in sys.argv
junction="--junction" in sys.argv
case=client.evidence/("K01Boarding849" if junction else "K01Boarding848" if shallow else HERE.name)
prior=client.evidence/("K01Boarding848" if junction else "K01Boarding847" if shallow else "K01Boarding846")
base=Path(game.read(prior/"selected-assets.json")["directory"])
assert game.digest(base/"mounted/files.json")==game.read(prior/"playable.json")["bundleSha256"]
if exe:=shutil.which("pwsh.exe"):
    os.environ.setdefault("WF_AUDIT_POWERSHELL",exe)
art.use_host_shell()
with art.background_scope(case,task="K01 stationary boarding frame curvature, ordinary isolated client"):
    dest=client.stage(flush=base,curved_frame=case.name)
    before="after-r2" if shallow or junction else "after-r4"
    client.shoot("after-r2",dest/"mounted",
                 game.read(dest/"reopen.json"),output=case,reference=prior/"shipping"/before/"1080")
    art.playable(dest,output=case,prior_case=prior,prefix="K01-Boarding-"+case.name[-3:]+"-")
