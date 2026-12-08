"""The author matrices act on vertices in their modelled ship-space pose."""
import math
import numpy as np
from scope import G2,data

PLACEMENTS=data(G2,"placements")
STATES=PLACEMENTS["states"]
MECHANISMS={r["id"]:r for r in PLACEMENTS["mechanisms"]}
IDENTITY=np.eye(4)
HEAD="SM_TL26_Probe_Head"
FOLLOW=("SM_TL26_SampleCartridge","SM_TL26_CoreCarrier")
assert all(PLACEMENTS["follow"][name]==HEAD for name in FOLLOW)

def state(name):
    return {k:np.array(m,float) for k,m in STATES[name].items()}

def packed(m):
    return np.asarray(m)[:3].reshape(12).round(9).tolist()

def along(a,b,t):
    """Rigid travel about the prescribed common hinge, or linear travel for slides."""
    if t==0:return a
    if t==1:return b
    delta=b@np.linalg.inv(a)
    rot=delta[:3,:3]; move=delta[:3,3]
    v=np.array([rot[2,1]-rot[1,2],rot[0,2]-rot[2,0],rot[1,0]-rot[0,1]])
    if np.linalg.norm(v)<1e-8:
        assert np.max(abs(rot-np.eye(3)))<1e-5
        step=np.eye(4);step[:3,3]=t*move
    else:
        axis=v/np.linalg.norm(v); angle=math.atan2(np.linalg.norm(v)/2,(np.trace(rot)-1)/2)
        x,y,z=axis
        cross=np.array([[0,-z,y],[z,0,-x],[-y,x,0]])
        r=np.eye(3)+math.sin(t*angle)*cross+(1-math.cos(t*angle))*cross@cross
        parallel=axis*(axis@move)
        pivot=np.linalg.lstsq(np.vstack([np.eye(3)-rot,axis]),np.r_[move-parallel,0],rcond=None)[0]
        step=np.eye(4);step[:3,:3]=r;step[:3,3]=pivot-r@pivot+t*parallel
    return step@a

def paths():
    open_cradle=state("cradle_seated_open")
    above={k:v.copy() for k,v in open_cradle.items()}
    for name in FOLLOW:above[name][2,3]+=22
    swing={k:v for k,v in open_cradle.items() if k!="SM_TL26_CradleArm"}
    return {
      "cradle-unlock":[state("cradle_clamped"),state("cradle_knob_slack"),swing,open_cradle],
      "cradle-seat":[above,open_cradle],
      "carrier-draw":[state("cradle_clamped_main_inside"),state("cradle_drawn_main")],
      "archive-travel":[state("archive_in"),state("archive_half"),state("archive_full"),state("archive_full_bars_open")],
      "sample-cup":[state("rest"),state("cup_lifted"),state("cup_at_mouth")],
      "glovebox":[state("rest"),state("glovebox_latch_back"),state("glovebox_door_up"),state("glovebox_tray_drawn")],
    }

def blend(a,b,t):
    return {k:along(a.get(k,IDENTITY),b.get(k,IDENTITY),t) for k in sorted(set(a)|set(b))}

def moving_frames(names,base_frames):
    reset={k:packed(IDENTITY) for k in names}
    frames=[]
    for f in base_frames:
        tr=f["transforms"]
        if HEAD not in tr and "SM_TL26_PortInnerDoor" not in tr:continue
        merged=dict(reset,**tr)
        if HEAD in tr:
            for k in FOLLOW:merged[k]=tr[HEAD]
        frames.append(dict(f,transforms=merged))
    for label,sequence in paths().items():
        for step,(a,b) in enumerate(zip(sequence,sequence[1:])):
            for tick in range(13):
                t=tick/12
                x={k:packed(v) for k,v in blend(a,b,t).items()}
                frames.append(dict(label=label+"-"+str(step+1),t=t,transforms=dict(reset,**x)))
    return frames
