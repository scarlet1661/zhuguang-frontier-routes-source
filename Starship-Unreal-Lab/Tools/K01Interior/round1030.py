"""Opt-in private inspection only."""
import json, shutil
def plan(step,names,camera,out):
    take=step.split("-")[0]
    if take in ("pilot","mesh","table"):
        qdir=out.parents[2].parent/"交付包/Antigravity-逐光美术/K01-HAB-LOADED-MESH-PROBE"
        query=json.loads((qdir/("query_small_pilot.json" if take=="pilot" else "query_full_115_plus_spares.json")).read_bytes())
        query["readback"]=True
        if take=="table":query.update(partIds=["part_00180"],cabinComponents=[],maxVerticesPerMesh=240000)
        original=camera.helm.write
        def fixture(p,v):
            if p.name=="helm-views.json":original(p.with_name("hab-mesh-probe-query.json"),query)
            original(p,v)
        camera.helm.write=fixture
        observe=camera.helm.observe
        def save_probe(exe,height,views,port):
            observe(exe,height,views,port)
            files=list((camera.helm.CLIENT/"WayfarerCandidate/Automation/Verification").glob("save_package_*/hab-mesh-probe-output.json"))
            assert len(files)==1,files
            shutil.copyfile(files[0],out/step/"geometry.json")
        camera.helm.observe=save_probe
        return ["hab-250-starboard","hab-250-port","hab-420-port","hab-80-port","airlock-in","hab-aft-look-fwd"] if take=="mesh" else ["hab-250-starboard"]
    if take.startswith("doors"):
        steps=dict(shut=0,opening=.5,open=1,closing=.5,returning=0)
        frames=camera.frames
        for k in steps:camera.JOINTS[k]=([5,104,159],[0,412,125],82)
        def doors(keys):
            return [dict(v,leafOpen=steps[v["name"]]) for v in frames(keys)]
        camera.frames=doors
        return list(steps)
    if take.startswith(("walk","trace")):
        src=out.parents[2].parent/"交付包/Antigravity-逐光美术/K01-INTERIOR-TRAVEL-PROOF/walk-camera-views.json"
        route=json.loads(src.read_bytes())["views"]
        frames=walk(route) if take.startswith("walk") else [dict(q,sweep=True) for q in route]
        camera.frames=lambda keys:frames
        return [v["name"] for v in frames]
    if take.startswith("cargo"):
        frames=camera.frames
        steps={}
        for mode in ("empty","loaded","unloaded"):
            for side in ("port","starboard"):
                k=mode+"-"+side
                steps[k]=mode=="loaded"
                camera.JOINTS[k]=camera.JOINTS["hold-500-"+side]
        camera.frames=lambda keys:[dict(v,testLoad=steps[v["name"]]) for v in frames(keys)]
        return list(steps)
    if take.startswith("fit"):
        camera.JOINTS.update({"mess-seat":([236,149,127],[220,288,129],88),"mess-low":([142,130,94],[219,290,66],74),"berth-near":([212,-122,155],[220,-300,147],80),"galley-near":([17,-108,162],[-51,-257,182],78)})
        frames=camera.frames
        extra=[]
        for mode in ("empty","loaded","unloaded"):
            for side in ("port","starboard"):
                k=mode+"-"+side
                extra.append(k)
                camera.JOINTS[k]=camera.JOINTS["hold-500-"+side]
        camera.frames=lambda keys:[dict(v,testLoad=v["name"].startswith("loaded-")) if v["name"] in extra else v for v in frames(keys)]
        camera.JOINTS["plate-side"]=([-438,172,159],[-583,300,170],65)
        camera.JOINTS["plate-head"]=([-578,104,162],[-580,296,170],63)
        camera.JOINTS["under-mess"]=([227,120,55],[235,277,63],83)
        return ["plate-side","plate-head","under-mess","hold-letter","hold-service","hab-250-starboard","hab-80-port","hab-250-port","hab-aft-look-fwd","hab-fwd-look-aft","hab-420-starboard","hab-80-starboard","hold-500-port","hold-500-starboard","hold-ceiling","hold-entry-look-aft","aft-850-port","aft-800-look-aft","aft-850-starboard","pilot-workspace-clean","mess-seat","mess-low","berth-near","galley-near","hab-ceiling","hab-exit"]+extra
    return names


def walk(route):
    from math import atan2,hypot,cos,sin,pi
    # Keep the supplied eye points. Anticipate each turn rather than swinging through the ship.
    data=[]
    for q in route:
        x,y,z=[a-b for a,b in zip(q['target'],q['eye'])]
        yaw=atan2(y,x)
        if data:
            last=data[-1][3]
            yaw=last+(yaw-last+pi)%(2*pi)-pi
        data.append(q["eye"]+[yaw,atan2(z,hypot(x,y)),q["fov"]])
    shots=[]
    for k,(a,b) in enumerate(zip(data,data[1:])):
        prev=data[max(0,k-1)]
        nxt=data[min(k+2,len(data)-1)]
        n=max(12,round(hypot(b[0]-a[0],b[1]-a[1])*.105),round(abs(b[3]-a[3])*11.4))
        for j in range(n+(k==len(data)-2)):
            t=j/n
            def cubic(p,q,r,s):
                u,v=(r-p)*.5,(s-q)*.5
                if u*(r-q)<0:u=0.
                if v*(r-q)<0:v=0.
                return q+(u+t*(3*(r-q)-2*u-v+t*(2*(q-r)+u+v)))*t
            x,y,z,h,p,f=[cubic(*vals) for vals in zip(prev,a,b,nxt)]
            shots.append(dict(eye=[x,y,z],target=[x+185*cos(h),y+185*sin(h),z+185*sin(p)/cos(p)],fov=f,
                       standing=True,clean=True,name='walk%04d'%len(shots),continuous=bool(shots),sweep=True))
    return shots
