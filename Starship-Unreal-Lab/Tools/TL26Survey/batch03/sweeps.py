"""Mechanism measurements in centimetres on the materialised UE triangle buffers."""
import itertools
import sys
from collections import Counter
import numpy as np
from scope import ART,OUT,G2,data,read,write
from poses import IDENTITY,MECHANISMS,FOLLOW,HEAD,paths,blend,state
from geometry import native,surfaces
from measure import transform,ray
from plan import pose,MECH

sys.dont_write_bytecode=True
sys.path.append(str(ART/G2/"source"))
from b2_kit import crossings

PREFIX="SM_TL26_"
def radial(scene):
    bore=scene.select(FOLLOW[0],lambda s:s=="canister_bore").reshape(-1,3)[:,[0,2]]
    trough=scene.select(FOLLOW[1],lambda s:s=="carrier_trough_rnd").reshape(-1,3)[:,[0,2]]
    centre=(bore.max(0)+bore.min(0))*.5
    radius=np.linalg.norm(bore-centre,axis=1)
    cylinder=radius[radius>.1]
    assert np.ptp(cylinder)<.002
    return float(np.median(cylinder)-np.max(np.linalg.norm(trough-centre,axis=1)))

def run():
    scene=native(); parts=scene.parts
    def mesh(short):
        return parts[PREFIX+short]
    def subset(short,*labels,exclude=()):
        v=scene.select(PREFIX+short,lambda s:s.startswith(labels) and not s.startswith(exclude))
        assert len(v),(short,labels,exclude)
        return v
    def interior(*labels,exclude=()):
        return subset("Interior_Sample",*labels,exclude=exclude)
    def near(a,b,pad=8):
        lo,hi=a.min((0,1))-pad,a.max((0,1))+pad
        return np.ascontiguousarray(b[((b.max(1)>=lo)&(b.min(1)<=hi)).all(1)])
    def dist(a,b):
        return float(surfaces.distance(a,b)[0])
    fixed={
      "cradle":interior("prep_cradle","prep_bench_forward","prep_forward_wall","prep_landing","port_inner","prep_glovebox"),
      "archive":interior("archive"),
      "analyser":interior("analyser"),
      "glovebox":np.concatenate([interior("prep_glovebox","prep_bench_forward","prep_forward_wall","prep_landing","port_inner"),mesh("Glass"),mesh("PortInnerDoor")])}
    sets={
      "cradle-unlock":("cradle",["CradleArm","CradleLatch","CradleKnob","SampleCartridge","CoreCarrier"]),
      "cradle-seat":("cradle",["CradleArm","CradleLatch","CradleKnob","SampleCartridge","CoreCarrier"]),
      "carrier-draw":("cradle",["SampleCartridge","CoreCarrier","SampleMain","CradleArm","CradleLatch","CradleKnob"]),
      "archive-travel":("archive",["ArchiveCassette","ArchiveSlide","CassetteBarMain","CassetteBarControl","SampleMain","SampleControl"]),
      "sample-cup":("analyser",["SampleCup"]),
      "glovebox":("glovebox",["GloveboxLatch","GloveboxDoor","GloveboxTray"])}
    reports={}; total=0
    for family,seq in paths().items():
        target,shorts=sets[family]
        objects={k:mesh(k) for k in shorts};objects["fixed"]=fixed[target]
        before={};best={};violations=[];tested=0; ticks=0
        for segment,(a,b) in enumerate(zip(seq,seq[1:])):
            # At most 1 degree for hinges, and half a centimetre for straight travel.
            steps=1
            for n in set(a)|set(b):
                A=a.get(n,IDENTITY);B=b.get(n,IDENTITY)
                R=B[:3,:3]@np.linalg.inv(A[:3,:3])
                deg=np.degrees(np.arccos(np.clip((np.trace(R)-1)*.5,-1,1)))
                if deg>.01:steps=max(steps,int(np.ceil(deg)))
                else:steps=max(steps,int(np.ceil(np.linalg.norm(B[:3,3]-A[:3,3])/.5)))
            for t in np.linspace(0,1,steps+1):
                ticks+=1
                angles=blend(a,b,t)
                for one,two in itertools.combinations(objects,2):
                    key=one+"/"+two
                    A=angles.get(PREFIX+one,IDENTITY);B=angles.get(PREFIX+two,IDENTITY)
                    M=np.linalg.inv(B)@A
                    if key in before and np.allclose(M,before[key],atol=1e-8,rtol=0):continue
                    before[key]=M;tested+=1
                    T=transform(objects[one],M);other=near(T,objects[two])
                    if not len(other):continue
                    d=dist(T,other)
                    if d<best.get(key,float("inf")):best[key]=d
                    if d<.0001:
                        n=int(crossings(T,other))
                        if n:violations.append(dict(pair=key,segment=segment,t=float(t),crossings=n))
        reports[family]=dict(poses=ticks,distinctRelativePoses=tested,pairClearancesBelow8Cm={k:round(v,5) for k,v in best.items() if v<=8},strictCrossings=sum(v["crossings"] for v in violations),witnesses=violations[:12])
        total+=reports[family]["strictCrossings"]
        print(family,ticks,reports[family]["strictCrossings"],flush=True)
        write(OUT/"mechanism-sweeps.json",reports)
    shelf=("prep_glovebox_shelf","prep_glovebox_tray_guide")
    house=interior("prep_glovebox",exclude=shelf)
    body=np.concatenate([house,mesh("GloveboxDoor"),mesh("GloveboxLatch"),mesh("GloveboxTray"),near(house,mesh("Glass"))])
    lim={}
    for label,fixedtri in (("glovebox",body),("landingShelf",interior(*shelf))):
        labels=np.array([label]*len(fixedtri))
        lim[label]=scene.moving_check("port_inner_door",np.ascontiguousarray(fixedtri),labels)
    write(OUT/"receiving-door.json",lim)
    measure={}
    C=state("cradle_clamped")
    tube=transform(mesh("SampleCartridge"),C[FOLLOW[0]])
    measure["tubeToFourPadsCm"]=dist(tube,scene.select(PREFIX+"Interior_Sample",lambda k:k.startswith("prep_cradle") and k.endswith("_grip")))
    measure["tubeToCarrierMinCm"]=dist(mesh("SampleCartridge"),mesh("CoreCarrier"))
    measure["innerBoreRadialClearanceCm"]=radial(scene)
    m=state("archive_full")
    at=lambda k:transform(mesh(k),m.get(PREFIX+k,IDENTITY))
    measure["runnerToSlideCm"]=dist(transform(subset("ArchiveCassette","cassette_runner"),m[PREFIX+"ArchiveCassette"]),at("ArchiveSlide"))
    measure["slideToFixedRailCm"]=dist(at("ArchiveSlide"),interior("archive_rail"))
    measure["stopFixedToSlideCm"]=dist(interior("archive_rail_stop"),transform(subset("ArchiveSlide","slide_stop"),m[PREFIX+"ArchiveSlide"]))
    measure["stopSlideToRunnerCm"]=dist(transform(subset("ArchiveSlide","slide_stop"),m[PREFIX+"ArchiveSlide"]),transform(subset("ArchiveCassette","cassette_runner_stop"),m[PREFIX+"ArchiveCassette"]))
    end=state("cup_at_mouth");start=state("cup_lifted")
    frame=interior("analyser",exclude=("analyser_seat",))
    measure["sampleCupOutletMinCm"]=min(dist(transform(mesh("SampleCup"),blend(start,end,t)[PREFIX+"SampleCup"]),frame) for t in np.linspace(0,1,49))
    measure["gloveDoorReturnToSealCm"]=dist(subset("GloveboxDoor","hatch_return"),interior("prep_glovebox_door_seal"))
    measure["gloveDoorToGuideCm"]=dist(mesh("GloveboxDoor"),interior("prep_glovebox_door_guide"))
    measure["latchToKeeperCm"]=dist(mesh("GloveboxLatch"),interior("prep_glovebox_door_keeper"))
    hand=interior("prep_glovebox_glove");tray=mesh("GloveboxTray")
    measure["trayToGlovesMinCm"]=min(dist(transform(tray,blend(state("glovebox_door_up"),state("glovebox_tray_drawn"),t)[PREFIX+"GloveboxTray"]),hand) for t in np.linspace(0,1,49))
    alltri=np.concatenate(list(parts.values()))
    ports=data(G2,"group")["glovebox"]["glovePorts"]["centresUECm"];depth=[]
    for cx,cy,cz in ports:
        hits=ray(alltri,np.array([585.,cy,cz]),np.array([1.,0.,0.]));depth.append(float(585+min(hits)-cx))
    measure["gloveAxisFirstHitFromCentreCm"]=depth
    box=next(b for b in data(G2,"collision-proposal")["furniture"] if "archive" in b["name"])
    measure["archiveOverStaticBoxCm"]=float(box["min"][1]-at("ArchiveCassette")[:,:,1].min())
    measure["strictCrossings"]=total
    write(OUT/"fit-measurements.json",measure)
    print("Port door", {k:s["minimumCm"] for k,s in lim.items()},"fit metrics",measure,flush=True)

if __name__=="__main__":
    if sys.argv[1:]==["radial"]:
        path=OUT/"fit-measurements.json"; measured=read(path)
        measured["innerBoreRadialClearanceCm"]=radial(native())
        write(path,measured)
        print("Reopened trough-to-bore radial gap",measured["innerBoreRadialClearanceCm"])
    else:run()
