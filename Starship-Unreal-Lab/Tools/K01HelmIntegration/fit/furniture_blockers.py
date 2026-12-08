"""Size grounded furniture proxies in ship coordinates; compare reachable body penetrations."""
import json
from collections import deque
import numpy as np
from stock_parts import EVIDENCE, SOURCE, emit


def capsule_room(mask, radius):
    pad=int(np.ceil(radius/2))
    padded=np.pad(mask,pad)
    blocked=np.zeros_like(mask)
    for dx in range(-pad, pad+1):
        for dy in range(-pad,pad+1):
            if (dx*2)**2+(dy*2)**2>radius**2:continue
            y,x=dy+pad,dx+pad
            blocked|=padded[y:y+mask.shape[0],x:x+mask.shape[1]]
    return blocked


def reachable(block,origin):
    ys,xs=block.shape
    out=np.zeros_like(block)
    y,x=origin
    assert not block[y,x]
    q=deque([(y,x)]);out[y,x]=True
    while q:
        y,x=q.popleft()
        for yy,xx in ((y,x-1),(y,x+1),(y-1,x),(y+1,x)):
            if 0<=yy<ys and 0<=xx<xs and not block[yy,xx] and not out[yy,xx]:
                out[yy,xx]=True;q.append((yy,xx))
    return out


def box_mask(x,y,center,extent,yaw=0):
    a=np.radians(yaw)
    dx=x-center[0];dy=y-center[1]
    return (np.abs(dx*np.cos(a)+dy*np.sin(a))<=extent[0]) & (np.abs(-dx*np.sin(a)+dy*np.cos(a))<=extent[1])


def build():
    f=np.load(EVIDENCE/"furniture-field.npz")
    x,y=np.meshgrid(f["x"],f["y"])
    top=f["top"]
    origin=(np.where(f["y"]==0)[0][0],np.where(f["x"]==590)[0][0])
    geo=json.loads((SOURCE/"import-manifest.json").read_bytes())
    # The cabin-local standing capsule centre travels at 92 cm, axis ends 35,149.
    old=np.zeros_like(top,dtype=bool)
    for part in geo["colliders"]:
        i=int(part["id"][8:])
        if i not in {*range(184,196),234,235}:continue
        a=np.array(part["boundsMin"]);b=np.array(part["boundsMax"])
        dz=max(0.,a[2]-149,35-b[2])
        if dz>=32:continue
        dx=np.maximum(0.,np.maximum(a[0]-x,x-b[0]))
        dy=np.maximum(0.,np.maximum(a[1]-y,y-b[1]))
        old |= dx*dx+dy*dy+dz*dz<=32**2

    # Retain the main cushion and displays' original blockers. The two desks
    # extend 48 cm aft of their original colliders. Their pad, runner heel, and
    # deck return have distinct heights and slopes. The seat rails and pan edge
    # also extend aft. Only cover those actual edges, leaving the footwell open.
    proxies=[]
    for side,name in ((-1,"Port"),(1,"Starboard")):
        for suffix,c,e,angle in [
            ("StationAft",[753.5,107.5,111.5],[31.5,16.0,1.5],25.0),
            # Two inscribed boxes approximate the real 3cm corner radius. The
            # cross-section is read from the authored square_profile at z=116.5.
            ("PalmRestCore",[725.44,84.01,115.70],[8.65,20.75,.24],25.0),
            ("PalmRestEnds",[725.44,84.01,116.55],[6.1,23.60,.24],25.0),
            ("SideReturn",[705.0,169.9,81.0],[39.45,4.55,5.0],13.25),
            ("SeatRail",[718.0,29.0,37.1],[47.8,5.45,0.75],0.0),
            ("RackPostHeel",[713.8,109.8,41.1],[3.85,1.35,1.0],23.7),
        ]:
            proxies.append({"name":name+suffix,"center":[c[0],side*c[1],c[2]],"extent":e,"yaw":side*angle})
    proxies.append({"name":"SeatPanRearLip","center":[681.1,0,57.5],"extent":[3.6,23.,.65],"yaw":0.0})
    boxes=old.copy()
    validations=[]
    for proxy in proxies:
        c=proxy["center"];e=proxy["extent"];a=np.radians(proxy["yaw"])
        inside=box_mask(x,y,c,e,proxy["yaw"])
        unsupported=inside&(top<c[2]-e[2])
        validations.append({"name":proxy["name"],"planSamples":int(inside.sum()),"unsupportedSamples":int(unsupported.sum()),
                        "minimumTopCm":round(float(top[inside].min()),2),"closestToCentrelineEntryCm":
                        round(float(np.hypot(x[inside]-590,y[inside]).min()-32),2)})
        # Exact rounded footprint, not a square expanded by radius at its corners.
        dx=(x-c[0])*np.cos(a)+(y-c[1])*np.sin(a)
        dy=-(x-c[0])*np.sin(a)+(y-c[1])*np.cos(a)
        boxes|=np.maximum(0.,np.abs(dx)-e[0])**2+np.maximum(0.,np.abs(dy)-e[1])**2<=32**2
    # Restrict paths to cabin interior. The side wall can introduce a smaller
    # true envelope; never count the exterior of the ship as a possible route.
    edge=(np.abs(y)>179)|(x>888)
    before=reachable(old|edge,origin);after=reachable(boxes|edge,origin)
    mask=(top>0)&(np.abs(y)<172)&(x<895)
    penetrate=capsule_room(mask,31.99) # Exact contact with the 32 cm mantle is allowed.
    classify={}
    for label,region in {
        "seatAndArms":(x>640)&(x<761)&(np.abs(y)<54),
        "sideTables":(x>670)&(x<850)&(np.abs(y)>=54)&(np.abs(y)<170),
        "centreInstruments":(x>=810)&(np.abs(y)<=82),
        "walkApproach":(x<=590)&(np.abs(y)<15)
    }.items():
        classify[label]={"beforeReachableBodyOverlapSamples":int((region&before&penetrate).sum()),
                         "afterReachableBodyOverlapSamples":int((region&after&penetrate).sum()),
                         "beforeReachableCentreInsideRenderedPlanSamples":int((region&before&mask).sum()),
                         "afterReachableCentreInsideRenderedPlanSamples":int((region&after&mask).sum())}
    emit("equipment-blockers.json",proxies)
    emit("equipment-blockers-check.json",{"units":"UE ship cm, box half extents","gridCm":2,"radiusCm":32,"origin":[590,0,92],
         "boxSamples":validations,"regions":classify,"notes":"Standing-body overlap uses a fine XY top-surface mask within 35–149cm and an expanded circular walking footprint. Counts are diagnostic. Preserved exterior hull can reduce actual reach. Use actual capsule sweeps in Shipping for final acceptance."})
    np.savez_compressed(EVIDENCE/"furniture-walk.npz",x=x,y=y,top=top,mask=mask,penetrate=penetrate,old=old,before=before,after=after)
    print(validations,classify)

if __name__=="__main__":build()
