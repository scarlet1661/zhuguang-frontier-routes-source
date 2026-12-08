"""Stage two fixed nozzle liners over MAIN974 and photograph them from the original berth camera."""
import os
from pathlib import Path
import shutil
import sys

here = Path(__file__).resolve().parent
lab = here.parents[1]
sys.path.insert(0, str(lab / "Tools"))
from K01DoorLeaf974 import client as door
from K01HullSkin948.client import stage
from K01HullSkin942 import client as wide

art, game, ev = door.art, door.game, door.ev
out = ev / here.name
base = Path(game.read(door.out / "selected-assets.json")["directory"])


def stage_liners():
    rows = game.read(out / "model/manifest.json")["parts"]
    for row in rows.values():
        row["fbx"] = str(out / "model" / row["fbx"])
    return stage(prior=base, out=out, here=here, layer="z"*148+"Nozzle975_137_P",
                 packages=[r["asset"] for r in rows.values()],
                 dependencies=[rows["batch_013_part_02516"]["slotAssets"]["K01_Liner"]],
                 extra_recipe={"rows":rows}, native_script=ev/"K01LiftDeck958/native_import.py")


def capture(dest, height):
    shot = out / "stern" / dest.name / str(height)
    if (shot / "captures.json").is_file():
        return
    ref = game.read(ev/"K01Access954/shipping/4f16629360ea/1080/captures.json")["samples"][0]
    names = art.WIDE+([art.ROOF] if height==1080 else [])
    def check(metric):
        assert metric["passed"] and metric["normalEntry"] and metric["normalSessionUnchanged"]
        s=metric["samples"][0]
        assert all(s[k]==ref[k] for k in ("file","camera","rotation","fov","exposure"))
        models=game.read(out/"model/manifest.json")["parts"]
        for name,row in models.items():
            key=row["part"][-10:]
            part=s["meshParts"][key]
            expected=row["originalTriangles"] if dest==base else row["triangles"]
            assert part["triangles"]==expected and part["mesh"].split(".")[0]==row["asset"]
            if dest!=base:
                assert part["materials"]["K01_Liner"].split(".")[0]==row["slotAssets"]["K01_Liner"]
    os.environ[art.BASE_ONLY]="0"
    observer=wide.previous.out/"observer"
    game.capture("Distribution725",binary=observer/game.read(observer/"build.json")["binary"],folder=shot,
                 bundle_dir=dest/"mounted",height=height,seed=art.SEED,base_version=821,fixed_step=True,
                 expected_images=names,distribution_check=check,shipping_symbols=wide.previous.symbols)


if __name__ == "__main__":
    if shell := shutil.which("pwsh.exe"):
        os.environ.setdefault("WF_AUDIT_POWERSHELL", shell)
    art.use_host_shell()
    out.mkdir(parents=True,exist_ok=True)
    with art.background_scope(out, task="K-01 fixed exhaust liner panels, stern berth camera"):
        for op in sys.argv[1:]:
            if op == "stage":
                stage_liners()
            elif op == "before":
                for height in (720,1080):
                    capture(base,height)
            elif op == "after":
                dest=Path(game.read(out/"selected-assets.json")["directory"])
                for height in (720,1080):
                    capture(dest,height)
            elif op == "playable":
                from K01Rail970.review import playable
                dest=Path(game.read(out/"selected-assets.json")["directory"])
                playable(out=out,sel=dest,previous_out=door.out,prefix="K01-Nozzle975-")
            else:
                raise ValueError(op)
