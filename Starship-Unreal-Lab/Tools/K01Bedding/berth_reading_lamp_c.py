"""Rebuild just the K-01 berth reading lamp as a flush, shielded round fixture."""
from pathlib import Path
from math import cos, sin, pi, sqrt
import json
import sys

import bpy
import numpy as np
from mathutils.bvhtree import BVHTree

sys.path.insert(0, str(Path(__file__).resolve().parent))
import sliding_fronts as geo

OUT = geo.STUDY / "berth-reading-lamp-c"
CX, WALL, CZ = 154.0, -308.72, 182.9
R, LENS_X, LENS_Z, LENS_CZ = 8.83, 4.55, 1.35, -5.75
HOOD, OPAL, METAL = "mat_0000", "mat_0022", "mat_0002"


def point(x, depth, z):
    return (CX + x, WALL + depth, CZ + z)


def circle(radius, depth, n=96):
    return [point(radius*cos(2*pi*i/n), depth, radius*sin(2*pi*i/n)) for i in range(n)]


def rim():
    part = geo.Part("part_01314")
    # Folded, satin installation ring and fine rolled retaining lip. Rear flange
    # touches the service wall; the ring never spans the optical aperture.
    profile = [(8.46,-.06),(9.03,-.06),(9.17,.045),(9.23,.24),(9.23,1.92),
               (9.21,2.6),(9.15,2.87),(9.05,3.04),(8.94,3.08),(8.84,3.03),
               (8.79,2.91),(8.77,2.69),(8.77,.34),(8.46,.34)]
    part.loft([circle(r,d,72) for r,d in profile], METAL)
    return part.object()


def seam(x):
    return -2.95 - 2.25*(x/R)**2


def crown(x,z):
    return 2.78 + 1.12*(1-(x*x+z*z)/(R*R)) - .09*z/R


def skin(x,z):
    edge=seam(x)
    if z>=edge+.14:
        return crown(x,z)
    # The low face turns inward to throw the beam down. At the junction a
    # rolled corner replaces the knife-edge joining the face and the hood.
    if z<=edge-.14:
        return crown(x,edge) + .57*(z-edge)
    delta=z-edge
    low_slope=.57
    high_slope=-2*1.12*edge/(R*R)-.09/R
    return crown(x,edge) + low_slope*delta + (high_slope-low_slope)*(delta+.14)**2/.56


def ellipse(scale,n=64):
    return [(scale*LENS_X*cos(2*pi*i/n),LENS_CZ+scale*LENS_Z*sin(2*pi*i/n)) for i in range(n)]


def optical_loop(scale, depth):
    return [point(x, skin(x,z)+depth,z) for x,z in ellipse(scale)]


def shell():
    p=geo.Part("part_00158")
    # Same angular samples on both boundaries, so the formed hood, lower
    # reflector and the window reveal meet without a T-junction.
    xs=sorted(set(round(x,8) for x in
              [R*cos(pi*i/36) for i in range(37)]+[x for x,_ in ellipse(1)]))
    cache={}
    def vert(x,d,z):
        key=tuple(round(v,6) for v in (x,d,z))
        if key not in cache:
            cache[key]=len(p.v)
            p.v.append(point(x,d,z))
        return cache[key]
    def face(ids):
        loop=list(dict.fromkeys(ids))
        if len(loop)>2:
            p.face(loop,HOOD)
    def limits(x):
        h=sqrt(max(0,R*R-x*x))
        s=max(-h,min(h,seam(x)))
        lheight=LENS_Z*sqrt(max(0,1-(x/LENS_X)**2))
        lower=max(-h,min(s,LENS_CZ-lheight))
        upper=max(-h,min(s,LENS_CZ+lheight))
        lo=max(upper,min(h,s-.14))
        hi=min(h,max(s,s+.14))
        return [-h,lower,upper,lo,s,hi,hi+(h-hi)*.33,hi+(h-hi)*.68,h]
    front=[]
    back=[]
    for x in xs:
        zs=limits(x)
        front.append([vert(x,skin(x,z),z) for z in zs])
        back.append([vert(x,.22,z) for z in (zs[0],zs[-1])])
    for i in range(len(xs)-1):
        for j in range(len(front[i])-1):
            if j==1 and -LENS_X < (xs[i]+xs[i+1])/2 < LENS_X:
                continue
            face([front[i][j],front[i+1][j],front[i+1][j+1],front[i][j+1]])
        face([*back[i],*reversed(back[i+1])])
        for k in (0,-1):
            face([back[i][k],back[i+1][k],front[i+1][k],front[i][k]])
    # Join the exact sampled aperture to a recessed optical bed. Every vertex
    # introduced by the full disk's circumference is also present on this lip.
    inside=[i for i,x in enumerate(xs) if -LENS_X<=x<=LENS_X]
    edge=[front[i][1] for i in inside]+[front[i][2] for i in reversed(inside[1:-1])]
    loops=[edge]
    for scale,offset in ((.983,-.06),(.959,-.20),(.925,-.55)):
        pts=[]
        for idx in edge:
            a,_,b=p.v[idx]
            x=(a-CX)*scale
            z=LENS_CZ+(b-CZ-LENS_CZ)*scale
            pts.append(vert(x,skin(x,z)+offset,z))
        loops.append(pts)
    for a,b in zip(loops,loops[1:]):
        for i in range(len(a)):
            k=(i+1)%len(a)
            face([a[i],a[k],b[k],b[i]])
    face(loops[-1])
    # Cast-in lower cut-off lip, open towards the aisle. At pillow height the
    # upper edge intercepts the direct view into the lower part of the lens.
    # Its ends turn back into the same dark cup; neither enters the metal rim.
    sections=[]
    for i in range(37):
        u=-1+2*i/36
        x=6.60*u
        top=-7.2+2.35*u*u
        h=.86*(1-.76*u*u)
        reach=2.94*(1-.96*u*u)
        root=skin(x,top)
        skirt=skin(x,top-h)
        section=[(skirt-.09,top-h),(skirt+.13,top-h),
                 (root+reach-.27,top-.37),(root+reach-.06,top-.23),
                 (root+reach,top-.11),(root+reach-.05,top-.035),
                 (root+reach-.15,top),(root+reach-.32,top-.035),
                 (root-.07,top-.30)]
        sections.append([point(x,d,z) for d,z in section])
    p.loft(sections,HOOD,False,True)
    return p.object()


def lens():
    p=geo.Part("part_00159")
    p.loft([optical_loop(s,d) for s,d in
            ((.912,-.54),(.942,-.47),(.946,-.41),(.932,-.36),
             (.85,-.30),(.68,-.255),(.41,-.222),(.16,-.21))],OPAL,False,True)
    return p.object()


def normals(obj):
    m=obj.data
    for f in m.polygons:
        f.use_smooth=len(f.vertices)<=4
    m.set_sharp_from_angle(angle=.80)
    m.update()


def visible(obj,eye,trees):
    # Independent first-hit check to the live diffuser vertices; sampling gives
    # the visible area projected into the eye rather than just the component ID.
    eye=np.array(eye,dtype=float)
    v,t=geo.geometry(obj)
    total=shown=0.
    for f in t:
        pts=v[f]
        hit=pts.mean(axis=0)
        d=hit-eye
        dist=np.linalg.norm(d)
        area=np.cross(pts[1]-pts[0],pts[2]-pts[0])
        # Mirror from Blender reverses winding.
        projected=max(0.,np.dot(area,d/dist))*.5/(dist*dist)
        if projected<1e-12: continue
        total+=projected
        blocked=any(tree.ray_cast(eye,d/dist,dist-.02)[0] is not None for tree in trees)
        if not blocked: shown+=projected
    return dict(directionWeightedLensVisibility=round(shown/total,3) if total else 0,
                unoccludedProjectedSolidAngleSr=round(shown,7))


def lock_export_triangles(obj):
    # Use exactly the tessellation that produced the sight rays and clay. FBX
    # importers otherwise choose their own splits for the optical bed n-gon.
    src=obj.data
    src.calc_loop_triangles()
    triangles=list(src.loop_triangles)
    vertices=[v.co[:] for v in src.vertices]
    loops=[list(t.loops) for t in triangles]
    faces=[list(t.vertices) for t in triangles]
    flat=[i for tri in loops for i in tri]
    normal=[src.corner_normals[i].vector[:] for i in flat]
    dst=bpy.data.meshes.new(src.name+"_explicit")
    dst.from_pydata(vertices,[],faces)
    for m in src.materials: dst.materials.append(m)
    for tri,poly in zip(triangles,dst.polygons):
        poly.material_index=src.polygons[tri.polygon_index].material_index
        poly.use_smooth=True
    for source_layer in src.uv_layers:
        target=dst.uv_layers.new(name=source_layer.name)
        for j,old in enumerate(flat):
            target.data[j].uv=source_layer.data[old].uv
    dst.normals_split_custom_set(normal)
    dst.update()
    obj.data=dst
    return faces


def check_written_triangles(path,faces):
    from importlib import reload
    from build_mattress_deck import bedding
    tree,_=reload(bedding.fbx2json).parse(str(path),use_namedtuple=True)
    objects=next(e for e in tree.elems if e.id==b"Objects")
    geom=next(e for e in objects.elems if e.id==b"Geometry")
    raw=np.array(next(e.props[0] for e in geom.elems if e.id==b"PolygonVertexIndex"))
    assert len(raw)==3*len(faces),path
    tris=raw.reshape(-1,3).copy()
    assert (tris[:,:2]>=0).all() and (tris[:,2]<0).all(),path
    tris[:,2]=-1-tris[:,2]
    assert np.array_equal(tris,faces),path
    return len(tris)


def main():
    OUT.mkdir(parents=True,exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.preferences.filepaths.save_version=0
    objects=[shell(),lens(),rim()]
    for ob in objects:
        normals(ob)
        assert len(ob.data.materials)==1
    for name,color,rough,metal in ((HOOD,(.057,.061,.059),.39,.13),
                                   (METAL,(.28,.31,.29),.34,.77),
                                   (OPAL,(.86,.78,.59),.29,0)):
        mat=geo.material(name)
        mat.diffuse_color=(*color,1)
        mat.roughness=rough
        mat.metallic=metal
    trees=[BVHTree.FromPolygons(*geo.geometry(ob),all_triangles=True) for ob in objects]
    pupil=point(0,skin(0,LENS_CZ)-.21,LENS_CZ)
    blend=OUT/"K01-Berth-Reading-Lamp-C.blend"
    audit={tag:visible(objects[1],eye,trees) for tag,eye in
           (("pillow",(142,-232,105)),("aisle",(0,15,160)),("front",(154,-153,182.9)))}
    if "--probe" in sys.argv:
        print("CUT-OFF PROBE",audit,flush=True)
        return
    bpy.ops.wm.save_as_mainfile(filepath=str(blend))
    faces={ob.name:lock_export_triangles(ob) for ob in objects}
    geo.OUT=OUT
    assets=geo.export(objects)
    for part,row in assets.items():
        path=OUT/"fbx"/(Path(row["asset"]).name+".fbx")
        row["triangles"]=check_written_triangles(path,faces[part])
        row["sha256"]=geo.digest(path)
    info=dict(design="C / flush round reading light",assets=assets,
              geometry=dict(centre=[CX,WALL,CZ],outerDiameterCm=18.46,
                            lensCentre=pupil,lensNormal=[0,.869,-.495],
                            lensVisible=audit,wallY=WALL,upperWallClearanceCm=round(192.93-CZ-9.23,3)),
              blendSha256=geo.digest(blend),addCollision=False,desktopInstalled=False)
    (OUT/"geometry.json").write_text(json.dumps(info,indent=2)+"\n",encoding="utf-8")
    print("C-LAMP READY",[(k,r["triangles"]) for k,r in assets.items()],audit,flush=True)


def clay():
    from mathutils import Vector
    bpy.ops.wm.open_mainfile(filepath=str(OUT/"K01-Berth-Reading-Lamp-C.blend"))
    render_dir=OUT/"grey"
    render_dir.mkdir(exist_ok=True)
    scene=bpy.context.scene
    for obj in scene.objects:
        for vert in obj.data.vertices:
            vert.co=(vert.co-Vector((CX,-WALL,CZ)))*.01
    for key,color,metal,rough in (
            (HOOD,(.105,.110,.111),.16,.34),
            (METAL,(.35,.36,.36),.6,.31),
            (OPAL,(.66,.67,.66),0.,.4)):
        mat=bpy.data.materials[key]
        mat.use_nodes=True
        node=next(n for n in mat.node_tree.nodes if n.type=="BSDF_PRINCIPLED")
        for field,value in (("Base Color",(*color,1)),("Roughness",rough),("Metallic",metal)):
            node.inputs[field].default_value=value
    bpy.ops.mesh.primitive_plane_add(size=2,location=(0,.0003,0),rotation=(pi*.5,0,0))
    wall=bpy.context.object
    wall.name="Studio backing only"
    wallmat=bpy.data.materials.new("Neutral backing")
    wallmat.diffuse_color=(.235,.247,.245,1.)
    wall.data.materials.append(wallmat)
    def aim(o,target):
        o.rotation_euler=(Vector(target)-o.location).to_track_quat("-Z","Y").to_euler()
    for name,local,watts,size in (("Left softbox",(-.27,-.37,.49),7,.36),
                                  ("Right softbox",(.30,-.45,.12),3,.30),
                                  ("Lower bounce",(.04,-.14,-.30),1.5,.22)):
        data=bpy.data.lights.new(name,"AREA")
        data.energy=watts
        data.shape="DISK"
        data.size=size
        obj=bpy.data.objects.new(name,data)
        scene.collection.objects.link(obj)
        obj.location=local
        aim(obj,(0,0,0))
    scene.world=bpy.data.worlds.new("Neutral studio")
    scene.world.use_nodes=True
    for n in scene.world.node_tree.nodes:
        if n.type=="BACKGROUND":
            n.inputs["Color"].default_value=(.58,.60,.62,1)
            n.inputs["Strength"].default_value=.29
    camera=bpy.data.objects.new("Inspection",bpy.data.cameras.new("Inspection"))
    scene.collection.objects.link(camera)
    scene.camera=camera
    camera.data.type="ORTHO"
    camera.data.ortho_scale=.235
    camera.data.clip_start=.002
    camera.data.clip_end=10
    scene.render.engine="CYCLES"
    scene.cycles.device="CPU"
    scene.cycles.samples=22
    scene.cycles.use_denoising=True
    scene.render.threads_mode="FIXED"
    scene.render.threads=6
    scene.render.resolution_x=560
    scene.render.resolution_y=500
    scene.render.resolution_percentage=100
    scene.view_settings.view_transform="AgX"
    for name,vec in (("01-aisle",(-154,-323.72,-22.90)),
                     ("02-profile",(.80,-.57,.19)),
                     ("03-pillow",(-12,-76.72,-77.90))):
        target=Vector((0,-.018,0))
        camera.location=target+Vector(vec).normalized()*.48
        aim(camera,target)
        scene.render.filepath=str(render_dir/(name+".png"))
        bpy.ops.render.render(write_still=True)


if __name__=="__main__":
    if "--clay" in sys.argv:
        clay()
    else:
        main()
