"""Build the Kestrel's low upholstered reading back, pressed-in book niche and star optic."""
from pathlib import Path
import json
import sys
from math import cos, exp, pi, sin, sqrt

import bpy
import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
import berth_books as manuals
import berth_fold_a as fold
import sliding_fronts as geo
import wall_backrest as old

OUT = geo.STUDY / "berth-reading-zone-b/right"
CLOTH = old.CLOTH
X0, X1 = 142.8, 378.4
HX0, HX1 = 281.7, 374.0
TOP, BOTTOM = 135.0, 102.0
LINER_Y = -305.92
TRAY_Z = 105.2
TRAY_FRONT_END_X = 349.0
LENS = np.array([334.5, -267.6, 112.25])
AXIS = (fold.TARGET - LENS) / np.linalg.norm(fold.TARGET - LENS)
RETIRE = ["part_00152", "part_00154", "part_01311", *[f"part_{n:05}" for n in range(1302,1307)],
          "part_01412", "part_01413", "part_01414"]


def ease(t):
    t = min(1., max(0., t))
    return t*t*(3.-2.*t)


def quarter(x, span, radius):
    """Amount by which the flat edge drops at an elliptical quadrant."""
    t = min(1., max(0., x/span))
    return radius * (1. - sqrt(max(0., 1.-(1.-t)**2)))


def outer(x):
    lo = 89.1 + quarter(x-X0, 3.7, 4.0) + quarter(X1-x, 5.2, 4.9)
    hi = 139.4 + ease((x-251.)/38.)*4.6 + .38*sin((x-147.)/49.)
    hi -= quarter(x-X0, 31., 21.) + quarter(X1-x, 9., 12.5)
    return lo, hi


def aperture(x):
    # The opening is formed in the pad, with a real upper return around the books.
    x = min(HX1, max(HX0, x))
    return (BOTTOM + quarter(x-HX0, 4.2, 4.2) + quarter(HX1-x, 4.4, 4.4),
            TOP - quarter(x-HX0, 7.6, 7.6) - quarter(HX1-x, 7.4, 7.4))


def pad_y(x,z):
    lo, hi = outer(x)
    # A little lumbar fullness, two shallow darts, and a soft turn at both perimeters.
    edge = max(0., min(x-X0, X1-x, z-lo, hi-z))
    y = -282.45 + 1.1*exp(-((z-108.)/12.)**2)
    for seam, swing in ((198., .55), (253., -.35)):
        offset = x-seam-swing*sin((z-90.)/50.*pi)
        y -= (1.06*exp(-(offset/1.12)**2)+.22*exp(-(offset/2.8)**2)) * (.46+.54*ease(edge/6.))
    # Euclidean distance to a rounded, inset rectangular pocket. A small turn
    # round this lip reads differently from the steel recess inside.
    mid = np.array([(HX0+HX1)/2, (TOP+BOTTOM)/2])
    half = np.array([(HX1-HX0)/2, (TOP-BOTTOM)/2])
    q = np.abs(np.array((x,z))-mid) - half + 5.5
    hole = max(0., float(np.linalg.norm(np.maximum(q,0.))+min(max(q),0.)-5.5))
    return y - 3.05*exp(-edge/1.85) - 1.55*exp(-hole/1.25)


def stations():
    points = list(np.arange(X0, X1, 3.0)) + [X0, X1, HX0, HX1]
    for x, sign, span in ((X0,1.,31.), (X1,-1.,9.), (HX0,1.,7.6), (HX1,-1.,7.4)):
        for a in np.linspace(0.,pi/2.,14):
            points.append(x + sign*span*(1.-cos(a)))
    for x in (X0, X1, HX0, HX1, 198., 253.):
        points += [x+t for t in (-3.,-1.7,-.85,-.35,.35,.85,1.7,3.) if X0 < x+t < X1]
    xs = []
    for p in sorted(set(round(v,5) for v in points)):
        if not xs or p-xs[-1]>.015:
            xs.append(p)
    assert all(x in xs for x in (X0,X1,HX0,HX1)), xs
    return xs


def cushion():
    p = geo.Part("part_00153")
    xs = stations()
    cols = []
    bottom_t=[0,.035,.085,.18,.43,.68,.85,.94,1.]
    hole_t=[.08,.20,.38,.58,.77,.91,1.]
    top_t=[.14,.38,.62,.84,.94,1.]
    lowidx=len(bottom_t)-1
    highidx=lowidx+len(hole_t)
    for x in xs:
        lo,hi=outer(x)
        al,ah=aperture(x)
        zs = [lo+(al-lo)*t for t in bottom_t]+[al+(ah-al)*t for t in hole_t]+[ah+(hi-ah)*t for t in top_t]
        # Keep intersections ordered even across the high-curvature upper left end.
        # Outside the pocket, use harmless interior grid stations under the local top.
        if x < HX0 or x > HX1:
            trim = min(ah,hi-2.0)
            zs = [lo+(al-lo)*t for t in bottom_t]+[al+(trim-al)*t for t in hole_t]+[trim+(hi-trim)*t for t in top_t]
        assert min(np.diff(zs))>0
        cols.append(p.loop([(x,pad_y(x,z),z) for z in zs]))
    for i,(a,b) in enumerate(zip(cols,cols[1:])):
        for j in range(len(a)-1):
            if HX0 <= xs[i] < HX1 and lowidx<=j<highidx:
                continue
            p.face([a[j],b[j],b[j+1],a[j+1]], CLOTH)
    start,end=xs.index(HX0),xs.index(HX1)
    rim=([c[lowidx] for c in cols[start:end+1]] + cols[end][lowidx+1:highidx+1]
         + [c[highidx] for c in cols[end-1:start-1:-1]] + cols[start][highidx-1:lowidx:-1])
    edge=([c[0] for c in cols]+cols[-1][1:]+[c[-1] for c in cols[-2::-1]]+cols[0][-2:0:-1])
    def extend(idx, y):
        vs=[p.v[i] for i in idx]
        side=p.loop([(x,y,z) for x,_,z in vs])
        for j,v in enumerate(idx):
            k=(j+1)%len(idx)
            p.face([v,idx[k],side[k],side[j]],CLOTH)
        return side
    # Return the outer cover into the wall and the aperture tightly onto its liner.
    extend(edge, -306.22)
    extend(rim, -287.25)
    obj=p.object()
    # This skin has two open backs. Define the front orientation explicitly so
    # its original FBX single-sided paint/cloth survives isolated UE import.
    for poly in obj.data.polygons:
        if abs(poly.normal.y)>.30 and poly.normal.y > 0:
            poly.flip()
        poly.use_smooth=True
    obj.data.update()
    for uv in obj.data.uv_layers[0].data:
        uv.uv*=100./old.SWATCH_CM
    return obj


def recess():
    p=geo.Part("part_00155")
    shell="mat_0020";metal="mat_0002";black="mat_0000"
    def contour(shrink,y):
        return geo.plane(geo.ring(HX0+shrink,HX1-shrink,BOTTOM+shrink,TOP-shrink,max(.4,6.1-shrink)),y)
    profiles=[contour(-.75,-286.3), contour(-.40,-284.85), contour(.10,-284.42),
              contour(.83,-284.60),contour(1.2,-285.25),contour(1.2,LINER_Y+.8),
              contour(1.97,LINER_Y)]
    p.loft(profiles,black,False,False,materials=[black,black,black,black,black,black])
    p.face(p.loop(profiles[-1]),black)
    # Aluminium sill rolls around the bottom of the cutout; the shallow tray
    # is deep enough for all four volumes, with a low retaining hem.
    front=-264.6
    # Fold the outside corner back into the return. A square end projected 25
    # pixels beyond the upholstered edge from the actual aisle eye.
    plan=[(HX0+.5,LINER_Y+.25),(HX1-.65,LINER_Y+.25),(HX1-.65,-287.0),
          (HX1-1.15,-285.45),(HX1-2.25,-284.25),
          (TRAY_FRONT_END_X+2.6,front-1.55),(TRAY_FRONT_END_X+1.2,front-.46),(TRAY_FRONT_END_X,front),
          (HX0+5.7,front),(HX0+2.8,front-.45),(HX0+.75,front-1.82),(HX0+.48,-279.)]
    p.loft([[(x,y,TRAY_Z+dz) for x,y in plan] for dz in (-1.37,-.24,0)],shell,False,True,
           materials=[metal,shell])
    # A pinched, rounded stock edge retains the books without a wire across their spines.
    yz=[(front-.12,TRAY_Z-.38),(front-.12,TRAY_Z+.37),(front-.26,TRAY_Z+.57),
        (front-.49,TRAY_Z+.57),(front-.64,TRAY_Z+.4),(front-.64,TRAY_Z-.38)]
    p.loft([[(x,y,z) for y,z in yz] for x in (HX0+5.9,TRAY_FRONT_END_X-.15)],metal,False,True)
    obj=p.object()
    for poly in obj.data.polygons:
        ys=[-obj.data.vertices[i].co.y for i in poly.vertices]
        if max(ys)-min(ys)<.001 and abs(ys[0]-LINER_Y)<.002 and poly.normal.y>0:
            poly.flip()
    obj.data.update()
    return obj


def books():
    books=[]
    for i,(original,x,width) in enumerate(zip(manuals.BOOKS,(306.,315.35,325.05,335.0),(7.3,7.05,6.80,7.20))):
        spec=list(original)
        spec[1]=x;spec[2]=width
        obj=manuals.book(spec,i)
        fold.offset(obj,(0.,-7.0,TRAY_Z-manuals.TOP))
        books.append(obj)
    return books


def optic():
    p=geo.Part("part_02638")
    m="mat_0247";dark="mat_0000"
    # Single shallow optical pod, seated against the shelf nose. The working
    # aperture sits ahead of both books and canopy and aims at the original star slide.
    lo = LENS-AXIS*3.4
    ring=geo.ring(lo[0]-4.8,lo[0]+4.8,lo[1]-4.0,lo[1]+3.7,3.1)
    p.loft([[(x,y,z) for x,y in ring] for z in (TRAY_Z-.04,TRAY_Z+.35,lo[2]+.10)],m,False,True)
    manuals.optical_ring(p,LENS,AXIS,[(-4.1,3.5),(-2.3,3.75),(-.42,3.70),(-.08,3.48),
        (-.08,2.72),(-.27,2.59)],[m,m,m,m,dark])
    manuals.optical_ring(p,LENS,AXIS,[(-.34,2.55),(-.15,2.55),(0.,2.34)],["mat_0256","mat_0256"])
    return p.object()


def main():
    OUT.mkdir(parents=True,exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.preferences.filepaths.save_version=0
    volumes=books()
    objects=[cushion(),recess(),*volumes,optic()]
    blend=OUT/"K01-B-Books-In-Cushion.blend"
    bpy.ops.wm.save_as_mainfile(filepath=str(blend))
    geo.OUT=OUT
    assets=geo.export(objects)
    assets["part_00153"]["bindings"]={CLOTH:"/Game/Wayfarer/BunkWall783/M_K01_WovenBolster"}
    for row in assets.values():
        row["sha256"]=geo.digest(OUT/"fbx"/(Path(row["asset"]).name+".fbx"))
    report=dict(assets=assets,retiredIds=RETIRE,blendSha256=geo.digest(blend),bookTopOfShelfCm=TRAY_Z,
                newLensCm=LENS.tolist(),lensAxis=AXIS.tolist(),ceilingTargetCm=fold.TARGET.tolist(),
                nicheCm=[HX0,HX1,BOTTOM,TOP],upholsteredBackrestXCm=[X0,X1],trayFrontRightXCm=TRAY_FRONT_END_X,
                desktopInstalled=False,addCollision=False,testOnly=True)
    (OUT/"geometry.json").write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding="utf8")
    print("Reading B",[(n,row["triangles"]) for n,row in assets.items()],flush=True)


def update_sill():
    blend=OUT/"K01-B-Books-In-Cushion.blend"
    geometry=OUT/"geometry.json"
    report=json.loads(geometry.read_bytes())
    assert geo.digest(blend)==report["blendSha256"]
    bpy.ops.wm.open_mainfile(filepath=str(blend))
    bpy.context.preferences.filepaths.save_version=0
    previous=bpy.data.objects["part_00155"]
    old_mesh=previous.data
    bpy.data.objects.remove(previous,do_unlink=True)
    bpy.data.meshes.remove(old_mesh)
    obj=recess()
    bpy.ops.wm.save_as_mainfile(filepath=str(blend))
    geo.OUT=OUT
    row=geo.export([obj])["part_00155"]
    row["sha256"]=geo.digest(OUT/"fbx"/(Path(row["asset"]).name+".fbx"))
    report["assets"]["part_00155"]=row
    report["blendSha256"]=geo.digest(blend)
    report["retiredIds"]=RETIRE
    report["trayFrontRightXCm"]=TRAY_FRONT_END_X
    geometry.write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding="utf8")
    print("B revised shelf",row,flush=True)


if __name__=="__main__":
    update_sill() if "--sill-only" in sys.argv else main()
