"""Replace only the two flange meshes in an isolated copy of the first B2 native assets."""
import json
import math
import os
from pathlib import Path

import unreal as u

LAB = Path(os.environ["WF_B2_LAB"])
OUT = LAB / "Automation/Evidence/PumpFlanges742/relief-radius"
assert Path(u.Paths.project_dir()).resolve() == (LAB/"Automation/Work/Release382Assets").resolve()
assert "-nullrhi" in u.SystemLibrary.get_command_line().lower()
sub = u.get_default_object(u.StaticMeshEditorSubsystem)
lib = u.EditorAssetLibrary


def rays(section, sign):
    vs, ix, ns, *_ = section
    vv = [(v.x*sign, v.y, v.z) for v in vs]
    nn = [(v.x*sign, v.y, v.z) for v in ns]
    triangles = []
    indices=iter(ix)
    for ia,ib,ic in zip(indices,indices,indices):
        a,b,c = vv[ia],vv[ib],vv[ic]
        by,bz,cy,cz = b[1]-a[1],b[2]-a[2],c[1]-a[1],c[2]-a[2]
        determinant = by*cz-bz*cy
        if abs(determinant)>1.e-8 and max(a[0],b[0],c[0])>.2:
            triangles.append((a,b[0]-a[0],c[0]-a[0],by,bz,cy,cz,determinant,nn[ia],nn[ib],nn[ic]))
    def sample(y,z):
        hits=[]
        for a,bx,cx,by,bz,cy,cz,d,na,nb,nc in triangles:
            qy,qz=y-a[1],z-a[2]
            s=(qy*cz-qz*cy)/d
            t=(by*qz-bz*qy)/d
            if min(s,t,1-s-t)>=-1.e-6:
                n=[(1-s-t)*x+s*b+t*c for x,b,c in zip(na,nb,nc)]
                hits.append((a[0]+s*bx+t*cx,tuple(x/math.hypot(*n) for x in n)))
        assert hits,(y,z)
        return max(hits)
    return sample


def profile(section, sign):
    cast = rays(section, sign)
    min_pad_normal, max_floor_spread, worst_tilt = 1., 0., 0.
    depths = []
    for i in range(6):
        a=i*math.pi/3
        for offset in (-1.26,0,1.26):
            t,n = cast(7.7*math.cos(a)-offset*math.sin(a),7.7*math.sin(a)+offset*math.cos(a))
            assert abs(t-3)<.018,(i,offset,t)
            min_pad_normal = min(min_pad_normal,n[0])
        a+=math.pi/6
        floor=[cast(8.35*math.cos(a)-off*math.sin(a),8.35*math.sin(a)+off*math.cos(a))
               for off in (-.91,0,.91)]
        depths.append(round(3-floor[1][0],3))
        max_floor_spread=max(max_floor_spread,max(t for t,_ in floor)-min(t for t,_ in floor))
        for _,n in floor:
            dot=sum(x*y for x,y in zip(n,floor[1][1]))
            worst_tilt=max(worst_tilt,math.degrees(math.acos(max(-1,min(1,dot)))))
    assert min_pad_normal>.996 and min(depths)>.90 and max_floor_spread<.055 and worst_tilt<3., (
        min_pad_normal,depths,max_floor_spread,worst_tilt)
    return dict(pocketDepthCm=depths, floorHeightRangeCm=round(max_floor_spread,4),
                floorShadingNormalSpreadDegrees=round(worst_tilt,3), seatAxialNormalMin=round(min_pad_normal,5))


def check(key, row, phase):
    mesh = lib.load_asset("/Game/Wayfarer/Meshes/batch_009_"+key)
    assert isinstance(mesh,u.StaticMesh)
    if phase=="import":
        for lod,source in enumerate(row["lods"]):
            assert sub.import_lod(mesh,lod,str(OUT/"fbx"/source["file"]))==lod
        assert lib.save_loaded_asset(mesh,False)
    assert mesh.get_num_lods()==3 and sub.get_simple_collision_count(mesh)==0
    assert mesh.get_editor_property("body_setup").get_editor_property("collision_trace_flag")==u.CollisionTraceFlag.CTF_USE_DEFAULT
    slots=[str(s.get_editor_property("imported_material_slot_name")) for s in mesh.static_materials]
    assert slots==row["slots"],(key,slots)
    for j,slot in enumerate(row["slots"]):
        assert mesh.get_material(j).get_path_name().split(".")[0]=="/Game/Wayfarer/Materials/Instances/MI_"+slot
    check_lods=[]
    for i,lod in enumerate(row["lods"]):
        metal,gasket=[u.ProceduralMeshLibrary.get_section_from_static_mesh(mesh,i,j) for j in (0,1)]
        assert len(metal[1]) and len(gasket[1]) and (len(metal[1])+len(gasket[1]))//3==lod["triangles"]
        bounds=[[round(fn(getattr(p,axis) for p in metal[0]),3) for axis in "xyz"] for fn in (min,max)]
        assert bounds==[[-3.,-10.,-10.],[3.,10.,10.]],(key,i,bounds)
        data=dict(triangles=lod["triangles"],boundsCm=bounds)
        if i==0:
            data.update(profile(metal,row["sign"]))
        check_lods.append(data)
    return dict(lods=check_lods,slots=row["slots"],simpleCollisionShapes=0)


phase=os.environ["WF_B2_RELIEF_PHASE"]
assert phase in ("import","reopen")
parts=json.loads((OUT/"geometry.json").read_bytes())["parts"]
report={key:check(key,row,phase) for key,row in parts.items()}
(OUT/(phase+".json")).write_text(json.dumps(report,indent=2)+"\n",encoding="utf8")
