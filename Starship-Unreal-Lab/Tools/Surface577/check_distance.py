"""Exercise the distance optimisation on analytic and existing real geometry."""
import sys
import time
from pathlib import Path
import numpy as np
sys.dont_write_bytecode = True
from diagnose import L, A, E, PACKAGE, module, ref, read, write, sha
from mesh_distance import mesh_dist


def main():
    g = module('original_distance577', A / 'ART-WORLD-14-belt-environment-v1/source-backup-p0/b4_gaps.py')
    plane = np.array([[[0.,0.,0.],[10.,0.,0.],[0.,10.,0.]]])
    lifted = plane + [0.,0.,3.]
    assert abs(mesh_dist(plane,lifted,g.tri_dist)[0] - 3.) < 1e-10
    piercing = np.array([[[1.,1.,-1.],[1.,1.,1.],[2.,1.,1.]]])
    assert mesh_dist(plane,piercing,g.tri_dist)[0] == 0.
    # Realistic regression for an over-aggressive broad phase: nearest pair is
    # late in both arrays and is not necessarily the first whole-box candidate.
    rng = np.random.default_rng(577)
    small_a = rng.normal(size=(17,3,3)) * 3 + [-15,0,0]
    small_b = rng.normal(size=(23,3,3)) * 3 + [15,0,0]
    for k in range(4):
        a, b = small_a.copy(), small_b.copy()
        a[-1] = plane[0]
        b[-1] = (lifted if k%2 else piercing)[0]
        if k>=2:
            a, b = a[::-1], b[::-1]
        assert abs(mesh_dist(a,b,g.tri_dist)[0] - g.mesh_dist(a,b)[0]) < 1e-8
    # Current mother source is unchanged; use published distances as independent
    # expected values, not a second expensive exhaustive run.
    parser = module('distance_fbx577', PACKAGE / 'source/k6_fbxio.py')
    source = PACKAGE / 'fbx/SM_W14_MotherRock.fbx'
    doc = parser.read(source)
    geom = next(n for n in doc['top'] if n.name=='Objects').one('Geometry')
    v = parser.value(geom.one('Vertices').props[0]).reshape(-1,3)[:,[1,0,2]]
    ix = parser.value(geom.one('PolygonVertexIndex').props[0])
    ix = np.where(ix<0,-ix-1,ix).reshape(-1,3)
    rock = v[ix]
    m1 = Path('C:/Users/A/AppData/Local/Temp/claude/d9eb69a47ed69959/ef1f76eb-c338-4706-8628-34724748c675/scratchpad/s577/w0/m1')
    _, _, geometry = g.load(str(m1))
    report = read(PACKAGE / 'reports/build-report.json')
    assert sha(source)==report['mesh']['sha256']
    old = {r['row']:r for r in report['installedRows']}
    rows=[]
    # Two original neighbouring meshes: one contact and one clear machine.
    for target in ('belt_mine/009','belt_mine/002'):
        start=time.perf_counter(); stats={}
        actual=mesh_dist(rock,geometry[target],g.tri_dist,stats)[0]
        expected=old[target]['minDistCm']
        assert isinstance(expected,(int,float)) and abs(actual-expected)<=.006, (target,actual,expected)
        rows.append(dict(target=target,actualCm=actual,publishedCm=expected,
                         seconds=time.perf_counter()-start,**stats))
    write(E / 'distance-optimization.json', dict(task='MAIN577',passed=True,
        sources=[ref(source),ref(PACKAGE / 'reports/build-report.json'),ref(Path(g.__file__)),
                 ref(m1 / 'scene/scene.npz'),ref(m1 / 'scene/scene.json'),ref(Path(__file__).with_name('mesh_distance.py'))],
        analyticCases=['parallel triangles separated by 3cm','edge pierces triangle'],
        exhaustiveSmallComparisons=4, realCases=rows,
        method='Only discard pairs whose conservative AABB lower bound exceeds the best exact distance. Same tri_dist predicate; no relaxed tolerance.',
        fullPackageChecked=False, authorFilesChanged=False, authorProcessModified=False))
    print(rows)


if __name__=='__main__':
    main()
