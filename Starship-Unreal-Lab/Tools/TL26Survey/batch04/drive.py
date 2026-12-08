"""Build a two-phase ramp cycle and matching original field-of-view cameras."""
import copy
import sys
import numpy as np
from scope import ART,B3,HERE,LOW,OLD_SCOPE,OUT,UP,read,write
sys.path.insert(0,str(HERE.parent))
from plan import about, compact

FOOT="r2-ramp-foot"
TOE="ramp-touchdown"
TRAVEL_ONLY="ramp-touchdown-at-102cm"


def mechanism():
    return next(m for m in read(OUT/"after/mechanisms.json")["mechanisms"] if m["id"]=="boarding_ramp")


def motion(m):
    mid=np.asarray(m["tMid"][UP],float)
    end=np.asarray(m["partTransforms"][LOW]["t1"],float)
    direction=(end[:3,3]-mid[:3,3])/m["extendCm"]
    assert abs(np.linalg.norm(direction)-1.)<1.e-5
    assert np.allclose(end[:3,:3],mid[:3,:3],atol=1.e-6,rtol=0)
    for angle in np.r_[np.arange(0.,m["angleDeg"],1.),m["angleDeg"]]:
        rot=about(m["pivotUECm"],m["axisUE"],angle)
        yield "fold",float(angle),{UP:rot,LOW:rot}
    assert np.max(np.abs(rot-mid))<.002
    for length in np.r_[np.arange(0.,m["extendCm"],.5),m["extendCm"]]:
        move=mid.copy()
        move[:3,3]+=direction*length
        yield "slide",float(length),{UP:mid,LOW:move}
    assert np.max(np.abs(move-end))<1.e-6


def make():
    source=read(OLD_SCOPE/"before/inspection-plan.json")
    previous=read(B3/"after/inspection-plan.json")
    selection=read(OUT/"selection.json")
    assert source["boxes"]==previous["boxes"] and len(source["boxes"])==86
    assert all(p["asset"]==selection["before"][p["id"]]["asset"] for p in source["parts"])
    orig=next(s for s in source["shots"] if s["name"]==FOOT)
    touch=copy.deepcopy(orig)
    touch.update(name=TOE,eye=[880.,-800.,-43.],target=[790.,-700.,-190.],hfov=60.)
    m=mechanism()
    states=list(motion(m))
    old=next(m for m in read(ART/"staging-p0/data/mechanisms.json")["mechanisms"] if m["id"]=="boarding_ramp")
    for k in (UP,LOW):
        assert np.allclose(np.asarray(old["partTransforms"][k]["t1"])[:3].ravel(),orig["transforms"][k],rtol=0,atol=.000001)
    for variant in ("before","after"):
        p=copy.deepcopy(source)
        p["parts"]=[dict(id=k,**{f:r[f] for f in ("asset","triangles","slot")}) for k,r in selection[variant].items()]
        p["shots"]=[copy.deepcopy(orig),copy.deepcopy(touch)]
        p.update(cycle=[],routes=[],openings=[],mechanisms=[])
        if variant=="after":
            p["mechanisms"]=["boarding_ramp"]
            p["cycle"]=[dict(stage=stage,value=v,transforms=compact(transforms)) for stage,v,transforms in states]
            end=compact(states[-1][2])
            for camera in p["shots"]:
                camera["transforms"].update(end)
            # Control for the 5.2 cm change, with identical rebuilt meshes.
            p["shots"].append(dict(copy.deepcopy(touch),name=TRAVEL_ONLY))
        write(OUT/variant/"inspection-plan.json",p)


if __name__=="__main__":
    make()
