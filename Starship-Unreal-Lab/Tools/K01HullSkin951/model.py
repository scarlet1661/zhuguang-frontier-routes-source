"""Form the upper flange of the numbered sheet over the fixed roof-side rail."""
from functools import lru_cache
import hashlib
import json
import sys
from pathlib import Path

import numpy as np

tools = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(tools))
from K01HullSkin950.model import axes, f, fx, lab, model, part

out = lab/"Automation/Evidence/K01HullSkin951/model"
source = out.parents[1]/"K01HullSkin950/model/part_02484.fbx"
stations = [110,123,153,285,395,438,490,526,551,565,574]
levels = [296,296,296,296,295.7,294.4,288.1,280.6,274.8,270.8,268.0]
keepers = [129,285,442,554]


def unit(v):
    return v/np.linalg.norm(v)


def append(layer, name, values):
    prop = layer.one(name).props[0]
    layer.one(name).props[0] = fx.array(chr(prop[0]), np.concatenate((fx.value(prop),np.ravel(values))))


def make():
    m = f.batch_models(source,{part})[part]
    pivot = np.array(json.loads((model/"manifest.json").read_bytes())["parts"][part]["pivotCm"])
    idx = f.triangles(m)
    tri = (m["V"]*axes+pivot)[m["corners"][idx]]
    mats = np.asarray(m["slots"])[m["mat"]]
    low,high = tri.min(1),tri.max(1)
    mask = ((low[:,0]<579)&(high[:,0]>104)&(high[:,1]>262)&(high[:,2]>230)&(low[:,2]<312)
            &np.isin(mats,["mat_k01starboardhull","K01_Ivory","mat_0239"]))
    subset = np.flatnonzero(mask)
    tris = tri[subset]
    a,b,c = tris[:,0],tris[:,1]-tris[:,0],tris[:,2]-tris[:,0]
    det = b[:,0]*c[:,2]-b[:,2]*c[:,0]
    det = np.where(abs(det)>1.e-8,det,np.inf)
    @lru_cache(None)
    def sample(x,z):
        u = ((x-a[:,0])*c[:,2]-(z-a[:,2])*c[:,0])/det
        v = (b[:,0]*(z-a[:,2])-b[:,2]*(x-a[:,0]))/det
        yy = a[:,1]+b[:,1]*u+c[:,1]*v
        valid = (u>=-1.e-7)&(v>=-1.e-7)&(u+v<=1.0000001)&np.isfinite(det)&(yy>255)
        if x>153 and np.any(valid & (mats[subset]=="mat_k01starboardhull")):
            valid &= mats[subset]=="mat_k01starboardhull"
        assert valid.any(),(x,z)
        k = np.argmax(np.where(valid,yy,-np.inf))
        return yy[k],subset[k],np.array([1-u[k]-v[k],u[k],v[k]])

    # Values across the section are centimetres: buried toe, pressed apron,
    # lower hem, fastener land, upper return and buried tongue.
    offsets = [-12,-10,-8,-6.8,-5.3,-4.4,-4.05,-3.8,3.8,4.7,6,8,9.5]
    relief = [-1.15,-.3,.5,.8,1.0,1.4,2.6,2.86,11.1,11.25,9.3,3.1,-1.25]
    def position(x,d,dy):
        z = np.interp(x,stations,levels)+d
        # Follow the curved door jamb at the lower corner of the apron.
        sheet_x = x+np.interp(x,[110,166],[1.,0.])*max(0.,-d-8)*.94
        y = sample(sheet_x,z)[0]
        taper = np.interp(x,[110,116,123,557,566,574],[0,.61,1,1,.63,0])
        return np.array([sheet_x,y+(dy+1.2)*taper-1.2,z])

    def land(x,d,depth=0.):
        return position(x,d,np.interp(d,[-3.8,3.8],[2.86,11.1])+depth)

    vertices, faces, slots, groups = [],[],[],[]
    lookup = {}
    def point(v):
        key = tuple(np.round(v,7))
        if key not in lookup:
            lookup[key] = len(vertices)
            vertices.append(v)
        return lookup[key]

    def face(p,q,r,slot,group,front=None):
        if front is None:
            front = np.array([0.,1.,.85])
        # Ship coordinates reflect the FBX y axis.
        if np.dot(np.cross(q-p,r-p),front)>0:
            q,r = r,q
        faces.append([point(p),point(q),point(r)])
        slots.append(m["slots"].index(slot))
        groups.append(group)

    ivory,metal,dark = "mat_0239","mat_0237","K01_Graphite"
    half = 4.5
    xs = sorted(set([float(x) for x in (*stations,*np.arange(110,574,5),574,153)]
                    +[x+s for x in keepers for s in (-half,half)]))
    xs = [x for x in xs if all(abs(x-center)>=half for center in keepers)]
    for x1,x2 in zip(xs,xs[1:]):
        for j,(d1,d2) in enumerate(zip(offsets,offsets[1:])):
            if d1==-3.8 and any(x1<x<x2 for x in keepers):
                continue
            p,q = position(x1,d1,relief[j]), position(x2,d1,relief[j])
            r,s = position(x2,d2,relief[j+1]), position(x1,d2,relief[j+1])
            group = "apron" if j<4 else "fold"+str(j)
            # The curved lip changes its outward normal at the turned-under edge.
            front = -np.cross(q-p,s-p)
            face(p,q,r,ivory,group,front)
            face(p,r,s,ivory,group,front)
    for center in keepers:
        # Annulus between the land and countersink, a recessed head, and a hex socket.
        angles = np.arange(24)*np.pi/12+np.pi/4
        def ring(radius,depth):
            return [land(center+radius*np.cos(t),.82*radius*np.sin(t),depth) for t in angles]
        outer = []
        for t in angles:
            cx,cy = np.cos(t),np.sin(t)
            scale = max(abs(cx),abs(cy))
            # Straight cell boundaries match the lands on either side of the screw.
            u,v = (cx/scale+1)/2,(cy/scale+1)/2
            edge = sum(weight*land(center+dx,d) for dx,d,weight in
                [(-half,-3.8,(1-u)*(1-v)),(half,-3.8,u*(1-v)),
                 (half,3.8,u*v),(-half,3.8,(1-u)*v)])
            outer.append(edge)
        socket = [land(center+1.36*np.cos(t)*(.866/np.cos((t%(np.pi/3))-np.pi/6)),
                       1.36*.82*np.sin(t)*(.866/np.cos((t%(np.pi/3))-np.pi/6)),-.73) for t in angles]
        floors = [p-np.array([0,.88,0]) for p in socket]
        rings = [outer,ring(3.05,0),ring(2.70,-.83),ring(2.48,-.92),ring(2.30,-.66),socket,floors]
        for j,(s1,s2) in enumerate(zip(rings,rings[1:])):
            for i in range(24):
                k = (i+1)%24
                mat = [ivory,metal,dark,metal,metal,dark][j]
                face(s1[i],s1[k],s2[k],mat,f"seat{j}")
                face(s1[i],s2[k],s2[i],mat,f"seat{j}")
        p = np.mean(floors,axis=0)
        for i in range(24):
            face(p,floors[i],floors[(i+1)%24],dark,"socketFloor")

    doc = fx.read(source)
    geom = next(n for n in doc["top"] if n.name=="Objects").one("Geometry")
    points = np.asarray(vertices)
    local = (points-pivot)/axes
    faces = np.asarray(faces)
    indices = faces+len(m["V"])
    append(geom,"Vertices",local)
    coded = indices.copy()
    coded[:,2] = -coded[:,2]-1
    append(geom,"PolygonVertexIndex",coded)
    starts = np.arange(faces.size).reshape(-1,3)+len(m["corners"])
    edges = np.sort(np.stack((faces,np.roll(faces,-1,axis=1)),axis=2),axis=2)
    first = np.unique(edges.reshape(-1,2),axis=0,return_index=True)[1]
    append(geom,"Edges",starts.ravel()[np.sort(first)])
    append(geom.one("LayerElementMaterial"),"Materials",slots)
    ab,ac = local[faces[:,1]]-local[faces[:,0]],local[faces[:,2]]-local[faces[:,0]]
    ns = np.cross(ab,ac)
    assert np.linalg.norm(ns,axis=1).min()>1.e-12
    smooth = {}
    for g,ids,n in zip(groups,faces,ns):
        for i in ids:
            k = (g,i)
            smooth[k] = smooth.get(k,0)+n
    normals = np.array([unit(smooth[(g,i)]) for g,ids in zip(groups,faces) for i in ids])
    nl = geom.one("LayerElementNormal")
    start = len(fx.value(nl.one("Normals").props[0]))//3
    append(nl,"Normals",normals)
    append(nl,"NormalsIndex",start+np.arange(len(normals)))
    samples = [sample(x,z) for x,_,z in points]
    for ul,tl,bl in zip(geom.find("LayerElementUV"),geom.find("LayerElementTangent"),geom.find("LayerElementBinormal")):
        name = fx.value(ul.one("Name").props[0]).decode()
        old = m["UV"][name]
        uv = np.array([w@old[idx[i]] for _,i,w in samples])[faces]
        start = len(fx.value(ul.one("UV").props[0]))//2
        append(ul,"UV",uv)
        append(ul,"UVIndex",start+np.arange(faces.size))
        t1,t2 = uv[:,1]-uv[:,0],uv[:,2]-uv[:,0]
        den = t1[:,0]*t2[:,1]-t1[:,1]*t2[:,0]
        tangent = ab*t2[:,1,None]-ac*t1[:,1,None]
        tangent *= np.where(den<0,-1.,1.)[:,None]
        tangent[np.abs(den)<1e-12] = ab[np.abs(den)<1e-12]
        tangent /= np.linalg.norm(tangent,axis=1)[:,None]
        binormal = np.cross(ns,tangent)
        binormal /= np.linalg.norm(binormal,axis=1)[:,None]
        append(tl,"Tangents",np.repeat(tangent,3,axis=0))
        append(bl,"Binormals",np.repeat(binormal,3,axis=0))
    out.mkdir(parents=True,exist_ok=True)
    path = out/source.name
    path.write_bytes(fx.write_bytes(doc))
    parsed = f.batch_models(path,{part})[part]
    for attr in ("V","corners","N","mat"):
        assert np.array_equal(parsed[attr][:len(m[attr])],m[attr])
    for name,uv in m["UV"].items():
        assert np.array_equal(parsed["UV"][name][:len(uv)],uv)
    assert np.array_equal(parsed["corners"][len(m["corners"]):].reshape(-1,3),indices)
    witness = land(285-half,3.8)
    metrics = dict(fbx=str(path),sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
                   triangles=len(m["mat"])+len(faces),added=len(faces),keeperStationsCm=keepers,
                   upperReturnEmbedCm=[1.2,1.25],source=hashlib.sha256(source.read_bytes()).hexdigest())
    (out/"witness.json").write_text(json.dumps((witness-pivot).tolist()))
    (out/"check.json").write_text(json.dumps(metrics,indent=2))
    return metrics

if __name__ == "__main__":
    print(make())
