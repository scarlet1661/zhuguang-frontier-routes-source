"""Match player eyes and record which B2 original can supply each before frame."""
import copy
import json
import sys
from pathlib import Path
import numpy as np
from scope import ART,LAB,OUT,B2,G1,G3,G2,data,read,write
from poses import HEAD,FOLLOW,STATES,MECHANISMS,IDENTITY,packed,state,moving_frames
sys.path.insert(0,str(LAB/"Tools/TL26Survey"))
import plan as rig

def old_poses(raw):
    def value(key,v):
        if key=="probe" or isinstance(v,(float,int)):return v
        return rig.MECH[key]["midAt"] if v=="tMid" else int(v.removeprefix("t"))
    return rig.merged({k:value(k,v) for k,v in raw.items()})

def signature(s,allowed):
    norm=lambda v:np.array(v,float).round(5).tolist()
    transforms={k:norm(v) for k,v in s["transforms"].items() if k in allowed and not np.allclose(v,packed(IDENTITY),rtol=0,atol=1e-6)}
    return json.dumps([norm(s["eye"]),norm(s["target"]),round(float(s["hfov"]),5),transforms],sort_keys=True)

def make():
    selection=read(OUT/"selection.json"); base=read(B2/"after/inspection-plan.json")
    candidates={}; names={};refs={}
    def add(name,eye,aim,fov,trans,placement,group,view,shown):
        trans=dict(trans)
        for k in FOLLOW:
            if HEAD in trans:trans[k]=trans[HEAD]
        if placement in STATES:
            trans.update({k:packed(v) for k,v in state(placement).items()})
        s=dict(name=name,eye=eye,target=aim,hfov=fov,transforms=trans)
        key=signature(s,selection["after"])
        n=names.setdefault(key,name)
        if n not in candidates:candidates[n]=s
        refs.setdefault(n,[]).append(dict(name=name,group=group,sourceView=view,placement=placement,authorShows=shown))
    required={"B2_01_service_reach_mat","B2_02_port_inside_mat","B2_04_prep_work_mat","B2_06_archive_turn_mat","B2_06_archive_near_mat"}
    for s in base["shots"]:
        if s["name"] not in required:continue
        for placer in (("rest","glovebox_tray_drawn") if s["name"]=="B2_04_prep_work_mat" else ("rest",)):
            n=s["name"]+("-tray" if placer!="rest" else "")
            add(n,s["eye"],s["target"],s["hfov"],s["transforms"],placer,"B2",s["name"],"whole ship")
    for g in (G1,G3,G2):
        for r in data(g,"render-report")["renders"]:
            if r["tag"]!="cand":continue
            n=Path(r["file"]).stem.removesuffix("_cand")
            pose=old_poses(r["state"])
            if r["placement"]=="given in the shots file":
                table=read(next((ART/g/"source").glob("*shots.json")))["shots"]
                raw=next(s for s in table if n=="B3_"+s["name"]+"_"+s["kind"])
                for name,m in raw["xf"].items():
                    if name in selection["after"]:pose[name]=packed(m)
            add(n,r["eyeUECm"],r["targetUECm"],r["hfov"],pose,r["placement"],g,r["file"],r["shown"])
    assert required<={s["name"] for s in candidates.values()}
    report={}
    for variant in ("before","after"):
        p=copy.deepcopy(base)
        p["parts"]=[dict(id=k,**{f:r[f] for f in ("asset","slot","triangles")}) for k,r in selection[variant].items()]
        p["shots"]=[]
        known={}
        if variant=="before":
            for s in base["shots"]:
                known[signature(s,selection[variant])]=dict(source="B2",file=s["name"]+".png")
        else:
            props=data(G2,"collision-proposal")
            p["boxes"]=[dict(b,group=g) for g in ("decks","hull","bulkheads","furniture","exterior") for b in props[g]]
            previous={b["name"]:b for b in base["boxes"]}
            current={b["name"]:b for b in p["boxes"]}
            assert len(p["boxes"])==86 and not props["moving"] and current.keys()-previous.keys()=={"prep_core_cradle"}
            assert all(current[k]==v for k,v in previous.items())
            new=set(selection["after"])-set(selection["before"])
            old=set().union(*(set(x["transforms"]) for x in base["cycle"]))
            p["cycle"]=moving_frames(sorted(old|new),base["cycle"])
            p["mechanisms"]=["probe","port_inner_door",*[k for k in MECHANISMS if k!="thin_section"]]
        for name,s in candidates.items():
            key=signature(s,selection[variant])
            if key not in known:
                known[key]=dict(source=variant,file=name+".png")
                p["shots"].append(dict(s,transforms={k:v for k,v in s["transforms"].items() if k in selection[variant]}))
            report.setdefault(name,dict(uses=refs[name],eye=s["eye"],target=s["target"],horizontalFOV=s["hfov"]))[variant]=known[key]
        write(OUT/variant/"inspection-plan.json",p)
        print(variant,len(p["shots"]),"additional ordinary shipping frames per resolution",flush=True)
    write(OUT/"camera-index.json",dict(views=report,note="All eyes show the fully assembled ship and both resolutions use the same B2 inspection lights. Author isolated or exploded eye points show the corresponding physical assembly."))

if __name__=="__main__":make()
