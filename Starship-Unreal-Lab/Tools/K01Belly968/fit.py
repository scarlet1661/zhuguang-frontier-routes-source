"""Compare new and stock sill contact throughout the overlapping cover strokes."""
import sys,json
from pathlib import Path
import numpy as np
from mathutils.bvhtree import BVHTree
sys.path.insert(0,str(Path(__file__).resolve().parent))
from locate import g,orig,mesh,ev,out,read,inventory
def shape(path,key,pivot):
    raw=g.k1_fbx.batch_models(path,{key})[key]
    return mesh(raw,np.array(pivot))[0]
def tree(tri):
    v=tri.reshape(-1,3)
    return BVHTree.FromPolygons(v.tolist(),np.arange(len(v)).reshape(-1,3).tolist(),all_triangles=True)
def throat_x(tris,y0,y1):
    lo=np.array([-114.,y0,-17.7]);hi=np.array([114.,y1,-15.3])
    xs=[]
    for tri in tris[np.all(tris.min(1)<=hi,axis=1)&np.all(tris.max(1)>=lo,axis=1)]:
        p=tri
        for j in (1,2):
            for level,sign in ((lo[j],1),(hi[j],-1)):
                if not len(p):break
                poly=[]
                for a,b in zip(p,np.roll(p,-1,axis=0)):
                    u=sign*(a[j]-level);v=sign*(b[j]-level)
                    if u>=0:poly.append(a)
                    if u*v<0:poly.append(a+(b-a)*(u/(u-v)))
                p=np.asarray(poly)
        if len(p):xs.extend(p[:,0])
    return (min(xs),max(xs)) if xs else None
def test():
    key="part_01125";r=orig[key]
    a=shape(g.lab/"SourceData/FBX"/r["fbx"],key,r["origin"])
    n="batch_005_"+key
    b=shape(out/"model"/(n+".fbx"),n,r["origin"])
    seats=[tree(t) for t in (a,b)]
    changed=read(ev/"K01Belly966/model/manifest.json")["parts"]
    contacts=[set(),set()]
    for side in ("ForwardCover","AftCover"):
        group=[]
        pivot=g.rows["part_00695" if side=="ForwardCover" else "part_00710"]["origin"]
        for k,r in g.rows.items():
            if side not in r["sourcePath"]:continue
            n="batch_003_"+k
            if n in changed:tri=shape(ev/"K01Belly966/model"/(n+".fbx"),n,[0,0,0])
            else:tri=mesh(g.raw[k],np.zeros(3))[0]
            group.append(tri+np.asarray(r["origin"])-pivot)
        local=np.concatenate(group)
        for i in range(201):
            angle=np.deg2rad(i*34./200.);c,s=np.cos(angle),np.sin(angle)
            moving=tree(local@np.array([[1,0,0],[0,c,s],[0,-s,c]])+pivot)
            for j,seat in enumerate(seats):
                if moving.overlap(seat):contacts[j].add((side,i))
    print("sill / covers",list(map(len,contacts)),"added",sorted(contacts[1]-contacts[0])[:15])
    index=inventory()
    prev=ev/"K01Belly967/shipping"/Path(read(ev/"K01Belly967/selected-assets.json")["directory"]).name/"close"
    pm=read(prev/"phase-110.json")["presentationMetrics"]
    poses=[v for v in pm["checks382"] if "stowFrame" in v]
    extensions=[s["extension"] for s in pm["samples"][1:]]
    bindings=read(g.lab/"SourceData/runtime-bindings.json")
    up=bindings["motion"]["boarding"]["upper"]
    upper=next(n for n in bindings["nodes"] if n["source"]==up)
    assert next(a["node"] for a in bindings["actors"] if a["actor"]=="part_00409")==upper["id"]
    order=[2,0,1]
    matrix=np.asarray(upper["world"]).reshape(4,4)
    rest=matrix[:3,:3][order][:,order]
    lever=np.asarray(orig["part_00409"]["origin"])-matrix[:3,3][order]*100.
    def smooth(t):
        t=np.clip(t,0.,1.);return t*t*(3.-2.*t)
    anchorError=0.;slidingGap=None
    carried=[set(),set()]
    checks=("part_00409","part_00494","part_00534","part_00540")
    assert [p["stowFrame"] for p in poses]==list(range(121))
    for k in checks:
        p=Path(index[k][1]["fbx"]);local=shape(p,p.stem,[0,0,0])
        for pose,extension in zip(poses,extensions,strict=True):
            v=pose["tracked"][k]
            rotation=np.eye(3)
            if k=="part_00409":
                # WayfarerMechanisms::Pose swings Upper about UE's Y axis.
                # The mesh is baked in its deployed orientation; the tracked
                # Unreal euler Roll alone flips to 180 midway and loses pitch.
                p=np.clip((extension-.1)/.9,0.,1.)
                swing=smooth((p-.18)/(.34-.18));wave=np.sin(np.pi*swing)
                angle=-(np.pi+(np.pi-.598030921)*swing)
                c,s=np.cos(angle),np.sin(angle)
                rotation=np.array([[c,0,s],[0,1,0],[-s,0,c]])@np.linalg.inv(rest)
                anchor=np.array([100.+12.*wave,480.-305.*(1.-smooth(p/.18)),
                         -11.*(1.-smooth((swing-.65)/.35))+2.*wave-8.*(1.-smooth((p-.18)/.02))])
                err=np.linalg.norm(anchor+rotation@lever-[v["x"],v["y"],v["z"]])
                anchorError=max(err,anchorError)
                assert err<.025,(pose["stowFrame"],err)
            else:assert abs(v["roll"])<.01
            points=local@rotation.T+[v["x"],v["y"],v["z"]]
            if points[:,:,1].max()<328 or points[:,:,1].min()>418 or points[:,:,2].max()<-25:continue
            if k=="part_00409" and pose["stowFrame"]==74:
                # The folded stair translates only in Y during the return to
                # the drawer. Include the entire rail at the tabs' height.
                interval=throat_x(points,-10000.,10000.)
                left=b[b[:,:,0].max(1)<0];right=b[b[:,:,0].min(1)>0]
                slidingGap=min(interval[0]-left[:,:,0].max(),right[:,:,0].min()-interval[1])
                assert slidingGap>0,(interval,slidingGap)
            moving=tree(points)
            for j,seat in enumerate(seats):
                pairs=moving.overlap(seat)
                if pairs:
                    carried[j].add((k,pose["stowFrame"]))
                    if j==1:
                        i0,i1=np.asarray(pairs).T; region=b[np.unique(i1)]
                        print(k,pose["stowFrame"],"contact zone",region.min((0,1)),region.max((0,1)))
    import hashlib
    result=dict(perLeafPoses=201,stowFrames=len(poses),trackedParts=checks,stairAnchorMaxErrorCm=anchorError,
                foldedSlideLateralClearanceLowerBoundCm=slidingGap,
                testedUnderlipSha256=hashlib.sha256((out/"model"/"batch_005_part_01125.fbx").read_bytes()).hexdigest(),
                previousContacts=sorted(contacts[0]),candidateContacts=sorted(contacts[1]),
                trackedLoaderCandidatePairs=sorted(carried[1]),
                trackedLoaderNewPairs=sorted(carried[1]-carried[0]),
                newContacts=sorted(contacts[1]-contacts[0]))
    (out/"sill-sweep.json").write_text(json.dumps(result))
    assert not contacts[1]-contacts[0]
    assert not carried[1]-carried[0],sorted(carried[1]-carried[0])
if __name__=="__main__":test()
