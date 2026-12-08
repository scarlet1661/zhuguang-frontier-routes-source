"""Check the proposed damage decal against the first actual surface on the K-01 ray."""
import json
from pathlib import Path

import bpy
from mathutils import Vector


root = Path.cwd()
package = root.parent / "Starship-Interior/artifacts/gameplay-art/ART-COMBAT-06-drive-repair-v1/staging-p0"
proposal = json.loads((package / "data/pod.json").read_text(encoding="utf8"))
shot = json.loads((package / "data/sim.json").read_text(encoding="utf8"))["summary"]["A"]


def flip_y(coords):
    return Vector((coords[0], -coords[1], coords[2]))


ship = bpy.data.objects["K01_current_import"]
direction = flip_y(shot["dirShip"]).normalized()
start = flip_y(shot["contactShip"]) * 100 - direction * 1000
found, point, normal, face = ship.ray_cast(start, direction, distance=3000)
assert found and (point - flip_y(proposal["hit"]["pointUe"])).length < 0.01
assert normal.dot(flip_y(proposal["hit"]["normalUe"])) > 0.99999
offset = flip_y(proposal["breachCentreUe"]) - point
assert (offset - normal * 0.9).length < 0.01
assert all(any("breach" in layer for layer in frame["drawn"]) for frame in proposal["renders"].values())
out = root / "Automation/Evidence/RobotBench325/art/mesh-hit.json"
out.write_text(json.dumps(dict(face=face, pointUeCm=list(flip_y(point)), normalUe=list(flip_y(normal)),
                               outwardDecalOffsetCm=offset.dot(normal)), indent=2), encoding="utf8")
print("MAIN325 K-01 native author mesh hit:", face, tuple(flip_y(point)))
