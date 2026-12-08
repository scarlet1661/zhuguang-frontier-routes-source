"""Run one ordinary berth comparison on an independent hub profile."""
from pathlib import Path
import sys

lab = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(lab / "Tools"))
from OreBin611.check_frames import STATES
from Session370 import capture as runner

if __name__ == "__main__":
    height = int(sys.argv[1])
    assert height in (720, 1080)
    evidence = lab/"Automation/Evidence/OreBin611"
    runner.OUT = evidence/"terminal"
    runner.OUT.mkdir(exist_ok=True)
    runner.SHOTS = {108:list(STATES)}
    runner.native_identity = lambda: lab/"Automation/Evidence/Relay435/native/20261110-190919-990478/online-at-hub.json"
    normal = evidence/"normal"
    result = runner.capture(height, normal=normal)
    if result.get("passed"):
        runner.write(normal/f"client{height}.json",
                     dict(result, resolution=[height*16//9,height], output=str(runner.OUT/f"shipping/{height}"), normalEntry=True))
    print({k:result.get(k) for k in ("passed","sha256","deferred")})
    sys.exit(0 if result.get("passed") else 1)
