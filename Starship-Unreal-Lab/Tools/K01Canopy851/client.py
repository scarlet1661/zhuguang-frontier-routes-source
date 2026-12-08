"""Photograph the isolated windshield through the two existing Shipping observers."""
import os
from pathlib import Path
import shutil
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from K01Boarding843 import client
from K01RoofTurret841Scope import capture as setup

art,game=client.art,client.game
case=client.evidence/HERE.name
before=client.evidence/"K01Access850"
base=Path(game.read(before/"selected-assets.json")["directory"])
variant="after-final"

def detail(mount, *, output=case, state=variant, previous=before/"detail/after"):
    reference=game.read(previous/"captures.json")
    observer=before/"detail-observer"
    build=game.read(observer/"build.json")
    binary=observer/build["binary"]
    assert game.digest(binary)==reference["clientSha256"]==build["sha256"]
    names=[s["file"] for s in reference["samples"]]
    out=output/"detail"/state
    def check(m):
        assert m["passed"] and m["normalEntry"] and m["normalSessionUnchanged"]
        for current,prior in zip(m["samples"],reference["samples"],strict=True):
            for field in ("file","camera","rotation","exposure","fov","seated","external","extension","parts","vpHeight","vpWidth"):
                assert current[field]==prior[field],field
    if not (out/"captures.json").is_file():
        os.environ[setup.BASE_ONLY]="0"
        game.capture("Distribution725",binary=binary,folder=out,bundle_dir=mount,seed=setup.SEED,
                     base_version=821,height=1080,fixed_step=True,expected_images=names,distribution_check=check)
    phase=game.read(out/"phase-110.json")
    assert phase["actualPackagedClient"] and not any(phase[k] for k in ("nativeWindow","osInput","personalSaveAccessed"))
    check(phase["presentationMetrics"])

if __name__=="__main__":
    if shell:=shutil.which("pwsh.exe"):
        os.environ.setdefault("WF_AUDIT_POWERSHELL",shell)
    art.use_host_shell()
    with art.background_scope(case,task="K-01 actual side glazing and aperture, isolated client"):
        assert game.digest(base/"mounted/files.json")==game.read(before/"playable.json")["bundleSha256"]
        formed=case/"assets/c7302c26e136"
        if not (formed/"reopen.json").exists():
            formed=client.stage(flush=base,canopy=True)
        recipe=game.read(formed/"recipe.json")
        assert recipe["baseMounted"]==game.digest(base/"mounted/files.json")
        for key, row in game.read(HERE/"model/manifest.json")["parts"].items():
            assert row["sha256"]==recipe["rows"][key]["sha256"]
        dest=client.stage(flush=formed,canopy="glass")
        checked=game.read(formed/"reopen.json")|game.read(dest/"reopen.json")
        client.shoot(variant,dest/"mounted",checked,output=case,
                     reference=before/"shipping/after/1080")
        detail(dest/"mounted")
        art.playable(dest,output=case,prior_case=before,prefix="K01-Canopy-851-")
