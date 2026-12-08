"""Build the K-01 fixed stern casting and deck accesses on the installed 828 hull.

Run from Blender in background mode. All design coordinates are ship-local UE cm.
Only the additive triangles are authored. The original hull retains its six sections,
original corner normals, atlas UVs and component attachment pivot.
"""
from collections import Counter
import hashlib
import json
from pathlib import Path
import sys

import bpy
from mathutils import Vector
from mathutils.geometry import delaunay_2d_cdt
import numpy as np

HERE = Path(__file__).resolve().parent
LAB = HERE.parents[2]
sys.path[:0] = [str(LAB / "Tools/Exterior748"), str(LAB / "Tools/K01LowRidgeA1")]
from model import Surface, export_surface, read_surface, source
from check_mesh import Roof

KEY = "part_02484"
BASE = LAB / "Automation/Evidence/K01FacetedShell828"
STOCK = BASE / "stern-r1/fbx/part_02484.fbx"
STOCK_HASH = "3ce9d40f4b5a52cd87c9449dafc53cfb9015ada61079ba6c81ecc4722233f711"
GRAPHITE, PAINT, SAGE = 0, 1, 6


def clipped(u0, u1, v0, v1, du, dv=None):
    dv = du if dv is None else dv
    return np.array([(u0+du,v0),(u1-du,v0),(u1,v0+dv),(u1,v1-dv),
                     (u1-du,v1),(u0+du,v1),(u0,v1-dv),(u0,v0+dv)],float)


def inset(loop, width):
    """Offset a CCW mitred perimeter in its drawing plane."""
    points = []
    for a,b,c in zip(np.roll(loop,1,axis=0),loop,np.roll(loop,-1,axis=0)):
        u,v = b-a,c-b
        u,v = u/np.linalg.norm(u),v/np.linalg.norm(v)
        bisector = np.array([-u[1]-v[1],u[0]+v[0]])/(1+u@v)
        points.append(b + width*bisector)
    return np.array(points)


def facet(mesh, pts, toward, slot):
    begin = len(mesh.faces)
    mesh.facet(pts, toward)
    mesh.slots[begin:] = [slot]*(len(mesh.faces)-begin)


def tessellate(outer, holes, spacing):
    points = []
    polygons = []
    for perimeter in [outer,*holes]:
        first = len(points)
        points.extend(perimeter.tolist())
        polygons.append(list(range(first,len(points))))
    if spacing:
        lo,hi=outer.min(0),outer.max(0)
        for u in np.arange(lo[0]+spacing*.47,hi[0],spacing):
            for v in np.arange(lo[1]+spacing*.37,hi[1],spacing):
                points.append([u,v])
    vv,_,ff,_,_,owners = delaunay_2d_cdt([Vector(p) for p in points],[],polygons,0,1.e-6)
    return [np.array([list(vv[i]) for i in f]) for f,groups in zip(ff,owners)
            if groups==[0]]


def cap(mesh, perimeter, holes, project, offset, toward, slot, spacing=None):
    for tri in tessellate(perimeter,holes,spacing):
        facet(mesh,[project(q,offset) for q in tri],toward,slot)


def loft(mesh, a, b, layer_a, layer_b, project, toward, slot, inward=False):
    for i,p in enumerate(a):
        j=(i+1)%len(a)
        edge=a[j]-p
        # Map the outward direction in the profile plane into ship space.
        side=np.array([edge[1],-edge[0]])/np.linalg.norm(edge)
        side=project(p+side,layer_a)-project(p,layer_a)
        if inward:
            side=-side
        points=[project(p,layer_a),project(a[j],layer_a),
                project(b[j],layer_b),project(b[i],layer_b)]
        normal=np.asarray(toward)+side
        for ids in ((0,1,2),(0,2,3)):
            facet(mesh,[points[k] for k in ids],normal,slot)


def stud(mesh, point, radius, project, z0, z1, metal=GRAPHITE):
    ang=np.arange(8)*np.pi/4 + np.pi/8
    q=point+radius*np.column_stack([np.cos(ang),np.sin(ang)])
    inner=point+.80*(q-point)
    toward=project(point,z1+1)-project(point,z1)
    loft(mesh,q,inner,z0,z1,project,toward,metal)
    facet(mesh,[project(p,z1) for p in inner],toward,metal)


def pocket(mesh, outline, project, top, floor, bar, shell_slot):
    toward=project(outline[0],top+1)-project(outline[0],top)
    throat=inset(outline,1.25)
    pad=inset(outline,2.15)
    loft(mesh,outline,throat,top,top-.9,project,toward,shell_slot,True)
    loft(mesh,throat,pad,top-.9,floor,project,toward,GRAPHITE,True)
    cap(mesh,pad,[],project,floor,toward,GRAPHITE)
    inner=inset(bar,.65)
    loft(mesh,bar,bar,floor-.1,top-1.15,project,np.zeros(3),shell_slot)
    loft(mesh,bar,inner,top-1.15,top-.45,project,toward,shell_slot)
    cap(mesh,inner,[],project,top-.45,toward,shell_slot)


def rear_closure(mesh):
    # The flange wraps the existing asymmetric 828 closure. The recessed door,
    # its double pull pockets, and the four captive fasteners form one service unit.
    outer=clipped(-262,262,17,274,38,31)
    octagon=clipped(-206,206,54,239,25,20)
    toward=np.array([-1.,0.,0.])
    def face(q,h):
        return np.array([-1145.-h,*q])
    stations=[(outer,-1.0),(outer,5.3),(inset(outer,5),11.5),
              (inset(outer,13),15.5),(inset(octagon,-11.4),15.5),
              (inset(octagon,-5.3),12.0),(inset(octagon,-2.2),5.7),(octagon,4.2)]
    for i,((a,ha),(b,hb)) in enumerate(zip(stations,stations[1:])):
        loft(mesh,a,b,ha,hb,face,toward if i else np.zeros(3),GRAPHITE if i==6 else PAINT,i>=4)
    # A narrow shadow gap and a low inward rolled hem hold the graphite panel.
    lip=inset(octagon,2.4)
    panel=inset(octagon,5.5)
    loft(mesh,octagon,lip,4.2,3.2,face,toward,GRAPHITE,True)
    loft(mesh,lip,panel,3.2,5.6,face,toward,GRAPHITE)
    openings=[clipped(y-30,y+30,136,167,4.5) for y in (-107.,107.)]
    cap(mesh,panel,openings,face,5.6,toward,GRAPHITE)
    for q,y in zip(openings,(-107.,107.)):
        pocket(mesh,q,face,5.6,-3.45,clipped(y-24.5,y+24.5,148.5,153.5,1.6),PAINT)
    for y in (-229.,229.):
        for z in (47.,244.):
            stud(mesh,np.array([y,z]),5.7,face,15.35,16.75)
    for y in (-183.,183.):
        for z in (76.,216.):
            stud(mesh,np.array([y,z]),2.65,face,5.55,6.38)
    # Folded lower crossmember carries the latch-side load into the keel.
    # Its central inspection shoe is lifted clear of both drive saddles.
    sill=np.array([[-128,-34],[128,-34],[169,-13],[235,8],[246,20],
                   [-246,20],[-235,8],[-169,-13]],float)
    def lower(q,d):
        return np.array([-1134.-d,*q])
    for a,b,ha,hb in ((sill,sill,-50,1.),(sill,inset(sill,3.),1.,8.)):
        loft(mesh,a,b,ha,hb,lower,toward,GRAPHITE)
    cap(mesh,inset(sill,3.),[],lower,8.,toward,GRAPHITE)
    shoe=np.array([[-74,-51],[74,-51],[101,-38],[123,9],[-123,9],[-101,-38]],float)
    for a,b,ha,hb in ((shoe,shoe,-11.,12.),(shoe,inset(shoe,4),12.,17.)):
        loft(mesh,a,b,ha,hb,lower,toward,GRAPHITE)
    cap(mesh,inset(shoe,4),[],lower,17.,toward,GRAPHITE)


def cradle(mesh, mirror):
    # A polygonal saddle cups only the LOWER drive envelope. Keep the factory
    # thrust aperture, flare, silver upper lip, and existing seal in front intact.
    center=470.*mirror
    angles=np.deg2rad([162,184,207,231,252,270,288,309,333,356,378])
    rad=np.array([178,182,188,209,200,193,200,209,188,182,178],float)
    def section(x,r):
        return np.column_stack([np.full(len(angles),x),center+r*np.cos(angles),
                                78+r*np.sin(angles)])
    inner=166.
    rings = [section(-1035.,167.),section(-1035.,rad-11),section(-1090.,rad),
             section(-1142.,rad),section(-1157.,rad-5.2),
             section(-1162.,rad-12),section(-1162.,inner+2),section(-1156.,inner),
             section(-1035.,167.)]
    for band,(a,b) in enumerate(zip(rings,rings[1:])):
        for i in range(len(angles)-1):
            phi=(angles[i]+angles[i+1])/2
            out=np.array([0.,np.cos(phi),np.sin(phi)])
            toward=([1,0,0] if band==0 else -out if band==7 else
                    (np.array([-1,0,0]) if band in (4,5,6) else out))
            facet(mesh,[a[i],a[i+1],b[i+1],b[i]],toward,GRAPHITE)
    for i,sg in ((0,-1),(-1,1)):
        phi=angles[i]
        toward=sg*np.array([0,-np.sin(phi),np.cos(phi)])
        # Opposed inner/outer boundary forms a concave strip in this radial plane.
        loop=np.array([row[i] for row in rings[:-1]])
        from mathutils.geometry import tessellate_polygon
        for tri in tessellate_polygon([[Vector(p) for p in loop]]):
            facet(mesh,loop[list(tri)],toward,GRAPHITE)
    # An inboard mounting shoe ties the saddle to the transom on both sides.
    outline=np.array([[228,31],[269,-5],[312,-21],[321,6],[308,34],[296,68],[230,76]],float)
    if mirror<0: outline[:,0]*=-1;outline=outline[::-1]
    project=lambda p,d:np.array([-1122.-d,*p])
    hood=inset(outline,3.2)
    loft(mesh,outline,outline,-38.,12.,project,np.zeros(3),GRAPHITE)
    loft(mesh,outline,hood,12.,15.4,project,[-1,0,0],GRAPHITE)
    cap(mesh,hood,[],project,15.4,[-1,0,0],GRAPHITE)


def subdivide(loop, counts):
    return np.array([a+(b-a)*(step/n) for a,b,n in zip(loop,np.roll(loop,-1,axis=0),counts)
                     for step in range(n)])


def roof_panel(mesh, skin, outline, windows, latches, rise, color):
    # Sample the base mesh at every vertex. Raised central deck facets carry
    # a rolled outer hem and self-draining, genuinely open fixture pockets.
    def project(p,d):
        x,y=p
        base=skin.hit(x,y)
        assert base is not None,(x,y)
        return np.array([x,y,base + (rise(x,y)*d if d>0 else d)])
    toward=np.array([0.,0.,1.])
    bands=[(0,-.45),(.4,.15),(2.7,.26),(3.5,.35),(9.5,.76),(19.,1.0)]
    # Each band and its tessellated cap share the exact same evaluated edge
    # vertices, including around the curved aft corner and the fore rail.
    def counts(loop):
        lengths=np.linalg.norm(np.roll(loop,-1,axis=0)-loop,axis=1)
        return np.maximum(1,np.ceil(lengths/24.).astype(int))
    divisions=counts(outline)
    def rim(d):
        return subdivide(inset(outline,d),divisions)
    for i,((ra,ha),(rb,hb)) in enumerate(zip(bands,bands[1:])):
        loft(mesh,rim(ra),rim(rb),ha,hb,project,toward,GRAPHITE if i==0 else color)
    top=rim(19.)
    holes=[subdivide(h,counts(h)) for h in windows]+[h for h,_ in latches]
    cap(mesh,top,holes,project,1.,toward,color,38)
    for win in windows:
        n=counts(win)
        a,b,c=[subdivide(inset(win,d),n) for d in (0,3.5,5.)]
        # The light inner shoulder falls down to the factory metal; there is
        # no bottom face over a window. Original rail / aerial stays exposed.
        for ra,rb,ha,hb in ((a,b,1.,.38),(b,c,.38,-.35)):
            loft(mesh,ra,rb,ha,hb,project,toward*.7,color,True)
    for hole,lever in latches:
        def absolute(p,d):
            return project(p,1.)+np.array([0,0,d])
        pocket(mesh,hole,absolute,0,-5.6,lever,GRAPHITE)


def decks(mesh, skin):
    # Two aft pressings straddle the retained full-width radiator service band.
    # The forward edge of the second lid clears the turret mounting footprint.
    rear=np.array([[-1142,-145],[-1136,-194],[-1100,-242],[-1042,-271],
                   [-1019,-245],[-1019,245],[-1042,271],[-1100,242],
                   [-1136,194],[-1142,145]],float)
    middle=clipped(-852,-413,-275,275,48,39)
    def pair(x,y):
        return (clipped(x-14,x+14,y-10,y+10,3.5),clipped(x-9.0,x+9.,y-2.5,y+2.5,1.))
    roof_panel(mesh,skin,rear,[],[],lambda x,y:14.7,SAGE)
    roof_panel(mesh,skin,middle,[],[pair(-778,-193),pair(-778,193)],
               lambda x,y:23.-.018*abs(y),SAGE)
    # Recess both actual roof fittings. The aerial stays up through its own
    # flared pocket, separated by a full structural web from the central rail.
    forward=clipped(-163,483,-216,216,49,42)
    rail=clipped(-119,422,-86,86,9.)
    aerial=clipped(191,256,-143,-99,7.)
    def height(x,y):
        return np.interp(abs(y),[0,85,145,198,220],[1.7,2.0,6.5,12.8,12.0])
    roof_panel(mesh,skin,forward,[rail,aerial],[pair(-66,-165),pair(365,165)],height,PAINT)


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    assert hashlib.sha256(STOCK.read_bytes()).hexdigest()==STOCK_HASH
    rows=json.loads((LAB/"SourceData/import-manifest.json").read_bytes())["parts"]
    pivot=np.array(next(r["origin"] for r in rows if r["id"]==KEY))
    donor=source.batch_models(STOCK)[KEY]
    skin=Roof(donor,pivot)
    mesh=read_surface(donor,100,pivot)
    old_count=len(mesh.faces)
    zones={}
    for name,action in (("transom",lambda:rear_closure(mesh)),
                        ("portMount",lambda:cradle(mesh,-1)),("starboardMount",lambda:cradle(mesh,1)),
                        ("deck",lambda:decks(mesh,skin))):
        start=len(mesh.faces)
        action()
        geo=np.array(mesh.faces[start:])[:,:,:3]
        zones[name]=dict(triangles=len(geo),boundsShipCm=np.round([geo.min((0,1)),geo.max((0,1))],3).tolist())
    fbx=HERE/f"{KEY}.fbx"
    slots=[*donor["slots"],"K01_Sage"]
    res=export_surface(KEY,mesh,pivot,slots,list(donor["UV"]),fbx)
    out=source.batch_models(fbx)[KEY]
    restored=read_surface(out,100,pivot)
    assert len(restored.faces)==len(mesh.faces) and out["slots"]==slots
    expected=np.array(mesh.faces[:old_count])
    actual=np.array(restored.faces[:old_count])
    assert np.max(abs(actual[:,:,:3]-expected[:,:,:3]))<.002
    assert np.max(abs(actual[:,:,6:]-expected[:,:,6:]))<.00001
    assert np.array_equal(out["mat"][:old_count],donor["mat"])
    stock_meta=json.loads((BASE/"stock.json").read_bytes())[KEY]
    bindings=dict(stock_meta["materials"])
    bindings["K01_Sage"]="/Game/K01WholeShell829/Materials/MI_K01_Sage"
    res.update(key=KEY,fbx=fbx.name,pivot=pivot.tolist(),materialPaths=bindings,
               asset="/Game/K01WholeShell829/Meshes/"+KEY,
               baseAsset="/Game/Wayfarer/Inspection577/K01Stern/Meshes/part_02484",
               baseSha256=STOCK_HASH,baseTriangles=old_count,newTriangles=len(mesh.faces)-old_count,
               uvChannels=len(out["UV"]),sectionTriangles=dict(Counter(slots[i] for i in mesh.slots)),
               zones=zones,shipSpace="UE cm, +X forward, +Y starboard, Z up")
    res["slotAssets"]=res.pop("materialPaths")
    (HERE/"manifest.json").write_text(json.dumps({"parts":{KEY:res}},indent=2),encoding="utf-8")
    print(json.dumps(res,indent=2))


if __name__=="__main__":
    main()
