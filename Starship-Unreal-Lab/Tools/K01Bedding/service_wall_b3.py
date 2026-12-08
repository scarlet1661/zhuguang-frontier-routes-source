"""Shape the six affected sheets on the approved R2 living quarters assembly."""
from math import atan, degrees, pi, sin
from pathlib import Path
import json
import sys

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
import service_wall_b as base
from service_wall_b import mesh

OUT = base.OUT.parent / "b3-long-sweep"
A, B = -54.0, 112.0
RISE = 43.6
PARTS = ("part_02376", "part_02377", "part_02373", "part_02374", "part_00199", "part_00198")
STATIONS = tuple(A + (B - A) * i / 28 for i in range(29))


def progress(x, a, b):
    return max(0., min(1., (x - a) / (b - a)))


def ease(t):
    return t * t * t * (10. - 15. * t + 6. * t * t)


def sill(x):
    return 112. + RISE * ease(progress(x, A, B))


def lip_scale(x):
    return 1. - .36 * sin(pi * progress(x, A, B)) ** 2


def rim_termination(x):
    # The third stainless sheet turns back against the green housing over its
    # last 12 cm. Its real folded edge still catches a narrow sweep of light.
    return -2.35 * ease(progress(x, 10.25, 22.25))


def backsplash(id_, left, right):
    panel = mesh.Part(id_)
    xs = sorted({left, right, *(x for x in STATIONS if left < x < right),
                 *(x for x in (10.25, 13.25, 16.25, 19.25, 21.) if left < x < right)})
    def section(x):
        lift = sill(x) - 112.
        inset = rim_termination(x)
        yz = [(-308.52,114.12+lift),(-306.52,114.12+lift),(-305.99,114.42+lift),
              (-305.83,114.88+lift),(-305.83,148.84),(-306.14,149.25),
              (-306.68,149.42),(-308.52,149.42),(-308.52,148.91),
              (-306.40,148.82),(-306.40,115.07+lift),(-308.52,114.69+lift)]
        return [(y + inset, z) for y, z in yz]
    base.sweep(panel, xs, section, base.EDGE)
    def return_edge(x):
        dy, dz = rim_termination(x), sill(x)-112.
        lip = [(-307.88,113.32),(-304.97,113.32),(-304.49,113.59),(-304.43,113.92),
               (-304.79,114.29),(-306.11,114.66),(-307.88,114.69)]
        return [(y + dy, z + dz) for y, z in lip]
    base.sweep(panel, xs, return_edge, "mat_0001")
    if id_ == "part_00198":
        # A hem curls around the free edge. Its lower endpoint meets the new
        # lower return instead of leaving a vertical tongue below the chamfer.
        def side(x):
            low = sill(x) - 112. + 114.53
            dy = rim_termination(x)
            yz = [(-306.28, low),(-305.73, low),(-305.73,148.89),
                  (-306.03,149.17),(-306.28,149.17)]
            return [(y + dy, z) for y, z in yz]
        base.sweep(panel, (right-.55, right), side, base.STAINLESS)
    return panel.object()


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    source = base.OUT / "geometry.json"
    previous = json.loads(source.read_bytes())
    assert mesh.digest(base.OUT / "K01-Living-Service-Wall-B.blend") == previous["blendSha256"]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.preferences.filepaths.save_version = 0
    assembled = base.main_wall(STATIONS, sill, lip_scale)
    for obj in base.splashbacks():
        if obj.name in PARTS:
            bpy.data.objects.remove(obj, do_unlink=True)
        else:
            assembled.append(obj)
    assembled.extend((backsplash("part_00199", -93.69, -35.91),
                      backsplash("part_00198", -35.61, 22.25)))
    scene = OUT / "K01-Living-Service-Wall-B3.blend"
    bpy.ops.wm.save_as_mainfile(filepath=str(scene))
    mesh.OUT = OUT
    assets = mesh.export([obj for obj in assembled if obj.name in PARTS])
    assert set(assets) == set(PARTS)
    sink = mesh.rows["part_00163"]["boundsMax"]
    clock = mesh.rows["part_00156"]["boundsMin"]
    assert sill(sink[0]) > 112. and sill(sink[0]) + 1. > sink[2]
    assert sill(clock[0]) < clock[2] and sill(134.) < clock[2]
    # Front face and all shelf/clock mounting points are inherited from R2.
    maximum_error = max(abs(sill((a+b)/2)-(sill(a)+sill(b))/2) for a,b in zip(STATIONS, STATIONS[1:]))
    report = {"design": "B3 continuous bend", "blendSha256": mesh.digest(scene),
              "assets": assets, "baselineGeometrySha256": mesh.digest(source),
              "base": "../r2-stock-face", "addCollision": False,
              "reusedUnchangedParts": sorted(set(previous["assets"]) - set(assets)),
              "curve": {"startXcm": A, "endXcm": B, "runCm": B-A, "riseCm": RISE,
                        "maximumSlopeDegrees": degrees(atan(1.875*RISE/(B-A))),
                        "endpointSlope": 0., "endpointCurvature": 0.,
                        "profile": "quintic smootherstep", "tessellatedMidpointErrorCm":maximum_error},
              "clearances": {"sinkTopCm":sink[2], "clockBottomCm":clock[2],
                             "railAtClockLeftCm":sill(clock[0]), "railAtClockRightCm":sill(134.),
                             "backsplashLastFrontYcm":-305.83+rim_termination(22.25),
                             "backsplashLastLowerEdgeCm":sill(22.25)+1.32}}
    (OUT/"geometry.json").write_text(json.dumps(report,indent=2), encoding="utf-8")
    print(report["curve"], {k:v["triangles"] for k,v in assets.items()}, flush=True)


if __name__ == "__main__":
    main()
