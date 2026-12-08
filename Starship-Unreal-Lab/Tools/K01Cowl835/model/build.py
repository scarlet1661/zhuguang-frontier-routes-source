"""Create one folded drive cheek and one shoulder end on each side of K-01."""
from pathlib import Path
import sys
import json
import numpy as np
import bpy
from mathutils import Vector
from mathutils.geometry import tessellate_polygon

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import geometry as geo
from geometry import survey, io, old, face

def write(name, payload):
    (HERE/name).write_text(json.dumps(payload, indent=2)+'\n', encoding='utf-8')

def warped_cap(side):
    mesh = io.Surface()
    survey.cowl.canopy(mesh, side)
    # Carry the forward side of the hood under the existing shoulder lid. The
    # pocket on the crown is aft of the brake and follows its original panel.
    for f in mesh.faces:
        p = f[:,:3]
        cross = np.abs(side*p[:,1]-470.)
        x0 = np.interp(cross,[29,57,132,151,155],[-1019,-1024,-1005.4,-1001.6,-1001])
        end = np.interp(cross,[29,57,132,151,155],[-969,-973,-962.5,-960.3,-960])
        t = np.clip((p[:,0]-x0)/(end-x0),0,1)
        if np.max(t)<1e-6:
            continue
        initial = np.cross(p[1]-p[0],p[2]-p[0])
        n = initial @ f[0,3:6]
        p[:,0] += t*np.interp(cross,[29,57,132,155],[84,82,61,52])
        p[:,2] += t*np.interp(cross,[29,57,132,155],[53,54,33,26])
        p[:,1] += side*np.sign(side*p[:,1]-470.)*t*np.interp(cross,[29,57,132,155],[3,5,6,4])
        normal=np.cross(p[1]-p[0],p[2]-p[0])
        f[:,3:6] = normal/np.linalg.norm(normal)*np.sign(n)
    return mesh

def poly(mesh, vertices, side, slot):
    """Triangulate an outboard plate in local elevation. Winding is independent of side."""
    xyz=np.array(vertices,float)
    projected=[Vector((p[0],p[2],0)) for p in xyz]
    for tri in tessellate_polygon([projected]):
        face(mesh,xyz[list(tri)],[0,side,0],slot)

def lip_curve(x, cap):
    y=616.
    for _ in range(5):
        p=survey.ray(cap,(x,y,140),(0,0,1))
        assert p is not None,(x,y)
        z=float(p[2])+1.8
        y=dark_y(x,z)
    return (x,z)

def dark_y(x,z):
    return 625.8+.022*(x+1000)-.157*max(0,z-166)+.148*max(0,38-z)

def green_y(x,z):
    return 629.2+.32*(x+993)-.23*max(0,z-171)

# One interface from the toe of the sill up to the hood, in station elevation.
# The top incline is pronounced in the boarding view; the bottom turns onto
# the foot once. The two exterior plates use these very same edge vertices.
flank = [(-1010,8),(-1003,37),(-999.5,158),(-994,170),
         (-953,216),(-926,244),(-918,251)]

def stations(side, cap):
    def position(xz,where=dark_y):
        x,z=xz
        return np.array((x,side*where(x,z),z))
    crest=[lip_curve(x,cap) for x in [-1139.,-1102.,-1002.,-967.,-933.]]
    upper=[*crest,flank[-1],flank[-2],flank[-3],flank[-4],flank[-5],
           (-1056,158),(-1075,177),(-1117,212)]
    upright=[(-1056,158),flank[-5],flank[1],(-1060,37)]
    # This is a single continuous side pressing. The relief on the foot is its
    # full inclined face, with no separate seat, bright wedge, or end bracket.
    shoe=[(-1060,37),flank[1],flank[0],(-1015,-22),(-1043,-65),(-1069,-78),
          (-1125,-52),(-1138,-37),(-1132,-24),(-1111,-19)]
    upper=[position(q) for q in upper]
    upright=[position(q) for q in upright]
    foot=[position(q) for q in shoe]
    # The forward end of the dark shoe goes beneath the side rail. Above the
    # rail it resolves into the leading green flange, at the same edge.
    heel=[position(q) for q in [flank[0],(-935,8),(-934,-22),(-946,-34),(-1043,-65),(-1015,-22)]]
    return upper,upright,foot,heel

def joinback(mesh, outside, inward, side, slot):
    center=np.mean(outside,axis=0)
    for a,b,c,d in zip(outside,np.roll(outside,-1,axis=0),
                       np.roll(inward,-1,axis=0),inward):
        normal=(a+b)*.5-center
        face(mesh,[a,b,c,d],normal,slot)
    poly(mesh,inward,-side,slot)

def assembly_cheek(mesh,side,slots,cap):
    matte,green,lip=[slots.index(k) for k in ('K01_CastSlate','K01_SageFrame','K01_LipShade')]
    planes=stations(side,cap)
    # The front is tessellated across the three brake lines. Edge multiplicity
    # determines one common perimeter, so no overlapping end-caps at the bends.
    edges={}
    def add_face(p,slot):
        poly(mesh,p,side,slot)
        for a,b in zip(p,[*p[1:],p[0]]):
            edge=tuple(sorted((tuple(a),tuple(b))))
            if edge in edges:
                del edges[edge]
            else: edges[edge]=(a,b)
    for p in planes:
        add_face(p,matte)
    # A continuous side wall swept to the underside of the roof and to the
    # lower saddle. The old shell lies inside the wall, under the outboard skin.
    back=np.array([0.,-side*36.,0.])
    def inner(p):
        q=p+back
        # The back of the toe follows the circumference outside the stock
        # sleeve, including the full interval between stations. The front
        # surface and load edge stay on their original bend lines.
        if p[2]<45.:
            q[1]=side*max(side*q[1],side*p[1]-8.)
        return q
    for p in planes: poly(mesh,[inner(v) for v in p],-side,matte)
    center=np.mean(np.concatenate(planes),axis=0)
    for a,b in edges.values():
        face(mesh,[a,b,inner(b),inner(a)],(a+b)*.5-center,matte)

    def shoulder_row(x,z):
        # The trailing portion passes under the unmodified frame. It avoids
        # the inspection opening, including the existing countersunk fasteners.
        xc=float(np.interp(z,[8,37,158,170,216,244,251],[-932,-932,-932,-932,-908,-897,-892]))
        yd=dark_y(x,z)
        return np.array([(x,side*yd,z),(x+2.,side*(yd+2.5),z),
                         (x+6.,side*green_y(x+6,z),z),
                         (xc,side*green_y(xc,z),z)])
    rings=[shoulder_row(*q) for q in flank]
    for a,b in zip(rings,rings[1:]):
        for i in range(3):
            face(mesh,[a[i],a[i+1],b[i+1],b[i]],[-.2,side,0],green)
    wall=[*rings[0],*[r[-1] for r in rings[1:]],*rings[-1][-2::-1],
          *[r[0] for r in rings[-2:0:-1]]]
    joinback(mesh,wall,np.array(wall)+[0,-side*15.,0],side,green)
    # An inside lip under the crown also keeps the original housing's fifth
    # material slot: its painted face is hidden behind the outer green flange.
    a,b=rings[-2],rings[-1]
    face(mesh,[a[2]+back,a[3]+back,b[3]+back,b[2]+back],[0,-side,0],lip)

def sill(mesh,side,paint,black):
    # Unfold the actual MAIN830 sill into three profiles and run each visible
    # face only up to the original octagon boundary. Sharing that contour with
    # the stock part avoids stacking two almost parallel painted surfaces.
    def point(q):
        x,z,d=q
        y=np.interp(x,[-1025,-997,-970,-950,-944,-919],[627,629,629,630,636,647])+d
        return np.array((x,side*y,z+.038*(x+875)*np.clip(z/185,0,1)))
    def emit(p,mat,n):
        # The original shell has a plan crease at x=-944. Crossing this station
        # with one triangle would bring its diagonal out in the specular light.
        patches=[np.array(p,float)]
        for x in [-997.,-970.,-950.,-944.]:
            split=[]
            for part in patches:
                if part[:,0].min()>=x or part[:,0].max()<=x: split.append(part);continue
                for lr in (-1,1):
                    clipped=[]
                    for i,b in enumerate(part):
                        a=part[i-1];da=a[0]-x;db=b[0]-x
                        if da*db<0:clipped.append(a+da/(da-db)*(b-a))
                        if db*lr>=0:clipped.append(b)
                    if len(clipped)>=3:split.append(np.array(clipped))
            patches=split
        for p in patches:
            xyz=np.array([point(q) for q in p])
            for ix in tessellate_polygon([[Vector(v) for v in xyz]]):
                face(mesh,xyz[list(ix)],n,mat)
    # [aft-cut x, original start of the straight section, height, depth].
    bands=[(-1025,-939,-40,-4),(-1024,-932,-30,11),(-1021,-930,-26,15),
           (-1011,-930,4,15),(-1010,-932,9,11),(-1010,-939,8,-4)]
    for i,(a,b) in enumerate(zip(bands,bands[1:])):
        l0,r0,z0,d0=a;l1,r1,z1,d1=b
        p=[(l0,z0,d0),(r0,z0,d0)]
        if i==2:p += [(-948,-20,15),(-948,-2,15)]
        p.extend([(r1,z1,d1),(l1,z1,d1)])
        emit(p,black if i in (0,4) else paint,[0,side, (0,-.65,0,.65,1)[i]])
    # Side and rear closures stay behind the visible laps.
    tip=np.array([point((l,z,d)) for l,r,z,d in bands])
    for ix in tessellate_polygon([[Vector(v) for v in tip]]):
        face(mesh,tip[list(ix)],[-1,0,0],black)
    emit([(bands[0][0],-40,-4),(-939,-40,-4),(-966,-29,-4),(-966,-3,-4),
          (-939,8,-4),(bands[-1][0],8,-4)],black,[0,-side,0])

def set_inner_apron(mesh,side):
    # MAIN830's generic casing still sticks through the tailored cheek at two
    # places. Re-form that outboard patch under the new skin using a monotone
    # bend: the old layers retain their order and their own materials.
    changed=[]
    def new_position(p):
        x,y,z=p
        end=np.clip((x+989)/22.,0,1)*np.clip((-909-x)/19.,0,1)
        height=np.clip((z-14.)/37,0,1)*np.clip((288.-z)/33,0,1)
        dy=max(0,side*y-588.)*.54*end*height
        return p-[0,side*dy,0]
    for i,f in enumerate(mesh.faces):
        p=f[:,:3]
        q=np.array([new_position(v) for v in p])
        if np.max(abs(q-p))<1e-7:continue
        before=Vector(np.cross(p[1]-p[0],p[2]-p[0])).normalized()
        after=Vector(np.cross(q[1]-q[0],q[2]-q[0])).normalized()
        rotation=before.rotation_difference(after)
        f[:,3:6]=[rotation@Vector(n) for n in f[:,3:6]]
        f[:,:3]=q
        changed.append(i)
    return changed

def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    import importlib.util
    loader=importlib.util.spec_from_file_location('joint834_builder',geo.OLD/'build.py')
    prior=importlib.util.module_from_spec(loader);loader.loader.exec_module(prior)
    rows,parts=geo.load()
    key='part_02484'
    core=io.read_surface(parts[key],100,io.ORIGINS[key])
    count=survey.SPECS[key]['protectedTriangles']
    core.faces=core.faces[:count];core.slots=core.slots[:count]
    mats=old[key]['slotAssets']
    index=lambda k:list(mats).index(k)
    features={}
    caps={}
    for side,tag in [(1,'starboard'),(-1,'port')]:
        cap=warped_cap(side)
        tree=survey.bvh(np.asarray(cap.faces)[:,:,:3])
        caps[side]=tree
        def add(label, fn):
            f=len(core.faces);fn()
            features[tag+label]=dict(firstTriangle=f,triangles=len(core.faces)-f)
        def crown():
            core.faces.extend(cap.faces);core.slots.extend(cap.slots)
        add('Canopy',crown)
        # The inner drive cradle is a separate assembly. Only its existing
        # geometry is retained here; the exterior foot now belongs to the cheek.
        def saddle():
            nested=io.Surface()
            io.saddle(nested,side)
            for oldface,sl in zip(nested.faces,nested.slots):
                f=oldface.copy();y=f[:,1]*side
                frac=np.clip((y-468)/110,0,1)
                f[:,1]-=side*frac*40
                f[:,0]+=np.clip((-1035-f[:,0])/130,0,1)*frac*77
                f[:,2]+=frac*12
                core.add(f,sl)
        add('Saddle',saddle)
        # The original arch samples the starboard cap only; it mirrors the
        # finished section internally for the opposite engine.
        add('Throat',lambda:prior.radial_liner(core,side,caps[1]))
        add('Sill',lambda:sill(core,side,index('K01_Ivory'),index('K01_Graphite')))
    io.HERE,io.ASSET=HERE,'/Game/K01Cowl834'
    row=io.register(key,core,mats,list(parts[key]['UV']),old[key]['sha256'],
                    dict(protectedTriangles=count,features=features))
    out={key:row}
    write('hull-row.json',row)
    for side,key in [(-1,'part_02478'),(1,'part_02479')]:
        m=parts[key]
        stock=io.read_surface(m,100,io.ORIGINS[key]);n=old[key]['sourceTriangles']
        stock.faces=stock.faces[:n];stock.slots=stock.slots[:n]
        apron=set_inner_apron(stock,side)
        assembly_cheek(stock,side,m['slots'],caps[1])
        out[key]=io.register(key,stock,old[key]['slotAssets'],list(m['UV']),old[key]['sha256'],
                             dict(sourceTriangles=n,relievedStockApron=apron,features={'deepDriveCheekAndFrame':
                                  dict(firstTriangle=n,triangles=len(stock.faces)-n)}))
    write('socket-rows.json',dict(parts={k:v for k,v in out.items() if k!='part_02484'}))
    write('manifest.json',dict(base='MAIN834 / 1b938bf40934',units='UE ship centimetres',collision='NoCollision',parts=out))
    print({k:(d['sha256'],d['triangles']) for k,d in out.items()})
if __name__=='__main__': main()
