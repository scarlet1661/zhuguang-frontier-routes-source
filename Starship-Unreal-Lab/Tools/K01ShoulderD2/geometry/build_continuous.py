"""Close the two D2 R2 panel joints using their original border vertices."""
from pathlib import Path
import json
import sys

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import build


def border_segments(faces, groups, group, v):
    """UV.u follows the opening lip, then the outer skin, from back to front."""
    segments = []
    for tri in faces[groups == group]:
        border = tri[np.abs(tri[:, 7] - v) < 1e-8]
        if len(border) == 2:
            first, last = sorted(border, key=lambda p: p[6])
            segments.append((first, last))
    segments.sort(key=lambda pair: pair[0][6])
    assert segments
    for a, b in zip(segments, segments[1:]):
        assert np.max(np.abs(a[1][:3] - b[0][:3])) < 1e-6
    return segments


def stitch(left, right, add):
    """Join unequal border subdivisions without adding a T-junction."""
    assert abs(left[0][0][6] - right[0][0][6]) < 1e-8
    assert abs(left[-1][1][6] - right[-1][1][6]) < 1e-8
    i = j = 0
    a, b = left[0][0], right[0][0]
    while i < len(left) or j < len(right):
        end_a = left[i][1][6] if i < len(left) else float("inf")
        end_b = right[j][1][6] if j < len(right) else float("inf")
        if abs(end_a - end_b) < 1e-8:
            # Lip folds have separate normals on either side of the step.
            a, end1 = left[i]
            b, end2 = right[j]
            add([a, end1, end2, b])
            a, b = end1, end2
            i += 1
            j += 1
        elif end_a < end_b:
            a, end = left[i]
            add([a, end, b])
            a = end
            i += 1
        else:
            b, end = right[j]
            add([a, end, b])
            b = end
            j += 1


class ContinuousFrame:
    def __init__(self, source, pivot, side):
        self.side = side
        self.added = build.Surface()
        self.tags = []

    def build(self):
        owner = 2478 if self.side < 0 else 2479
        with np.load(HERE / "r2/new-only.npz") as donor:
            sel = donor["owners"] == owner
            uv = donor["uv0"][sel]
            faces = np.concatenate([donor["triangles"][sel], donor["normals"][sel], uv, uv], axis=2)
            groups = donor["groups"][sel]
            mats = donor["materials"][sel]
        src_v = lambda angle: .04 + .92 * (angle - build.LOW) / (build.HIGH - build.LOW)
        banks = [(src_v(a - .11), src_v(a + .11)) for a in build.SPLITS]
        bank_v = np.array(banks).flatten()
        internal = ((groups == "return")
                    & (np.max(np.abs(faces[:, :, 7, None] - bank_v), axis=1).min(axis=1) < 1e-8))
        assert 0 < internal.sum() < (groups == "return").sum()
        for face, name, group in zip(faces[~internal], mats[~internal], groups[~internal], strict=True):
            self.added.faces.append(face)
            self.added.slots.append(2 if name == build.CHEEK else 3)
            self.tags.append(group)
        stitches = []
        for a, b in banks:
            for group in ("edge", "paint"):
                left = border_segments(faces, groups, group, a)
                right = border_segments(faces, groups, group, b)
                begin = len(self.added.faces)
                stitch(left, right, lambda polygon: self.added.add(polygon, 2))
                count = len(self.added.faces) - begin
                assert count == len(left) + len(right)
                self.tags.extend([group] * count)
                stitches.append(dict(group=group, bankSegments=[len(left), len(right)], infillTriangles=count,
                                     oldBankV=[a, b]))
        self.audit[owner] = dict(oldReturnWallsRemoved=int(internal.sum()),
                                 previousTrianglesRetained=int((~internal).sum()), joints=stitches)
        return self.added

    audit = {}


if __name__ == "__main__":
    old_sha = {p.name: build.sha(p) for p in (HERE / "r2/fbx").glob("*.fbx")}
    build.OUT = HERE / "continuous"
    build.Endframe = ContinuousFrame
    build.main()
    path = build.OUT / "geometry.json"
    facts = json.loads(path.read_bytes())
    facts.update(geometry="Continuous cheek and opening lip across the two former panel joints. "
                          "D2 R2 seating, pressed latch, engine collar, bore and original geometry retained.",
                 closure=ContinuousFrame.audit, originalD2Sha256=old_sha)
    facts["materialUV"]["paint"]["splitV"] = []
    path.write_text(json.dumps(facts, indent=2), encoding="utf-8")
