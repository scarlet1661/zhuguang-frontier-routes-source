"""Verify that smoothing the pressed white apron changed only corner normals.

Pass an original flat FBX directory after -- to compare against that snapshot;
otherwise re-export the original flat-shaded triangulation into a temporary dir.
"""
from collections import Counter
import importlib.util
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / 'Exterior748'))
from model import source


def flat_reference(folder):
    spec = importlib.util.spec_from_file_location('shoulder836', HERE / 'build.py')
    author = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(author)
    author.HERE = folder

    def flat_facet(self, points, mat, hint, smooth=None):
        return author.s.Shoulder.facet(self, points, mat, hint)

    author.Form.facet = flat_facet
    author.main()


def compare(key, original):
    before = source.batch_models(original / (key + '.fbx'), {key})[key]
    after = source.batch_models(HERE / (key + '.fbx'), {key})[key]
    for prop in ('V', 'corners', 'sizes', 'mat', 'slots'):
        assert np.array_equal(before[prop], after[prop]), (key, prop)
    for uv, values in before['UV'].items():
        assert np.array_equal(values, after['UV'][uv]), (key, uv)
    a, b = before['N'], after['N']
    active = np.linalg.norm(a-b, axis=1) > .0002
    mater = np.asarray(after['slots'])[np.repeat(after['mat'], after['sizes'])]
    assert Counter(mater[active]) == {'K01_PanelPaint': 1200}
    jumps = [0., 0.]
    for v in np.unique(after['corners'][active]):
        group = active & (after['corners'] == v)
        for i, n in enumerate((a[group], b[group])):
            jumps[i] = max(jumps[i], float(np.linalg.norm(n-n[0], axis=1).max()))
    assert jumps[1] < .0001
    return dict(normalsChanged=int(active.sum()), maxCornerNormalDifferenceBefore=jumps[0],
                maxCornerNormalDifferenceAfter=jumps[1], triangleAndCornerOrderUnchanged=True,
                uvsMaterialsPositionsUnchanged=True)


if __name__ == '__main__':
    with TemporaryDirectory(prefix='k01-apron-flat-') as temp:
        original = Path(temp)
        if '--' in sys.argv and sys.argv.index('--')+1 < len(sys.argv):
            original = Path(sys.argv[sys.argv.index('--')+1])
        else:
            flat_reference(original)
        results = {key: compare(key, original) for key in ('part_02487', 'part_02488')}
    (HERE/'apron-normals.json').write_text(json.dumps(results, indent=2), encoding='utf8')
    print(results)

