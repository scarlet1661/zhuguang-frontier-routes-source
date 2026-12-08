"""Observe exterior, vestibule and undercarriage at matched fixed viewpoints in Shipping."""
import os
import sys
from pathlib import Path

from trial import BASE, FRONT, LAB, OUT, game, observe_stop_request, read, reserve, sha, shipping, write
from RockStation613.beacon_distance671 import build

HERE=Path(__file__).resolve().parent
OBSERVER=OUT/"photo-client"
SEED="Surface514/terminal/shipping/720/crew-seed.json"
VIEWS=("aft","boarding","vestibule","nose","main-gear")


def compile_camera(context=OBSERVER, observer_file=HERE/"observer.inl"):
    expected=read(BASE/"normal/static.json")["sourceHashes"].copy()
    source=LAB/"Plugins/WayfarerRuntime/Source"
    reference=read(LAB/"Automation/Evidence/RobotDispatch729/normal/acceptance-plan.json")["options"]["baseline_sources"]
    pins={}
    for k,h in expected.items():
        if sha(source/k)!=h:
            original=LAB/reference[k]
            assert sha(original)==h,k
            pins[k]=original
    key="WayfarerRuntime/Private/WayfarerSurface514Audit.inl"
    pins[key]=observer_file
    expected[key]=sha(pins[key])
    proof=context/"build.json"
    if not proof.exists():
        with reserve("build"):
            build(context,748,isolated_sources=pins)
    data=read(proof)
    assert data["hostRestored"] and data["sourceHashes"]==expected
    assert sha(context/data["binary"])==data["sha256"]
    return data


def capture_details(closed=False,edges=False):
    context=OBSERVER
    source=HERE/"observer.inl"
    views=VIEWS
    if edges:
        assert closed
        context=OUT/"edge-photo-client"
        context.mkdir(exist_ok=True)
        text=source.read_text("utf-8")
        start=text.index("    const FDoorView Views[]=")
        end=text.index("    static int32 Step",start)
        views=("upper-edge","right-gear")
        revised=text[:start]+"""    const FDoorView Views[]={
        {TEXT("upper-edge"),{44,750,226},{160,412,166},52},
        {TEXT("right-gear"),{-1245,510,-202},{-1280,338,-71},64}
    };
"""+text[end:]
        source=context/"observer.inl"
        if not source.exists():source.write_bytes(revised.encode("utf-8"))
        assert source.read_text("utf-8")==revised
    camera=compile_camera(context,source)
    shipping.OUT=OUT
    section="edges" if edges else ("closed" if closed else "details")
    seed=SEED
    if closed:
        # The normal vessel controller opens both leaves while docked. Release the
        # mooring in a separate snapshot at the identical local berth coordinates.
        # Normal game code chooses the closed pose; the observer only positions the camera.
        state=read(LAB/"Automation/Evidence"/SEED)
        assert state["flight"]==dict(dock="haven",pos=[0,0,0],yaw=0,pitch=0,scene_context="haven")
        state["flight"]["dock"]=""
        path=OUT/"gate-closed-seed.json"
        if not path.exists():write(path,state)
        assert read(path)==state
        seed=path.relative_to(LAB/"Automation/Evidence").as_posix()
    shipping.CAMERAS[section]=("Surface514",seed,views)
    for candidate in (False,True):
        tag="After" if candidate else "Before"
        client="Edge" if edges else "Camera"
        root=LAB/("Builds/Wayfarer-DoorCoat750-"+client+tag)/"Windows"
        static=read(BASE/"normal/static.json")
        src=Path(static["root"])
        files={n:(src/n,h) for n,h in static["hashes"].items()}
        binary=game.exe.as_posix()
        files[binary]=(context/camera["binary"],camera["sha256"])
        static["hashes"][binary]=camera["sha256"]
        for bundle in [FRONT/"finish/bundle"]+([OUT/"bundle"] if candidate else []):
            for name,h in read(bundle/"files.json").items():
                n="WayfarerCandidate/Content/Paks/"+name
                assert n not in files and Path(name).name==name
                files[n]=(bundle/name,h)
        for n,(source,h) in files.items():
            dest=root/n
            assert dest.resolve().is_relative_to(root.resolve()) and not dest.is_symlink()
            assert not {"saved","playerdata","userdata","verification"}.intersection(k.lower() for k in Path(n).parts)
            assert sha(source)==h
            if not dest.exists():
                dest.parent.mkdir(parents=True,exist_ok=True)
                os.link(source,dest)
            assert sha(dest)==h
        assert {p.name for p in (root/"WayfarerCandidate/Content/Paks").glob("*.utoc")}=={
            Path(n).name for n in files if n.endswith(".utoc") and "/Paks/" in n}
        for height in (720,1080):
            shipping.capture(root,static,candidate,section,height)
            folder=OUT/"shipping"/tag.lower()/str(height)/section
            check=read(folder/"phase-108.json")["presentationMetrics"]
            assert check["cameraOnly"] and check["coatedMeshes"]==(9 if candidate else 0)
            assert len(check["materials"])==9


if __name__=="__main__":
    observe_stop_request()
    if sys.argv[1]=="build":compile_camera()
    elif sys.argv[1]=="capture":capture_details()
    elif sys.argv[1]=="closed":capture_details(True)
    elif sys.argv[1]=="edges":capture_details(True,True)
    else:raise ValueError(sys.argv[1])
