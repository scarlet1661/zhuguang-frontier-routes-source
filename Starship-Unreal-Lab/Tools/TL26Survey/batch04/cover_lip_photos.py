"""Repeat the G1b camera sequence on the combined ship. Reuse all G1b before originals."""
import os

from cover_lips import BASE, OUT, read, sha, write
from reveal_photo import PRIOR as FIRST_RAMP, client


def run():
    selection = read(OUT/"selection.json")["after"]
    original = read(BASE/"after/inspection-plan.json")
    lips = {k for k in selection if k.endswith(("BoardingSillLip","BoardingHeadLip"))}
    assert len(lips)==2 and len(original["boxes"])==86
    mechanism = next(m for m in read(BASE/"after/mechanisms.json")["mechanisms"] if m["id"]=="boarding_ramp")
    assert mechanism["extendCm"]==107.5 and not lips.intersection(mechanism["movingParts"])
    parts = original["parts"] + [dict(id=name, **{f:selection[name][f] for f in ("asset","triangles","slot")}) for name in sorted(lips)]
    expected_exe = read(BASE/"shipping/after/720/capture.json")["inputs"]["binary"]
    build = next(p for p in FIRST_RAMP.glob("observer-*/build.json") if read(p)["sha256"] == expected_exe)
    exe = build.parent/read(build)["binary"]
    assert sha(exe)==expected_exe
    photos = {}
    for standing, heights in ((False,(720,1080)),(True,(1080,))):
        root = OUT/"standing" if standing else OUT
        old_root = BASE/"standing" if standing else BASE
        plan = read(old_root/"after/inspection-plan.json")
        plan["parts"] = parts
        assert plan["inspectionLightScale"]==.065 and plan["boxes"]==original["boxes"]
        write(root/"after/inspection-plan.json",plan)
        if standing:
            mounted = read(OUT/"mounted/files.json")
            (root/"mounted").mkdir(exist_ok=True)
            for n,h in mounted.items():
                dest = root/"mounted"/n
                if not dest.exists():
                    os.link(OUT/"mounted"/n,dest)
                assert sha(dest)==h
            write(root/"mounted/files.json",mounted)
        client.OUT = root
        for height in heights:
            client.capture(exe,"after",height)
            folder = root/"shipping/after"/str(height)
            old_folder = old_root/"shipping/after"/str(height)
            rc, ref = (read(d/"capture.json") for d in (folder,old_folder))
            run, base_run = (read(d/"tl26-run.json") for d in (folder,old_folder))
            assert rc["inputs"]["binary"]==ref["inputs"]["binary"]==expected_exe
            assert rc["inputs"]["fixture"]==ref["inputs"]["fixture"]
            assert run["submittedBoxCount"]==base_run["submittedBoxCount"]==86 and len(run["meshes"])==49
            assert not any(m["id"] in lips and (m["triangles"]!=6 or m["material"]!="MI_TL26_Surface") for m in run["meshes"])
            assert run["inspectionLightScale"]==base_run["inspectionLightScale"]
            if not standing and height==720:
                assert run["mechanismFrames"]==base_run["mechanismFrames"] and run["matrixReadbackMaxError"]<.01
            for c,old_c in zip(run["images"],base_run["images"],strict=True):
                assert c==old_c, (height,c["file"])
                filename=c["file"]
                old_sh=ref["images"][filename]["sha256"]
                assert sha(old_folder/filename)==old_sh
                photos[f"{height}/{filename}"]=dict(
                    before=dict(path=str(old_folder/filename),sha256=old_sh),
                    after=dict(path=str(folder/filename),sha256=rc["images"][filename]["sha256"]),
                    eye=c["measuredEye"],target=c["target"],hfov=c["hfov"],
                    lightScale=run["inspectionLightScale"],client=expected_exe)
            write(OUT/"originals.json",photos)

if __name__=="__main__":
    run()
