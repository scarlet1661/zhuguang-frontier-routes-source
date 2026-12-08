"""Mount only the formed covers and record both directions with the MAIN965 Shipping binary."""
import argparse, os, shutil, subprocess, sys
from pathlib import Path

here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent))
from K01LiftDeck965 import client as baseline
art,game=baseline.art,baseline.game
out=baseline.out.parent/here.name
obs=baseline.obs
prior=baseline.prev.mount.parent

def stage():
    rows={k:dict(r,fbx=str(out/"model"/r["fbx"])) for k,r in game.read(out/"model/manifest.json")["parts"].items()}
    return baseline.prev.prior.old.stage_builder.stage(prior=prior,out=out,here=here,
            packages=[r["asset"] for r in rows.values()],native_script=out.parent/"K01LiftDeck958/native_import.py",
            extra_recipe={"rows":rows},layer="z"*139+"Belly966_128_P")

def record(dest,mode):
    cam=game.read(baseline.out/"hatch-plan.json")
    if mode=="close":
        recorder=baseline.out/"capture.py"
        config=baseline.out/"hatch-plan.json"
    else:
        recorder=out.parent/"K01LiftDeck960/capture.py"
        # Establish the normal loaded state, then stow in two strokes to fit the
        # existing observer turn budget. Subsequent targets drive native deployment.
        if mode=="detail":
            cam["height"]=1080
            poses=[(1.,"wide-23000"),(.12,"prime"),(.05,"half"),(0.,"closed")]
        else:
            poses=[(1.,"wide-23000"),(.12,"prime"),(-.00395,"open-000")]
            poses.extend((min(i*2/60/3.1,1.),f"open-{i:03}") for i in range(1,94))
        cam["poses"]=[dict(extension=e,file=f+".png") for e,f in poses]
        config=out/(mode+"-plan.json");game.write(config,cam)
    shots=out/"shipping"/dest.name/mode
    if not (shots/"capture_summary.json").is_file():
        subprocess.run([sys.executable,"-X","utf8",str(recorder),"capture","--obs",str(obs),
            "--mount",str(dest/"mounted"),"--config",str(config),"--out",str(shots)],check=True)

if __name__=="__main__":
    ap=argparse.ArgumentParser();ap.add_argument("mode",choices=("stage","close","open","detail","film"))
    mode=ap.parse_args().mode
    if shell:=shutil.which("pwsh.exe"):os.environ.setdefault("WF_AUDIT_POWERSHELL",shell)
    art.use_host_shell()
    with art.background_scope(out,task="K01 formed belly covers in isolated Shipping"):
        dest=stage() if mode=="stage" else Path(game.read(out/"selected-assets.json")["directory"])
        for shot in (("close","open","detail") if mode=="film" else () if mode=="stage" else (mode,)):
            record(dest,shot)
