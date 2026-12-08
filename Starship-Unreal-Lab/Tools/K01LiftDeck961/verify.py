"""Check the recorded Shipping cross sections over the complete presentation stroke."""
import json
from pathlib import Path
import numpy as np

out=Path(__file__).resolve().parents[2]/"Automation/Evidence/K01LiftDeck961"
def hull(points):
    pts=sorted(set(map(tuple,points)))
    def chain(seq):
        a=[]
        for p in seq:
            while len(a)>1:
                u,v=a[-2:]
                if (v[0]-u[0])*(p[1]-u[1])>(v[1]-u[1])*(p[0]-u[0])+1e-10:break
                a.pop()
            a.append(p)
        return a
    return np.array(chain(pts)[:-1]+chain(reversed(pts))[:-1])
def shape(section):
    return hull([(p["y"],p["z"]) for p in section])
def moved(poly,pose):
    c,s=pose["cos"],pose["sin"]
    return poly@np.array([[c,s],[-s,c]])+[pose["y"],pose["z"]]
def gap(a,b):
    edges=np.concatenate((np.roll(a,-1,axis=0)-a,np.roll(b,-1,axis=0)-b))
    axes=np.stack((-edges[:,1],edges[:,0]),axis=1)/np.linalg.norm(edges,axis=1)[:,None]
    a,b=a@axes.T,b@axes.T
    return float(np.maximum(a.min(0)-b.max(0),b.min(0)-a.max(0)).max())
def inspect(folder):
    phase=json.loads((folder/"original/phase-110.json").read_bytes())
    metrics=phase["presentationMetrics"]["checks382"]
    real=next(m for m in metrics if "sealSweep" in m)
    blade=[shape(vertices) for vertices in real["leafGeometry"]]
    top=shape(real["upperGeometry"][0]);bottom=shape(real["lowerGeometry"][0])
    pin=shape([p for p in real["pinsGeometry"][0] if abs(abs(p["x"])-70.25)<.001])
    fixed=json.loads((out/"geometry.json").read_bytes())
    channels=fixed["clampsYZ"]
    roof=[(81.05,1.),(82.,.49),(82.,-1.3),(81.05,-1.3)]
    stations=real["sealSweep"]; results={}
    for v in stations:
        moving=[moved(p,v["leaf"]) for p in blade]
        u,l=moved(top,v["top"]),moved(bottom,v["bottom"])
        def record(k,margin):
            if k not in results or results[k]["cm"]>margin:results[k]={"cm":round(margin,6),"at":v["d"]}
        for label,p in [("upperWiper",u),("lowerWiper",l),("upperClamp",hull(channels[0])),("lowerClamp",hull(channels[1])),("apertureRoof",hull(roof))]:
            record(label,min(gap(p,b) for b in moving))
        record("wiperToWiper",gap(u,l))
        record("upperWiperToPin",gap(u,moved(pin,v["pin"])))
        record("lowerWiperToPin",gap(l,moved(pin,v["pin"])))
    assert len(stations)==401
    return dict(stations=len(stations),minimumSeparationCm=results,cargo=[m for m in metrics if "wheelGapCm" in m])
if __name__=="__main__":
    import sys
    folder=Path(sys.argv[1]) if len(sys.argv)>1 else Path(json.loads((out/"captures.json").read_bytes())["folder"])
    report=inspect(folder);print(json.dumps(report["minimumSeparationCm"],indent=2))
    assert all(v["cm"]>0 for v in report["minimumSeparationCm"].values())
    (out/"clearance.json").write_text(json.dumps(report,indent=2))

