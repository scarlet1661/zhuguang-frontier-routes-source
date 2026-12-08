"""Mount the revised drive internals over MAIN981, photograph at the established stern eye."""
from pathlib import Path
import os
import sys
import shutil

here = Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent))
from K01ShoulderPump981 import client as previous
from K01HullSkin948.client import stage
from K01Rail970.review import playable

art, game = previous.art, previous.game
ev = previous.out.parent
out = ev/here.name
base = Path(game.read(previous.out/"selected-assets.json")["directory"])
reference = previous.out/"shipping"/base.name
obs = out/"observer"


def stage_cores():
    rows = game.read(out/"model/manifest.json")["parts"]
    for row in rows.values():
        row["fbx"] = str(out/"model"/row["fbx"])
    deps = sorted({v for row in rows.values() for v in row["slotAssets"].values()})
    return stage(prior=base,out=out,here=here,layer="z"*155+"Core982_144_P",
                 packages=[r["asset"] for r in rows.values()],dependencies=deps,
                 extra_recipe={"rows":rows},native_script=ev/"K01LiftDeck958/native_import.py")


def capture_berth(dest,height):
    wide = previous.wide
    observer = wide.previous.out/"observer"
    folder = out/"shipping"/dest.name/str(height)
    ref = game.read(reference/str(height)/"captures.json")["samples"]
    rows = game.read(out/"model/manifest.json")["parts"]
    def verify(report):
        assert report["passed"] and report["normalEntry"] and report["normalSessionUnchanged"]
        for sample,old in zip(report["samples"],ref,strict=True):
            assert all(sample[k]==old[k] for k in ("camera","rotation","fov","file","vpWidth","vpHeight","exposure"))
            for name,part in old["meshParts"].items():
                expected = dict(part)
                row = rows.get("batch_013_"+name)
                if row:
                    expected["triangles"] = row["triangles"]
                    expected["materials"] = {k:v+"."+v.rsplit("/",1)[1] for k,v in row["slotAssets"].items()}
                assert sample["meshParts"][name]==expected,(name,sample["meshParts"][name],expected)
    if not (folder/"captures.json").exists():
        os.environ[art.BASE_ONLY] = "0"
        game.capture("Distribution725",binary=observer/game.read(observer/"build.json")["binary"],folder=folder,
                     bundle_dir=dest/"mounted",height=height,seed=art.SEED,base_version=821,fixed_step=True,
                     expected_images=[s["file"] for s in ref],distribution_check=verify,shipping_symbols=wide.previous.symbols)
    verify(game.read(folder/"phase-110.json")["presentationMetrics"])


def build_observer():
    from K01HullSkin941 import observer as build_tools
    donor = ev/"K01LiftDeck965/observer"
    pins = game.read(donor/"build.json")["sourceHashes"].copy()
    normal = game.read(art.NORMAL/"acceptance-plan.json")["options"]["baseline_sources"]
    folders = [donor,*sorted(ev.glob("K01*/observer"),reverse=True)]
    sources = {}
    for key,sha in pins.items():
        files = [art.LAB/"Plugins/WayfarerRuntime/Source"/key]
        if key in normal:
            files.append(art.LAB/normal[key])
        files += [f/Path(key).name for f in folders if f!=obs]
        sources[key] = next(p for p in files if p.is_file() and game.digest(p)==sha)
    key = next(k for k in pins if k.endswith("/WayfarerAssets382Audit.inl"))
    src = sources[key].read_text("utf8")
    insert = src.index('    if (FParse::Param(FCommandLine::Get(),TEXT("WayfarerDistribution725")))')
    obs.mkdir(parents=True,exist_ok=True)
    target = obs/Path(key).name
    target.write_bytes((src[:insert]+(here/"ignition.inl").read_text("utf8")+"\n"+src[insert:]).encode("utf8"))
    sources[key] = target
    pins[key] = game.digest(target)
    if not (obs/"build.json").exists() or game.read(obs/"build.json")["sourceHashes"]!=pins:
        with art.exterior.reserve("build"):
            game.guard.idle(build_tools.H)
            build_tools.builder.build(obs,809,isolated_sources=sources)
    assert game.read(obs/"build.json")["sourceHashes"]==pins


def capture_power(dest):
    folder=out/"powered"/dest.name/"1080"
    def verify(report):
        assert report["passed"] and report["normalEntry"] and report["actualThrust"]
        shot=report["samples"][0]
        ref=next(s for s in game.read(reference/"1080/captures.json")["samples"] if s["file"]=="stern-whole.png")
        assert all(shot[k]==ref[k] for k in ("camera","rotation","fov","vpWidth","vpHeight"))
        assert all(m["visible"] and m["coreDriven"] and m["output"]>.1 for m in shot["motors"])
        for motor,side in zip(shot["motors"],(-1,1),strict=True):
            assert max(abs(a-b) for a,b in zip(motor["socket"],[-1197.2,side*470,78],strict=True))<.05
    phase_file=folder/"phase-110.json"
    binary=obs/game.read(obs/"build.json")["binary"]
    if not phase_file.exists():
        game.capture("K01CoreDeparture982",binary=binary,folder=folder,
                     bundle_dir=dest/"mounted",height=1080,seed=art.SEED,base_version=821,fixed_step=True,
                     expected_images=["stern-powered.png"],distribution_check=verify,shipping_symbols=previous.wide.previous.symbols)
    phase=game.read(phase_file)
    assert phase["actualPackagedClient"] and phase["passed"]
    assert not any(phase[k] for k in ("personalSaveAccessed","nativeWindow","osInput"))
    assert game.digest(folder/"crew-seed.json")==game.digest(art.SEED)
    metric=phase["presentationMetrics"]
    assert not metric["finalState"]["flight"]["dock"] and game.read(art.SEED)["flight"]["dock"]=="haven"
    verify(metric)
    game.write(folder/"departure.json",dict(client=game.digest(binary),mount=game.digest(dest/"mounted/files.json"),
        sourceSave=game.digest(art.SEED),photo=game.digest(folder/"stern-powered.png"),sample=metric["samples"][0]))


if __name__=="__main__":
    if shell:=shutil.which("pwsh.exe"):
        os.environ.setdefault("WF_AUDIT_POWERSHELL",shell)
    art.use_host_shell()
    with art.background_scope(out,task="K-01 dual recessed drive cores and rear-view comparison"):
        for op in sys.argv[1:]:
            if op=="stage":
                stage_cores()
            elif op=="observer":
                build_observer()
            else:
                dest=Path(game.read(out/"selected-assets.json")["directory"])
                if op in ("1080","720"):
                    capture_berth(dest,int(op))
                elif op=="power":
                    capture_power(dest)
                elif op=="playable":
                    playable(out=out,sel=dest,previous_out=previous.out,prefix="K01-AnnularCore982-")
                else:
                    raise ValueError(op)
