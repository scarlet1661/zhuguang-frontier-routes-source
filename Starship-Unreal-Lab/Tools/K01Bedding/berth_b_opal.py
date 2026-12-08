"""Preserve the private old lens' local emissive falloff in the relocated lens."""
import os
from contextlib import ExitStack
from pathlib import Path
import shutil
import sys

LAB=Path(__file__).resolve().parents[2]
TOOLS=Path(__file__).resolve().parent
sys.path.insert(0,str(TOOLS))
import round_lamp_opal as original

REF=LAB/"Automation/Evidence/K01BeddingStudy/berth-reading-lamp-c/reference-fit"
OUT=REF.parents[1]/"berth-reading-zone-b/left/opal"
SOURCE_INSTANCE=original.INSTANCE
FOLDER="/Game/Wayfarer/K01BerthReadingColumn/"
INSTANCE=FOLDER+"MI_K01_ReadingOpal"
MASTER=FOLDER+"M_K01_ReadingOpal"

def commandlet():
    import unreal as u
    if os.environ["WF_DECK_PHASE"]=="import":
        # This source is the existing lamp MI prior to its private falloff pass.
        assert u.EditorAssetLibrary.duplicate_asset(SOURCE_INSTANCE,INSTANCE)
    original.MATERIAL=MASTER
    original.INSTANCE=INSTANCE
    original.DIFFUSION=original.DIFFUSION.replace("13.628524,-4.112073","-26.721476,-58.862073")
    original.commandlet()

def stage():
    from service_wall_client import game,exterior
    OUT.mkdir(exist_ok=True,parents=True)
    exterior.OUT=OUT
    game.guard.idle(game.host)
    rels={name:exterior.relative(name) for name in (SOURCE_INSTANCE,INSTANCE,MASTER)}
    with ExitStack() as stack:
        stack.enter_context(exterior.stage(exterior.dependencies({"opal":original.STOCK})))
        for rel in rels.values():
            hosted=game.host/rel
            assert not hosted.exists() and not (LAB/rel).exists()
            hosted.parent.mkdir(exist_ok=True,parents=True)
            stack.callback(hosted.unlink,missing_ok=True)
        source=REF/"native"/rels[SOURCE_INSTANCE]
        assert game.digest(source)==game.read(REF/"native-ready.json")[rels[SOURCE_INSTANCE].as_posix()]
        shutil.copy2(source,game.host/rels[SOURCE_INSTANCE])
        if (OUT/"native-ready.json").exists():
            for rel,key in game.read(OUT/"native-ready.json").items():
                assert game.digest(OUT/"native"/rel)==key
                shutil.copy2(OUT/"native"/rel,game.host/rel)
        else:
            for phase in ("import","reopen"):
                env=dict(os.environ,WF_DECK_LAB=str(LAB),WF_VISUAL_STUDY_DIR=str(OUT),WF_DECK_PHASE=phase,
                    WAYFARER_COMMANDLET="1",PYTHONDONTWRITEBYTECODE="1")
                args=[str(game.engine/"UnrealEditor-Cmd.exe"),game.project,"-run=pythonscript","-script="+str(Path(__file__)),*game.guard.FLAGS]
                with exterior.reserve("texture"):
                    game.run_tool(args,game.host,"opal-"+phase,OUT,env)
                assert (OUT/f"opal-{phase}.json").exists(),phase
            assert game.read(OUT/"opal-import.json")==game.read(OUT/"opal-reopen.json")
            hashes={}
            for name in (INSTANCE,MASTER):
                r=rels[name]
                dest=OUT/"native"/r
                dest.parent.mkdir(parents=True,exist_ok=True)
                shutil.copy2(game.host/r,dest)
                hashes[r.as_posix()]=game.digest(dest)
            game.write(OUT/"native-ready.json",hashes)
        game.write(OUT/"asset.json",dict(asset=INSTANCE,cookSinglePackageNoRefs=True))
        if not (OUT/"bundle/files.json").exists():
            game.bundle(OUT,Path(INSTANCE[6:]),"K01BerthBOpalCook",assets_only=True,extra_assets=[MASTER],
                        container_name="z"*48+"K01ReadingColumnOpal_804_P")

if __name__=="__main__":
    (commandlet if os.environ.get("WAYFARER_COMMANDLET") else stage)()
