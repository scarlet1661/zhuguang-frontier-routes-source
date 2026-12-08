"""Reuse the selected 954 camera and capture only the changed mount."""
from pathlib import Path
import json
import subprocess
import sys

lab=Path(__file__).resolve().parents[2]
ev=lab/"Automation/Evidence"
out=ev/"K01Mast955"
baseline=ev/"K01Access954/rail-and-feet/after/capture_summary.json"
q=json.loads(baseline.read_bytes())
dest=Path(json.loads((out/"selected-assets.json").read_bytes())["directory"])
observer=lab.parent/"交付包/Antigravity-逐光美术/红隼登船梯换机位免重编/access953_review.py"
for height,poses in [(1080,"1:stair.png"),(720,"0.89:raising.png+0:stowed.png+1:deployed.png")]:
    folder=out/"shipping"/dest.name/str(height)
    if not (folder/"capture_summary.json").exists():
        subprocess.run([sys.executable,"-X","utf8",str(observer),"capture","--mount",str(dest/"mounted"),
            "--eye",*map(str,q["localEye"]),"--aim",*map(str,q["localAim"]),"--fov",str(q["fov"]),
            "--height",str(height),"--poses",poses,"--out",str(folder)],cwd=lab,check=True)
    actual=json.loads((folder/"capture_summary.json").read_bytes())
    for k in ("localEye","localAim","fov","binarySha256","seedSha256"):
        assert actual[k]==q[k],k
    assert actual["height"]==height and Path(actual["mountDir"])==dest/"mounted"
