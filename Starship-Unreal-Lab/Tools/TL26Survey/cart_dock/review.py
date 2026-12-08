"""Play the authored cart cycle on independent native meshes in the existing ship observer."""
import os
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from TL26Survey.cart_dock.scope import ART, BASE, CYCLE, HOST, LAB, OUT, prepare, read, sha, write


def stage():
    from TL26Survey.batch03.stage import stage as stage_private
    if not (OUT / "mounted/files.json").exists():
        prepare()
        stage_private(OUT, BASE, HOST, HERE, "TL26CartDockCycleCook", "zzzzzzzzzzTL26CartDockCycle_P",
                      prepare, inherited_geometry=read(BASE / "after/native-geometry.json"))


def playback(view_set):
    source = ART / CYCLE
    # The artist renders independently. Identify exactly the animation we import even
    # if the optional render frames have not yet been sealed with the final manifest.
    inputs = {}
    snapshot = OUT / "playback-inputs"
    snapshot.mkdir(exist_ok=True)
    for name in ("assembly.json","cycle.json","cameras.json"):
        original=source / "data" / name
        inputs[name]=sha(original)
        cached=snapshot / name
        if not cached.exists():shutil.copyfile(original,cached)
        assert sha(cached)==inputs[name]==sha(original),name
    write(snapshot/"selection.json",inputs)
    assembly = read(snapshot/"assembly.json")
    cycle = read(snapshot/"cycle.json")
    camera = read(snapshot/"cameras.json")
    selected = read(OUT / "selection.json")["after"]
    for row in [assembly["scene"], *assembly["movingParts"]]:
        assert selected[row["part"]]["sha256"] == row["sha256"] == sha(ART / row["fbx"])
    assert set(cycle["parts"]) == {r["part"] for r in assembly["movingParts"]}
    assert len(cycle["frames"]) == cycle["frameCount"] == 221 and cycle["fps"] == 30
    assert sha(ART / assembly["collision"]["file"]) == assembly["collision"]["sha256"]
    collision = read(ART / assembly["collision"]["file"])
    boxes = [b for group in ("decks", "bulkheads", "furniture", "hull", "exterior") for b in collision[group]]
    # The photo observer only instantiates fixed geometry. Keep animated collision
    # proposals with their owner instead of leaving invisible boxes at its rest pose.
    assert len(boxes) + len(collision["moving"]) == assembly["collision"]["boxes"] == 286
    door = next(r for r in read(ART / "staging-p0/data/mechanisms.json")["mechanisms"] if r["id"] == "door_machinery")
    # Place the entire assembled ship, collision and cameras on the fixed B2 inspection
    # stage as one rigid rig. Its lamp lies at (980,-259,210) in stage coordinates.
    # The old ship origin placed the cart outside that lamp's attenuation radius.
    output=OUT/view_set
    hook_light=view_set=="hook-light"
    wide=view_set=="doorway"
    offset=(1359,19,185) if hook_light else (1328,39,128)
    def offset_point(point):
        return [a+b for a,b in zip(point,offset,strict=True)]
    for box in boxes:
        for key in ("min","max"):box[key]=offset_point(box[key])
    def flatten(matrix):
        return [v+offset[i] if j==3 else v for i,row in enumerate(matrix[:3]) for j,v in enumerate(row)]
    rest=flatten([[1,0,0,0],[0,1,0,0],[0,0,1,0]])
    def pose(frame):
        transforms = dict.fromkeys(selected,rest)
        transforms.update({p: flatten(m) for p, m in zip(cycle["parts"], cycle["frames"][frame], strict=True)})
        transforms["SM_TL26_DoorMachinery"] = flatten(door["partTransforms"]["SM_TL26_DoorMachinery"]["t1"])
        return transforms
    def shot(frame, view, fov):
        return dict(name=f"{view}-{frame:03d}",eye=offset_point(camera[view+"Eye"]),
                    target=offset_point(camera[view+"Target"]),hfov=fov,transforms=pose(frame))
    shots = [shot(f, "standing", 62) for f in range(0, 221, 2)]
    shots += [shot(f, view, fov) for view,fov in (("hook",34),("pedal",80)) for f in (0,32,86,173,185,220)]
    if wide:
        camera.update(doorwayEye=[-150,-270,162],doorwayTarget=[-330,-272,72])
        shots=[shot(frame,"doorway",76) for frame in (0,86,220)]
    if hook_light:
        shots=[shot(f,"hook",34) for f in (0,32,86,173,185,220)]
    plan = read(BASE / "after/inspection-plan.json")
    if hook_light:plan["inspectionLightScale"]=.0025
    plan["ground"]+=offset[2]
    plan.update(parts=[dict(id=k, **{key: r[key] for key in ("triangles","asset","slot")}) for k,r in selected.items()],
                boxes=boxes, openings=[], routes=[], mechanisms=["cart_dock_full_cycle"],
                cycle=[] if (wide or hook_light) else [dict(transforms=pose(f)) for f in range(cycle["frameCount"])], shots=shots)
    write(output/"after/inspection-plan.json",plan)
    write(output/"lighting.json",dict(translationCm=offset,lightInShipCm=[a-b for a,b in zip((980,-259,210),offset)],
          shipCameraSource=snapshot.joinpath("cameras.json").name,lightScale=plan["inspectionLightScale"]))
    sys.path.insert(0,str(HERE.parent/"batch02"))
    # Both the background runner and the legacy TL26 observer import a module named scope.
    sys.modules.pop("scope",None)
    import client
    ref = read(BASE/"shipping/after/1080/capture.json")["inputs"]["binary"]
    build = next(p for p in (BASE.parent/"TL26Batch02").glob("observer-*/build.json") if read(p)["sha256"]==ref)
    exe=build.parent/read(build)["binary"]
    assert sha(exe)==ref
    client.OUT=output
    client.capture(exe,"after",720,bundle_dir=OUT/"mounted",include_debug_symbols=False)
    folder=output/"shipping/after/720"
    visual=read(folder/"capture.json")["images"]
    camera_names=("doorway",) if wide else ("hook",) if hook_light else ("standing","pedal")
    for camera_name in camera_names:
        views=[m for n,m in visual.items() if n.startswith(camera_name+"-")]
        assert views and min(m["stdLuma"] for m in views)>4,(camera_name,views[0])
    record=read(folder/"tl26-run.json")
    assert record["submittedBoxCount"]==len(boxes) and len(record["images"])==len(shots)
    if wide or hook_light:return
    assert record["mechanismFrames"]==cycle["frameCount"] and record["matrixReadbackMaxError"]<.01


def finish():
    from PIL import Image, ImageDraw, ImageFont
    output=OUT/"machinery-light"
    folder=output/"shipping/after/720"
    visual=read(folder/"capture.json")["images"]
    record=read(folder/"tl26-run.json")
    assert record["mechanismFrames"]==221 and record["matrixReadbackMaxError"]<.01
    assert len([n for n in visual if n.startswith("standing-")])==111
    assert min(v["stdLuma"] for n,v in visual.items() if not n.startswith("hook-"))>4
    hook_folder=OUT/"hook-light/shipping/after/720"
    if any(m["stdLuma"]<=4 for n,m in visual.items() if n.startswith("hook-")):
        repaired=read(hook_folder/"capture.json")["images"]
        assert {n for n in visual if n.startswith("hook-")}==set(repaired) and min(m["stdLuma"] for m in repaired.values())>4
    with subprocess.Popen(["ffmpeg","-y","-v","error","-f","image2pipe","-framerate","15","-vcodec","png","-i","pipe:0",
                    "-c:v","libx264","-crf","17","-pix_fmt","yuv420p","-movflags","+faststart",str(output/"cart-cycle.mp4")],
                   stdin=subprocess.PIPE,creationflags=subprocess.CREATE_NO_WINDOW) as encoder:
        for frame in range(0,221,2):
            path=folder/f"standing-{frame:03d}.png"
            assert sha(path)==visual[path.name]["sha256"]
            encoder.stdin.write(path.read_bytes())
        encoder.stdin.close()
        if encoder.wait()!=0:raise RuntimeError("Unable to encode the cart cycle")
    board=Image.new("RGB",(1440,312),"#1c252a")
    draw=ImageDraw.Draw(board)
    font=ImageFont.truetype("C:/Windows/Fonts/msyh.ttc",20)
    for i,(n,caption) in enumerate((("032","踩住脚踏推入"),("086","到位松脚，钩鼻落到杆后"),("173","退出前重新抬钩"))):
        draw.text((480*i+10,6),caption,font=font,fill="white")
        with Image.open(hook_folder/("hook-"+n+".png")) as frame:
            board.paste(frame.convert("RGB").resize((480,270),Image.Resampling.LANCZOS),(480*i,40))
    board.save(output/"hook-sequence.jpg",quality=94)
    write(output/"review.json",dict(inputs=read(OUT/"playback-inputs/selection.json"),
          geometry=read(OUT/"native-hook-and-keeper.json"),matrixReadbackMaxError=record["matrixReadbackMaxError"],
          ordinaryShipping=True,operatorRig=False,roomLighting="isolated inspection lights",
          fixedBoxes=record["submittedBoxCount"],movingBoxPhysicsTested=False,
          sources={k:sha(OUT/k/"shipping/after/720/capture.json") for k in ("machinery-light","doorway","hook-light")}))


if __name__ == "__main__":
    if sys.argv[1]=="finish":
        finish()
        sys.exit(0)
    sys.path.insert(0,str(HERE.parents[1]/"K01Bedding"))
    from galley_upper_client import use_host_shell
    from service_wall_b3_client import background_scope
    from Workflow.resource_budget import acceptance_session
    if shutil.which("pwsh.exe"):
        os.environ.setdefault("WF_AUDIT_POWERSHELL",shutil.which("pwsh.exe"))
    use_host_shell()
    with background_scope(OUT,task="TL26 cart docking and release"), acceptance_session():
        if sys.argv[1]=="stage":stage()
        elif sys.argv[1]=="capture":playback("machinery-light")
        elif sys.argv[1]=="overview":playback("doorway")
        elif sys.argv[1]=="hook":playback("hook-light")
