"""Build the ordinary-client plan, retaining each distinct author eye, optical angle and mechanism pose."""
import copy
import json
import sys
from pathlib import Path
from scope import LAB, OUT, P0, STOCK, GROUPS, data, read, write
sys.path.insert(0,str(LAB/"Tools/TL26Survey"))
import plan as rig

def poses(raw):
    result={}
    for key,value in raw.items():
        if key=="probe": result[key]=value
        elif isinstance(value,(int,float)):result[key]=value
        elif value in ("t0","t1"): result[key]=int(value[1])
        elif value=="tMid": result[key]=rig.MECH[key]["midAt"]
        else:raise ValueError((key,value))
    return rig.merged(result)

def camera_table(base):
    shots=[]; index={}; provenance={}
    def add(name,eye,aim,fov,trans,group,kind,label,shown):
        key=json.dumps([eye,aim,round(fov,6),trans],sort_keys=True)
        if key not in index:
            index[key]=name
            shots.append(dict(name=name,eye=eye,target=aim,hfov=fov,transforms=trans))
            provenance[name]=[]
        provenance[index[key]].append(dict(group=group,view=name,kind=kind,label=label,authorShows=shown))
    for s in base["shots"]:
        add(s["name"],s["eye"],s["target"],76,s["transforms"],"P0","player",s["name"],"whole ship")
    for g in GROUPS:
        entries=data(g,"render-report")["renders"]
        for r in entries:
            if r["tag"]!="cand":continue
            player=r["shown"]=="whole ship"
            fname=Path(r["file"]).stem.removesuffix("_cand")
            add(fname,r["eyeUECm"],r["targetUECm"],r["hfov"],poses(r["state"]),g,
                "player" if player else "assembly-eye",r.get("title",r.get("note",fname)),r["shown"])
        for r in entries:
            if r["tag"]=="base":
                paired=next(t for t in entries if t["file"]==r["file"].replace("_base.","_cand."))
                assert all(r[k]==paired[k] for k in ("eyeUECm","targetUECm","hfov","state"))
    return shots,provenance

def make():
    sel=read(OUT/"selection.json")
    base=read(P0/"lighting-0.065/plan.json")
    shots,refs=camera_table(base)
    write(OUT/"camera-index.json",dict(views=refs,total=len(shots),sceneNotes="All captures use the assembled ship and the accepted P0 lights. Author isolated-piece view directions are also photographed in the assembled scene."))
    for variant in ("before","after"):
        p=copy.deepcopy(base);p["shots"]=shots
        for row in p["parts"]:
            selrow=sel[variant][row["id"]]
            row.update(asset=selrow["asset"],triangles=selrow["triangles"],slot=selrow["slot"])
        if variant=="after":
            collision=data(GROUPS[-1],"collision-proposal")
            p["boxes"]=[dict(box,group=group) for group in ("decks","hull","bulkheads","furniture","exterior") for box in collision[group]]
            assert len(p["boxes"])==85 and not collision["moving"]
            for hole in p["openings"]:
                # Sweep the unchanged P0 centre line and an adjacent solid sill in the delivered boxes.
                hole["probeOnly"]=True
                hole["control"]=[[x,y,hole["z"][0]-3] for x,y,z in hole["trace"]]
            for key in ("bulkhead_prep","prep_forward_wall"):
                assert sum(b["name"].startswith(key) for b in p["boxes"])>=4
        write(OUT/variant/"inspection-plan.json",p)
    print(len(shots),"unique eyes / states;",sum(any(v["kind"]=="player" for v in rows) for rows in refs.values()),"player / whole ship",flush=True)
if __name__=="__main__":make()

