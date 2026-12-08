"""Seat B2: fair the shoulder rail into its pivot ear after the first Shipping review."""
from pathlib import Path
import json
import math
import os
import sys

LAB=Path(__file__).resolve().parents[2]
ROOT=LAB/"Automation/Evidence/K01PilotSeatStudy"
FIRST=ROOT/"open-frame-b2"
BASE=ROOT/"open-frame-b"
OUT=FIRST/"shoulder-fit"
HARD=OUT/"hardware"
sys.path.insert(0,str(Path(__file__).parent))


def read(p):
    return json.loads(p.read_bytes())


def write(p,value):
    p.write_text(json.dumps(value,indent=2,ensure_ascii=False),encoding="utf8")


def sculpt():
    import bpy
    import numpy as np
    import bmesh
    for folder in (OUT/"fbx",HARD/"fbx"):
        folder.mkdir(parents=True,exist_ok=True)
    bpy.ops.wm.open_mainfile(filepath=str(FIRST/"K01-PilotSeat-B2.blend"))
    bpy.context.preferences.filepaths.save_version=0
    obj=bpy.data.objects["part_00069"]
    row=read(FIRST/"geometry.json")
    data=obj.data
    stats={}
    for side in (-1,1):
        channel=obj.vertex_groups[f"Pressed seat channel {side}"].index
        ear=obj.vertex_groups[f"Shoulder frame eye {side}"].index
        face=[]
        pin=[]
        for v in data.vertices:
            x,y,z=v.co
            group={g.group for g in v.groups}
            if channel in group and z>134.:
                p=max(0.,min(1.,(z-134.)/9.))
                v.co.x=x+2.08*p*p*(3-2*p)
                if z>143.25:face.append(v.co.x)
            elif ear in group:
                fy=-y-side*27.12
                fz=z-148.70
                r=math.hypot(fy,fz)
                if r<1.70:
                    pin.append(tuple(v.co))
                    continue
                # Aim the rounded lower tail along the rail. Keep the circular bore untouched.
                if fz<0:
                    v.co.y=y-side*.43*(-fz)
                    if z<146.9:v.co.z=146.9+(z-146.9)*.74
        assert face and min(face)>682.78,(side,min(face))
        assert len(pin)==128,(side,len(pin))
        stats[str(side)]=dict(railFrontAtJointX=min(face),lugFrontX=681.15,
                              frontSeparationCm=round(min(face)-681.15,3),unchangedBoreVertices=len(pin))
    data.update()
    bm=bmesh.new()
    bm.from_mesh(data)
    assert all(e.is_manifold for e in bm.edges)
    bm.free()
    data.calc_loop_triangles()
    assert all(t.area>1.e-8 for t in data.loop_triangles)
    hard=row["assets"]["part_00069"]
    assert len(data.loop_triangles)==hard["triangles"]==11204
    xyz=np.array([list(v.co) for v in data.vertices])*(1,-1,1)
    local=xyz-np.asarray(hard["pivot"])
    hard["bounds"]=[local.min(0).tolist(),local.max(0).tolist()]
    assert xyz[:,0].max()<725. and np.abs(xyz[:,1]).max()<39.
    row["shoulderFit"]=stats
    write(OUT/"geometry.json",row)
    write(HARD/"geometry.json",dict(assets={"part_00069":hard}))
    bpy.ops.wm.save_as_mainfile(filepath=str(OUT/"K01-PilotSeat-B2.blend"))
    for v in data.vertices:v.co=(np.asarray(v.co)-np.asarray(hard["pivot"])*(1,-1,1))/100
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active=obj
    filename=Path(hard["asset"]).name+".fbx"
    bpy.ops.export_scene.fbx(filepath=str(HARD/"fbx"/filename),use_selection=True,object_types={"MESH"},
                             axis_forward="-Y",axis_up="Z",apply_unit_scale=True,apply_scale_options="FBX_SCALE_UNITS",
                             mesh_smooth_type="OFF",bake_anim=False)
    for original in (HARD/"fbx"/filename,FIRST/"fbx"/"batch_000_part_00064.fbx"):
        dest=OUT/"fbx"/original.name
        if not dest.exists():os.link(original,dest)
    print("Rolled rail ends seated beneath shoulder ears",stats,flush=True)


def complete_overlay(review):
    from contextlib import ExitStack
    import shutil
    game=review.game
    ext=review.exterior
    folder=OUT/"one-package"
    folder.mkdir(exist_ok=True)
    ext.OUT=folder
    geometry=read(OUT/"geometry.json")["assets"]
    assets={k:v["asset"] for k,v in geometry.items()}
    materials={s:"/Game/Wayfarer/Materials/Instances/MI_"+s for v in geometry.values() for s in v["slots"]}
    cloth=["/Game/Wayfarer/PilotSeat756/"+s for s in ("M_K01_SeatWeave","T_K01_SeatWeave_BC","T_K01_SeatWeave_N")]
    sources={assets["part_00064"]:FIRST,assets["part_00069"]:HARD}
    sources.update({name:BASE for name in cloth})
    pins={}
    for name,original in sources.items():
        rel=ext.relative(name)
        checksum=read(original/"native-ready.json")[rel.as_posix()]
        assert checksum==game.digest(original/"native"/rel)
        pins[name]=checksum
    if (folder/"bundle/files.json").exists():
        assert read(folder/"packed-sources.json")==pins
        return folder/"bundle"
    ext.observe_stop_request()
    game.guard.idle(game.host)
    with ExitStack() as clean:
        clean.enter_context(ext.stage(ext.dependencies({**assets,**materials})))
        for name,original in sources.items():
            rel=ext.relative(name)
            target=game.host/rel
            assert target.resolve().is_relative_to((game.host/"Content").resolve())
            target.parent.mkdir(parents=True,exist_ok=True)
            if target.exists():
                if game.digest(target)==pins[name]:continue
                hold=folder/"host-hold"/rel
                assert not hold.exists()
                hold.parent.mkdir(parents=True,exist_ok=True)
                os.replace(target,hold)
                clean.callback(os.replace,hold,target)
            else:
                clean.callback(target.unlink,missing_ok=True)
            shutil.copy2(original/"native"/rel,target)
        names=list(sources)
        game.write(folder/"asset.json",dict(asset=names[0],cookSinglePackageNoRefs=True))
        game.bundle(folder,Path(names[0][6:]),"K01SeatB2CompleteCook",assets_only=True,extra_assets=names[1:],
                    container_name="zzzzzzzzzzK01PilotSeatB2Final_757_P")
    game.write(folder/"packed-sources.json",pins)
    return folder/"bundle"


def shipping():
    import detail_review as review
    import detail_plates as sheets
    import numpy as np
    if not (HARD/"native-ready.json").is_file():
        review.stage_meshes(HARD,"K01PilotSeatB2ShoulderCook","zzzzzzzzzzK01SeatB2Shoulder_757_P")
    bundle=complete_overlay(review)
    old=OUT/"shipping"
    held=OUT/"diagnostic-layered-captures"
    if (OUT/"review-bundle/files.json").is_file() and old.is_dir() and not held.exists():
        assert old.resolve().parent==held.resolve().parent==OUT.resolve()
        assert (old/"after/720/captures.json").is_file() and not (OUT/"shoulder-photo-check.json").exists()
        old.rename(held)
    review.OUT=OUT
    for h in (720,1080):
        review.capture(h,bundle)
    sheets.out=sheets.plates.out=OUT
    sheets.stats()
    sheets.comparison("aisle",720,"b-to-b2-aisle.jpg")
    sheets.comparison("rear-quarter",1080,"b-to-b2-rear-quarter.jpg")
    sheets.close_details()
    counts={}
    for h in (720,1080):
        def pixels(folder):
            p=folder/"shipping/after"/str(h)/"rear-quarter.png"
            return np.array(sheets.plates.openimg(p),dtype=np.int16)
        dif=np.abs(pixels(FIRST)-pixels(OUT)).max(axis=2)
        scale=h/720
        shoulder=dif[int(192*scale):int(274*scale),int(519*scale):int(805*scale)]
        counts[h]=int((shoulder>12).sum())
        # The vertex count did not change; this verifies the fitted overlay actually won load order.
        assert counts[h]>=60,(h,counts)
    write(OUT/"shoulder-photo-check.json",counts)


if __name__=="__main__":
    if "--" in sys.argv and sys.argv[-1]=="sculpt":
        sculpt()
    elif sys.argv[-1]=="shipping":
        shipping()
    elif sys.argv[-1]=="grey":
        import detail_plates as sheets
        sheets.plates.out=OUT
        sheets.plates.grey()
