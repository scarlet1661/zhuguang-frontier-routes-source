"""Build and export only the closed galley counter and door changes over the approved geometry."""
from pathlib import Path
import json,sys
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

HERE=Path(__file__).resolve().parent
LAB=HERE.parents[1]
EV=LAB/"Automation/Evidence"
BASE=EV/"K01GalleySinkStudy/fixed-a/fit-r2"
LOCKERS=EV/"K01CabinLockers760"
OUT=EV/"K01GalleySinkStudy/lower-cabinets/closed-detail"
for p in (LAB/"Tools",LAB/"Tools/GalleyDrinkStudy/detail",LAB/"Tools/GalleySinkA",HERE):
    sys.path.insert(0,str(p))
from forms import MIRROR
from hardware import hinge,palm_pad,vent,worktop_front
from sheet import form_drainboard,press_door
from GalleySinkA.model import triangles_of
from stock_cut import source_surface


def load_objects(file,keys):
    with bpy.data.libraries.load(str(file),link=False) as (source,dest):
        assert set(keys)<=set(source.objects)
        dest.objects=keys
    for ob in dest.objects:
        bpy.context.collection.objects.link(ob)
        for slot in ob.material_slots:
            name=slot.material.name.split('.')[0]
            known=bpy.data.materials.get(name)
            if known is not None:slot.material=known
    return {ob.name:ob for ob in dest.objects}


def counter_uv(obj,row):
    f,_,layers=source_surface(LAB,row)
    which=np.flatnonzero(np.max(np.abs(f[:,:,2]-108.),axis=1)<.002)
    reference=f[which,:,:2]
    inv=np.linalg.inv(np.concatenate([reference,np.ones((*reference.shape[:2],1))],axis=2))
    for poly in obj.data.polygons:
        co=np.array([obj.data.vertices[obj.data.loops[i].vertex_index].co[:] for i in poly.loop_indices])
        if (np.abs(co[:,2]-108.)>.0005).any():continue
        pos=np.column_stack((co[:,:2],np.ones(len(co))))
        for loop,v in zip(poly.loop_indices,pos):
            weights=np.einsum("k,nkj->nj",v,inv);j=int(np.argmax(weights.min(1)))
            for target,exact in zip(obj.data.uv_layers,layers):
                target.data[loop].uv=weights[j]@exact[which[j]]


def trace(obj,origin,direction):
    pts,ids=triangles_of(obj)
    tree=BVHTree.FromPolygons(pts,ids,all_triangles=True)
    p,_,_,_=tree.ray_cast(Vector(np.array(origin)*MIRROR),Vector(np.array(direction)*MIRROR))
    return None if p is None else list(np.asarray(p)*MIRROR)


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.preferences.filepaths.save_version=0
    (OUT/"fbx").mkdir(exist_ok=True,parents=True)
    rows={r["id"]:r for r in json.loads((LAB/"SourceData/import-manifest.json").read_bytes())["parts"]}
    flags={r["actor"]:r for r in json.loads((LAB/"SourceData/runtime-bindings.json").read_bytes())["actors"]}
    released=json.loads((LOCKERS/"geometry.json").read_bytes())["assets"]
    models=load_objects(BASE/"K01-Galley-Fixed-Tap-A.blend",["part_00167"])
    b=models["part_00167"]
    old_bowl=[v.co.copy() for v in b.data.vertices if v.co.z<107.8]
    models.update(load_objects(LOCKERS/"K01-CabinetFronts-A.blend",["part_00169","part_00171"]))
    form_drainboard(b)
    vents=[-91.,-101.,-111.,-121.]
    press_door(models["part_00169"],-24.,[])
    press_door(models["part_00171"],-104.,vents)
    models["part_00164"]=worktop_front(rows["part_00164"])
    counter_uv(models["part_00164"],rows["part_00164"])
    for i,x in enumerate(vents):
        models[f"part_{1336+i:05d}"]=vent(x)
    for i,(x,z) in enumerate(((-24,34.95),(-24,72.05),(-104,34.95),(-104,72.05))):
        models[f"part_{1418+i:05d}"]=hinge(x,z)
    models["part_00202"]=palm_pad(-24.)
    models["part_00203"]=palm_pad(-104.)
    unchanged={tuple(round(k,4) for k in v.co) for v in b.data.vertices if v.co.z<107.8}
    assert all(tuple(round(k,4) for k in v) in unchanged for v in old_bowl)
    probes={str(y):[round(trace(b,(x,y,125),(0,0,-1))[2],3) for x in (17.0,7.,-3.,-6.5,-11.)]
            for y in (-261.5,-249.5,-237.8)}
    for heights in probes.values():
        assert all(a>=b-.003 for a,b in zip(heights,heights[1:])),heights
    assert max(v.co.x for v in b.data.vertices)<20.65
    for x in vents:
        for dx in (.94,1.12,1.28):
            ray=(x+dx,-185.,30.8)
            assert trace(models["part_00171"],ray,(0,-1,0)) is None
            assert trace(models[f"part_{1336+vents.index(x):05d}"],ray,(0,-1,0)) is None
    for k,x in (("part_00169",-24),("part_00171",-104)):
        door=models[k]
        assert trace(door,(x,-180.,75.5),(0,-1,0)) is None
        assert abs(trace(door,(x,-180.,52.),(0,-1,0))[1]+193.13)<.03
    assets={}
    for key,ob in models.items():
        row=rows[key]
        ob.name=ob.data.name=key
        for s in ob.material_slots:
            name=s.material.name
            if '.' in name and bpy.data.materials.get(name.split('.')[0]):s.material=bpy.data.materials[name.split('.')[0]]
        ob.data.calc_loop_triangles()
        low=min(t.area for t in ob.data.loop_triangles)
        assert low>1e-9,(key,'zero-area triangle',low)
        coords=np.array([v.co[:] for v in ob.data.vertices])*MIRROR-row['origin']
        mats=[s.material.name for s in ob.material_slots]
        assert mats[0]==row["slots"][0] and len(set(mats))==len(mats),(key,mats,row['slots'])
        assert len(ob.data.uv_layers)==2 and not flags[key]['mechanism'] and not flags[key]['collisionEnabled']
        assets[key]=dict(asset="/Game/Wayfarer/Meshes/"+Path(row["fbx"]).stem+"_"+key,
            sourceTriangles=released.get(key,{}).get('triangles',row['triangles']),
            triangles=len(ob.data.loop_triangles),slots=mats,uvChannels=2,pivot=row["origin"],
            bounds=[coords.min(0).tolist(),coords.max(0).tolist()])
    (OUT/"geometry.json").write_text(json.dumps(dict(assets=assets,clearance=dict(
        currentPocketClear=True,closedDoors=2,originalBelowLipVertices=len(old_bowl),drainboardDescentCm=probes,
        actualVentOpenings=len(vents),pressDepthCm=.98,witnessXcm=[17,7,-3,-6.5,-11])),indent=2),encoding="utf8")
    bpy.ops.wm.save_as_mainfile(filepath=str(OUT/"K01-Galley-Closed-Detail.blend"))
    for key,ob in models.items():
        row=assets[key];pivot=np.array(row["pivot"])*MIRROR
        for v in ob.data.vertices:v.co=(np.asarray(v.co)-pivot)/100
        bpy.ops.object.select_all(action="DESELECT");ob.select_set(True);bpy.context.view_layer.objects.active=ob
        bpy.ops.export_scene.fbx(filepath=str(OUT/"fbx"/(Path(row["asset"]).name+".fbx")),use_selection=True,
            object_types={"MESH"},axis_forward="-Y",axis_up="Z",apply_unit_scale=True,
            apply_scale_options="FBX_SCALE_UNITS",mesh_smooth_type="OFF",bake_anim=False)
    print("closed counter assets", {k:v["triangles"] for k,v in assets.items()},probes,flush=True)


if __name__=="__main__":main()
