"""Build the selected turned-back bunk in ship centimetres, for an isolated K-01 overlay."""
from pathlib import Path
from math import atan2, cos, exp, hypot, pi, sin, sqrt
import hashlib
import json
import sys

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.geometry import delaunay_2d_cdt

LAB = Path(__file__).resolve().parents[2]
OUT = LAB / "Automation/Evidence/K01BeddingStudy/turned-back-b"
MIRROR = np.array((1., -1., 1.))
SHEET, BLANKET, PILLOW, WELT = "part_00147", "part_01296", "part_01297", "part_01298"
TAU = 2*pi
rows = {r["id"]: r for r in json.loads((LAB/"SourceData/import-manifest.json").read_bytes())["parts"]}
sys.path.insert(0, str(Path(bpy.utils.resource_path("LOCAL"))/"scripts/addons_core/io_scene_fbx"))
import fbx2json


def ease(x):
    t = min(1., max(0., x))
    return t*t*(3.-2.*t)


class Surface:
    """Points and oriented faces in UE space; the authoring scene uses mirrored Y."""
    def __init__(self, ident):
        self.ident = ident
        self.points, self.tex, self.faces = [], [], []

    def point(self, xyz, uv=None):
        self.points.append(tuple(xyz))
        self.tex.append(tuple(uv if uv is not None else (xyz[0]/100, -xyz[1]/100)))
        return len(self.points)-1

    def grid(self, lines, underside=False):
        for a,b in zip(lines, lines[1:]):
            for j in range(len(a)-1):
                face = (a[j], a[j+1], b[j+1], b[j])
                self.faces.append(face[::-1] if underside else face)

    def object(self):
        mesh = bpy.data.meshes.new(self.ident)
        mesh.from_pydata((np.array(self.points)*MIRROR).tolist(), [], [f[::-1] for f in self.faces])
        mesh.update()
        name = rows[self.ident]["slots"][0]
        mat = bpy.data.materials.new(name) if not bpy.data.materials.get(name) else bpy.data.materials[name]
        mesh.materials.append(mat)
        for channel in ("UVMap", "SourceProjection"):
            uv = mesh.uv_layers.new(name=channel)
            for i,loop in enumerate(mesh.loops):
                uv.data[i].uv = self.tex[loop.vertex_index]
        mesh.uv_layers.active_index = 0
        for face in mesh.polygons:
            face.use_smooth = True
        obj = bpy.data.objects.new(self.ident, mesh)
        bpy.context.collection.objects.link(obj)
        return obj


def sheet_z(x, y):
    # Fabric compresses beneath the pillow and draws into two short bias folds at its shoulder.
    compression = .88*exp(-((x-132)/19)**2-((y+239)/31)**2)
    tension = .47*exp(-((x-158)/20)**2)*exp(-((y+222+.57*(x-154))/3.9)**2)
    tension += .22*exp(-((x-154)/14)**2-((y+259-.34*(x-152))/3.0)**2)
    edge = min(ease((x-102.6)/10), ease((y+293.45)/6), ease((-186.55-y)/6))
    return 80.5+(tension-compression)*edge


def mattress():
    # Retain every source triangle below the top panel and its exact perimeter.
    row = rows[SHEET]
    src,_ = fbx2json.parse(str(LAB/"SourceData/FBX"/row["fbx"]), use_namedtuple=True)
    objs = next(o for o in src.elems if o.id==b"Objects")
    geom = next(g for g in objs.elems if g.id==b"Geometry" and g.props[1].split(b"\0")[0]==SHEET.encode())
    raw = {k.id:k.props[0] for k in geom.elems if k.id in (b"Vertices",b"PolygonVertexIndex")}
    xyz = np.asarray(raw[b"Vertices"]).reshape(-1,3)*100*MIRROR + row["origin"]
    original = np.asarray(raw[b"PolygonVertexIndex"]).reshape(-1,3).copy()
    original[original<0] = -1-original[original<0]
    skin = Surface(SHEET)
    shared, rim = {}, set()

    def corner(p):
        key=tuple(np.round(p,5))
        if key not in shared:
            shared[key]=skin.point(p)
        return shared[key]

    for tri in original:
        p = xyz[tri]
        if np.all(p[:,2]>80.49):
            continue
        face = [corner(v) for v in p]
        # Express each retained source triangle with its outward UE-space winding.
        normal = np.cross(p[1]-p[0],p[2]-p[0])
        if normal.dot(p.mean(0)-row["origin"]) < 0:
            face.reverse()
        skin.faces.append(face)
        rim.update(corner(v) for v in p if v[2]>80.49)
    rim = sorted(rim,key=lambda i:atan2(skin.points[i][1]+240,skin.points[i][0]-215))
    outline = [Vector(skin.points[i][:2]) for i in rim]
    def inside(x,y):
        return all((b.x-a.x)*(y-a.y)-(b.y-a.y)*(x-a.x)>1e-3
                   for a,b in zip(outline,outline[1:]+outline[:1]))
    xy = outline + [Vector((x,y)) for x in np.arange(106.,326.,5.) for y in np.arange(-291.,-187.,4.)
                    if inside(x,y)]
    edges = [(i,(i+1)%len(rim)) for i in range(len(rim))]
    verts, _, faces, origins, _, _ = delaunay_2d_cdt(xy, edges, [list(range(len(rim)))], 1, 1e-6)
    vmap=[]
    for p,ids in zip(verts,origins):
        old = next((rim[i] for i in ids if i<len(rim)),None)
        vmap.append(old if old is not None else skin.point((p.x,p.y,sheet_z(p.x,p.y))))
    for face in faces:
        a,b,c = [vmap[i] for i in face]
        aa,bb,cc = [np.array(skin.points[i]) for i in (a,b,c)]
        skin.faces.append((a,b,c) if np.cross(bb-aa,cc-aa)[2]>0 else (a,c,b))
    return skin


def perimeter(grid):
    return grid[0][:-1]+[r[-1] for r in grid[:-1]]+grid[-1][:0:-1]+[r[0] for r in grid[:0:-1]]


def pillow_and_welt():
    shell, welt = Surface(PILLOW), Surface(WELT)
    top, bottom, seam = [], [], []
    for v in np.linspace(-1.,1.,35):
        rt,rb,rs=[],[],[]
        for u in np.linspace(-1.,1.,29):
            # Offset the two corners of the case slightly on the bias. The shallow
            # edge pleats run inward from actual seam loads at different positions.
            x = 132.7+23.4*u*(1-.07*abs(v)**5)+1.9*v+.5*u*v
            y = -240.4+40.4*v*(1-.045*abs(u)**5)-1.05*u+.48*sin(2.6*v)*abs(u)**3
            crown = max(0.,(1-u*u)*(1-v*v))
            edge_height = 83.45+.50*sin(2.4*u+2.2*v)+.38*u*v
            dent = 2.05*exp(-((u-.06)/.55)**2-((v+.03)/.46)**2)*crown
            wrinkle = 0.
            for side,along,tilt in ((1,.45,.66),(1,-.40,-.39),(-1,.54,-.47),(-1,-.63,.64)):
                inward=1-side*u
                wrinkle -= .57*exp(-((v-along-tilt*inward)/.055)**2-((inward-.17)/.17)**2)
            for side,along in ((1,-.55),(-1,.38)):
                inward=1-side*v
                wrinkle -= .46*exp(-((u-along+.46*inward)/.083)**2-((inward-.15)/.14)**2)
            rt.append(shell.point((x,y,edge_height+.35+10.6*crown**.64-dent+wrinkle)))
            contact = ease(crown/.46)
            rb.append(shell.point((x,y,(edge_height-.32)*(1-contact)+(sheet_z(x,y)-.10)*contact)))
            rs.append((x,y,edge_height))
        top.append(rt);bottom.append(rb);seam.append(rs)
    shell.grid(top);shell.grid(bottom,underside=True)
    top_edge, bottom_edge = perimeter(top),perimeter(bottom)
    for i,j in zip(range(len(top_edge)),[*range(1,len(top_edge)),0]):
        shell.faces.append((top_edge[j],top_edge[i],bottom_edge[i],bottom_edge[j]))
    curve=np.array(perimeter(seam))
    loops=[]
    for i,p in enumerate(curve):
        tangent=curve[(i+1)%len(curve)]-curve[i-1]
        tangent/=np.linalg.norm(tangent)
        out=np.cross(tangent,(0.,0.,1.)); out/=np.linalg.norm(out)
        up=np.cross(out,tangent)
        loops.append([welt.point(p+out*(.09+.26*cos(a))+up*(.25*sin(a))) for a in np.arange(8)*TAU/8])
    for i,ring in enumerate(loops):
        other=loops[(i+1)%len(loops)]
        for j in range(8):
            k=(j+1)%8
            welt.faces.append((ring[j],other[j],other[k],ring[k]))
    return shell,welt


def blanket():
    cloth=Surface(BLANKET)
    # s=1 at the top of the mattress's near rolled edge. After that,
    # increasing s follows real fabric length around the edge and down the side.
    stations=np.unique(np.r_[np.linspace(0,1,34),1+np.linspace(.006,.060,10),1+np.linspace(.065,.171,9)])
    field,uv,hem=[],[],[]
    for s in stations:
        t=min(s,1.)
        over=max(0.,(s-1)*100)
        fold_x=164.5+10.8*t+1.8*sin(pi*t)+1.3*ease(over/17.1)
        width=3.2+29.5*ease(t)-16.*ease(over/17.1)
        radius=.72+.84*ease(t)
        end=327.6-.7*cos(s*3.6)
        # Developed coordinates start at the free shoulder hem, make one continuous
        # half-turn, then continue to the foot. UVs remain attached to the yarn.
        flap=-pi*radius-np.linspace(width,0,15)
        turn=-radius*np.linspace(pi,0,11)[1:]
        body=np.linspace(0,end-fold_x,52)[1:]
        coords=[]; maps=[]; widths=[]
        for i,run in enumerate(np.r_[flap,turn,body]):
            back=max(0.,-run-pi*radius)
            if run < -pi*radius+1e-7:
                x=fold_x+back
                lift=.66+(2*radius-.66)*exp(-(back/7.0)**1.4)
                lift+=.58*ease((back/width-.67)/.33)*sin(pi*.73*t)**2
            elif run < 0:
                a=-run/radius
                x=fold_x-radius*sin(a)
                lift=radius*(1-cos(a))
            else:
                x=fold_x+run
                lift=0.
            # Follow the rounded foot of the installed mattress.
            corner=max(0.,x-307.5)
            near=-206.5+sqrt(max(0.,20.6**2-corner**2))
            far=-480-near
            y=far+(near-far)*t
            z=sheet_z(x,y)+.60
            z+=1.30*exp(-((x-201-.23*(y+242))/8.8)**2)*(.25+.75*t)
            z+=1.90*exp(-((x-276+.28*(y+235))/12.6)**2)*(.30+.70*(1-t))
            z+=.55*exp(-((x-305-.11*(y+209))/6.9)**2)
            bend=3.75
            a=min(pi/2,over/bend)
            y+=bend*sin(a)
            z-=bend*(1-cos(a))
            z-=max(0.,over-bend*pi/2)
            edge=ease(over/17.1)
            z+=edge*(1.20*sin((x-190.)/19.7)+.67*cos((x-206.)/13.3)+.25*sin(x/8.3))
            y+=edge*(.37+.66*sin((x-191.)/20.3))
            coords.append((x,y+lift*sin(a),z+lift*cos(a)))
            maps.append(((fold_x+run)/100, -(far+t*(near-far)+over)/100))
            widths.append(.205+.085*max(exp(-i*i/2),exp(-((s-1.171)/.007)**2)))
        field.append(coords);uv.append(maps);hem.append(widths)
    field=np.array(field)
    normal=np.cross(np.gradient(field,axis=1),np.gradient(field,axis=0))
    normal/=np.linalg.norm(normal,axis=2,keepdims=True)
    # True double skin means the underside stays visible with the installed opaque material.
    skins=[]
    for side in (1,-1):
        layer=field+side*np.array(hem)[:,:,None]*normal
        g=[[cloth.point(p,tex) for p,tex in zip(row,texrow)] for row,texrow in zip(layer,uv)]
        cloth.grid(g,underside=side<0)
        skins.append(perimeter(g))
    a,b=skins
    for i in range(len(a)):
        j=(i+1)%len(a)
        cloth.faces.append((a[j],a[i],b[i],b[j]))
    return cloth


def main():
    OUT.mkdir(parents=True,exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.preferences.filepaths.save_version=0
    bpy.context.scene.unit_settings.system="METRIC"
    skins=[mattress(),blanket(),*pillow_and_welt()]
    objects={s.ident:s.object() for s in skins}
    actors={a["actor"]:a for a in json.loads((LAB/"SourceData/runtime-bindings.json").read_bytes())["actors"]}
    assets={};trees={}
    for part,obj in objects.items():
        row=rows[part]
        assert not actors[part]["mechanism"] and not actors[part]["collisionEnabled"]
        obj.data.calc_loop_triangles()
        pt=np.array([v.co[:] for v in obj.data.vertices])*MIRROR
        tris=[t.vertices[:] for t in obj.data.loop_triangles]
        assert min(t.area for t in obj.data.loop_triangles)>1e-9,part
        trees[part]=BVHTree.FromPolygons(pt.tolist(),tris,all_triangles=True)
        bounds=pt-row["origin"]
        assets[part]=dict(asset="/Game/Wayfarer/Meshes/"+Path(row["fbx"]).stem+"_"+part,
                          pivot=row["origin"],sourceTriangles=row["triangles"],triangles=len(tris),
                          sourceSlots=row["slots"],slots=row["slots"],uvChannels=2,
                          bounds=[bounds.min(0).tolist(),bounds.max(0).tolist()])
    # The source ellipsoid repeats each pole. Its 64 zero-area triangles are
    # absent from UE's existing render LOD. Keep the FBX count in the receipt.
    assert assets[PILLOW]["sourceTriangles"]==1088
    assets[PILLOW].update(sourceFbxTriangles=1088,sourceCollapsedPoleTriangles=64,sourceTriangles=1024)
    curtain=np.load(LAB/"Automation/Evidence/K01BunkCurtainStudy/strap-a/upper-fall/part_00160.npz")
    curtain_tree=BVHTree.FromPolygons(curtain["pointsUE"].tolist(),curtain["faces"].tolist(),all_triangles=True)
    hits=len(trees[BLANKET].overlap(curtain_tree))
    assert hits==0 and not trees[PILLOW].overlap(trees[BLANKET])
    front_tops=[rows[k]["boundsMax"][2] for k in ("part_00148","part_00150","part_00149","part_00151")]
    drop=assets[BLANKET]["bounds"][0][2]-max(front_tops)
    assert drop>0
    model=OUT/"K01-Bunk-TurnedBack-B.blend"
    bpy.ops.wm.save_as_mainfile(filepath=str(model))
    json_data=dict(assets=assets,chosen="B",blendSha256=hashlib.sha256(model.read_bytes()).hexdigest(),
                   curtainIntersections=hits,blanketToPillowIntersections=0,
                   blanketAboveDrawerFrontsCm=round(drop,2))
    (OUT/"geometry.json").write_text(json.dumps(json_data,indent=2),encoding="utf8")
    target=OUT/"fbx"; target.mkdir(exist_ok=True)
    for part,obj in objects.items():
        row=assets[part]
        origin=np.asarray(row["pivot"])*MIRROR
        for v in obj.data.vertices:
            v.co=(np.asarray(v.co)-origin)/100.
        bpy.ops.object.select_all(action="DESELECT")
        obj.select_set(True); bpy.context.view_layer.objects.active=obj
        bpy.ops.export_scene.fbx(filepath=str(target/(Path(row["asset"]).name+".fbx")),use_selection=True,
                                 object_types={"MESH"},axis_forward="-Y",axis_up="Z",apply_unit_scale=True,
                                 apply_scale_options="FBX_SCALE_UNITS",mesh_smooth_type="OFF",bake_anim=False)
    print("Bunk B",[(k,r["triangles"]) for k,r in assets.items()],json_data["blanketAboveDrawerFrontsCm"],flush=True)


if __name__=="__main__":
    main()
