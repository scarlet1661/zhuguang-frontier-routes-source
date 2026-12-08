"""Fair the small D2 cheek latch into the two already joined engine cowls."""
from pathlib import Path
import json
import sys

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import build
from build_r1 import PlanarEndframe


class FlushFrame:
    audit = {}

    def __init__(self, source_mesh, pivot, side):
        self.owner = 2478 if side < 0 else 2479
        self.shape = PlanarEndframe(source_mesh, pivot, side)
        self.added = build.Surface()
        self.tags = []

    def build(self):
        with np.load(HERE / 'continuous/new-only.npz') as donor:
            part = donor['owners'] == self.owner
            p, n, uv = donor['triangles'][part], donor['normals'][part], donor['uv0'][part]
            t = np.concatenate([p, n, uv, uv], axis=2)
            groups, materials = donor['groups'][part], donor['materials'][part]
        removed = np.isin(groups, ['latch', 'latch-paddle'])
        for face, mat, tag in zip(t[~removed], materials[~removed], groups[~removed], strict=True):
            self.added.faces.append(face)
            self.added.slots.append(2 if mat == build.CHEEK else 3)
            self.tags.append(tag)

        fs = np.array([build.LATCH_F-.103, build.LATCH_F+.103])
        angles = np.array([build.LATCH_A-2.75, build.LATCH_A+2.75])
        a, b = self.shape.cheek_uv(fs, angles)
        shell = t[groups == 'paint'].reshape(-1, 10)
        corners = shell[np.all((shell[:, 6:8] >= a-1e-9) & (shell[:, 6:8] <= b+1e-9), axis=1)]
        assert np.all(np.any(np.isclose(corners[:, 6:8], a) | np.isclose(corners[:, 6:8], b), axis=1))
        # Match every vertex of the actual outer skin boundary, including
        # uneven corner subdivisions from the original D2 panel triangulation.
        us = np.unique(corners[:, 6])
        vs = np.unique(corners[:, 7])
        u, v = np.meshgrid(us, vs)
        f = (u-.16)/.8
        angle = build.LOW+(v-.04)*(build.HIGH-build.LOW)/.92
        fresh = np.concatenate([self.shape.skin(f, angle), self.shape.normal(f, angle),
                                np.stack([u,v,u,v], axis=-1)], axis=-1)
        border_error = 0.
        for vertex in corners:
            i = np.abs(vs-vertex[7]).argmin()
            j = np.abs(us-vertex[6]).argmin()
            border_error = max(border_error, np.linalg.norm(fresh[i,j,:3] - vertex[:3]))
        assert border_error < 1e-6
        size = len(self.added.faces)
        for i in range(len(vs)-1):
            for j in range(len(us)-1):
                self.added.add([fresh[i,j],fresh[i+1,j],fresh[i+1,j+1],fresh[i,j+1]], 2)
        count = len(self.added.faces) - size
        self.tags.extend(['paint'] * count)
        assert count == 2*(len(us)-1)*(len(vs)-1)
        self.audit[self.owner] = dict(deletedOldLatchTriangles=int(removed.sum()),infillTriangles=count,
                                      maxBorderErrorCm=float(border_error), boundaryUV=[a.tolist(), b.tolist()])
        return self.added


if __name__ == '__main__':
    build.OUT = HERE / 'continuous-flush'
    build.Endframe = FlushFrame
    build.main()
    path = build.OUT/'geometry.json'
    result = json.loads(path.read_bytes())
    joined = json.loads((HERE/'continuous/geometry.json').read_bytes())
    result.update(geometry='Two panel seams closed and the small oblong cheek pocket faired flush on both engines.',
                  closure=joined['closure'], latchClosure=FlushFrame.audit,
                  originalD2Sha256=joined['originalD2Sha256'])
    result['materialUV']['paint']['splitV'] = []
    del result['materialUV']['paint']['catchUV']
    path.write_text(json.dumps(result, indent=2), encoding='utf-8')
