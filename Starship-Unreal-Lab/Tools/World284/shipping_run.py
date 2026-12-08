"""Prepare or run only the isolated material comparison; no desktop deployment."""
from pathlib import Path
import sys

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "World283"))
from package import build, E, read, write

OUT = E / "MineMaterial284-20261101"


def prepare(out, task):
    native = read(OUT / "native.json")
    group = native["group"]
    assert native["passed"] and len(group) == 7 and group[0]=="R" and group[1:].isdigit()
    assert len(native["outputs"]) == 6 and all(k.startswith(f"Content/World284/{group}/") for k in native["outputs"])
    source = (HERE.parent / "World283/MineRuntime.inl").read_text("utf8")
    prefix, sep, _ = source.partition("Map MineGame283(AWayfarerGameRuntime& R)")
    assert sep and source.count(sep) == 1
    revised = task=="MAIN285"
    shots = (HERE / ("MaterialShots285.inl" if revised else "MaterialShots.inl")).read_text("utf8")
    if revised:
        prefix += (HERE/"StagedSurface.inl").read_text("utf8")+"\n"
    assert shots.count("@VARIANT_FOLDER@") == 1
    label="Mine285" if revised else "Mine284"
    build(out=out, task=task, label=label, audit_include=prefix+shots.replace("@VARIANT_FOLDER@",f"/Game/World284/{group}"), extra_assets=native["outputs"])
    import container_check
    container_check.OUT = out
    folder=Path(read(out/"candidate.json")["archive"])/"Windows"
    _,_,rows=container_check.list_container(folder,label.lower())
    exports={r["Filename"].replace("\\","/").lower():r for r in rows if r["ChunkType"]=="ExportBundleData"}
    proof={}
    for rel in native["outputs"]:
        matched=[r for name,r in exports.items() if name.endswith("/wayfarercandidate/"+rel.lower())]
        assert len(matched)==1 and matched[0]["DeliveryType"]=="Installed" and int(matched[0]["Size"])>0,rel
        proof[rel]={k:matched[0][k] for k in ("Hash","Size","ChunkType")}
    write(out/"container.json",dict(archive=str(folder),passed=True,exports=proof))


if __name__=="__main__":
    args=sys.argv[1:]
    revised=args[:1]==["--staged"]
    if revised: args=args[1:]
    task,label,out=("MAIN285","mine285",E/"MineMaterial285-20261101") if revised else ("MAIN284","mine284",OUT)
    if args==["prepare"]: prepare(out,task)
    elif args in (["1080"],["720"]):
        assert read(out/"container.json")["passed"]
        # Load explicitly: World278 reuses the same module filename.
        sys.path.insert(0,str(HERE.parent/"World283"))
        from render import capture
        capture(int(args[0]),evidence=out,task=task,label=label)
    else: raise SystemExit("[--staged] prepare | 1080 | 720")
