"""How bright the alcove ceiling and its fittings read in the client photos of the baseline, at the photos' own exposure.

python alcove_visibility.py <package dir> <flange67 client photo folder (.../haven/1080)>

Writes visibility.json. Luminance is Rec.709 from the 8-bit sRGB pixels (0 to 255), not linear light.
The boxes are pixel rectangles in the 1920 x 1080 client frames; each names the finish that fills it.
"""
import hashlib
import json
from pathlib import Path
import sys

sys.dont_write_bytecode = True
import numpy as np
from PIL import Image

BOXES = {
    "entry-context.png": {
        "alcove ceiling beside the nozzle (mat_0231)": [520, 600, 760, 670],
        "alcove ceiling beside the detector (mat_0231)": [1160, 600, 1400, 670],
        "centre service cover plate (mat_0232, Mould1038)": [830, 600, 1090, 640],
        "old suppression nozzle (mat_0032 Seal1038 and mat_0233 charcoal rail)": [435, 580, 480, 620],
        "old smoke detector, whole (mat_0234 enamel body, mat_0081 stainless rim)": [1420, 575, 1505, 630],
        "main ceiling above the lamp (mat_0231)": [600, 60, 1300, 330],
        "entry lamp face": [300, 500, 1600, 560],
    },
    "entry-opposite.png": {
        "old smoke detector, inside its rim (mat_0234 enamel)": [60, 680, 300, 860],
        "alcove ceiling next to the detector (mat_0231)": [380, 600, 700, 1000],
    },
}


def main():
    package, photos = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve()
    out = dict(source=photos.parent.parent.name, unit="Rec.709 luminance of 8-bit sRGB pixels, 0 to 255", frames={})
    for name, boxes in BOXES.items():
        path = photos / name
        im = np.asarray(Image.open(path).convert("RGB")).astype(np.float64)
        rows = {}
        for label, (x0, y0, x1, y1) in boxes.items():
            p = im[y0:y1, x0:x1]
            lum = 0.2126 * p[..., 0] + 0.7152 * p[..., 1] + 0.0722 * p[..., 2]
            rows[label] = dict(box=[x0, y0, x1, y1], mean=round(float(lum.mean()), 1), p5=round(float(np.percentile(lum, 5)), 1), p95=round(float(np.percentile(lum, 95)), 1),
                               meanRGB=[round(float(v), 1) for v in p.reshape(-1, 3).mean(0)])
        out["frames"][name] = dict(sha256=hashlib.sha256(path.read_bytes()).hexdigest(), regions=rows)
    ctx = out["frames"]["entry-context.png"]["regions"]
    out["reading"] = dict(
        ceiling=ctx["alcove ceiling beside the detector (mat_0231)"]["mean"], lightMoulding=ctx["centre service cover plate (mat_0232, Mould1038)"]["mean"],
        oldNozzle=ctx["old suppression nozzle (mat_0032 Seal1038 and mat_0233 charcoal rail)"]["mean"],
        note="on the same ceiling plane, in the same frame and exposure, the light moulding of the centre cover reads about four times the ceiling, while the old nozzle's dark seal finish reads below it; "
             "the old detector shows only where its stainless rim catches the lamp. The candidate therefore puts mat_0232 on the hatch doors and the detector's cap and fins, and mat_0081 on the nozzle, guard and rose, "
             "and adds no emissive part. This is an inference from finishes already in the frame, not a capture of the candidate.")
    (package / "visibility.json").write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n", encoding="utf8")
    print("VISIBILITY", out["reading"]["ceiling"], out["reading"]["lightMoulding"], out["reading"]["oldNozzle"])


if __name__ == "__main__":
    main()