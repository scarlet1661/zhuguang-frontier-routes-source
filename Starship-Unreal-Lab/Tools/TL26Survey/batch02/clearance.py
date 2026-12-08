"""Independent dimensional checks on UE re-open data and unchanged manufacturing joint laws (cm)."""
from math import ceil
from surfaces import *
import sight

def wrist(scene):
    names=PROBE["movingParts"];fore,head=names[2:];labels=scene.labels
    metal=lambda s:s.startswith("wrist_")
    sleeve=lambda s:s=="wrist_sleeve_rnd"
    groups=[("forearm-body/head",~np.array([metal(s) for s in labels[fore]]),np.ones(len(labels[head]),dtype=bool)),
            ("wrist-hardware/head-body",np.array([metal(s) for s in labels[fore]]),~np.array([sleeve(s) for s in labels[head]])),
            ("wrist-hardware/bore",np.array([metal(s) for s in labels[fore]]),np.array([sleeve(s) for s in labels[head]])),
            ("pin/bore",labels[fore]=="wrist_pin",labels[head]=="wrist_sleeve_rnd")]
    rest=np.array(PROBE["poses"]["stowed"]["angles"])
    ax=linkage(rest)[3]
    org=ax[:3,3];normal=ax[:3,1]
    named={k:float(p["angles"][-1]-p["angles"][-2]) for k,p in PROBE["poses"].items()}
    start=min(named.values());end=max(named.values())
    def mat(a):
        v=rest.copy();v[-1]=v[-2]+a
        return arm(v)[head]
    for k,v in named.items():
        actual=arm(PROBE["poses"][k]["angles"])
        assert np.max(np.abs(np.linalg.inv(actual[fore])@actual[head]-mat(v)))<.002,k
    pin=scene.select(fore,lambda s:s=="wrist_pin").reshape(-1,3)-org
    bore=scene.select(head,sleeve)-org
    assert len(pin) and len(bore)
    axial1=pin@normal; axial2=(bore@normal).flatten()
    radial=pin-np.outer(axial1,normal); pin_radius=np.linalg.norm(radial,axis=1).max()
    uv=bore@ax[:3,[0,2]]
    # The shortest radial distance from the axis to the edges of each projected sleeve face.
    delta=np.roll(uv,-1,axis=1)-uv
    frac=np.clip(-(uv*delta).sum(axis=-1)/np.maximum((delta*delta).sum(axis=-1),1e-30),0,1)
    bore_radius=np.linalg.norm(uv+frac[:,:,None]*delta,axis=-1).min()
    cross=uv[:,:,0]*np.roll(uv[:,:,1],-1,axis=1)-uv[:,:,1]*np.roll(uv[:,:,0],-1,axis=1)
    assert not np.any(np.all(cross>1e-6,axis=1)|np.all(cross< -1e-6,axis=1)),"bore capped"
    results={}
    for name,fi,hi in groups:
        fixed=np.ascontiguousarray(scene.parts[fore][fi]); moving=np.ascontiguousarray(scene.parts[head][hi])
        assert len(fixed) and len(moving),name
        a=labels[fore][fi];b=labels[head][hi]
        radial=moving-org;radial-=np.einsum('...i,i->...',radial,normal)[...,None]*normal
        radius=float(np.linalg.norm(radial,axis=-1).max())
        count=ceil((end-start)/.25)
        record=(1e20,0,0,0); named_measures={}
        for angle in sorted(set(np.linspace(start,end,count+1))|set(named.values())):
            tri=transform(moving,mat(angle));d,i,j=distance(fixed,tri)
            if angle in named.values():named_measures.update({k:d for k,v in named.items() if angle==v})
            if d<record[0]:record=(d,float(angle),i,j)
        d,angle,i,j=record; margin=d-radius*np.radians((end-start)/count)*.5
        results[name]=dict(minimumCm=d,angleDeg=angle,continuousLowerBoundCm=margin,labels=[a[i],b[j]],namedCm=named_measures,steps=count)
    return dict(relativeRangeDeg=[start,end],pairs=results,pinRadiusCm=pin_radius,boreInradiusCm=bore_radius,
                pinRadialClearanceCm=bore_radius-pin_radius,axialEngagementCm=min(axial1.max(),axial2.max())-max(axial1.min(),axial2.min()))

def swing_checks(scene):
    sample=PREFIX+"Interior_Sample";tray=MECH["pass_tray"]["movingParts"][0]
    ids=["port_inner_door","pass_lid_prep","pass_lid_lab"];r={}
    for key in ids:
        fixed,names=scene.obstacle([sample,tray],pose("pass_tray",1 if key=="pass_lid_lab" else 0))
        r[key]=scene.moving_check(key,fixed,names)
    lids={};lidnames=[]
    for key in ids[1:]:lids.update(pose(key,1));lidnames+=MECH[key]["movingParts"]
    fixed,names=scene.obstacle([sample]+lidnames,lids)
    r["pass_tray"]=scene.moving_check("pass_tray",fixed,names)
    for key in MECH:
        if key.startswith("door_neck_"):
            others=[v["movingParts"][0] for k,v in MECH.items() if k.startswith("door_neck_") and k!=key]
            fixed,names=scene.obstacle([PREFIX+n for n in ("Neck","Hull_Crew","Hull_Sample","Interior_Crew","Interior_Sample")]+others)
            r[key]=scene.moving_check(key,fixed,names)
    r["oppositeGate"]=closed_gate(scene)
    return r

def closed_gate(scene):
    sample=PREFIX+'Interior_Sample'
    boxes={b['name']:b for b in read(G3/'data/collision-proposal.json')['bulkheads']}
    centre=(boxes['bulkhead_prep_0']['max'][1]+boxes['bulkhead_prep_1']['min'][1])/2
    sill=boxes['bulkhead_prep_2']['max'][2]
    sides={}
    for side in ('prep','lab'):
        ys=scene.select(sample,lambda s:s=='pass_frame_'+side+'_cheek')[:,:,1].ravel()
        lid=scene.parts[MECH['pass_lid_'+side]['movingParts'][0]]
        land=scene.select(sample,lambda s:s=='pass_frame_'+side+'_land')
        sides[side]=dict(widthCm=float(ys[ys>centre].min()-ys[ys<centre].max()),heightCm=float(lid[:,:,2].min()-sill),closedLidToSealCm=distance(lid,land)[0])
    return dict(widthCm=sides['prep']['widthCm'],heightCm=sides['prep']['heightCm'],ends=sides)

def distance_polyline_box(path,lo,hi):
    path=np.array(path,float)
    def point(p):return float(np.linalg.norm(np.maximum(np.maximum(lo-p,p-hi),0)))
    best=1e9
    for a,b in zip(path,path[1:]):
        l,h=0.,1.
        for _ in range(65):
            u=(2*l+h)/3;v=(l+2*h)/3
            if point(a+u*(b-a))<point(a+v*(b-a)):h=v
            else:l=u
        best=min(best,point(a),point(b),point(a+(b-a)*(l+h)/2))
    return best

def probe_platform(scene):
    plat=PREFIX+"ServicePlatform"
    spec=read(G3/"data/replacement.json")
    target=next(row for row in spec["replace"] if plat in str(row) and "newPieces" in row and "toe_board" in row["newPieces"])
    new=set(target["newPieces"]);obst=scene.select(plat,new.__contains__)
    labels=scene.labels[plat][[n in new for n in scene.labels[plat]]]
    assert len(obst)
    k=PROBE["movingParts"]; angles=lambda label:np.array(PROBE["poses"][label]["angles"],float)
    covername=MECH["port_cover"]["movingParts"][0];cover=transform(scene.parts[covername],pose("port_cover",1)[covername])
    steps=60;segments={};worst=1e9;cover_record=None;max_rad=[]
    rest=angles("stowed");frames=linkage(rest)
    for idx,name in enumerate(k):
        mesh=scene.parts[name]; radius=[]
        for j,f in enumerate(frames):
            if j>idx:radius.append(0.);continue
            # Upper bound valid at every combination of pitches: downstream link lengths plus local vertex radius.
            own=np.linalg.norm(mesh-frames[idx][:3,3],axis=-1).max()
            downstream=sum(np.linalg.norm(frames[t+1][:3,3]-frames[t][:3,3]) for t in range(j,idx))
            radius.append(float(own+downstream))
        max_rad.append(radius)
    for a,b in zip(PROBE["sequence"],PROBE["sequence"][1:]):
        if (b+"->"+a) in segments:continue
        v,w=angles(a),angles(b);by_part=[]
        for idx,name in enumerate(k):
            best=(1e9,0.,0);best_cover=(1e9,0.)
            for t in np.linspace(0,1,steps+1):
                tri=transform(scene.parts[name],arm(v+(w-v)*t)[name])
                d,i,j=distance(tri,obst)
                if d<best[0]:best=(d,float(t),j)
                if {a,b}=={"approach","deliver"} and idx==2:
                    dc,_,_=distance(tri,cover);best_cover=min(best_cover,(dc,float(t)))
            bound=float(np.radians(np.abs(w-v))@np.array(max_rad[idx]))/(steps*2)
            if best_cover[0]<1e6:cover_record=dict(minimumCm=best_cover[0],t=best_cover[1],endpointCm=distance(transform(scene.parts[name],arm(w)[name]),cover)[0],continuousLowerBoundCm=best_cover[0]-bound)
            by_part.append(dict(part=name,minimumCm=best[0],limit=labels[best[2]],t=best[1],continuousLowerBoundCm=best[0]-bound))
        segments[a+"->"+b]=by_part;worst=min(worst,*[r["minimumCm"] for r in by_part])
    path=data("layout")["routes"]["R4_probe_service"]["points"]
    board=scene.select(plat,lambda s:s=="toe_board"); ds=[]
    # Each toe board has offset geometry around the open end. Measure each disconnected piece separately.
    for t in board:
        ds.append(distance_polyline_box([p[:2] for p in path],t[:,:2].min(axis=0),t[:,:2].max(axis=0)))
    return dict(platformMinCm=worst,forwardSegments=segments,reverse="same transforms in reverse order",forearmToOpenCover=cover_record,
                r4ToeBoardAxisCm=min(ds),r4MarginCm=min(ds)-32)

def run():
    scene=Scene()
    sight.OUT=OUT/"after";sight.run()
    new=read(sight.OUT/"sight.json");old=read(LAB/"Automation/Evidence/TL26SurveyP0/sight.json")
    assert [p["point"] for p in new["zone"]]==[p["point"] for p in old["zone"]]
    idx=lambda a:[i for i,p in enumerate(a["zone"]) if not p["visible"]]
    write(OUT/"pilot-sight.json",dict(samples=81,visible=new["zoneVisible"],blocked=idx(new),baselineBlocked=idx(old),blockers=new["blockers"],sampleTip=new["sampleTip"]))
    print("seated sight",new["zoneVisible"],idx(new),flush=True)
    for filename,fn in (("native-sweeps",swing_checks),("native-platform",probe_platform),("native-wrist",wrist)):
        result=fn(scene);write(OUT/(filename+".json"),result);print(filename,flush=True)

if __name__=="__main__":
    if sys.argv[1:]==['gate']:
        result=read(OUT/'native-sweeps.json');result['oppositeGate']=closed_gate(Scene());write(OUT/'native-sweeps.json',result)
        print(result['oppositeGate'])
    else:run()

