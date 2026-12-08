"""Mount a one-mesh overlay on MAIN958 and revisit its exact lift-raising frame."""
import os
from pathlib import Path
import shutil
import subprocess
import sys

here = Path(__file__).resolve().parent
sys.path.insert(0, str(here.parent))
from K01LiftDeck958 import client as last

game, art = last.game, last.art
out = last.out.parent / here.name
base = Path(game.read(last.out / "selected-assets.json")["directory"])
prior_shots = game.read(last.out / "review-capture.json")
ref_dir = Path(prior_shots["folder"])
deck = "batch_002_part_00494"


def stage(row):
    return last.prior.mast.previous.prior.builder.stage(
        prior=base, out=out, here=here, packages=[row["asset"]],
        native_script=last.out/"native_import.py", extra_recipe={"rows":{deck:row}},
        layer="z"*134+"LiftDeck959_123_P")


def run():
    row = dict(game.read(out/"model/manifest.json")["parts"][deck])
    row["fbx"] = str(out/"model"/row["fbx"])
    dest = stage(row)
    old = game.read(last.out/"playable.json")
    binary = Path(old["executable"])
    assert game.digest(binary) == prior_shots["binary"]
    art.prepare_playable(binary, output=out, build_name="K01-LiftDeck959-"+dest.name,
                         release_manifest=art.NORMAL/"static.json", overlay=dest/"mounted",
                         shipping_symbols=last.prior.mast.previous.prior.views.old.previous.symbols)
    game_info = game.read(out/"playable.json")
    launcher = Path(game_info["workingDirectory"])/"逐光.exe"
    if not launcher.exists():
        shutil.copy2(old["launcher"], launcher)
    game.write(out/"playable.json",dict(game_info, launcher=str(launcher),installedOnDesktop=False))
    old_sample = game.read(ref_dir/"phase-110.json")["presentationMetrics"]["samples"][0]
    assert old_sample["file"] == "raising.png"
    assert game.digest(ref_dir/"raising.png")==prior_shots["images"]["raising.png"]
    shot = out/"shipping"/dest.name/"720"
    if not (shot/"phase-110.json").is_file():
        camera = game.read(Path(prior_shots["baseline"])/"capture_summary.json")
        names = sorted(old_sample["parts"])
        src = (last.access/"access953_review.py").read_text(encoding="utf8")
        src = last.replace(src,'len(s["parts"]) == 7','set(s["parts"]) == set('+repr(names)+')')
        runner = out/"capture.py"
        runner.write_bytes(src.encode())
        subprocess.run([sys.executable,"-X","utf8",str(runner),"capture","--obs",str(last.obs),
                        "--mount",str(dest/"mounted"),"--eye",*map(str,camera["localEye"]),
                        "--aim",*map(str,camera["localAim"]),"--fov",str(camera["fov"]),
                        "--height","720","--poses","0.89:raising.png","--out",str(shot)],check=True)
    phase = game.read(shot/"phase-110.json")
    pm = phase["presentationMetrics"]
    assert phase["passed"] and phase["actualPackagedClient"] and pm["normalEntry"] and pm["normalSessionUnchanged"]
    assert not any(phase[k] for k in ("nativeWindow","osInput","personalSaveAccessed"))
    assert game.digest(shot/"crew-seed.json")==game.digest(ref_dir/"crew-seed.json")
    frame, = pm["samples"]
    for field in ("camera","rotation","fov","exposure","extension","file","vpHeight"):
        assert frame[field] == old_sample[field], field
    expected = {k:dict(v) for k,v in old_sample["parts"].items()}
    expected["part_00494"]["triangles"] = row["triangles"]
    assert frame["parts"] == expected
    assert game.digest(shot/"raising.png") != prior_shots["images"]["raising.png"]
    game.write(out/"review-capture.json",dict(
        before=str(ref_dir/"raising.png"),after=str(shot/"raising.png"),
        camera=frame["camera"],rotation=frame["rotation"],extension=frame["extension"],sameExposure=True,
        meshTriangles=row["triangles"],binarySha256=prior_shots["binary"],
        beforeSha256=prior_shots["images"]["raising.png"],afterSha256=game.digest(shot/"raising.png")))


if __name__ == "__main__":
    if pwsh := shutil.which("pwsh.exe"):
        os.environ.setdefault("WF_AUDIT_POWERSHELL",pwsh)
    art.use_host_shell()
    with art.background_scope(out,task="K-01 pressed lift deck sidewalls; matched raising frame"):
        run()
