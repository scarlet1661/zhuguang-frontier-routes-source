"""A single isolated B5 mesh over the accepted ship, two normal views and two walks."""
from pathlib import Path
import math
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from TL26Survey.batch05.scope import ART, BASE, EV, HOST, LAB, OUT, PART, PRIVATE, REVISION, prepare, read, sha, write

INHERITS_ENTRY = REVISION in ("r2", "b6", "b6-r1")
CAMERAS = ("r2-entry-locker",) if INHERITS_ENTRY else ("r2-entry-locker", "r2-entry-tools")
ROUTES = ("R2_pilot","R4_probe_service")
OLD_PHOTOS = EV / "TL26Batch04Scope"
B3 = EV / "TL26Batch03"


def stage_mesh():
    from TL26Survey.batch03.stage import stage
    prepare()
    # G1c and G1d were mounted independently. Their combined manifest has 49 rows.
    if INHERITS_ENTRY:
        reg = read(BASE/"after/native-geometry.json")
    else:
        reg = read(BASE/"head/after/native-geometry.json")
        sill = "SM_TL26_BoardingSillLip"
        reg[sill] = read(BASE/"sill/after/native-geometry.json")[sill]
    assert set(reg) == set(read(BASE/"selection.json")["after"])
    stage(OUT, BASE, HOST, HERE, OUT.name + "Cook", "zzzzzzzz" + OUT.name + "_P", prepare,
          inherited_geometry=reg)


def capture():
    # Reuse the exact 720p observer and original pilot paths. Execute the routes along
    # with the two photographs in one process; 'before' mode skips player movements.
    sys.path.insert(0,str(HERE.parent/"batch02"))
    import client
    ref_dir = BASE/"shipping/after/720" if INHERITS_ENTRY else OLD_PHOTOS/"shipping/before/720"
    ref = read(ref_dir/"capture.json")
    old_plan = read(OLD_PHOTOS/"before/inspection-plan.json")
    old_views = read(ref_dir/"tl26-run.json")
    selected = read(OUT/"selection.json")["after"]
    source = read(B3/"after/inspection-plan.json")
    assert len(selected)==49 and source["boxes"]==old_plan["boxes"]==read(BASE/"after/inspection-plan.json")["boxes"]
    assert len(old_plan["boxes"])==86
    assert source["inspectionLightScale"]==old_plan["inspectionLightScale"]==.065
    plan = dict(old_plan, parts=[dict(id=k, **{fld:v[fld] for fld in ("asset","triangles","slot")}) for k,v in selected.items()],
                routes=[row for row in source["routes"] if row["name"] in ROUTES],
                shots=[row for row in old_plan["shots"] if row["name"] in CAMERAS],
                mechanisms=[], cycle=[], openings=[])
    assert len(plan["shots"])==len(CAMERAS) and len(plan["routes"])==len(ROUTES)
    write(OUT/"after/inspection-plan.json", plan)
    build = next(p for p in (EV/"TL26Batch02").glob("observer-*/build.json") if read(p)["sha256"]==ref["inputs"]["binary"])
    metadata = read(build)
    binary = build.parent/metadata["binary"]
    assert metadata["hostRestored"] and sha(binary)==ref["inputs"]["binary"]
    client.OUT=OUT
    client.capture(binary,"after",720)
    folder=OUT/"shipping/after/720"
    rc=read(folder/"capture.json")
    run=read(folder/"tl26-run.json")
    assert run["photosOnly"] is False and run["submittedBoxCount"]==86 and len(run["meshes"])==49
    assert rc["inputs"]["fixture"]==ref["inputs"]["fixture"] and rc["inputs"]["binary"]==ref["inputs"]["binary"]
    assert run["inspectionLightScale"] == old_views["inspectionLightScale"]
    old_routes = {r["route"]:r for r in read(B3/"shipping/after/720/tl26-run.json")["routes"]}
    walks = {}
    for r in run["routes"]:
        prev=old_routes[r["route"]]
        assert r["walked"] and r["grounded"] and r["reachedWaypoints"]==prev["waypoints"]==r["waypoints"]
        walks[r["route"]]={k:r[k] for k in ("walked","grounded","reachedWaypoints","waypoints","ticks","initialFoot","endFoot")}
        walks[r["route"]]["referenceEndFoot"]=prev["endFoot"]
        walks[r["route"]]["sameFootTrack"]=r["footTrack"]==prev["footTrack"]
        assert max(abs(v-w) for v,w in zip(r["endFoot"],prev["endFoot"],strict=True))<.15
    assert set(walks)==set(ROUTES)
    mesh=next(row for row in run["meshes"] if row["id"]==PART)
    assert mesh["triangles"]==selected[PART]["triangles"] and mesh["material"]=="MI_TL26_Surface"
    old_images={row["file"]:row for row in old_views["images"]}
    pairs={}
    for row in run["images"]:
        f=row["file"]
        previous=old_images[f]
        assert all(row[k]==previous[k] for k in ("file","eye","target","hfov","forward"))
        eye_difference=math.dist(row["measuredEye"], previous["measuredEye"])
        # World-to-local subtraction after the real capsule walk can differ by a floating-point ULP.
        assert eye_difference < 1e-6 and sha(ref_dir/f)==ref["images"][f]["sha256"]
        assert sha(folder/f)==rc["images"][f]["sha256"]
        pairs[f]=dict(before=dict(path=str(ref_dir/f),sha256=ref["images"][f]["sha256"]),
                      after=dict(path=str(folder/f),sha256=rc["images"][f]["sha256"]),pose=row,
                      measuredEyeDifferenceCm=eye_difference)
    write(OUT/"client-review.json",dict(testOnly=True,desktopInstalled=False,originals=pairs,walks=walks,
          capsule={k:run[k] for k in ("pawn","movement","radius","halfHeight","stepHeight")},
          sameCameraBinary=rc["inputs"]["binary"],lightScale=run["inspectionLightScale"],mesh=mesh,
          otherMeshes=48,boxes=86,photoReference=str(ref_dir.relative_to(EV)),safety=rc["safety"]))
    print("B5 entry", {k:v["reachedWaypoints"] for k,v in walks.items()}, list(pairs), flush=True)


if __name__=="__main__":
    if sys.argv[1]=="stage":
        stage_mesh()
    elif sys.argv[1]=="capture":
        capture()
    else:
        raise SystemExit("entry_review.py stage|capture")
