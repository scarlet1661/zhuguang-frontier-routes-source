"""Author the slept-in B pillow against the reviewed head-end tray, in ship centimetres."""
from collections import Counter
from hashlib import sha256
import json
from math import cos, exp, pi, sin
from pathlib import Path
import sys

import bpy
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_mattress_deck import world_mesh
import model as bed

BASE = bed.OUT / "level-head-r2"
OUT = bed.OUT / "pillow-b"
MATERIAL = "/Game/Wayfarer/BunkPillowB/M_K01_PillowCotton"
TILE_CM = 11.8


def edge_xy(u, v):
    # Slightly sheared cut panels, with the near corners drawn towards their seams.
    x = 132.85 + 24.45*u*(1-.066*abs(v)**7) + 1.75*v + .52*u*v
    y = -240.1 + 41.9*v*(1-.045*abs(u)**7) - 1.05*u
    x += .36*abs(u)**4*sin(4.6*v+.6)
    y += abs(v)**5*(.43*sin(4.25*u+.6)+.26*sin(8.7*u))
    return x, y


def sewn_height(u, v):
    # Corners lie low. The cloth between them follows the displaced fill.
    return 1.22 + .94*(1-u*u) + .80*(1-v*v) + .32*sin(2.8*u+1.7*v)


def load_fold(distance, across, reach, width, amplitude):
    along = max(0., distance)/reach
    fade = exp(-1.7*along**2) * (.65+.35*bed.ease(distance/2.4))
    width *= .70+.53*min(along, 1.)
    return amplitude*fade*(exp(-(across/width)**2)-
                           .58*exp(-((across+1.45*width)/(1.28*width))**2))


def relief(u, v):
    # A broad, displaced impression trailing toward the near end; the wall-side
    # shoulder retains more fill. No point dimple and no concentric valley.
    crown = max(0., 1-u*u)**.50 * max(0., 1-v*v)**.48
    along = v-.13
    hollow = 6.75*exp(-((u+.13-.27*along)/.61)**2-(along/.52)**2)
    far_fill = 1.95*exp(-((v+.54)/.48)**2-((u-.02)/.92)**2)
    displacement = 0.
    near = (1.-v)*41.9
    for start, slope, bend, reach, width, amplitude in (
            (-17.2,.33,.19,19.0,1.80,1.08),(-9.4,.41,.14,21.0,1.55,.91),
            (1.5,.26,.06,11.0,1.36,.60),(15.1,-.28,-.10,9.0,1.40,.56)):
        path = start + slope*near + bend*near**2/22.
        displacement += load_fold(near,24.45*u-path,reach,width,amplitude)
    for side, start, slope, reach, width, amplitude in (
            (1.,-29.,.56,9.,1.55,.62),(1.,-21.,.19,6.5,1.25,.40),
            (1.,14.4,-.41,10.,1.56,.52),(-1.,4.8,.54,10.2,1.65,.58),
            (-1.,-13.2,.17,7.8,1.72,.45)):
        inward = (1.-side*u)*24.45
        displacement += load_fold(inward,41.9*v-start-slope*inward,reach,width,amplitude)
    boundary = min((1.-abs(u))*24.45,(1.-abs(v))*41.9)
    return (12.75 + far_fill - hollow)*crown + displacement*bed.ease(boundary/2.8)


def make_pillow(mattress, fit=None):
    shell, seam = bed.Surface(bed.PILLOW), bed.Surface(bed.WELT)
    def support(x,y):
        point = mattress.ray_cast((x,y,125), (0,0,-1),65)[0]
        assert point is not None,(x,y)
        return point.z

    # The cotton's grain follows the sewn panel, not the review camera. A small
    # bias around the compressed corners moves the yarn with the cloth.
    def uv(x,y,u,v):
        return ((x+.32*sin(3*v+u))/TILE_CM,(-y+.46*sin(2*u-v))/TILE_CM)

    top, sewing_line = [], []
    nv,nu = fit["height"].shape if fit is not None else (83,57)
    for iv,v in enumerate(np.linspace(-1.,1.,nv)):
        row, edge = [], []
        for iu,u in enumerate(np.linspace(-1.,1.,nu)):
            x,y = edge_xy(u,v)
            if fit is not None:
                x += .72
                y = -240.1+(y+240.1)*.95
            z = support(x,y)+sewn_height(u,v)
            top_relief = relief(u,v)
            if fit is not None:
                z += .38+.32*sin(6*u+.6)*max(v,0.)**3
                top_relief += float(fit["height"][iv,iu])
            row.append(shell.point((x,y,z+.13+top_relief),uv(x,y,u,v)))
            edge.append((x,y,z))
        top.append(row)
        sewing_line.append(edge)
    shell.grid(top)
    rim = np.array(bed.perimeter(sewing_line))
    outer = bed.perimeter(top)
    for size, float_above in ((1.,None),(.985,1.10),(.948,.44),(.87,-.04),(.68,-.075),(.43,-.075),(.18,-.065)):
        inner = []
        for x0,y0,sz in rim:
            x = 132.85+(x0-132.85)*size
            y = -240.1+(y0+240.1)*size
            z = sz-.13 if float_above is None else support(x,y)+float_above
            inner.append(shell.point((x,y,z),(x/TILE_CM,-y/TILE_CM)))
        for i in range(len(outer)):
            j = (i+1)%len(outer)
            shell.faces.append((outer[j],outer[i],inner[i],inner[j]))
        outer = inner
    center = shell.point((132.85,-240.1,support(132.85,-240.1)-.065),(132.85/TILE_CM,240.1/TILE_CM))
    for i,idx in enumerate(outer):
        shell.faces.append((outer[(i+1)%len(outer)],idx,center))

    # Narrow flat-felled join. It uses the exact same cotton as the shell.
    loops = []
    for i,p in enumerate(rim):
        tangent = rim[(i+1)%len(rim)]-rim[i-1]
        tangent /= np.linalg.norm(tangent)
        out = np.cross(tangent,(0.,0.,1.))
        out /= np.linalg.norm(out)
        up = np.cross(out,tangent)
        loop = []
        for theta in np.arange(6)*2*pi/6:
            q = p+out*(.035+.22*cos(theta))+up*(.15*sin(theta))
            loop.append(seam.point(q,(q[0]/TILE_CM,-q[1]/TILE_CM)))
        loops.append(loop)
    for i,a in enumerate(loops):
        b = loops[(i+1)%len(loops)]
        for j in range(6):
            k = (j+1)%6
            seam.faces.append((a[j],b[j],b[k],a[k]))
    return shell,seam


def main(fit=None, output=OUT):
    source = BASE/"K01-Bunk-Level-Head-R2.blend"
    original = json.loads((BASE/"geometry.json").read_bytes())
    assert sha256(source.read_bytes()).hexdigest() == original["blendSha256"]
    baseline = json.loads((bed.OUT/"geometry.json").read_bytes())["assets"]
    bpy.ops.wm.open_mainfile(filepath=str(source))
    bpy.context.preferences.filepaths.save_version = 0
    _,_,mattress = world_mesh(bpy.data.objects[bed.SHEET])
    _,_,blanket = world_mesh(bpy.data.objects[bed.BLANKET])
    for name in (bed.PILLOW,bed.WELT):
        bpy.data.objects.remove(bpy.data.objects[name],do_unlink=True)
    output.mkdir(exist_ok=True)
    assets = {}
    for skin in make_pillow(mattress,fit):
        ob = skin.object()
        points,faces,tree = world_mesh(ob)
        assert min(t.area for t in ob.data.loop_triangles)>1e-7,ob.name
        edges = Counter(tuple(sorted((a,b))) for f in faces for a,b in zip(f,f[1:]+f[:1]))
        assert set(edges.values())=={2},ob.name
        assert not tree.overlap(blanket),ob.name
        a = dict(baseline[ob.name])
        local = points-a["pivot"]
        a.update(triangles=len(faces),bounds=[local.min(0).tolist(),local.max(0).tolist()],
                 bindings={a["slots"][0]:MATERIAL})
        assets[ob.name] = a
        if ob.name==bed.PILLOW:
            measurements = {}
            for label,u,v in (("hollow",-.13,.13),("wallShoulder",.02,-.48),("outerShoulder",.55,.05)):
                x,y = edge_xy(u,v)
                top = tree.ray_cast((x,y,120),(0,0,-1),50)[0]
                bottom = tree.ray_cast((x,y,65),(0,0,1),40)[0]
                sheet = mattress.ray_cast((x,y,110),(0,0,-1),40)[0]
                assert top and bottom and sheet
                assert abs(bottom.z-sheet.z)<.24,(label,bottom.z,sheet.z)
                measurements[label] = dict(topZcm=round(top.z,3),baseContactCm=round(bottom.z-sheet.z,3))
            hollow_to_shoulder = measurements["wallShoulder"]["topZcm"]-measurements["hollow"]["topZcm"]
            assert 3.0 < hollow_to_shoulder < 8.,hollow_to_shoulder

    blend = output/"K01-Bunk-Pillow-B.blend"
    bpy.ops.wm.save_as_mainfile(filepath=str(blend))
    record = dict(sourceBlendSha256=original["blendSha256"],blendSha256=sha256(blend.read_bytes()).hexdigest(),
                  assets=assets,profile=measurements,hollowToWallShoulderCm=round(hollow_to_shoulder,3),
                  blanketIntersections=0,desktopInstalled=False)
    if fit is not None:
        record["foldSculpt"] = fit["record"]
    (output/"geometry.json").write_text(json.dumps(record,indent=2),encoding="utf8")
    fbx = output/"fbx"
    fbx.mkdir(exist_ok=True)
    for name,a in assets.items():
        obj = bpy.data.objects[name]
        pivot = np.asarray(a["pivot"])*bed.MIRROR
        for vert in obj.data.vertices:
            vert.co = (np.asarray(vert.co)-pivot)/100.
        bpy.ops.object.select_all(action="DESELECT")
        obj.select_set(True)
        bpy.context.view_layer.objects.active = obj
        bpy.ops.export_scene.fbx(filepath=str(fbx/(Path(a["asset"]).name+".fbx")),use_selection=True,
                                 object_types={"MESH"},axis_forward="-Y",axis_up="Z",apply_unit_scale=True,
                                 apply_scale_options="FBX_SCALE_UNITS",mesh_smooth_type="OFF",bake_anim=False)
    print("K01 B pillow",measurements,{k:v["triangles"] for k,v in assets.items()},flush=True)


if __name__=="__main__":
    main()
