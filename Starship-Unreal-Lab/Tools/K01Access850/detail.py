"""Inspect the stock and revised moving parts on the same ordinary client."""
import os
from pathlib import Path
import shutil
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from K01RoofTurret841Scope import capture as setup

game=setup.game
case=setup.EVIDENCE/HERE.name
prior=setup.EVIDENCE/"K01Boarding849"
folder=case/"detail-observer"
folder.mkdir(exist_ok=True,parents=True)
baseline=setup.OUT/"observer"
hashes=game.read(baseline/"build.json")["sourceHashes"].copy()
sources=game.read(setup.NORMAL/"acceptance-plan.json")["options"]["baseline_sources"]
pins={k:setup.LAB/p for k,p in sources.items()}
hdr="WayfarerRuntime/Private/WayfarerExteriorPresentation411.h"
pins[hdr]=setup.EVIDENCE/"K01Cowl834/observer"/Path(hdr).name
owner=setup.observe.OWNER
pins[owner]=baseline/Path(owner).name
assert all(game.digest(pins.get(k,setup.LAB/"Plugins/WayfarerRuntime/Source"/k))==h for k,h in hashes.items())
original=pins[owner].read_text("utf8")
start=original.index('    if (FParse::Param(FCommandLine::Get(),TEXT("WayfarerDistribution725"))) {')
end=original.index('    if(FParse::Param(FCommandLine::Get(),TEXT("WayfarerDistribution725"))){',start)
pins[owner]=folder/Path(owner).name
pins[owner].write_bytes((original[:start]+(HERE/"detail.inl").read_text("utf8")+original[end:]).encode())
hashes[owner]=game.digest(pins[owner])
if exe:=shutil.which("pwsh.exe"):
    os.environ.setdefault("WF_AUDIT_POWERSHELL",exe)
setup.use_host_shell()
with setup.background_scope(case,task="K01 ladder motion, installed inspection meshes and pilot eye, isolated"):
    record=folder/"build.json"
    if not record.is_file() or game.read(record)["sourceHashes"]!=hashes:
        with setup.exterior.reserve("build"):
            setup.observe.build(folder,809,isolated_sources=pins)
    built=game.read(record)
    binary=folder/built["binary"]
    assert built["hostRestored"] and game.digest(binary)==built["sha256"]
    manifest=game.read(HERE/"model/manifest.json")
    names=["stair-deployed.png","stair-half.png","stair-stowed.png","windshield-close.png","pilot-eye.png"]
    for variant,c in (("before",prior),("after",case)):
        mount=Path(game.read(c/"selected-assets.json")["directory"])/"mounted"
        out=case/"detail"/variant
        def check(m):
            assert m["passed"] and m["normalEntry"] and m["normalSessionUnchanged"]
            assert [s["file"] for s in m["samples"]]==names
            for s,value in zip(m["samples"],[1.,.5,0.,1.,1.]):
                assert abs(s["extension"]-value)<.011 and s["vpHeight"]==1080
                assert set(s["parts"])==set(manifest["movingEnvelope"])
                for k,p in s["parts"].items():
                    recipe=manifest["parts"]["batch_002_"+k]
                    assert p["triangles"]==(12 if variant=="before" else recipe["triangles"]), (k,p)
                    assert p["mesh"].split(".")[0]==recipe["asset"] and p["collision"]==0
            assert m["samples"][-1]["seated"] and not m["samples"][-1]["external"]
        if not (out/"captures.json").exists():
            os.environ[setup.BASE_ONLY]="0"
            game.capture("Distribution725",binary=binary,folder=out,bundle_dir=mount,seed=setup.SEED,
                         base_version=821,height=1080,fixed_step=True,expected_images=names,distribution_check=check)
        phase=game.read(out/"phase-110.json")
        assert phase["actualPackagedClient"] and not phase["personalSaveAccessed"]
        check(phase["presentationMetrics"])
    a,b=[game.read(case/"detail"/v/"captures.json") for v in ("before","after")]
    for s,t in zip(a["samples"],b["samples"],strict=True):
        assert all(s[k]==t[k] for k in ("file","camera","rotation","fov","exposure","extension","seated","external"))
        for k,p in s["parts"].items():
            assert all(v==t["parts"][k][f] for f,v in p.items() if f!="triangles")
