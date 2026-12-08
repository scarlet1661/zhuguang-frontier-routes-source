"""Photograph both sides with the same camera observer and aligned inspection floor."""
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"batch02"))
import client
sys.path.insert(0,str(HERE.parents[1]))
from TL26Survey.batch04.scope import B3,OLD_SCOPE,OUT,read,sha


if __name__=="__main__":
    client.OUT=OUT
    record=read(OLD_SCOPE/"shipping/before/720/capture.json")
    old=OLD_SCOPE/"shipping/before/720/r2-ramp-foot.png"
    assert record["images"][old.name]["sha256"]==sha(old)
    builds=B3.parent/"TL26Batch02"
    meta=next(p for p in builds.glob("observer-*/build.json") if read(p)["sha256"]==record["inputs"]["binary"])
    assert sha(meta.parent/read(meta)["binary"])==record["inputs"]["binary"]
    exe=client.observer(align_ground=True)
    receipt=next(read(p) for p in OUT.glob("observer-*/build.json") if read(p)["sha256"]==sha(exe))
    previous=read(meta)["sourceHashes"]
    assert previous.keys()==receipt["sourceHashes"].keys()
    assert [k for k,h in previous.items() if h!=receipt["sourceHashes"][k]]==[client.base.CPP]
    old_source=(B3.parent/"TL26Batch02/observer-source"/Path(client.base.CPP).name).read_bytes()
    new_source=(OUT/"observer-source"/Path(client.base.CPP).name).read_bytes()
    assert old_source.count(b"FVector(0,0,Ground-16)")==1
    assert old_source.replace(b"FVector(0,0,Ground-16)",b"FVector(0,0,Ground-15)")==new_source
    for variant in ("before","after"):
        for height in (720,1080):
            client.capture(exe,variant,height)
