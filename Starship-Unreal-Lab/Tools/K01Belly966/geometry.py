"""Read the original hinged leaves and project them into the MAIN965 review camera."""
import json
import sys
from pathlib import Path
import numpy as np

lab = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(lab.parent / "Starship-Interior/artifacts/gameplay-art/ART-K01-01-exterior-refinement-v1/candidate-port-section-p0/source"))
import k1_fbx

out = lab / "Automation/Evidence/K01Belly966"
read = lambda p: json.loads(p.read_bytes())
rows = {r["id"]:r for r in read(lab/"SourceData/import-manifest.json")["parts"]
        if any(k in r["sourcePath"] for k in ("/ForwardCover/","/AftCover/"))}
fbx = lab/"SourceData/FBX/batch_003.fbx"
raw = k1_fbx.batch_models(fbx, set(rows))
def triangles(k):
    m=raw[k]
    return (m["V"]*[100,-100,100])[m["corners"][k1_fbx.triangles(m)]]+rows[k]["origin"]

def project(tris):
    eye=np.array([265.,744.,-149.]); forward=np.array([0.,350.,-62.])-eye
    forward/=np.linalg.norm(forward)
    right=np.cross([0,0,1],forward);right/=np.linalg.norm(right)
    up=np.cross(forward,right);v=tris-eye
    return np.stack([640+v@right/(v@forward)*1108.5125,360-v@up/(v@forward)*1108.5125],axis=-1),v@forward

if __name__=="__main__":
    from PIL import Image,ImageDraw
    v=next((out.parent/"K01LiftDeck965/shipping").glob("*/hatch"))
    data=read(v/"phase-110.json")["presentationMetrics"]["checks382"]
    for i in (102,120):
        im=Image.open(v/f"tick-{i:03}.png").convert("RGB")
        d=ImageDraw.Draw(im);faces=[]
        for k,r in rows.items():
            loc=np.array([0,220,-70.5 if "ForwardCover" in r["sourcePath"] else -77.5])
            leaf="part_00695" if "ForwardCover" in r["sourcePath"] else "part_00710"
            roll=np.radians(-next(s for s in data if s.get("stowFrame")==i)["tracked"][leaf]["roll"])
            c,s=np.cos(roll),np.sin(roll)
            rot=np.array([[1,0,0],[0,c,-s],[0,s,c]])
            pts,z=project((triangles(k)-loc)@rot.T+loc)
            for pp,zz in zip(pts,z):faces.append((zz.mean(),pp,k))
        np.random.seed(747)
        colors={k:tuple(np.random.randint(55,220,3)) for k in rows}
        ids=Image.new("I",im.size);idd=ImageDraw.Draw(ids)
        for _,q,k in sorted(faces,key=lambda x:-x[0]):
            polygon=list(map(tuple,q));d.polygon(polygon,fill=colors[k]);idd.polygon(polygon,fill=int(k[-5:]))
        for y in (237,255,270,285,300,320,340,360,380,405):
            print(i,y,[ids.getpixel((x,y)) for x in (251,257,270,300,330,344,380,480,555,660,760,870,935)])
        out.mkdir(exist_ok=True)
        im.save(out/f"ids-{i}.jpg")
    for k in rows:
        t=triangles(k)
        if k.endswith(("695","710")):
            n=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0])
            j=np.argsort(-np.linalg.norm(n,axis=1))[:10]
            print(k,np.round(t[j[:5]],1))
        elif len(t)<7:print(k,np.round(np.unique(t.reshape(-1,3),axis=0),1).tolist())
