"""Isolated player-camera review of the next two K-01 exterior work zones."""
import os
from pathlib import Path
import shutil
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from K01Boarding843 import client

game,art=client.game,client.art
case=client.evidence/HERE.name
prior=client.evidence/"K01Boarding849"
base=Path(game.read(prior/"selected-assets.json")["directory"])
assert game.digest(base/"mounted/files.json")==game.read(prior/"playable.json")["bundleSha256"]
if exe:=shutil.which("pwsh.exe"):
    os.environ.setdefault("WF_AUDIT_POWERSHELL",exe)
art.use_host_shell()
with art.background_scope(case,task="K-01 boarding ladder and lower windshield carrier, isolated Shipping"):
    dest=client.stage(flush=base,access=True)
    client.shoot("after",dest/"mounted",game.read(dest/"reopen.json"),output=case,
                 reference=prior/"shipping/after-r2/1080")
    art.playable(dest,output=case,prior_case=prior,prefix="K01-Access-850-")
