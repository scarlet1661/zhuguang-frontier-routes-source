"""Check the two telescopes from their exported vertices against the runtime ram law."""
from pathlib import Path
import json
import sys
import numpy as np

lab=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(lab/"Tools"))
from K01Nozzle832.model import build as io
out=lab/"Automation/Evidence/K01Mast955"
rows=json.loads((out/"model/manifest.json").read_bytes())["parts"]
stock=json.loads((lab/"SourceData/import-manifest.json").read_bytes())["parts"]
data=json.loads((lab/"SourceData/runtime-bindings.json").read_bytes())
freight=data["motion"]["freight"]
nodes={n["source"]:n for n in data["nodes"]}

def verts(n):
    key=next(k for k in rows if int(k[-5:])==n)
    raw=io.source.batch_models(out/"model"/rows[key]["fbx"],{key})[key]
    return np.unique(np.round(raw["V"]*[100,-100,100],5),axis=0)

def smooth(a,b,x):
    t=np.clip((x-a)/(b-a),0,1)
    return t*t*(3-2*t)

records=[]
for side,first,cap,foot,riser in [(1,615,612,534,freight["risers"][0]),(-1,658,655,540,freight["risers"][1])]:
    origin=io.ORIGINS[f"part_{first:05d}"]
    anchor=np.array([side*130.,635.,50.])
    axis=(anchor-origin)/np.linalg.norm(anchor-origin)
    x=np.array([1.,0.,0.])
    v=np.cross(axis,x)
    dirs=np.arange(16)*2*np.pi/16+np.pi/16
    normals=np.outer(np.cos(dirs),x)+np.outer(np.sin(dirs),v)
    tubes=[verts(first+3*j) for j in range(8)]
    gaps=[]
    for outer,inner in zip(tubes,tubes[1:]):
        z=outer@axis
        ring=outer[abs(z-17.24)<.001]
        assert len(ring)==16
        gaps.append(float(((ring@normals.T).max(0)-(inner@normals.T).max(0)).min()))
    assert min(gaps)>.05,gaps
    joint=verts(cap)
    # Ear planes cut from the actual FBX above/below the pivot hole.
    ear_x=np.unique(abs(joint[abs(joint[:,2])>3.4,0]))
    ear_inner=float(ear_x.min())
    assert ear_inner>5.30,ear_x
    close=[]
    for s in stock:
        if s["kind"]!="visual":continue
        a,b=np.array(s["boundsMin"]),np.array(s["boundsMax"])
        if np.all(a<=joint.max(0)+io.ORIGINS[f"part_{cap:05d}"]) and np.all(b>=joint.min(0)+io.ORIGINS[f"part_{cap:05d}"]):
            close.append(int(s["id"][-5:]))
    assert set(close)=={cap-3,cap,first},close
    world=nodes[riser["id"]]["world"]
    pivot=np.array([world[11],world[3],world[7]])*100
    overlaps=[];pin_axis_errors=[]
    for ext in np.linspace(0,1,241):
        p=np.clip((ext-.1)/.9,0,1)
        a=riser["side"]*np.pi*.5*(1.-smooth(.76,.84,p))
        pin_axis=np.array([np.cos(a),0,-np.sin(a)])
        start=pivot+np.array([np.sin(a),0,np.cos(a)])*96
        for lift in [-163.5,-54.,1.]:
            floor=-54+(lift+54)*smooth(.84,.93,p)
            end=np.array([side*130,647.5,floor+8])
            span=np.linalg.norm(end-start)
            overlaps.append(35.-(span-35.)/7)
            pin_axis_errors.append(abs(np.dot(pin_axis,end-start)))
    assert max(pin_axis_errors)<.001 and min(overlaps)>10
    clear=ear_inner-max(abs(tubes[0][:,0]))-max(pin_axis_errors)
    assert clear>.09
    pad=verts(foot)+io.ORIGINS[f"part_{foot:05d}"]
    bottom=pad[pad[:,2]<-162.49]
    assert np.all(abs(bottom[:,0])<85) and abs(bottom[:,2].min()+162.50)<.05
    records.append(dict(side=side,boreClearanceCm=gaps,earToOuterStageLowerBoundCm=clear,
                        minStageOverlapCm=min(overlaps),padEmbedCm=-162.50-bottom[:,2].min(),
                        capBoundsTouchDeployed=close))
(out/"fit.json").write_text(json.dumps(dict(posesPerLiftHeight=241,liftHeightsCm=[-163.5,-54,1],
                                            sides=records),indent=2),encoding="utf8")
print([(r["side"],min(r["boreClearanceCm"]),r["minStageOverlapCm"],r["earToOuterStageLowerBoundCm"]) for r in records])
