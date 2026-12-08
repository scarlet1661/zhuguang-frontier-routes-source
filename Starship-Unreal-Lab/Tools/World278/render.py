"""Normal-time Shipping flight. Never create a test profile while the player is busy."""
import datetime as dt, importlib.util, math, sys
from pathlib import Path
sys.dont_write_bytecode=True
from shipping import HERE,OUT,DEST,guard,read,write
from sightlines import intersects
spec=importlib.util.spec_from_file_location("real_journey",HERE.parent/"Flight275/render.py")
journey=importlib.util.module_from_spec(spec);spec.loader.exec_module(journey)

def archived_paths():
    plan=read(OUT/"plan.json")
    review=read(OUT/"container-review.json")
    assert plan["task"]=="MAIN278" and plan["testOnly"] and not plan["desktopEligible"]
    assert plan["candidate"]==str(DEST) and review["verified"]
    # The journey runner verifies all program hashes, the exact executable and
    # its manifest before launch. The old build host need not still be in use.
    return None,DEST

journey.paths=archived_paths

def gate_status():
    players=guard.player_activity(guard.processes())
    status=dict(at=dt.datetime.now().astimezone().isoformat(),players=players,
        renderStarted=False,reason="player_active" if players else "requires_20s_idle_check")
    write(OUT/"gpu-gate.json",status)
    return players

def inspect(size,output=OUT,task="MAIN278"):
    import numpy as np
    from PIL import Image,ImageOps,ImageDraw
    state=read(output/f"shipping-{size}.json");folder=Path(state["output"])
    assert state["task"]==task and state["passed"] and state["phases"]==[35,36]
    safety=read(folder/"security-after.json")
    assert safety["readable"] and safety["uacEventCount"]==0 and not safety["firewallEvents"]
    rows=[]; xs,ys=np.meshgrid((np.arange(96)+.5)/96*2-1,1-(np.arange(54)+.5)/54*2)
    for phase in (35,36):
        frame=read(folder/f"phase-{phase}.json")
        for shot in frame["presentationMetrics"]["images"]:
            world=shot["world278"]; actor=world["actor"];w,h=world["width"],world["height"]
            assert (w,h)==tuple(state["resolution"]) and actor["ready"] and actor["noCollision"]
            assert actor["noNavigation"] and actor["noShadow"]
            disks=world["disks"]; assert (len(disks)==4)==world["valid"]
            tan=math.tan(math.radians(world["horizontalFovDeg"]/2))
            rays=np.stack([np.ones_like(xs),xs*tan,ys*tan*h/w],axis=-1)
            rays=rays/np.linalg.norm(rays,axis=-1)[...,None]
            seen={};touches={};diameters={}
            for d in disks:
                axis=np.asarray(d["cameraRay"]);assert abs(np.linalg.norm(axis)-1)<1e-5
                seen[d["id"]]=round(float(np.mean((rays@axis)>=math.cos(d["angularRadiusRad"]))),5)
                touches[d["id"]]=bool(intersects(axis,math.sin(d["angularRadiusRad"]),tan,tan*h/w))
                diameters[d["id"]]=round(w*math.tan(d["angularRadiusRad"])/tan,3)
            rows.append(dict(file=shot["file"],step=shot["step"],phase=shot["phase"],external=shot["external"],
                valid=world["valid"],actorVisible=actor["visible"],projectedFractionBeforeDepth=seen,
                intersectsViewBeforeDepth=touches,diameterIfOnAxisPixels=diameters))
    assert all(any(r["external"]==ext and r["valid"] and r["actorVisible"] for r in rows) for ext in (True,False))
    chosen=[]
    for phase in ("orbital_depart","cruise","approach"):
        for ext in (False,True):
            group=[r for r in rows if phase in r["phase"] and ext==r["external"]]
            if group:chosen.append(max(group,key=lambda r:sum(r["projectedFractionBeforeDepth"].values())))
    if chosen:
        sheet=Image.new("RGB",(768,((len(chosen)+1)//2)*242));draw=ImageDraw.Draw(sheet)
        for i,r in enumerate(chosen):
            x,y=i%2*384,i//2*242
            with Image.open(folder/r["file"]) as im:sheet.paste(ImageOps.contain(im,(384,216)),(x,y))
            draw.text((x+4,y+217),r["phase"]+" / "+("external" if r["external"] else "cockpit"),fill="white")
        sheet.save(folder/"world278-contact-sheet.jpg",quality=92)
    write(output/f"frame-index-{size}.json",dict(images=rows,evidence=str(folder),
        note="Projected coverage ignores nearer ship/port geometry; it does not prove pixels or visual quality."))

if __name__=="__main__":
    assert len(sys.argv)==2 and sys.argv[1] in ("gate","720","1080")
    if gate_status():print("Player active; no graphics client or test profile created.")
    elif sys.argv[1]!="gate":
        assert read(OUT/"container-review.json")["verified"]
        size=int(sys.argv[1]); receipt=OUT/f"shipping-{size}.json"
        if not receipt.exists() or not read(receipt)["passed"]:journey.run(size)
        inspect(size)
