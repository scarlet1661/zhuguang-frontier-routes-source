"""Bound clearance from the installed galley door to the selected under-counter rack."""
import json
import math
import sys
from pathlib import Path

import bpy
from mathutils import Matrix

TOOLS = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(TOOLS), str(TOOLS / "GalleyCounterDoors")]
from GalleyCounterDoors import inset_a as door


def check():
    case = TOOLS.parent / "Automation/Evidence/K01BeddingStudy/galley-berth-pocket-c/board-rack-b"
    source = case / "model/geometry.json"
    geom = json.loads(source.read_bytes())
    rack_right = max(part["boundsShipCm"][1][0] for name, part in geom["components"].items() if name.startswith("B-"))
    installed = door.OUT / "narrow-reveal/K01-Galley-Inset-A-Narrow.blend"
    bpy.ops.wm.open_mainfile(filepath=str(installed))
    body = bpy.data.objects["part_00162"]

    def front_y(z):
        return door.trace(body, (-138., -150., z), (0, -1, 0))[1]

    # Undo the very slight slope of the installed cabinet. This pitch preserves X.
    pitch = math.atan((front_y(80.) - front_y(28.)) / 52.)
    fit = (Matrix.Translation((0, -front_y(55.), 55.)) @ Matrix.Rotation(pitch, 4, "X") @
           Matrix.Translation((0, door.JAMB, -55.)))
    inv = fit.inverted()
    leaf, handle, left_x, _ = door.LEAVES[0]
    axis_x, axis_y = left_x + door.PIN_INSET, -(door.LAND - door.PIN_DEPTH)
    limits = {}
    for name in (leaf, handle, "part_00202", "part_01420", "part_01421"):
        spans = []
        for vertex in bpy.data.objects[name].data.vertices:
            pos = inv @ vertex.co
            dx, dy = pos.x - axis_x, pos.y - axis_y
            # x(theta) = axis_x + dx*cos(theta) + dy*sin(theta), 0 <= theta <= pi/2.
            least = -math.hypot(dx, dy) if dx < 0 and dy < 0 else min(dx, dy)
            spans.append(axis_x + least)
        limits[name] = min(spans)
    gap = min(limits.values()) - rack_right
    assert gap > 0, (limits, rack_right)
    result = {"units":"ship cm","rangeDegrees":[0,90],"rackRightX":rack_right,"partMinimumX":limits,
              "lateralClearanceLowerBound":gap,"includes":"door, handle, latch stop, both hinge assemblies; moving the entire hinges is conservative",
              "method":"continuous model-space bound; closed furniture has no player-operated animation in this check"}
    (case / "door-fit.json").write_text(json.dumps(result,indent=2)+"\n",encoding="utf-8")
    print("Rack to door lateral lower bound: %.2f cm" % gap, flush=True)


if __name__ == "__main__":
    check()
