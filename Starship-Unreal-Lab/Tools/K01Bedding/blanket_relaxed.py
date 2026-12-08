"""Re-lay the turned blanket edge on the mattress, keeping the approved sewn cloth."""
import hashlib
import json
import math
import sys
from pathlib import Path

import bpy
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import model as bed
from blanket_finish import MARGIN, cut_row
from build_mattress_deck import world_mesh

BASE = HERE.parents[1] / "Automation/Evidence/K01BeddingStudy/turned-back-b"
PREVIOUS = BASE / "blanket-wool-finish"
OUT = BASE / "blanket-relaxed"
SCENE = "K01-Bunk-Wool-Drape.blend"
PART = "part_01296"
FLIP = np.array([1., -1., 1.])


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def smooth(t):
    t = np.clip(t, 0., 1.)
    return t * t * (3. - 2. * t)


def bell(value, center, scale):
    return np.exp(-((value - center) / scale) ** 2)


def laid_row(t, fall, original):
    old_fold, old_width, old_radius, end = cut_row(t, fall)
    start = old_fold - old_width - math.pi * old_radius
    # Both ends of the pattern are fixed. Redistribute slack between the turn and the panel.
    edge = 181.6 + 14.3*t + 1.05*math.sin(math.pi*t) + .50*math.sin(2*math.pi*t) + .68*fall
    radius = 1.06 + .19*math.sin(math.pi*t) + .22*t + .13*fall
    fold = .5*(edge + start + math.pi*radius)
    width = edge - fold
    back = np.linspace(width, 0., 21)
    angle = np.linspace(math.pi, 0., 13)[1:]
    old_body = np.linspace(old_fold, end, 77)[1:]
    body = old_body + (fold-old_fold)*(1.-smooth((old_body-old_fold)/47.))
    x = np.r_[fold+back, fold-radius*np.sin(angle), body]
    developed = np.r_[fold-math.pi*radius-back, fold-radius*angle, body]
    rest = 1.03 + .24*bell(t, 0., .09) + .60*smooth(fall)
    lifting = rest+(2.*radius-rest)*np.exp(-(back/(4.5+1.2*t))**1.65)
    lifting += .12*bell(t, .3, .30)*bell(back, 7., 5.)*smooth(back/4.)
    lift = np.r_[lifting, radius*(1.-np.cos(angle)), np.zeros_like(body)]
    y = -291.70 + 103.40*t
    # Shallow, offset undulations support both layers. The free hem settles across them.
    ripple = 1.20*bell(x, 200.+14.*(1.-t), 15.5)*bell(t,.55,.43)
    ripple += .66*bell(x, 223.-10.*t, 12.)*bell(t,.88,.42)
    ripple += .34*bell(x, 183.+6.*(1.-t), 13.)*bell(t,.44,.36)
    over = (17.8+.70*np.cos((x-185.)/23.)+.35*bell(x,231.,20.))*fall
    bend = 5.9
    a = np.minimum(math.pi/2., over/bend)
    drop = bend*(1.-np.cos(a)) + np.maximum(0.,over-bend*math.pi/2.)
    out = bend*np.sin(a)+np.sin(a)*(.72*ripple+lift)*(.92+.08*np.cos(a))
    out += smooth(fall)*(.39+.40*np.sin((x-182.)/17.))
    z = np.array([bed.sheet_z(float(v),y) for v in x])
    z += .49+ripple*(.40+.60*np.cos(a))+lift*np.cos(a)-drop
    target = np.column_stack((x,y+out,z))
    influence = (1.-smooth((original[:,0]-220.)/35.))[:,None]
    centers = original + influence*(target-original)
    u = MARGIN+(1.-2.*MARGIN)*(developed-start)/(end-start)
    v = 1.-MARGIN-(1.-2.*MARGIN)*(108.*t+18.*fall)/126.
    return centers, np.column_stack((u,np.full_like(u,v))), influence


def normalised(v):
    return v / np.linalg.norm(v, axis=-1, keepdims=True).clip(1.e-12)


def section_metrics(field, tree):
    edge = field[:52,0]
    straight = np.linspace(edge[0,0],edge[-1,0],len(edge))
    distances = []
    for x,y in edge[7:48:2,:2]:
        hits = []
        top = 120.
        for _ in range(4):
            pt, _, _, _ = tree.ray_cast((float(x-2.5),float(y),top),(0.,0.,-1.))
            if pt is None:
                break
            top = float(pt.z)-.008
            hits.append(float(pt.z))
        if len(hits)==4:
            distances.append(hits[1]-hits[2])
    patch = field[:52]
    sel=(patch[:,:,0]>=187.) & (patch[:,:,0]<=219.) & (patch[:,:,1]>=-238.) & (patch[:,:,1]<=-196.)
    lift=[float(z-bed.sheet_z(float(x),float(y))) for x,y,z in patch[sel]]
    return dict(freeHemMaxBowCm=round(float(max(abs(straight-edge[:,0]))),3),
                maxMidSurfaceAboveMattressCm=round(max(lift),3),
                medianAirBelowTurnCm=round(float(np.median(distances)),3) if distances else None,
                airSamples=len(distances))


def build():
    from mathutils.bvhtree import BVHTree

    previous = json.loads((PREVIOUS/"geometry.json").read_bytes())
    assert digest(PREVIOUS/SCENE) == previous["blendSha256"]
    bpy.ops.wm.open_mainfile(filepath=str(PREVIOUS/SCENE))
    bpy.context.preferences.filepaths.save_version=0
    ob=bpy.data.objects[PART]
    mesh=ob.data
    old, faces, old_tree=world_mesh(ob)
    rows=[(t,0.) for t in np.linspace(0.,1.,52)]
    rows += [(1.,f) for f in np.r_[np.linspace(.027,.45,9),np.linspace(.50,1.,11)]]
    shape=(len(rows),109,3)
    n=shape[0]*shape[1]
    boundary=bed.perimeter(np.arange(n).reshape(shape[:2]).tolist())
    assert len(old)==2*n+len(boundary)
    original=(.5*(old[:n]+old[n:2*n])).reshape(shape)
    half=np.linalg.norm(old[:n]-old[n:2*n],axis=1).reshape(shape[:2])*.5
    change=[laid_row(t,f,row) for (t,f),row in zip(rows,original)]
    field=np.stack([row[0] for row in change])
    uv=np.stack([row[1] for row in change]).reshape(-1,2)
    influence=np.stack([row[2] for row in change]).reshape(-1,1)
    normals=normalised(np.cross(np.gradient(field,axis=1),np.gradient(field,axis=0)))
    outline=field.reshape(-1,3)[boundary]
    tangent=np.roll(outline,-1,axis=0)-np.roll(outline,1,axis=0)
    outward=normalised(np.cross(tangent,normals.reshape(-1,3)[boundary]))
    rim=outline+outward*half.ravel()[boundary,None]*.72
    new=np.concatenate([(field+half[:,:,None]*normals).reshape(-1,3),
                        (field-half[:,:,None]*normals).reshape(-1,3),rim])
    moved=influence.ravel()>0
    moved=np.r_[moved,moved,moved[boundary]]
    loop_points=np.array([loop.vertex_index for loop in mesh.loops])
    source_uv=np.zeros((len(old),2))
    old_loop_uv=np.empty(len(loop_points)*2,dtype=np.float32)
    mesh.uv_layers[0].data.foreach_get("uv",old_loop_uv)
    source_uv[loop_points]=old_loop_uv.reshape(-1,2)
    uv=source_uv[:n]+influence*(uv-source_uv[:n])
    rim_uv=uv[boundary].copy()
    uv_tangent=np.roll(rim_uv,-1,axis=0)-np.roll(rim_uv,1,axis=0)
    rim_uv+=normalised(np.column_stack((-uv_tangent[:,1],uv_tangent[:,0])))*[.0022,.0035]
    per_vertex_uv=np.concatenate([uv,uv,rim_uv])
    for i in np.flatnonzero(moved):
        mesh.vertices[int(i)].co=tuple(new[i]*FLIP)
    for layer in mesh.uv_layers:
        data=np.empty_like(old_loop_uv)
        layer.data.foreach_get("uv",data)
        values=data.reshape(-1,2)
        affected=moved[loop_points]
        values[affected]=per_vertex_uv[loop_points[affected]]
        layer.data.foreach_set("uv",data)
    mesh.update()

    points, new_faces, tree=world_mesh(ob)
    assert len(new_faces)==len(faces)==previous["assets"][PART]["triangles"]
    assert np.array_equal(old[~moved],points[~moved]) and len(mesh.uv_layers)==2
    before,after=section_metrics(original,old_tree),section_metrics(field,tree)
    print("fold profile",before,after,flush=True)
    assert after["freeHemMaxBowCm"]<before["freeHemMaxBowCm"]
    assert after["maxMidSurfaceAboveMattressCm"]<before["maxMidSurfaceAboveMattressCm"]
    intersections=[(a,b) for a,b in tree.overlap(tree) if a<b and set(new_faces[a]).isdisjoint(new_faces[b])]
    if intersections:
        a,b=intersections[0]
        raise ValueError(("cloth overlaps",len(intersections),points[new_faces[a]],points[new_faces[b]],a,b))
    for name in (bed.PILLOW,bed.WELT,"part_00146"):
        assert not tree.overlap(world_mesh(bpy.data.objects[name])[2]),name
    curtain=np.load(bed.LAB/"Automation/Evidence/K01BunkCurtainStudy/strap-a/upper-fall/part_00160.npz")
    assert not tree.overlap(BVHTree.FromPolygons(curtain["pointsUE"].tolist(),curtain["faces"].tolist(),all_triangles=True))
    mattress=world_mesh(bpy.data.objects[bed.SHEET])[2]
    touching={i for face,_ in tree.overlap(mattress) for i in new_faces[face]}
    depths=[]
    for i in touching:
        surface,normal,_,dist=mattress.find_nearest(tuple(points[i]))
        if np.dot(points[i]-np.asarray(surface),np.asarray(normal))>0.:
            depths.append(dist)
    intrusion=max(depths,default=0.)
    assert intrusion<.15,("mattress",intrusion)
    drawers=max(bed.rows[k]["boundsMax"][2] for k in ("part_00148","part_00150","part_00149","part_00151"))
    clearance=float(points[:,2].min()-drawers)
    assert clearance>0.
    stock=previous["assets"][PART]
    local=points-np.asarray(stock["pivot"])
    asset={**stock,"bounds":[local.min(0).tolist(),local.max(0).tolist()]}
    OUT.mkdir(exist_ok=True,parents=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(OUT/SCENE))
    record=dict(assets={PART:asset},blendSha256=digest(OUT/SCENE),sourceBlendSha256=previous["blendSha256"],
                foldProfile={"before":before,"after":after},maxMattressIntrusionCm=round(intrusion,4),
                hemAboveDrawerFrontsCm=round(clearance,3),selfIntersections=0,pillowIntersections=0,
                curtainIntersections=0,unchangedVertices=int(sum(~moved)),desktopInstalled=False)
    (OUT/"geometry.json").write_text(json.dumps(record,indent=2),encoding="utf8")
    fbx=OUT/"fbx"/(Path(stock["asset"]).name+".fbx")
    fbx.parent.mkdir(exist_ok=True)
    pivot=np.asarray(stock["pivot"])*FLIP
    for vert in mesh.vertices:
        vert.co=(np.asarray(vert.co)-pivot)/100.
    bpy.ops.object.select_all(action="DESELECT")
    ob.select_set(True)
    bpy.context.view_layer.objects.active=ob
    bpy.ops.export_scene.fbx(filepath=str(fbx),use_selection=True,object_types={"MESH"},axis_forward="-Y",
                             axis_up="Z",apply_unit_scale=True,apply_scale_options="FBX_SCALE_UNITS",
                             mesh_smooth_type="OFF",bake_anim=False)


if __name__=="__main__":
    build()
