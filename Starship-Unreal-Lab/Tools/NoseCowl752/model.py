"""Form the C-03 upper nose in the installed FBX, sharing its shell perimeter."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys

import numpy as np
from PIL import Image

LAB = Path(__file__).resolve().parents[2]
ART = LAB.parent / "Starship-Interior/artifacts/gameplay-art/ART-SHIP-C03-playable-v1"
OUT = LAB / "Automation/Evidence/NoseCowl752/satin"
sys.path.insert(0, str(ART / "source-p18-hull-nozzles-r1"))
import k6_fbxio as fbx

NAME = "SM_C03_Hull"
STOCK = ART / "candidate-p18-hull-nozzles-r1/fbx" / (NAME + ".fbx")
MODEL = OUT / "fbx" / (NAME + ".fbx")


def unit(v):
    return v / np.linalg.norm(v)


def positions(doc):
    return next(n for n in doc["top"] if n.name == "Objects").one("Geometry")


def read_faces(g):
    def get(node):
        return fbx.value(node.props[0])
    def corners(layer, data, indices, n):
        return get(layer.one(data)).reshape(-1, n)[get(layer.one(indices))]
    idx = get(g.one("PolygonVertexIndex"))
    xyz = get(g.one("Vertices")).reshape(-1, 3)[np.where(idx < 0, -idx-1, idx)]
    normals = corners(g.one("LayerElementNormal"), "Normals", "NormalsIndex", 3)
    uvs = [corners(layer, "UV", "UVIndex", 2) for layer in g.find("LayerElementUV")]
    materials = get(g.one("LayerElementMaterial").one("Materials"))
    ends = np.flatnonzero(idx < 0) + 1
    return [tuple(a[i:j] for a in (xyz, normals, *uvs)) + (int(m),)
            for i, j, m in zip(np.r_[0, ends[:-1]], ends, materials)]


def store_faces(g, faces):
    def put(node, kind, data):
        node.props[0] = fbx.array(kind, np.asarray(data).reshape(-1))
    def indexed(col):
        values = {}
        indices = [values.setdefault(tuple(row), len(values))
                   for face in faces for row in face[col]]
        return np.asarray(list(values), dtype=float), np.asarray(indices, dtype=np.int32)
    points, idx = indexed(0)
    ends = np.cumsum([len(f[0]) for f in faces])
    seen = set()
    edges = []
    for a,b in zip(np.r_[0, ends[:-1]], ends):
        for k in range(a,b):
            edge = tuple(sorted((idx[k],idx[k+1 if k+1 < b else a])))
            if edge not in seen:
                seen.add(edge)
                edges.append(k)
    idx[ends-1] = -1-idx[ends-1]
    put(g.one("Vertices"), "d", points)
    put(g.one("PolygonVertexIndex"), "i", idx)
    put(g.one("Edges"), "i", edges)
    for col,(layer,key) in enumerate([(g.one("LayerElementNormal"),"Normals"),
                                      *((u,"UV") for u in g.find("LayerElementUV"))], 1):
        values, idx = indexed(col)
        put(layer.one(key), "d", values)
        put(layer.one(key+"Index"), "i", idx)
    put(g.one("LayerElementMaterial").one("Materials"),"i",[f[4] for f in faces])


def coating():
    """Find and reuse a continuous, padded region of the installed blue cheek paint."""
    def channel(pkg, suffix):
        return np.asarray(Image.open(ART/pkg/"textures"/("T_C03_Exterior_"+suffix+".png")).convert("RGB"), dtype=np.int16)
    bc = channel("candidate-p20-exterior-finish","BC")
    orm = channel("candidate-p20-exterior-finish","ORM")
    normal = channel("candidate-p7-exterior-material","N")
    good = ((abs(bc-[63,81,93]).max(2)<=6) & (abs(orm[:,:,1]-106)<=12)
            & (orm[:,:,2]<=2) & (orm[:,:,0]>=248) & (abs(normal-[128,128,255]).max(2)<=5))
    summed = np.pad(good.astype(np.int32),((1,0),(1,0))).cumsum(0).cumsum(1)
    for w,h in [(256,128),(192,96),(144,72),(104,52),(72,40)]:
        count = summed[h:,w:]-summed[:-h,w:]-summed[h:,:-w]+summed[:-h,:-w]
        y,x = np.where(count==w*h)
        if len(x):
            # Prefer the same atlas neighbourhood sampled by the installed starboard cheek.
            best = np.argmin((x+w/2-0.35*2048)**2+(y+h/2-0.30*2048)**2)
            return [int(x[best]),int(y[best]),w,h]
    raise ValueError("No padded blue cheek patch in installed maps")


def make():
    assert sha256(STOCK.read_bytes()).hexdigest()=="9084b99523369594e6f1ed1726143849741d4bbeb64ff31cd82e0e4c04ef2354"
    doc = fbx.read(STOCK)
    g = positions(doc)
    faces = read_faces(g)
    # Ten unbroken foredeck bays between the windshield brow and the nose cap.
    xs = np.array([990,1000,1025,1040,1050,1075,1100,1125,1150,1175,1200.])
    rings = {}
    edge_normals = {}
    for k in range(10):
        for side in (1,-1):
            ids = [14*k + (7+j if side>0 else 6-j) for j in range(5)]
            for band,i in enumerate(ids):
                p,n = faces[i][:2]
                assert len(p)==4 and faces[i][4]==0 and np.isclose(p[:,0].min(),xs[-2-k])
                for x in (xs[-2-k],xs[-1-k]):
                    ii = np.flatnonzero(np.isclose(p[:,0],x))
                    ii = sorted(ii,key=lambda t:abs(p[t,1]))
                    for j,which in enumerate(ii):
                        rings[x,side,band+j]=p[which]
                        if band==4 and j==0:
                            edge_normals[x,side]=n[which]
    x0,y0,w,h = coat = coating()
    fractions = np.array([0,.13,.32,.50,.68,.87,1.])
    def interp(x,side):
        j=np.clip(np.searchsorted(xs,x,side="right")-1,0,len(xs)-2)
        t=(x-xs[j])/(xs[j+1]-xs[j])
        return np.array([(1-t)*rings[xs[j],side,b]+t*rings[xs[j+1],side,b] for b in range(5)])
    def fade(x):
        t=np.clip(min((x-xs[0])/26,(xs[-1]-x)/30),0,1)
        return t*t*(3-2*t)
    def profile(x,q,side):
        pts=interp(x,side)
        j=min(int(q),3)
        t=q-j
        orig=pts[j]*(1-t)+pts[j+1]*t
        # A single convex Bezier crown, tangent to the centreline and to the installed cheek.
        # Retain the measured transverse coordinate so the skin neither overhangs nor opens a gap.
        y=abs(orig[1])
        end=abs(pts[4,1])
        height=pts[0,2]+1.0-pts[4,2]
        cheek=unit(pts[4]-pts[3])
        handles=[0,.595*end,end-abs(cheek[1]/cheek[2])*.52*height,end]
        lo,hi=0.,1.
        for _ in range(22):
            u=(lo+hi)*.5
            v=1-u
            projected=3*v*v*u*handles[1]+3*v*u*u*handles[2]+u**3*end
            if projected<y:lo=u
            else:hi=u
        u=(lo+hi)*.5
        v=1-u
        z=pts[4,2]+height*(v*v*(1+2*u)+3*v*u*u*.52)
        p=orig.copy()
        p[2]+=(z-orig[2])*fade(x)
        return p
    def geom_normal(x,q,side):
        dx=profile(min(x+.02,1200),q,side)-profile(max(x-.02,990),q,side)
        dq=profile(x,min(q+.0005,4),side)-profile(x,max(q-.0005,0),side)
        n=unit(np.cross(dx,dq)*side)
        if q==0:
            n[1]=0
        return unit(n)
    new_faces=[]
    touched=set()
    new_only=[]
    maxmove=0.
    for i,old in enumerate(faces):
        if i>=140 or i%14 not in range(3,11):
            new_faces.append(old)
            continue
        touched.add(i)
        p,n,uv0,uv1,mat=old
        side=1 if p[:,1].mean()>0 else -1
        b=i%14-7 if side==1 else 6-i%14
        lo,hi=xs[9-i//14],xs[10-i//14]
        def ring(x):
            nonlocal maxmove
            ss=[0.,1.] if x in (990,1200) else fractions
            ii=sorted(np.flatnonzero(np.isclose(p[:,0],x)),key=lambda t:abs(p[t,1]))
            items=[]
            for s in ss:
                q=b+s
                oldpos=p[ii[0]]*(1-s)+p[ii[1]]*s
                v=profile(x,q,side)
                if x in (990,1200) or q==4:
                    v=oldpos
                maxmove=max(maxmove,np.linalg.norm(v-oldpos))
                norm=geom_normal(x,q,side)
                if q==4:
                    norm=edge_normals[x,side]
                elif x in (990,1200):
                    norm=unit((1-s)*n[ii[0]]+s*n[ii[1]])
                # One continuous cheek-paint projection across the middle, padded on all four edges.
                uv=np.array([(x0+12+(w-24)*(v[1]/550+.5))/2048,
                             1-(y0+12+(h-24)*(x-990)/210)/2048])
                items.append((v,norm,uv,(1-s)*uv1[ii[0]]+s*uv1[ii[1]]))
            return items
        a,d=ring(lo),ring(hi)
        polys=[]
        if len(a)==len(d):
            polys=[[a[t],d[t],d[t+1],a[t+1]] for t in range(len(a)-1)]
        else:
            edge,inner=(a,d) if len(a)==2 else (d,a)
            mid=len(inner)//2
            polys=[[edge[0],inner[t],inner[t+1]] for t in range(mid)]
            polys.append([edge[0],edge[1],inner[mid]])
            polys.extend([edge[1],inner[t],inner[t+1]] for t in range(mid,len(inner)-1))
        for poly in polys:
            P,N,U,T=map(np.stack,zip(*poly))
            cross=np.cross(P[1]-P[0],P[2]-P[0])
            assert np.linalg.norm(cross)>.001,(i,P)
            if cross@N.mean(0)<0:
                P,N,U,T=P[::-1],N[::-1],U[::-1],T[::-1]
            f=(P,N,U,T,4)
            new_faces.append(f)
            new_only.append(f)
    assert len(touched)==80
    MODEL.parent.mkdir(parents=True,exist_ok=True)
    store_faces(g,new_faces)
    # The private satin instance uses the same maps. Its scalar override applies only to the presswork.
    objects=next(n for n in doc["top"] if n.name=="Objects")
    defs=next(n for n in doc["top"] if n.name=="Definitions")
    links=next(n for n in doc["top"] if n.name=="Connections")
    mat=fbx.clone(objects.find("Material")[0])
    mat_id=752250001
    assert all(fbx.value(n.props[0])!=mat_id for n in objects.kids if n.props)
    mat.props[:2]=[fbx.scalar("L",mat_id),fbx.string(b"C03_CowlSatin\x00\x01Material")]
    objects.kids.append(mat)
    link=fbx.clone(links.kids[-1])
    link.props[1]=fbx.scalar("L",mat_id)
    links.kids.append(link)
    mat_def=next(n for n in defs.find("ObjectType") if fbx.value(n.props[0])==b"Material")
    for count in (defs.one("Count"),mat_def.one("Count")):
        count.props[0]=fbx.scalar("I",1+fbx.value(count.props[0]))
    MODEL.write_bytes(fbx.write_bytes(doc))
    back=read_faces(positions(fbx.read(MODEL)))
    assert all(f[4]==b[4] and all(np.array_equal(a,c) for a,c in zip(f[:4],b[:4])) for f,b in zip(new_faces,back))
    def boundary(fs):
        edges=Counter()
        for P,*_ in fs:
            vs=[tuple(np.round(v,6)) for v in P]
            for a,b in zip(vs,vs[1:]+vs[:1]):
                edges[tuple(sorted((a,b)))]+=1
        assert max(edges.values())==2
        return {k for k,n in edges.items() if n==1}
    assert boundary([faces[i] for i in touched])==boundary(new_only)
    # Symmetry of the actual output, and incidence of each port / starboard shared seam.
    pts={tuple(np.round(v,5)) for f in new_only for v in f[0]}
    assert all((x,-y,z) in pts for x,y,z in pts)
    bounds=np.concatenate([f[0] for f in new_faces])*[1,-1,1]
    def tris(fs):return sum(len(f[0])-2 for f in fs)
    report=dict(sourceSHA256=sha256(STOCK.read_bytes()).hexdigest(),fbxSHA256=sha256(MODEL.read_bytes()).hexdigest(),
                parts={NAME:dict(triangles=tris(new_faces),trianglesBySlot=[tris(f for f in new_faces if f[4]==i) for i in range(5)],
                                 boundsLocalCm=[bounds.min(0).tolist(),bounds.max(0).tolist()])},
                originalTriangles=tris(faces),sourceFacesChanged=len(touched),unchangedFaces=len(faces)-len(touched),
                checkedMirror=True,openBoundaryEqualsOriginal=True,maxVertexOffsetCm=round(maxmove,3),
                paintAtlasRectanglePx=coat,extraScrews=0,extraHoles=0)
    (OUT/"geometry.json").write_text(json.dumps(report,indent=2),encoding="utf8")
    print(json.dumps(report))


if __name__=="__main__":
    make()
