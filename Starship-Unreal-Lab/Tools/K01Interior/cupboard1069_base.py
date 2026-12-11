"""Measure what supports each lowest bowl, and whether its locator contacts the ceramic."""
import hashlib
import json
import sys
from pathlib import Path
import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).parent))
from fixture1064_probe import world, bvh

scene = Path(bpy.data.filepath)
meta = json.loads((scene.parent / 'changes.json').read_bytes())
with scene.open('rb') as f:
    digest = hashlib.file_digest(f, 'sha256').hexdigest()
assert digest == meta['modelSHA256']
prefix = 'H08C | Upper liner | '
parts = {o.name: o for o in bpy.data.objects if o.type == 'MESH'}
shelves = [o for o in parts.values() if o.name in {
    'H08 | Upper liner | rack', 'H08 | Upper liner | light pelmet'}]
assert len(shelves) == 2
surfaces = {o.name: bvh(o) for o in shelves}
stacks = {}
for name, body in parts.items():
    if not name.startswith(prefix + 'stoneware'):
        continue
    foot = parts[name.replace('stoneware', 'unglazed foot')]
    pts = world(foot)
    lo = min(v.z for v in pts)
    key = tuple(round((max(v[i] for v in pts) + min(v[i] for v in pts))/2, 1) for i in range(2))
    stacks.setdefault(key, []).append((lo, body, foot))
assert len(stacks) == 5
rows = []
for (cx, cy), stack in sorted(stacks.items()):
    z, bowl, foot = min(stack, key=lambda entry: entry[0])
    locators = [o for o in parts.values() if o.name.startswith(prefix + 'silicone locator')]
    def distance(obj):
        pts = world(obj)
        return sum(((max(v[i] for v in pts) + min(v[i] for v in pts))/2 - k)**2
                   for i, k in enumerate((cx, cy, z)))
    locator = min(locators, key=distance)
    assert distance(locator) < 1
    ring = bvh(locator)
    bottom = [v for v in world(foot) if v.z <= z + .008]
    gaps, names = [], set()
    for p in bottom:
        hits = [(hit.z, name) for name, tree in surfaces.items()
                if (hit := tree.ray_cast(Vector((p.x, p.y, p.z + .5)), Vector((0, 0, -1)), 2)[0]) is not None]
        assert hits, (foot.name, p)
        surface_z, name = max(hits)
        names.add(name)
        gaps.append(p.z - surface_z)
    rows.append(dict(foot=foot.name, stack=len(stack), supports=sorted(names), rays=len(gaps),
                     minGapCm=min(gaps), maxGapCm=max(gaps), locator=locator.name,
                     locatorVsBody=len(ring.overlap(bvh(bowl))), locatorVsFoot=len(ring.overlap(bvh(foot)))))
print(json.dumps(rows))
(scene.parent / 'cupboard-base-contact.json').write_text(json.dumps(dict(modelSHA256=digest, rows=rows), indent=2))
