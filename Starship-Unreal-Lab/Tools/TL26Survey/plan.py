"""Evaluate the author's mechanisms in ship coordinates, including the arm's absolute pitches."""
import math
import numpy as np
from common import OUT,ROOT,data,write

MECH={r["id"]:r for r in data("mechanisms")["mechanisms"]}
IDENTITY=np.eye(4)

def rotation(axis,degrees):
    n=np.asarray(axis,dtype=float)
    n/=np.linalg.norm(n)
    x,y,z=n
    k=np.array([[0,-z,y],[z,0,-x],[-y,x,0]])
    a=math.radians(degrees)
    return np.eye(3)+math.sin(a)*k+(1-math.cos(a))*(k@k)

def about(pivot,axis,angle):
    m=IDENTITY.copy()
    m[:3,:3]=rotation(axis,angle)
    p=np.asarray(pivot)
    m[:3,3]=p-m[:3,:3]@p
    return m

def linkage(angles):
    r=MECH["probe"]
    psi,*tilts=np.radians(angles)
    e=np.array([math.cos(psi),math.sin(psi),0])
    z=np.array([0.,0.,1.])
    n=np.cross(e,z)
    lengths=r["linksCm"]
    shoulder=np.array([*r["slewAxisUECm"],r["shoulderZ"]])
    def frame(p,d):
        m=IDENTITY.copy()
        m[:3,:3]=np.column_stack((d,n,np.cross(d,n)))
        m[:3,3]=p
        return m
    # The turret's origin is on its own vertical rotation axis; height cancels
    # relative to stow. The three other origins follow their upstream link.
    frames=[frame(shoulder,e)]
    joint=shoulder.copy()
    for pitch,length in zip(tilts,lengths,strict=True):
        d=e*math.cos(pitch)+z*math.sin(pitch)
        frames.append(frame(joint,d))
        joint=joint+d*length
    return frames

PROBE=MECH["probe"]
REST_INV=[np.linalg.inv(m) for m in linkage(PROBE["poses"]["stowed"]["angles"])]
def arm(angles):
    return {k:f@inv for k,f,inv in zip(PROBE["movingParts"],linkage(angles),REST_INV,strict=True)}

def pose(id,t):
    m=MECH[id]
    if id=="probe":return arm(PROBE["poses"][t]["angles"])
    ends=m["partTransforms"]
    result={}
    for p,states in ends.items():
        end=np.array(states["t1"])
        if m["kind"]=="slide":
            mat=IDENTITY.copy()
            mat[:3,3]=np.array(m["slideUECm"])*t
        elif m["kind"]=="rotate":
            mat=about(m["pivotUECm"],m["axisUE"],m["angleDeg"]*t)
        elif m["kind"]=="slide2":
            split=m["midAt"]
            mid=np.array(m["tMid"][p])
            mat=(IDENTITY+(mid-IDENTITY)*t/split if t<=split else mid+(end-mid)*(t-split)/(1-split))
        elif m["kind"]=="rotate+slide":
            split=m["midAt"]
            if t<=split:
                mat=about(m["pivotUECm"],m["axisUE"],m["angleDeg"]*t/split)
            else:
                mid=np.array(m["tMid"][p])
                mat=mid+(end-mid)*(t-split)/(1-split)
        else:raise ValueError(m["kind"])
        result[p]=mat
    return result

def compact(transforms):
    return {k:v[:3,:].round(9).flatten().tolist() for k,v in transforms.items()}

def merged(states):
    out={}
    for k,v in states.items():out.update(pose(k,v))
    return compact(out)

def plan():
    a=data("assembly")
    c=data("collision-proposal")
    l=data("layout")
    for id,m in MECH.items():
        if id=="probe":
            for k,r in m["poses"].items():
                for p,observed in pose(id,k).items():
                    assert np.max(np.abs(observed-np.asarray(r["partTransforms"][p])))<.003,(id,k,p)
        else:
            for t,name in [(0,"t0"),(1,"t1")]:
                for p,observed in pose(id,t).items():
                    assert np.max(np.abs(observed-np.asarray(m["partTransforms"][p][name])))<.003,(id,p,name)
    cycle=[]
    other=[k for k in MECH if k!="probe"]
    for t in [*np.linspace(0,1,31),*np.linspace(1,0,31)[1:]]:
        cycle.append(dict(label="doors-seat-ramp-tray",t=round(float(t),6),transforms=merged({k:t for k in other})))
    seq=PROBE["sequence"]
    for a0,b0 in zip(seq,seq[1:]):
        a1=np.asarray(PROBE["poses"][a0]["angles"])
        b1=np.asarray(PROBE["poses"][b0]["angles"])
        for t in np.linspace(0,1,31):
            tr=arm(a1+t*(b1-a1))
            tr.update(pose("port_cover",1))
            cycle.append(dict(label=a0+"-"+b0,t=round(float(t),6),transforms=compact(tr)))
    routes=[]
    opened={"R1_prep_operator":["door_prep"],"R1_analyst":["door_neck_crew_a","door_neck_crew_b","door_neck_sample_a","door_neck_sample_b"],
            "R2_pilot":["boarding_ramp","door_helm"],"R3_rest_to_watch":["door_rest"],"R4_probe_service":["service_door"]}
    for id,keys in opened.items():
        routes.append(dict(name=id,points=[[x,y,(-6 if id=="R4_probe_service" and y>=-82 else 0)] for x,y in l["routes"][id]["points"]],
          transforms=merged({k:1 for k in keys}),closed=l["routes"][id].get("closed",[])))
    hand={"pass_lid_prep":1,"pass_lid_lab":1,"port_inner_door":1}
    shots=[
        ("pilot-starboard",l["sight"]["eye"],[1060,430,-165],{"helm_seat":1,"port_cover":1,"probe":"sample"}),
        ("pass-prep",[545,300,162],[425,150,100],hand),
        ("pass-lab",[296,215,162],[392,158,98],dict(hand,pass_tray=1)),
        ("service-stowed",[730,-40,156],[900,180,115],{"service_door":1})]
    boxes=[dict(row,group=g) for g in ("decks","hull","bulkheads","furniture","exterior") for row in c[g]]
    assert len(boxes)==76 and not c["moving"]
    # Only the two sample handoffs are filled by the submitted rectangular proposals.
    # The four jamb/sill/header boxes in each replacement leave a material passage.
    openings=[
        dict(name="bulkhead_prep",y=[125.,185.],z=[95.,140.],trace=[[389.,155.,107.],[411.,155.,107.]]),
        dict(name="prep_forward_wall",y=[269.3,325.3],z=[97.,153.],trace=[[644.,297.3,125.],[666.,297.3,125.]])]
    for opening in openings:
        row=next(row for row in boxes if row["name"]==opening["name"] and row["min"][1]<opening["y"][0]<row["max"][1])
        opening["oldMin"]=row["min"]
        x0,y0,z0=row["min"];x1,y1,z1=row["max"];a0,b0=opening["y"];c0,d0=opening["z"]
        opening["pieces"]=[dict(name=row["name"]+"_"+str(i),min=v,max=w) for i,(v,w) in enumerate([
            ([x0,y0,z0],[x1,a0,z1]),([x0,b0,z0],[x1,y1,z1]),([x0,a0,z0],[x1,b0,c0]),([x0,a0,d0],[x1,b0,z1])])]
    plan=dict(parts=[dict(id=n,asset=ROOT+"/Meshes/"+n,triangles=r["triangles"],slot=r["slot"]) for n,r in a["parts"].items()],
          boxes=boxes,openings=openings,inspectionLightScale=1.0,ground=l["groundZ"],mechanisms=list(MECH),cycle=cycle,routes=routes,sampleRoute=l["routes"]["R1_sample"]["points"],
          shots=[dict(name=n,eye=e,target=v,transforms=merged(s)) for n,e,v,s in shots])
    write(OUT/"inspection-plan.json",plan)
    return plan

if __name__=="__main__":plan()
