"""Photograph the pillow-end joint on the furnished wall under its installed reading light."""
import sys

from service_wall_client import STUDY, SEED, game
from service_wall_b3_client import background_scope
from galley_upper_client import use_host_shell
import berth_reading_b_camera as camera
import berth_reading_joints_client as joint

BASE = STUDY/"berth-reading-zone-b-joints"
OUT = STUDY/"berth-reading-zone-b-pillow-joint"
VIEWS = {
    "pillow-joint.png": ((57,-171,113), (122,-293,84), 55),
    "pillow-oblique.png": ((167,-170,138), (126,-293,88), 55),
}


def closeups(after):
    folder=OUT/("shipping" if after else "before")/"near/1080"
    binary=camera.observer(VIEWS, OUT/"close-camera")
    state=OUT if after else BASE
    overlay=state/"mounted"
    prior=game.read(BASE/"shipping/detail-framed/1080/captures.json")["samples"][0]
    triangle_counts=dict(prior["partTriangles"])
    if after:
        for tag, row in game.read(OUT/"geometry.json")["assets"].items():
            triangle_counts[tag]=row["triangles"]
    def check(metrics):
        assert metrics["passed"] and metrics["normalEntry"] and metrics["normalSessionUnchanged"]
        for row, (name,(eye,aim,fov)) in zip(metrics["samples"],VIEWS.items(),strict=True):
            xyz=lambda s: tuple(float(t.split("=")[1]) for t in s.split())
            assert row["file"]==name and xyz(row["cameraLocal"])==eye and xyz(row["targetLocal"])==aim and row["fov"]==fov
            assert all(abs(a-b)<.02 for a,b in zip(xyz(row["renderEye"]),eye))
            assert row["partTriangles"]==triangle_counts and row["fabric"]==prior["fabric"],row
    pins=dict(client=game.digest(binary), overlay=game.digest(overlay/"files.json"), seed=game.digest(SEED))
    if not (folder/"captures.json").is_file():
        game.capture("Distribution725",binary=binary,folder=folder,bundle_dir=overlay,height=1080,seed=SEED,
                     base_version=786,fixed_step=True,expected_images=list(VIEWS),distribution_check=check)
        game.write(folder/"inputs.json",pins)
    safe=game.read(folder/"client-safety.json")
    assert safe["exitCode"]==safe["endpoints"]==safe["windows"]==0
    assert game.read(folder/"inputs.json")==pins
    phase=game.read(folder/"phase-110.json")
    check(phase["presentationMetrics"])
    assert phase["actualPackagedClient"] and not phase["personalSaveAccessed"]
    shot=game.read(folder/"captures.json")
    assert shot["clientSha256"]==pins["client"]
    for name,sha in shot["images"].items():
        assert game.digest(folder/name)==sha
    return folder


def after():
    joint.OUT=OUT
    joint.stage("K01BerthPillowJoint_807_P")
    joint.mount(BASE/"mounted")
    joint.aisle.OUT=OUT
    captures={}
    for h in (720,1080):
        captures[str(h)]=joint.aisle.photo(h,False,BASE/"shipping")
        print("aisle",h,flush=True)
    previous=OUT/"before/near/1080"
    final=closeups(True)
    for folder in (previous,final):
        assert game.read(folder/"captures.json")["clientSha256"]==game.read(previous/"captures.json")["clientSha256"]
    captures["near"]=dict(before=str(previous),after=str(final),images=game.read(final/"captures.json")["images"])
    game.write(OUT/"paired.json",dict(captures=captures,desktopInstalled=False,rollback=str(BASE/"mounted")))
    review()


def review():
    from berth_postcard_review import read_view
    import berth_reading_b_review as sheets
    from PIL import ImageChops
    sheets.REVIEW=OUT/"review"
    sheets.REVIEW.mkdir(exist_ok=True)
    records={}
    for key,name,old,new,title in (
        ("aisle","aisle.png",BASE/"shipping/1080",OUT/"shipping/1080","通道看床头"),
        ("near","pillow-joint.png",OUT/"before/near/1080",OUT/"shipping/near/1080","床头左前方"),
        ("oblique","pillow-oblique.png",OUT/"before/near/1080",OUT/"shipping/near/1080","沿枕边斜看"),
    ):
        a,baseline=read_view(old,name,1080)
        b,revision=read_view(new,name,1080)
        assert baseline["camera"]==revision["camera"] and baseline["client"]==revision["client"]
        delta=ImageChops.difference(a,b)
        histogram=delta.convert("L").histogram()
        records[key]=dict(before=baseline,after=revision,pixelsOver8=sum(histogram[9:]))
        sheets.board(key+".jpg",[("上版 · "+title,a),("本次 · 同机位实拍",b)],(768,432))
    game.write(sheets.REVIEW/"matched.json",records)


if __name__=="__main__":
    use_host_shell()
    with background_scope(OUT,task="K01 pillow-side junction isolated Shipping comparison"):
        if sys.argv[1:] == ["before"]:
            print(closeups(False),flush=True)
        elif sys.argv[1:] == ["after"]:
            after()
        else:
            raise SystemExit("before | after")
