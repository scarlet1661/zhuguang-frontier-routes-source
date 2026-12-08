"""Read the accepted MAIN961 meshes and replay the straight, loaded K-01 lift crossing in cm."""
from pathlib import Path
import json
import math
import numpy as np

lab = Path(__file__).resolve().parents[2]
evidence = lab / "Automation/Evidence"
out = evidence / "K01LiftDeck961"
read = lambda path: json.loads(path.read_bytes())
parts = read(lab / "SourceData/runtime-cargo-bindings.json")["models"]
cases = [r for r in parts if r["kind"] == "visual" and r["sourcePath"].startswith("CasePrototypes/trade_S1_secured/")]
rover = [r for r in parts if r["kind"] == "visual" and r["sourcePath"].startswith("CargoRover/")]
pallet = [r for r in parts if r["id"] in {"cpart_00002","cpart_00003","cpart_00004","cpart_00005"}]
guards = read(evidence/"K01Mast955/guards/manifest.json")["parts"]
masts = read(evidence/"K01Mast955/model/manifest.json")["parts"]
stock = {p["id"]:p for p in read(lab/"SourceData/import-manifest.json")["parts"]}
def bounds(parts):
    return np.array([np.min([p["boundsMin"] for p in parts],axis=0), np.max([p["boundsMax"] for p in parts],axis=0)])
def mounted(rows, n):
    r = next(p for k,p in rows.items() if k.endswith(f"part_{n:05d}"))
    return np.array(r["boundsLocalCm"]) + r["pivotCm"]
def ramp(x):
    t=np.clip(x,0,1)
    return t*t*(3-2*t)

# Carrier is level; the rover itself pitches with the axle heights. At full loading
# readiness all three side/end rails stand upright. Only the entrance bar translates.
t=np.linspace(.7,7.4,13401)
y=np.interp(t,[.7,4.9,6.1,6.7,7.4],[2800,644,644,644,455])
lift=np.interp(t,[4.9,6.1],[-163.5,0])
deck=np.where(lift<=-131,-154.45,np.where(lift>=-110,lift,-154.45+44.45*ramp((lift+131)/21)))
deployment=np.clip((-133.5-lift)/30,0,1)
angle=math.asin(8.63/math.hypot(54.7,.9))+math.atan2(.9,54.7)
def support_at(y):
    u=y-644-82.14-1.3
    toe=54.7*math.cos(angle)+.9*math.sin(angle)
    bridge=-154.45+.74-.9-u*math.tan(angle)+.9/math.cos(angle)
    return np.where((y>=562)&(y<=726),deck+1,np.where((deployment>=.999)&(y>726)&(u<=toe),bridge,lift))

c=bounds(cases);p=bounds(pallet);r=bounds(rover)
centres=np.array([(x,dy,z) for x in (-26.25,26.25) for dy in (-28.75,28.75) for z in (18,71.5)])
c=np.array([(centres+c[0]).min(0),(centres+c[1]).max(0)])
load=np.array([np.minimum(p[0],c[0]),np.maximum(p[1],c[1])])
end=mounted(guards,525)
entrance=end[0,2]+deck+163.5+60*np.minimum(ramp((t-3.8)/.45),1-ramp((t-4.9)/.5))
inner=np.array([stock["part_00547"]["boundsMin"],stock["part_00547"]["boundsMax"]])
inboard=inner[0,2]+130*np.minimum(np.clip((t-6.1)/.55,0,1),np.clip((7.95-t)/.55,0,1))
payload_base=support_at(y)+12
payload=(y+load[0,1],y+load[1,1],payload_base+load[1,2])
front=support_at(y+66);rear=support_at(y-66)
tilt=np.arctan((front-rear)/132)
rover_yz=[(y+dy*np.cos(tilt)-dz*np.sin(tilt),(front+rear)/2+dy*np.sin(tilt)+dz*np.cos(tilt))
           for dy in r[:,1] for dz in r[:,2]]
vehicle=(np.min([v[0] for v in rover_yz],0),np.max([v[0] for v in rover_yz],0),np.max([v[1] for v in rover_yz],0))
gaps={}
for name,beam,z in [("outer",end,entrance),("inner",inner,inboard)]:
    for obj,(ylo,yhi,top) in [("standard8U",payload),("rover",vehicle)]:
        idx=(ylo<=beam[1,1])&(yhi>=beam[0,1])
        gaps[name+"_"+obj]=round(float((z-top)[idx].min()),2)
side=min(mounted(guards,i)[0,0] for i in [505,508,511])
foot=mounted(masts,534)[0,0]
report=dict(method="loaded centreline envelope; 0.5 ms sampling, full deployment; in/out traverse the same Timeline",
            fullStackHeightAbovePalletCm=round(load[1,2],2),headroomWhileCrossingCm=gaps,
            stowedGateToParkedPalletHorizontalCm=round(end[0,1]-(644+p[1,1]),2),
            sideGuardWidthCm=round(2*side,2),footInnerWidthCm=round(2*foot,2),
            roverBodyWidthCm=round(r[1,0]-r[0,0],2),sideFootToRoverLateralCm=round(foot-r[1,0],2),
            sideFootToPalletLateralCm=round(foot-load[1,0],2),
            fullyRaisedOuterGateUnderbarCm=round(end[0,2]+163.5+60-1,2))
print(json.dumps(report,indent=2))
(out/"rail-load-clearance.json").write_text(json.dumps(report,indent=2))
