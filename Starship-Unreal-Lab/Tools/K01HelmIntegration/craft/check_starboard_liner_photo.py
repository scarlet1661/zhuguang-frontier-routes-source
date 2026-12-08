"""Check the original cream liner, outside the new service cover, in the cooked client."""
from argparse import ArgumentParser
import hashlib
import json
from pathlib import Path

import numpy as np
from PIL import Image


EV = Path(__file__).resolve().parents[3] / "Automation/Evidence/K01HelmIntegration"
VIEW = "starboard-screen-pillar"
# Visible parts of the same retained plane, either end of the access opening.
POINTS = [(1168,468), (1201,457), (1247,455), (1282,457), (1604,691), (1688,718)]


def observe(folder):
    f = folder / (VIEW + ".png")
    receipt = json.loads((folder / "installation.json").read_bytes())
    if hashlib.sha256(f.read_bytes()).hexdigest() != receipt["views"][f.name]:
        raise ValueError("Capture does not match its client receipt")
    phase = json.loads((folder / "phase-108.json").read_bytes())
    if not (phase["passed"] and phase["actualPackagedClient"]):
        raise ValueError("Ordinary client frame required")
    camera = next(s for s in phase["presentationMetrics"]["samples"] if s["view"] == VIEW)
    im = np.asarray(Image.open(f).convert("RGB"), dtype=float)
    if im.shape != (1080,1920,3):
        raise ValueError("The original camera and 1080p raster are required")
    samples = [np.median(im[y-3:y+4,x-3:x+4],axis=(0,1)).tolist() for x,y in POINTS]
    return [camera[k] for k in ("eye","rotation","fov")], samples


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("final", type=Path)
    parser.add_argument("--out", type=Path)
    opt = parser.parse_args()
    reference, old = observe(EV / "craft-r19/shipping/haven/1080")
    shot, new = observe(opt.final)
    if reference != shot:
        raise ValueError("Different camera")
    error = np.max(np.abs(np.subtract(old,new)),axis=1)
    passed = bool(np.all(error < 18))
    data = dict(view=VIEW, before="R19", pointsXY=POINTS, rgbBefore=old, rgbAfter=new,
                maxChannelDelta=error.tolist(), passed=passed)
    if opt.out:
        opt.out.parent.mkdir(parents=True,exist_ok=True)
        opt.out.write_text(json.dumps(data,indent=2),encoding="utf8")
    print(json.dumps(data))
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
