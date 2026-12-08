"""Stage and photograph only G1b's upper ramp over the selected G1+G1a assembly."""
import copy
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from TL26Survey.batch04.scope import ART, LAB, UP, LOW, OUT as PRIOR, read, write, sha

OUT = PRIOR.parent / "TL26Batch04RampG1b"
HOST = LAB / "Automation/Work/TL26Batch04RampG1bHost"
PACK = "candidate-b4-g1b-ramp-reveal-clearance"
PRIVATE = "/Game/Wayfarer/InspectionTL26Batch04RampG1b/Meshes/"
EXPECTED = "a168e20f390001893e311a805e42d618b353b1d2e92fe1faf29dbf93c97bc0d6"
HULL = "SM_TL26_Hull_Crew"
OLDUP = "99c8e992f44d7816133ff3426835954b221a83f5b593d6eb3eb9dff59a8f3542"
NEWUP = "964cf22080d28bbc21344bee5d107fe944bc498f123a7995f7485c41e24331ca"
OLDLOW = "53ef3b92ab678ab52ecfba9a24a26f9cd0a9dc5c179414729a5fb030d4b0b733"

def prepare():
    old = read(PRIOR / "selection.json")
    before = old["after"]
    assert before[UP]["sha256"] == OLDUP and before[LOW]["sha256"] == OLDLOW
    assert sha(ART / before[LOW]["file"]) == OLDLOW
    folder = ART / PACK
    manifest = folder/"SHA256SUMS.txt"
    handoff = ART/"handoff-b4-g1b-ramp-reveal-clearance.json"
    a = read(handoff)
    assert sha(manifest) == a["deliver"]["sha256sums"] == EXPECTED
    entries = {}
    for row in manifest.read_text("utf-8-sig").splitlines():
        if not row.strip(): continue
        h,f = row.split(None,1)
        p=Path(f.lstrip("*"))
        assert not p.is_absolute() and ".." not in p.parts and p not in entries
        assert sha(folder/p)==h,p
        entries[p]=h
    assert set(entries)=={p.relative_to(folder) for p in folder.rglob("*") if p.is_file() and p!=manifest}
    assert len(entries)+1==a["deliver"]["files"] and not any(a["flags"].values())
    f=Path("fbx")/(UP+".fbx")
    assert entries[f]==NEWUP and list((folder/"fbx").glob("*.fbx"))==[folder/f]
    after=copy.deepcopy(before)
    after[UP]=dict(before[UP],pack=PACK,file=(Path(PACK)/f).as_posix(),sha256=NEWUP,asset=PRIVATE+UP)
    assert after[UP]["triangles"]==840 and set(k for k in after if after[k]!=before[k])=={UP}
    selection=dict(before=before,after=after,imports=[after[UP]],baselineSelectionSHA256=sha(PRIOR/"selection.json"),collisionSHA256=old["collisionSHA256"])
    write(OUT/"selection.json",selection)
    write(OUT/"package-receipt.json",dict(manifest=EXPECTED,verifiedEntries=len(entries),upper=NEWUP,lower=OLDLOW,handoffSHA256=sha(handoff)))
    iface=read(PRIOR/"after/mechanisms.json")
    mech=next(m for m in iface["mechanisms"] if m["id"]=="boarding_ramp")
    assert mech["extendCm"]==107.5
    write(OUT/"after/mechanisms.json",iface)

def plans():
    root=read(PRIOR/"after/inspection-plan.json")
    sel=read(OUT/"selection.json")
    assert len(root["boxes"])==86
    defs=read(ART/PACK/"source/u1_shots.json")["shots"]
    # Keep complete installed interior and hull in all views, including foreground liners.
    wide=[dict(name="closed-inside",eye=[799,-268,115],target=[790,-445,105],hfov=76),
          dict(name="closed-outside",eye=[840,-726,104],target=[790,-448,106],hfov=62)]
    for state in ("before","after"):
        plan=copy.deepcopy(root)
        plan["parts"]=[dict(id=k,**{f:r[f] for f in ("asset","triangles","slot")}) for k,r in sel[state].items()]
        plan["shots"]=[]
        for cam in wide+defs:
            # R1–R4 are unchanged. These shots precede any opening.
            r={k:cam[k] for k in ("name","eye","target","hfov")}
            r["transforms"]={}
            plan["shots"].append(r)
        plan.update(routes=[],openings=[])
        if state=="before":
            plan.update(mechanisms=[],cycle=[])
        write(OUT/state/"inspection-plan.json",plan)

if __name__=="__main__":
    if sys.argv[1]=="stage":
        from TL26Survey.batch03.stage import stage
        stage(OUT,PRIOR,HOST,HERE/"reveal","TL26Batch04RampG1bCook","zzzzzzTL26Batch04RampG1b_P",prepare)
        plans()
    elif sys.argv[1]=="prepare":
        prepare()
        plans()
