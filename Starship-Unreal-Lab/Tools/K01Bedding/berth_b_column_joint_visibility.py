"""Check where the actual deck, mattress and header leave the changed shell visible."""
from pathlib import Path
from math import cos, radians, tan
import json
import sys
import bpy
from mathutils import Vector

sys.path.insert(0,str(Path(__file__).resolve().parent))
from berth_b_column_joints import OUT,BASE,surface,geo

study=geo.STUDY
def read(folder,ids):
    src,=folder.glob("*.blend")
    with bpy.data.libraries.load(str(src),link=False) as (_,loaded):
        loaded.objects=ids
    return [surface(o) for o in loaded.objects]

def ship(p):
    return Vector((p[0],-p[1],p[2]))

def test():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    old,=read(BASE,["part_00156"])
    new,=read(OUT,["part_00156"])
    other=[]
    for path,ids in [
        ("underbunk-fronts/sliding-e",["part_00146"]),("turned-back-b/mattress-and-deck-r1",["part_00147"]),
        ("turned-back-b/pillow-b-finish",["part_01297"]),("berth-header-fabric-continuous",["part_00004","part_00009"]),
        ("berth-reading-zone-b/backing",["part_01301"]),("berth-reading-zone-b/right",["part_00153"])]:
        other.extend(read(study/path,ids))
    eye=Vector((0.,15.,160.))
    forward=(Vector((210.,-234.,98.))-eye).normalized()
    right=Vector((0,0,1)).cross(forward).normalized()
    up=forward.cross(right)
    focal=640/tan(radians(38.))
    metrics={}
    for code,box in [('crown',(225,60,425,165)),('foot',(250,370,370,490))]:
        alteredBoundary=[]
        normalChanges=[]
        for y in range(box[1],box[3]):
            for x in range(box[0],box[2]):
                ray=ship((forward+right*((x+.5-640)/focal)-up*((y+.5-360)/focal)).normalized())
                a=old.ray_cast(ship(eye),ray)
                b=new.ray_cast(ship(eye),ray)
                if not (a[1] or b[1]):continue
                limits=[r[3] for g in other if (r:=g.ray_cast(ship(eye),ray))[1]]
                far=min(limits,default=1.e6)+.005
                oldVisible=a[1] is not None and a[3]<far
                newVisible=b[1] is not None and b[3]<far
                if oldVisible!=newVisible:alteredBoundary.append((x,y))
                if oldVisible and newVisible and a[1].dot(b[1])<cos(radians(10)):
                    normalChanges.append((x,y))
        def count(pts):
            return dict(pixels=len(pts),bounds=None if not pts else [min(x for x,y in pts),min(y for x,y in pts),
                max(x for x,y in pts),max(y for x,y in pts)])
        metrics[code]=dict(visibleOutlineChanges=count(alteredBoundary),visibleNormalChangesAbove10Degrees=count(normalChanges))
    (OUT/"game-view-projection.json").write_text(json.dumps(metrics,indent=2),encoding="utf-8")
    print("720p model projection with bedding and trim occlusion",metrics,flush=True)

if __name__=="__main__":
    test()
