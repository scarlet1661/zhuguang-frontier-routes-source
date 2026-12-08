"""Capture the representative view first; 1080p also protects forward and exterior views."""
import sys
from pathlib import Path

lab = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(lab / "Tools"))
from Cabin608.check_frames import states
from Session370 import capture as runner

height = int(sys.argv[1])
evidence = lab / "Automation/Evidence/Cabin608"
runner.OUT = evidence / "terminal"
runner.SHOTS = {108: states(height)}
runner.native_identity = lambda: lab / "Automation/Evidence/Relay435/native/20261110-190919-990478/online-at-hub.json"
normal = evidence / "normal-r1"
result = runner.capture(height, normal=normal)
if result.get("passed"):
    folder = runner.OUT / f"shipping/{height}"
    runner.write(normal / f"client{height}.json",
                 dict(result, resolution=[height*16//9, height], output=str(folder), normalEntry=True))
print({k: result.get(k) for k in ("passed", "pid", "sha256", "deferred")})
sys.exit(0 if result.get("passed") else 1)
