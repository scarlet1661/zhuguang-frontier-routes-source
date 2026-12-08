"""Locate the installed conveyor end in the archived player views at native pixel centres."""
import hashlib
import json
import sys

import numpy as np
from PIL import Image, ImageDraw

from transfer659_sight import evidence, lab, read, site

sys.path.insert(0, str(lab / "Tools/Foundation574"))
from check_views import ue_basis, xyz


def nearest(triangles, eye, directions):
    a, b, c = np.moveaxis(triangles, 1, 0)
    ab, ac = b - a, c - a
    delta = eye - a
    q = np.cross(delta, ab)
    pv = np.cross(directions[:, None], ac)
    det = (pv * ab).sum(-1)
    valid = abs(det) > 1e-9
    den = np.where(valid, det, 1)
    u = (pv * delta).sum(-1) / den
    v = (q * directions[:, None]).sum(-1) / den
    t = (ac * q).sum(-1) / den
    return np.where(valid & (u >= 0) & (v >= 0) & (u + v <= 1) & (t > 0), t, np.inf).min(1)


def main():
    scene, _, _ = site()
    conveyor = scene["001"]
    cap = conveyor[((conveyor[:, :, 1] < 83) & (conveyor[:, :, 2] > 30)).all(1)]
    corners = np.unique(cap.reshape(-1, 3), axis=0)
    assert len(corners) == 8
    source = evidence / "BerthContact641/terminal/shipping/720"
    dest = evidence / "Transfer659"
    result = {"scope": "Installed 001 terminal cap versus 000 triangles only. Pixel centres, two-sided. No HUD subtraction.",
              "terminalSiteM": corners.tolist(), "views": {}}
    for shot in read(source / "phase-108.json")["presentationMetrics"]["samples"]:
        name = shot["file"]
        if name not in ("approach-near.png", "berth-wide.png"):
            continue
        path = source / name
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        assert digest == read(source / "originals.json")[name]
        photo = Image.open(path).convert("RGB")
        w, h = photo.size
        eye = xyz(shot["siteCameraCm"]) / 100
        basis = ue_basis(xyz(shot["rotation"])) @ ue_basis(xyz(shot["siteRoot"].split("|")[1])).T
        focal = w * .5 / np.tan(np.deg2rad(shot["fov"] * .5))
        camera = (corners - eye) @ basis.T
        assert np.all(camera[:, 0] > 0)
        pixels = [w / 2, h / 2] + focal * camera[:, 1:] * [1, -1] / camera[:, :1]
        left, top = np.floor(pixels.min(0)).astype(int)
        right, bottom = np.ceil(pixels.max(0)).astype(int)
        yy, xx = np.mgrid[top:bottom, left:right]
        rays = np.stack((np.ones(xx.size), (xx.ravel()+.5-w/2)/focal, (h/2-yy.ravel()-.5)/focal), axis=1) @ basis
        target = nearest(cap, eye, rays)
        hit = np.isfinite(target)
        front = nearest(scene["000"], eye, rays[hit])
        covered = front < target[hit] - .001
        lower, upper = pixels.min(0).round(1), pixels.max(0).round(1)
        result["views"][name] = {"sourceSHA256": digest, "capBoundsPx": [lower.tolist(), upper.tolist()],
                                 "capPixels": int(hit.sum()), "gantryInFront": int(covered.sum())}
        box = (int(left)-2, int(top)-2, int(right)+2, int(bottom)+2)
        draw = ImageDraw.Draw(photo)
        draw.rectangle(box, outline="#41e9f4", width=2)
        label = (int(right)+65, int(bottom)+38)
        draw.line([(box[2],box[3]), label], fill="#41e9f4", width=2)
        draw.text(label, "  001 END", fill="white", stroke_width=2, stroke_fill="black")
        if name == "berth-wide.png":
            # A separate visible object, below the upper transfer. Pin it against the site mesh.
            x, y = 345, 195
            ray = np.array([[1, (x+.5-w/2)/focal, (h/2-y-.5)/focal]]) @ basis
            distance, owner = min((float(nearest(mesh, eye, ray)[0]), key)
                                  for key, mesh in scene.items() if len(mesh))
            assert owner == "000"
            result["views"][name]["lowerChuteSample"] = dict(pixel=[x,y], owner=owner,
                siteM=(eye + distance * ray[0]).round(2).tolist())
            draw.ellipse((x-3,y-3,x+3,y+3), outline="#ffb83f", width=2)
            draw.line([(x+3,y+3),(x+35,y+40)], fill="#ffb83f", width=2)
            draw.text((x+35,y+40), "  000 CHUTE", fill="white", stroke_width=2, stroke_fill="black")
        photo.save(dest / ("outfeed662-" + name))
    assert len(result["views"]) == 2
    (dest / "outfeed662.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(result["views"])


if __name__ == "__main__":
    main()
