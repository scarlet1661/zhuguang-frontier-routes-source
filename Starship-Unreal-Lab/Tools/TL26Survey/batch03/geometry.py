"""Read the reopened LOD0 buffers. Face labels identify surfaces, never define their clearance."""
import sys
import numpy as np
from scope import ART,LAB,OUT,B2,G2,read,write
from poses import HEAD,FOLLOW
sys.path.append(str(LAB/"Tools/TL26Survey/batch02"))
import surfaces
import clearance
import sight

def native():
    surfaces.OUT=OUT
    surfaces.G3=ART/G2
    return surfaces.Scene()

def probe():
    scene=native()
    rigid_pose=sight.pose
    def followed(k,t):
        mats=rigid_pose(k,t)
        if HEAD in mats:
            for child in FOLLOW:mats[child]=mats[HEAD]
        return mats
    sight.OUT=OUT/"after";sight.pose=followed
    sight.run()
    measured=read(OUT/"after/sight.json")
    baseline=read(B2/"after/sight.json")
    assert [v["point"] for v in baseline["zone"]]==[v["point"] for v in measured["zone"]]
    blocked=lambda doc:[i for i,row in enumerate(doc["zone"]) if not row["visible"]]
    vis=dict(visible=measured["zoneVisible"],samples=81,blocked=blocked(measured),baselineBlocked=blocked(baseline),blockers=measured["blockers"])
    write(OUT/"pilot-sight.json",vis)
    scene.parts[HEAD]=np.concatenate([scene.parts[HEAD],*[scene.parts[k] for k in FOLLOW]])
    scene.labels[HEAD]=np.concatenate([scene.labels[HEAD],*[np.array([k+"/"+label for label in scene.labels[k]]) for k in FOLLOW]])
    w=clearance.wrist(scene)
    write(OUT/"native-wrist.json",w)
    assert all(r["continuousLowerBoundCm"]>0 for r in w["pairs"].values()),w
    assert vis["visible"]==77 and vis["blocked"]==vis["baselineBlocked"],vis
    print("Pilot sight",vis,"wrist clearance",w["pinRadialClearanceCm"],flush=True)

if __name__=="__main__":probe()
