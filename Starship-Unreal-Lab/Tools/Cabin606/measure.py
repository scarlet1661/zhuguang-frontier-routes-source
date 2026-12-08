"""Measure the existing face-2 seam at three MAIN604 ray samples, in screen space."""
from pathlib import Path
import json
import numpy as np
from PIL import Image

from probe import E, L, NAMES, check, read, ref, write


def sample(path, points):
    with Image.open(path) as image:
        assert image.size == (1280, 720)
        rgb = np.asarray(image.convert("RGB"), dtype=float)
    luma = rgb @ [.2126, .7152, .0722]
    return [round(float(np.median(luma[y-3:y+4, x-3:x+4])), 2) for x,y in points]


def main():
    output = E / "720"
    receipt = read(output / "phase-108.json")
    check(receipt)
    safety = read(output / "client-safety.json")
    assert safety["exitCode"] == safety["windows"] == safety["endpoints"] == 0
    points = [(400,220), (440,290), (600,250)]
    survey = read(L / "Automation/Evidence/Cabin604/source-survey.json")
    for point in points:
        owner = next(row["nearest"][0] for row in survey["pixels"] if row["pixel"] == list(point))
        assert (owner["id"], owner["face"]) == ("part_02243", 2)
    baseline_sample = survey["camera"]["originalSample"]
    observed = receipt["presentationMetrics"]["samples"]
    for row in observed:
        assert row["camera"] == baseline_sample["camera"]
        def rotation(value):
            return {axis:float(angle) for axis,angle in (part.split("=") for part in value.split())}
        assert rotation(row["rotation"]) == rotation(baseline_sample["rotation"])
        assert row["fov"] == baseline_sample["fov"]
        assert all(row["exposure"][k] == v for k,v in baseline_sample["exposure"].items())

    paths = [Path(survey["sourceImage"]), *(output / (name+".png") for name in NAMES)]
    rows = {}
    for name, path in zip(["release603", *NAMES], paths):
        values = sample(path, points)
        rows[name] = dict(image=ref(path), luma=values,
                          contrastFirstMinusSecond=round(values[0]-values[1],2),
                          contrastFirstMinusThird=round(values[0]-values[2],2))
    write(E / "wall-samples.json", dict(points=points, owner="part_02243, source triangle 2",
          units="7x7 pixel median of display-referred RGB luma in 0..255, not irradiance",
          lightGroupsChanged=[r["disabledShadowLights"] for r in observed], rows=rows))
    print(json.dumps({k:v["luma"] for k,v in rows.items()}))


if __name__ == "__main__":
    main()
