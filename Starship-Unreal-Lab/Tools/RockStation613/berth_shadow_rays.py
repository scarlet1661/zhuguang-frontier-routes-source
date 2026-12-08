"""Bracket possible hull pixel depths using the captured hull box. Report first rock hits in site metres."""
import json
import re
import sys
from pathlib import Path

import numpy as np

from shoulder_transit import evidence, lab, scene
from whole_rock_berth_shadow import REGIONS


def xyz(value):
    return np.array([float(part.split("=")[1]) for part in value.split()])


def unit(v):
    return v / np.linalg.norm(v)


def sun_direction():
    source = lab / "Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private"
    stellar = (source / "WayfarerStellar.cpp").read_text(encoding="utf-8-sig")
    reference = (source / "WayfarerWorldReference.cpp").read_text(encoding="utf-8-sig")
    belt = next(line for line in stellar.splitlines() if 'Add(TEXT("belt_mine")' in line)
    star = next(line for line in reference.splitlines() if "WFWorldReference::StarCenter(" in line)
    vectors = lambda line: [np.fromstring(s, sep=",") for s in re.findall(r"FVector3d\(([-\d.,e+ ]+)\)", line)]
    pos, up = vectors(belt)
    up = unit(up)
    seed = np.array([0., 0., 1.]) if abs(up[2]) < .9 else np.array([1., 0., 0.])
    back = unit(seed - up * seed.dot(up))
    right = unit(np.cross(up, back))
    return np.array([-back, right, up]) @ unit(vectors(star)[-1] - pos)


def first_hits(tris, direction, starts):
    a, b, c = tris.transpose(1, 0, 2)
    e, f = b-a, c-a
    h = np.cross(direction, f)
    det = (e*h).sum(axis=1)
    valid = np.abs(det)>1.e-9
    inv = np.divide(1., det, out=np.zeros_like(det), where=valid)
    hits = []
    for origin in starts:
        delta = origin-a
        u = (delta*h).sum(axis=1)*inv
        q = np.cross(delta, e)
        v = (q*direction).sum(axis=1)*inv
        t = (q*f).sum(axis=1)*inv
        t = np.where(valid & (u>=0) & (v>=0) & (u+v<=1) & (t>0), t, np.inf)
        face = int(np.argmin(t))
        hit = None
        if np.isfinite(t[face]):
            ordered = np.flatnonzero(np.isfinite(t))
            ordered = ordered[np.argsort(t[ordered])]
            ordered = ordered[np.r_[True, np.diff(t[ordered]) > 1.e-6]]
            hit = dict(face=face, siteM=(origin+direction*t[face]).round(3).tolist(),
                       crossings=[dict(face=int(i), rangeM=round(t[i],3)) for i in ordered])
        hits.append(hit)
    return hits


def run(sha):
    read = lambda p: json.loads(p.read_bytes())
    base = evidence / "DriftCut719/whole-motherrock"
    private = base / "private-import" / sha
    m = read(base/"single-component/shipping720/phase-108.json")["presentationMetrics"]
    cam = next(s for s in m["samples"] if s["file"]=="berth-wide.png")
    assert np.allclose(xyz(cam["body"]),0) and cam["siteRoot"].startswith("0.000000,0.000000,0.000000|0.000000,0.000000,-0.000000|")
    eye = xyz(cam["siteCameraCm"])/100
    basis = scene.ue_basis(*xyz(cam["rotation"]))
    lo, hi = [xyz(m[k])/100 for k in ("hullMin","hullMax")]
    focal = 640/np.tan(np.radians(cam["fov"]/2))
    sun = sun_direction()
    sources = {"installed":read(evidence/"Bench706/north-wall710-review.json")["basis"]["foundation574/rock00"],
               "candidate":read(private/"source.json")}
    meshes = {k: scene.loadfbx(row.get("file") or row["source"], row["sha256"]) for k,row in sources.items()}
    report = dict(toSunSite=sun.tolist(),meshSHAs={k:v["sha256"] for k,v in sources.items()},
                  scope="Double-sided, rock only. 3x3 pixels per ROI, five depths per hull-box chord; sampled, not measured hull surface depths.",regions={})
    for name, (x0,y0,x1,y1) in REGIONS.items():
        if name=="tank_control":
            continue
        starts=[]
        for y in np.linspace(y0+.5,y1-.5,3):
            for x in np.linspace(x0+.5,x1-.5,3):
                d = np.array([1,(x-640)/focal,(360-y)/focal]) @ basis
                ta,tb=(lo-eye)/d,(hi-eye)/d
                near,far=np.minimum(ta,tb).max(),np.maximum(ta,tb).min()
                if not 0<near<=far:
                    raise ValueError(f"Pixel outside measured hull box: {(x,y)}")
                starts.extend(eye+d*t for t in np.linspace(near,far,5))
        info={"originsM":np.round(starts,3).tolist()}
        for k,mesh in meshes.items():
            hits=first_hits(mesh,sun,starts)
            info[k]=hits
            print(name, k, sum(p is not None for p in hits), "/",len(hits),
                  "middle", hits[len(hits)//2])
        report["regions"][name]=info
    out=private/"review/shadow-review/rock-only-rays.json"
    out.write_text(json.dumps(report,indent=2),encoding="utf-8")


if __name__=="__main__":
    run(sys.argv[1])
