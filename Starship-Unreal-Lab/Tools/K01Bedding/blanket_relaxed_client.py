"""Import the softened fold into the isolated host, retaining the previous cooked wool."""
from contextlib import ExitStack
from pathlib import Path
import shutil

from blanket_client import BASE, LAB, exterior, game, pictures
from CargoDeck753.prepare import stage_meshes

OUT=BASE/"blanket-relaxed"
PRIOR=BASE/"blanket-wool-finish"


def stage():
    exterior.OUT=OUT
    exterior.observe_stop_request()
    game.guard.idle(game.host)
    geometry=game.read(OUT/"geometry.json")
    assert game.digest(OUT/"K01-Bunk-Wool-Drape.blend")==geometry["blendSha256"]
    assert geometry["sourceBlendSha256"]==game.read(PRIOR/"geometry.json")["blendSha256"]
    expected=game.read(PRIOR/"native-ready.json")
    with ExitStack() as stash:
        for name in ("M_K01_BrushedCheck","T_K01_BrushedCheck_BC","T_K01_BrushedCheck_N"):
            rel=Path("Content/Wayfarer/BunkBlanket")/(name+".uasset")
            source=PRIOR/"native"/rel
            target=game.host/rel
            assert game.digest(source)==expected[rel.as_posix()]
            assert target.resolve().is_relative_to((game.host/"Content").resolve()) and not (LAB/rel).exists()
            if target.exists():
                assert game.digest(target)==expected[rel.as_posix()]
            else:
                target.parent.mkdir(exist_ok=True,parents=True)
                stash.callback(target.unlink,missing_ok=True)
                shutil.copy2(source,target)
        stage_meshes(OUT,"K01BlanketRelaxedCook","zzzzzzzzzzzzzzzzzzK01BlanketRelaxed_779_P")


if __name__=="__main__":
    stage()
    pictures(OUT,PRIOR)
