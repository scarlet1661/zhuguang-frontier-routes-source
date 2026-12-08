"""Use the unmodified B2 ordinary Shipping observer and its original exposure."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"batch02"))
import client
from scope import OUT as B2,read,sha

def run():
    client.OUT=B2.parent/"TL26Batch03"
    metadata=next(B2.glob("observer-*/build.json"))
    spec=read(metadata);exe=metadata.parent/spec["binary"]
    assert sha(exe)==spec["sha256"]
    for variant in ("after","before"):
        for height in (720,1080):
            client.capture(exe,variant,height)

if __name__=="__main__":run()
