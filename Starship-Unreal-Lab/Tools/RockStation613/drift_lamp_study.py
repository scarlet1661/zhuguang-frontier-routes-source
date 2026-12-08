"""One lamp and two stepped cuts, projected into the original approach frames."""
import hashlib
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image

LAB = Path(__file__).resolve().parents[2]
E = LAB / "Automation/Evidence"
W = LAB.parent / "Starship-Interior/artifacts/gameplay-art/ART-WORLD-11-belt-mine-worksite-v1"
sys.path.insert(0, str(W / "stopped-drift-depth-p0/source"))
import g1_scene as scene

OUT = E / "Counter716/rear-wall/one-lamp"


def unit(v):
    return v / np.linalg.norm(v, axis=-1, keepdims=True)


def hit(tri, origin, direction):
    a, b, c = tri.transpose(1, 0, 2)
    e, f = b-a, c-a
    p = np.cross(direction, f)
    det = (e*p).sum(1)
    inv = 1 / np.where(abs(det) > 1e-10, det, np.nan)
    q = origin-a
    u = (p*q).sum(1)*inv
    r = np.cross(q, e)
    v = (r*direction).sum(1)*inv
    t = (r*f).sum(1)*inv
    valid = (u >= 0) & (v >= 0) & (u+v <= 1) & (t > 0)
    return origin + t[valid].min()*direction


def cut_faces():
    # Along the right wall as seen from approach. The return in the middle
    # joins the two cut faces; the tapered end leaves the centre open.
    crest = np.array([[-174,-163,39],[-171,-107,45],[-178,-76,42],[-183,-58,35],
                      [-208,-55,31],[-219,-38,33],[-230,-24,24],[-244,-22,13]])
    toe = crest.copy()
    toe[:,0] += [8,5,7,6,5,7,6,3]
    toe[:,1] += [0,2,3,3,4,2,4,2]
    toe[:,2] = -10
    back = crest.copy()
    back[:,0] -= [14,18,13,14,9,12,8,6]
    back[:,2] += [2,5,3,2,4,3,2,-1]
    back_toe = back.copy()
    back_toe[:,2] = -10
    panels = []
    for a,b in ((toe,crest),(crest,back),(back,back_toe),(back_toe,toe)):
        for i in range(len(crest)-1):
            panels.extend([[a[i],a[i+1],b[i+1]], [a[i],b[i+1],b[i]]])
    for i in (0,-1):
        panels.extend([[toe[i],crest[i],back[i]], [toe[i],back[i],back_toe[i]]])
    return np.array(panels,float)


def build():
    OUT.mkdir(exist_ok=True)
    basis = json.loads((E/"Bench706/north-wall710-review.json").read_bytes())["basis"]
    with np.load(E/"Mouth620/bench/site.npz") as old:
        parts = {k:old[k] for k in old if k != "foundation574/rock00"}
    for k in ("foundation574/rock00","north-wall624"):
        parts[k] = scene.loadfbx(basis[k]["file"],basis[k]["sha256"])
    cuts = cut_faces()
    groups = [*parts.values(),cuts]
    foot = hit(parts["008"], np.array([-128.,-65.,12.]), np.array([0,0,-1.]))
    lamp = foot+[0,0,3.0]
    target = np.array([-190.,-56.,21.])
    forward = unit(target-lamp)
    right = unit(np.cross([0,0,1],forward))
    light_camera = dict(eye=lamp, basis=np.array([forward,right,np.cross(forward,right)]), fov=105.)
    shadows,_,_ = scene.raster(light_camera,groups)
    result = dict(kind="CPU composition over original Shipping frames; grey proxy, not photometric UE exposure",
                  mount="fixed south deck 008; one proposed 3 m work-light mast",foot=foot.tolist(),
                  lamp=lamp.tolist(), target=target.tolist(), coneHalfDegrees=[19,32],
                  lighting="inverse-square Lambert; illustrative display gain, original background exposure",
                  greyOff=11, frames={})
    for name,cam in scene.cameras().items():
        base = np.asarray(Image.open(cam["image"]).convert("RGB"))
        depth, owner, index = scene.raster(cam,groups)
        yy,xx = np.nonzero(owner==len(groups)-1)
        ids = index[yy,xx]
        f = 640/np.tan(np.radians(cam["fov"]/2))
        front,side,up = cam["basis"]
        d = front+(xx[:,None]+.5-640)*side/f-(yy[:,None]+.5-360)*up/f
        points = cam["eye"] + depth[yy,xx,None]*d
        lv = points-lamp
        uv,z = scene.proj(light_camera,points)
        ij = np.floor(uv).astype(int)
        inside = (ij[:,0]>=0)&(ij[:,0]<1280)&(ij[:,1]>=0)&(ij[:,1]<720)&(z>0)
        clear = np.zeros(len(z),bool)
        clear[inside] = z[inside] <= shadows[ij[inside,1],ij[inside,0]] + .45
        normals = unit(np.cross(cuts[ids,1]-cuts[ids,0],cuts[ids,2]-cuts[ids,0]))
        normals *= np.where((normals*d).sum(1)>0,-1,1)[:,None]
        cosine = unit(lv)@forward
        outer,inner = np.cos(np.radians([32,19]))
        cone = np.clip((cosine-outer)/(inner-outer),0,1)
        diffuse = np.maximum(0,(-unit(lv)*normals).sum(1))
        energy = cone**2 * diffuse * clear / (lv*lv).sum(1)
        gray = np.rint(255*(1.055*(.00335+520*energy)**(1/2.4)-.055)).clip(11,255).astype("uint8")
        off = base.copy()
        on = base.copy()
        off[yy,xx] = 11
        on[yy,xx] = gray[:,None]
        for tag,img in (("off",off),("on",on)):
            Image.fromarray(img).save(OUT/f"{name}-{tag}.png")
        # First six triangles are the outer face, the next two the return,
        # then the inset face. Count in each region separately.
        regions = {}
        for label,mask in (("outer",ids<6),("return",(ids>=6)&(ids<8)),("inset",(ids>=8)&(ids<14))):
            values=gray[mask]
            regions[label] = dict(visible=int(mask.sum()),liftOver12=int((values>23).sum()),
                                  median=int(np.median(values)) if len(values) else None)
        result["frames"][name]=dict(source=cam["image"],sourceSHA=hashlib.sha256(Path(cam["image"]).read_bytes()).hexdigest(),
                                   regions=regions,litPixels=int((gray>23).sum()))
    (OUT/"study.json").write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding="utf8")
    print(json.dumps(result["frames"],ensure_ascii=False))


if __name__=="__main__":
    build()
