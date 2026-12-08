"""Check the ordinary lower-resolution boarding view on the exact mounted final mesh."""
import os
from pathlib import Path
import sys
import shutil

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from K01Boarding843 import client

art,game=client.art,client.game
access="--access" in sys.argv
case=client.evidence/("K01Access850" if access else "K01Boarding849" if "--junction" in sys.argv else HERE.name)
frames=case/"shipping"/("after" if access else "after-r2")
folder=frames/"720"
prior=game.read(frames/"1080/captures.json")
indexed={s["file"]:s for s in prior["samples"]}
mount=Path(game.read(case/"selected-assets.json")["directory"])/"mounted"
keys=game.read(frames/"1080/inputs.json")
assert keys==dict(mountedSHA256=game.digest(mount/"files.json"),seedSHA256=game.digest(art.SEED))
build=game.read(client.OBSERVER/"build.json")
binary=client.OBSERVER/build["binary"]
assert game.digest(binary)==prior["clientSha256"]

def verify(metric):
    assert metric["passed"] and metric["normalEntry"] and metric["normalSessionUnchanged"]
    for sample in metric["samples"]:
        old=indexed[sample["file"]]
        assert (sample["vpWidth"],sample["vpHeight"])==(1280,720)
        assert all(sample[k]==old[k] for k in ("camera","rotation","fov","exposure","meshParts","dockedAt"))

if exe:=shutil.which("pwsh.exe"):
    os.environ.setdefault("WF_AUDIT_POWERSHELL",exe)
art.use_host_shell()
with art.background_scope(case,task="K01 boarding frame, 720p representative exterior"):
    if not (folder/"captures.json").exists():
        os.environ[art.BASE_ONLY]="0"
        game.capture("Distribution725",binary=binary,folder=folder,bundle_dir=mount,seed=art.SEED,
                     base_version=821,height=720,fixed_step=True,expected_images=art.WIDE,distribution_check=verify)
        game.write(folder/"inputs.json",keys)
    assert game.read(folder/"inputs.json")==keys
    run=game.read(folder/"phase-110.json")
    verify(run["presentationMetrics"])
    assert run["actualPackagedClient"] and not any(run[k] for k in ("nativeWindow","osInput","personalSaveAccessed"))
