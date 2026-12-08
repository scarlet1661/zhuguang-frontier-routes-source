"""Select useful visual QA windows using two existing native rules3 trajectory recordings.

Exact disk/frustum intersection for the unobstructed, forward-looking camera.
No GPU, no artistic pixels, no inference about the depth/brightness of visible surfaces.
"""
import math, sys
from pathlib import Path
sys.dont_write_bytecode=True
from shipping import LAB,E,OUT,read,write,sha

def dot(a,b):return sum(i*j for i,j in zip(a,b))
def unit(v):
    n=math.sqrt(dot(v,v));assert n>0
    return [i/n for i in v]
def cross(a,b):return (a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0])

def intersects(axis,sin_radius,tx,ty):
    # Best dot product between the source direction and a ray through the
    # image rectangle. The maximum is at the centre ray to the disk, an edge
    # extremum, or a corner. Centre-only tests miss large limbs near landing.
    f,r,u=axis
    if f>0 and abs(r)<=tx*f and abs(u)<=ty*f:return True
    candidates=[(x,y) for x in (-tx,tx) for y in (-ty,ty)]
    for x in (-tx,tx):
        m=f+r*x
        if m>0:candidates.append((x,max(-ty,min(ty,u*(1+x*x)/m))))
    for y in (-ty,ty):
        m=f+u*y
        if m>0:candidates.append((max(-tx,min(tx,r*(1+y*y)/m)),y))
    return max((f+r*x+u*y)/math.sqrt(1+x*x+y*y) for x,y in candidates)>=math.sqrt(1-sin_radius**2)

def main():
    inputs=E/"Camera263-20261031/runtime-20261031-143504-c864e81e/flight-path255-verification.json"
    model=LAB.parent/"Starship-Interior/artifacts/gameplay-art/ART-WORLD-01-system-foundation-v1/staging-p0/data/system-layout.json"
    data=read(inputs);assert data["passed"]
    ids=("agri_world","mining_moon","warm_giant","primary_star")
    bodies={x["id"]:x for x in read(model)["proposed"]["bodies"] if x["id"] in ids}
    assert set(bodies)==set(ids)
    # Centre outside the right edge but limb inside; a disk entirely behind
    # the camera must not be counted, even though its projection is centred.
    assert intersects(unit((1,1.03,0)),.04,1,.5625) and not intersects((-1,0,0),.99,1,.5625)
    results=[]
    for route in data["previewRoutes"]:
        for fov in (52,76):
            tx=math.tan(math.radians(fov*.5));ty=tx*9/16;windows=[];counts={k:0 for k in ids}
            for s in route["samples"]:
                forward=unit(s["forward"]);right=unit(cross(s["up"],forward));up=unit(cross(forward,right))
                visible=[]
                for k,b in bodies.items():
                    delta=[a-v for a,v in zip(b["centerMetres"],s["position"])]
                    dist=math.sqrt(dot(delta,delta));ray=unit(delta);ratio=b["radiusMetres"]/dist
                    assert 0<ratio<1
                    if intersects([dot(ray,axis) for axis in (forward,right,up)],ratio,tx,ty):
                        visible.append(k);counts[k]+=1
                if not windows or windows[-1]["visible"]!=visible:
                    windows.append(dict(first=s["t"],last=s["t"],visible=visible,samples=1))
                else:windows[-1].update(last=s["t"],samples=windows[-1]["samples"]+1)
            total=len(route["samples"]);empty=sum(w["samples"] for w in windows if not w["visible"])
            results.append(dict(origin=route["origin"],destination=route["destination"],fov=fov,
                total=total,empty=empty,bodiesTouchingFrustum=counts,windows=windows))
    write(OUT/"forward-sightlines.json",dict(sourceSha=sha(inputs),worldSha=sha(model),results=results,
        reference="rules3 trajectory data, ship at recorded centre, straight ahead with no freelook, 16:9",
        limitations="Geometry only: no hull/cockpit occlusion, shading, local port, FX or atmosphere. Not rendered screenshots."))
    for r in results:print(r["destination"],r["fov"],"empty",r["empty"],"/",r["total"],r["bodiesTouchingFrustum"])
if __name__=="__main__":main()
