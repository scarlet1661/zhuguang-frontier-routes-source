"""Review the private K-01 reading lamp on the latest furnished Shipping cabin."""
import argparse
import struct

from galley_upper_client import use_host_shell
from service_wall_client import LAB, SEED, STUDY, exterior, game, stage_meshes
from service_wall_b3_client import background_scope, packet
import upper_locker_camera as camera

OUT = STUDY / "berth-reading-lamp-c"
BASE = STUDY / "galley-upper-locker-a/mounted"
SOURCE = STUDY / "bedside-wall-b/observer-source" / camera.SOURCE.name
NAMES = ["aisle.png", "pillow-lamp.png"]
CAMERAS = [
    ("X=0.000 Y=15.000 Z=160.000", "X=210.000 Y=-234.000 Z=98.000"),
    ("X=142.000 Y=-232.000 Z=105.000", "X=150.000 Y=-284.000 Z=183.000"),
]


def section(source):
    a = source.index('    if(FParse::Param(FCommandLine::Get(),TEXT("WayfarerDistribution725")))')
    b = source.index("\n    }", source.index("if(++Step==2)", a)) + len("\n    }")
    return a, b


def prepare(side=False):
    assert game.digest(SOURCE) == game.read(SOURCE.parent.parent/"observer/build.json")["sourceHashes"][camera.observe.OWNER]
    source = SOURCE.read_text("utf-8")
    a, b = section(source)
    code = source[a:b]
    for old, new in (
        ("FVector(122,-125,151)", "FVector(142,-232,105)"),
        ("FVector(220,-296,129)", "FVector(150,-284,183)"),
        ("Step==0?76.:65.", "76."),
        ('TEXT("backrest-near.png")', 'TEXT("pillow-lamp.png")'),
        ('TEXT("part_00152"),TEXT("part_00153"),TEXT("part_00154"),TEXT("part_00155")',
         'TEXT("part_00158"),TEXT("part_00159"),TEXT("part_01314")'),
        ('TEXT("part_00153")', 'TEXT("part_00159")'),
        ('PolygonCounts->Values.Num()==4', 'PolygonCounts->Values.Num()==3'),
        ('four visible mounted bunk wall parts', 'three visible mounted reading lamp parts'),
        ('"fabric",Fabric', '"lensMaterial",Fabric'),
        ('Name=Step==0?TEXT("aisle.png")',
         'FVector LampLight=FVector::ZeroVector;for(TActorIterator<AActor> It(R.GetWorld());It;++It)if(It->ActorHasTag(TEXT("light_part_01315"))){LampLight=Ship.InverseTransformPosition(It->GetActorLocation());break;}\n            Name=Step==0?TEXT("aisle.png")'),
        ('{"partTriangles",PolygonCounts}', '{"partTriangles",PolygonCounts},{"lightLocal",LampLight.ToString()}'),
    ):
        assert code.count(old) == 1,old
        code = code.replace(old,new)
    output=OUT
    if side:
        output=OUT/"convex-body/side-camera-r2"
        for old,new in (
            ("Step==0?FVector(0,15,160):FVector(142,-232,105)", "FVector(79,-267,184)"),
            ("Step==0?FVector(210,-234,98):FVector(150,-284,183)", "FVector(158,-303,153)"),
            ("const double Fov=76.", "const double Fov=64."),
            ('Step==0?TEXT("aisle.png"):TEXT("pillow-lamp.png")', 'TEXT("along-wall.png")'),
            ('Name=TEXT("along-wall.png");', 'FVector RenderEye; FRotator RenderRotation; PC->GetPlayerViewPoint(RenderEye,RenderRotation);Name=TEXT("along-wall.png");'),
            ('{"lightLocal",LampLight.ToString()}', '{"lightLocal",LampLight.ToString()},{"renderEye",Ship.InverseTransformPosition(RenderEye).ToString()},{"renderRotation",RenderRotation.ToString()}'),
            ("if(++Step==2)", "if(++Step==1)"),
        ):
            assert code.count(old)==1,old
            code=code.replace(old,new)
    root = LAB/"Plugins/WayfarerRuntime/Source"
    pins = game.read(camera.RELEASE/"acceptance-plan.json")["options"].get("baseline_sources", {})
    owner = camera.observe.OWNER
    native = LAB/pins[owner] if owner in pins else root/owner
    assert game.digest(native) == game.read(camera.RELEASE/"static.json")["sourceHashes"][owner]
    base = native.read_text("utf-8")
    a, b = section(base)
    path = output/"observer-source"/SOURCE.name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes((base[:a]+code+base[b:]).encode("utf-8"))
    return path


def photo(variant,height=720):
    convex = variant in ("convex","convex-side")
    unique=variant in ("opal-unique","opal-unique-side")
    opal=variant in ("opal","opal-side") or unique
    reference=variant in ("reference","reference-side") or opal
    side=variant in ("convex-side","reference-side","opal-side","opal-unique-side")
    candidate=OUT/("reference-fit" if reference else "convex-body") if reference or convex else OUT
    scope=OUT/"convex-body/side-camera-r2" if side else OUT
    binary=camera.observer(prepared=prepare(side),output=scope)
    anchor=game.read(scope/"observer/build.json")
    overlay = BASE
    light_folder=candidate/("light-calibrated" if variant=="after-calibrated" else "light")
    if variant!="before":
        meshes=packet(BASE,candidate/"bundle",candidate/"mounted-meshes")
        if variant=="after-calibrated" or convex or reference:
            meshes=packet(meshes,OUT/"wall-seat/bundle",candidate/"mounted-meshes-with-wall")
        merged=candidate/("mounted-calibrated" if variant=="after-calibrated" else "mounted")
        overlay=packet(meshes,light_folder/"bundle",merged)
        if unique:
            import round_lamp_opal_mount
            overlay=round_lamp_opal_mount.mount(candidate,BASE,OUT/"wall-seat/bundle")
        elif opal:
            calibration=candidate/"opal-calibrated"
            overlay=packet(overlay,calibration/"bundle",calibration/"mounted")
    folder = OUT/"shipping"/variant/str(height)
    if convex or reference:
        folder=(candidate/"opal-calibrated" if opal else candidate)/("shipping-unique" if unique else "shipping")/("side-framed" if side else "after")/str(height)
    names,cameras,fov=NAMES,CAMERAS,76
    if side:
        names,cameras,fov=["along-wall.png"],[("X=79.000 Y=-267.000 Z=184.000","X=158.000 Y=-303.000 Z=153.000")],64
    expected = None
    if variant!="before":
        expected = {k:v["triangles"] for k,v in game.read(candidate/"geometry.json")["assets"].items()}
    light = (142,-257,174) if variant=="before" else game.read(light_folder/"placement.json")["locationUEcm"]
    def check(metrics):
        assert metrics["passed"] and metrics["normalEntry"] and metrics["normalSessionUnchanged"]
        for name, pair, row in zip(names, cameras, metrics["samples"], strict=True):
            assert row["file"]==name and row["fov"]==fov
            assert (row["cameraLocal"],row["targetLocal"])==pair
            assert row["lensMaterial"]==("MI_K01_Lamp_Opal" if reference else "MI_mat_0022"),row
            lamp_point = [float(field.split("=")[1]) for field in row["lightLocal"].split()]
            assert max(abs(a-b) for a,b in zip(lamp_point,light,strict=True)) < .02,(row,light)
            if expected:
                assert row["partTriangles"]==expected,(row["partTriangles"], expected)
    pins = {"observer":anchor["sha256"],"overlay":game.digest(overlay/"files.json"),"seed":game.digest(SEED)}
    if not (folder/"captures.json").is_file():
        exterior.observe_stop_request()
        game.capture("Distribution725",binary=binary,folder=folder,bundle_dir=overlay,height=height,
                     seed=SEED,base_version=786,fixed_step=True,expected_images=names,distribution_check=check)
        game.write(folder/"lamp-inputs.json",pins)
    assert game.read(folder/"lamp-inputs.json")==pins
    receipt=game.read(folder/"captures.json")
    check(game.read(folder/"phase-110.json")["presentationMetrics"])
    assert receipt["testOnly"] and receipt["clientSha256"]==anchor["sha256"]
    assert all(game.digest(folder/n)==receipt["images"][n] for n in names)
    for name in names:
        with (folder/name).open("rb") as stream:
            header=stream.read(24)
        assert header[:8]==b"\x89PNG\r\n\x1a\n" and struct.unpack(">II",header[16:24])==(height*16//9,height)
    safety=game.read(folder/"client-safety.json")
    assert safety["exitCode"]==safety["windows"]==safety["endpoints"]==0
    return folder


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action",choices=("before","stage","after","review","finish","calibrate","side-build","convex","reference-stage","reference","reference1080","opal","opal-unique"))
    action=parser.parse_args().action
    use_host_shell()
    with background_scope(OUT, task="K01 round shield reading lamp"):
        if action=="side-build":
            print(camera.observer(prepared=prepare(True),output=OUT/"convex-body/side-camera-r2"),flush=True)
            return
        if action=="reference1080":
            print(photo("reference",height=1080),flush=True)
            return
        if action in ("opal","opal-unique"):
            import round_lamp_opal
            candidate=OUT/"reference-fit"
            round_lamp_opal.stage(candidate)
            results={}
            for variant,h in ((action,720),(action+"-side",720),(action,1080)):
                folder=photo(variant,height=h)
                result=game.read(folder/"captures.json")
                previous=candidate/"shipping"/folder.parent.name/str(h)
                own=game.read(previous/"captures.json")
                assert result["clientSha256"]==own["clientSha256"]
                assert all(result["images"][n]!=own["images"][n] for n in result["images"])
                results[variant+str(h)]={"images":result["images"],"client":result["clientSha256"]}
            subdir="shipping-unique" if action=="opal-unique" else "shipping"
            game.write(candidate/"opal-calibrated"/subdir/"paired.json",dict(captures=results,
                       reusedFullLuminaire=game.digest(candidate/"mounted/files.json"),desktopInstalled=False))
            return
        reference=action in ("reference","reference-stage")
        candidate=OUT/"reference-fit" if reference else OUT/"convex-body" if action=="convex" else OUT
        if reference:
            import round_lamp_surfaces
            round_lamp_surfaces.stage(candidate)
            if action=="reference-stage":
                return
        if action=="convex":
            stage_meshes(candidate,"K01BerthConvexBodyCook","z"*34+"K01BerthConvexBody_797_P")
        if action in ("stage","finish"):
            stage_meshes(OUT,"K01BerthRoundLampCook","z"*31+"K01BerthLampC_797_P")
        if action=="calibrate":
            stage_meshes(OUT/"wall-seat","K01BerthRoundSeatCook","z"*33+"K01BerthLampSeat_797_P")
        if action in ("review","finish","calibrate","convex","reference"):
            native=game.read(candidate/"native-reopen.json")
            assert native==game.read(candidate/"native-import.json")
            photos={}
            selected={"calibrate":"after-calibrated","convex":"convex","reference":"reference"}.get(action,"after")
            for variant in ("before",selected):
                folder=photo(variant)
                photos[variant]=game.read(folder/"captures.json")
            latest=photos[selected]
            for q,r in zip(photos["before"]["samples"],latest["samples"],strict=True):
                assert all(q[k]==r[k] for k in ("file","cameraLocal","targetLocal","fov"))
                assert (q["lensMaterial"]!=r["lensMaterial"])==reference
                assert q["partTriangles"]!=r["partTriangles"] and q["lightLocal"]!=r["lightLocal"]
            assert photos["before"]["clientSha256"]==latest["clientSha256"]
            assert all(photos["before"]["images"][n]!=latest["images"][n] for n in NAMES)
            name="paired-calibrated.json" if action=="calibrate" else "paired.json"
            if action in ("convex","reference"):
                photos["side"]=game.read(photo(selected+"-side")/"captures.json")
            if reference:
                photos["reference1080"]=game.read(photo("reference",height=1080)/"captures.json")
            game.write(candidate/"shipping"/name,{
                "height":720,"additionalHeights":[1080] if reference else [],"cameras":NAMES,"client":latest["clientSha256"],
                "images":{k:v["images"] for k,v in photos.items()},"sample":{k:v["samples"] for k,v in photos.items()},
                "desktopInstalled":False,"nativeReopened":True,"collision":{k:v["collision"] for k,v in native.items()},
                "rollback":"Use the original galley-upper-locker-a/mounted manifest without this study's mesh and light overlays."
            })
        elif action in ("before","after"):
            print(photo(action),flush=True)

if __name__=="__main__":
    main()
