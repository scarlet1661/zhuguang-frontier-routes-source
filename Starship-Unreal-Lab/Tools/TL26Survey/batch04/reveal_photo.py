"""Reuse the verified B4 Shipping observer; capture both sides fully assembled."""
import sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"batch02"))
import client
from reveal_revision import OUT, PRIOR, UP, read, sha, write

def run():
    assert (OUT/"mounted/files.json").is_file()
    prior=read(PRIOR/"shipping/after/720/capture.json")
    build=next(f for f in PRIOR.glob("observer-*/build.json") if read(f)["sha256"]==prior["inputs"]["binary"])
    exe=build.parent/read(build)["binary"]
    assert sha(exe)==prior["inputs"]["binary"]
    client.OUT=OUT
    pairs={}
    for state in ("before","after"):
        for height in (720,1080):
            client.capture(exe,state,height)
            folder=OUT/"shipping"/state/str(height)
            r=read(folder/"capture.json"); native=read(folder/"tl26-run.json")
            assert native["submittedBoxCount"]==86 and len(native["meshes"])==47
            if state=="after" and height==720:
                assert native["mechanismFrames"]==len(read(OUT/"after/inspection-plan.json")["cycle"])
                assert native["matrixReadbackMaxError"]<.01
            for cam in native["images"]:
                f=cam["file"]
                row=dict(path=str(folder/f),sha256=r["images"][f]["sha256"],eye=cam["measuredEye"],
                         target=cam["target"],fov=cam["hfov"],light=native["inspectionLightScale"],client=sha(exe))
                pairs.setdefault(f"{height}/{f}",{})[state]=row
    for key,p in pairs.items():
        a,b=p["before"],p["after"]
        assert all(a[k]==b[k] for k in ("eye","target","fov","light","client")),key
    write(OUT/"originals.json",pairs)

if __name__=="__main__": run()
