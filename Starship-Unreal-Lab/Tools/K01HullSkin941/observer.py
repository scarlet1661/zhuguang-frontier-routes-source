"""Use MAIN940's runtime and replace only its inspection camera with the established two views."""
from pathlib import Path
import sys

here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent))
from K01Boarding843 import client as old
from RockStation613 import beacon_distance671 as builder
from Build516.benchmark import H

art,game,e=old.art,old.game,old.evidence
out=e/here.name
dst=out/"observer"
current=e/"K01VentService937/observer"


def build():
    dst.mkdir(exist_ok=True,parents=True)
    pinned=game.read(current/"build.json")["sourceHashes"].copy()
    normal=game.read(art.NORMAL/"acceptance-plan.json")["options"]["baseline_sources"]
    pins={}
    directories=[current,*sorted(e.glob("K01*/observer"),reverse=True)]
    for name,h in pinned.items():
        leaf=Path(name).name
        candidates=[art.LAB/"Plugins/WayfarerRuntime/Source"/name]
        if name in normal:
            candidates.append(art.LAB/normal[name])
        candidates.extend(d/leaf for d in directories)
        found=next((p for p in candidates if p.is_file() and game.digest(p)==h),None)
        assert found is not None,name
        pins[name]=found
    key=next(k for k in pins if k.endswith("/WayfarerAssets382Audit.inl"))
    old_camera=(old.OBSERVER/Path(key).name).read_text("utf-8")
    start=old_camera.index('    if (FParse::Param(FCommandLine::Get(),TEXT("WayfarerDistribution725")))')
    end=old_camera.index('    if(FParse::Param(FCommandLine::Get(),TEXT("WayfarerDistribution725")))',start)
    camera=old_camera[start:end]
    body=pins[key].read_text("utf-8")
    insertion=body.index('if(FParse::Param(FCommandLine::Get(),TEXT("WayfarerDistribution725")))')
    source=dst/Path(key).name
    source.write_text(body[:insertion]+camera+body[insertion:],encoding="utf-8")
    pins[key]=source
    pinned[key]=game.digest(source)
    if not (dst/"build.json").exists() or game.read(dst/"build.json")["sourceHashes"]!=pinned:
        with art.exterior.reserve("build"):
            game.guard.idle(H)
            builder.build(dst,809,isolated_sources=pins)
    assert game.read(dst/"build.json")["sourceHashes"]==pinned
