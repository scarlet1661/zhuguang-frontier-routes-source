"""Read-only admission of the eight MAIN572 connectors before isolated import."""
import hashlib
import json
import sys
from pathlib import Path
import numpy as np

sys.dont_write_bytecode = True
L = Path(__file__).resolve().parents[2]
T = Path(__file__).parent
E = L / 'Automation/Evidence/Connections574'
A = L.parent / 'Starship-Interior/artifacts/gameplay-art/ART-WORLD-14-belt-environment-v1/candidate-connectors-p1'
sys.path[:0] = [str(L / 'Tools/Rock568'), str(L / 'Tools/Environment571')]
import mesh_delta as fbx

read = lambda p: json.loads(p.read_bytes())
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()


def write(p, d):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes((json.dumps(d, ensure_ascii=False, indent=2) + '\n').encode())


def main():
    assert not (E / 'candidate-cpu.json').exists()
    sums = A / 'SHA256SUMS.txt'
    assert sha(sums) == '9042bb1af14b47bff83f0808a9fbe3771c7af7cacec03f9734b4ac626a1fbe74'
    listed = []
    for line in sums.read_text('utf-8-sig').splitlines():
        digest, name = line.split(maxsplit=1); p = A / name.lstrip('*')
        assert p.resolve().is_relative_to(A.resolve()) and sha(p) == digest, name
        listed.append(p.relative_to(A).as_posix())
    actual = {p.relative_to(A).as_posix() for p in A.rglob('*') if p.is_file()}
    assert actual == set(listed) | {'SHA256SUMS.txt'}
    rows = read(A / 'assembly.json')['rows']; report = read(A / 'reports/build-report.json')
    contract = L / 'Docs/ArtContracts/ART-WORLD-14-belt-connections-main572.json'
    assert sha(contract) == read(A / 'assembly.json')['contract']['sha256']
    assert len(rows) == len({x['id'] for x in rows}) == 8
    parts, expected, raw_meshes = [], {}, {}
    mi = '/Game/World428/Finish563/MI_W11_MineFrame'
    for row in rows:
        assert row['scale'] == 1 and row['slots'][0]['material'] == mi
        src = A / row['fbx']; assert sha(src) == row['fbxSha256']
        assert sha(L.parent / row['slots'][0]['materialSource']['path']) == row['slots'][0]['materialSource']['sha256']
        name = row['mesh']
        if name in raw_meshes: continue
        d = fbx.k.read(src); m = fbx.arrays(d)
        assert m['names'] == ['MI_W04_GreyDark']
        ts = m['triangles']; assert np.all(np.linalg.norm(np.cross(ts[:,1]-ts[:,0],ts[:,2]-ts[:,0]),axis=1) > .0001)
        # Same FBX coordinates as the installed W04 pieces: native flips Y,
        # runtime applies +90 yaw once. Site geometry is (raw.y, raw.x, raw.z).
        uv = m['uv'].copy(); uv[:,:,1] = 1-uv[:,:,1]
        native = ts * [1,-1,1]
        expected[name] = dict(triangles=native.tolist(), normals=(m['normals']*[1,-1,1]).tolist(), uv=uv.tolist(), slots=m['slots'].tolist())
        raw_meshes[name] = ts[:,:,[1,0,2]]
        parts.append(dict(name=name,source=str(src),sourceSHA=sha(src),candidate=row['suggestedAsset'],
            baseline='/Game/World428/Placed/SM_W04_Mine_CutFace',slots=m['names'],materials=[mi],triangles=len(ts),fullPrecisionUV=True,
            nativeMin=native.reshape(-1,3).min(0).tolist(),nativeMax=native.reshape(-1,3).max(0).tolist()))
    assert len(parts) == 4
    expected_counts = dict(SM_W14_GirderS1=1216,SM_W14_HangerS1=48,SM_W14_BearingN1=92,SM_W14_BearingN2=92)
    assert {x['name']:x['triangles'] for x in parts} == expected_counts
    total = sum(expected_counts[x['mesh']] for x in rows); assert total == 2808
    protect = read(L / 'Automation/Evidence/Environment571/protection.json')['originalKeepClearCm']
    measured = []
    for row in rows:
        basis = np.array([row[k] for k in ('xAxisUe','yAxisUe','zAxisUe')])
        assert np.max(np.abs(basis@basis.T-np.eye(3))) < 1e-7 and np.linalg.det(basis) > .99999
        ts = raw_meshes[row['mesh']] @ basis + row['locationUeCm']
        b = np.array([ts.reshape(-1,3).min(0),ts.reshape(-1,3).max(0)])
        assert np.max(np.abs(b-np.array(row['boundsUeCm']))) < .02, row['id']
        # Every entire connector is separated from both convex keep-clear
        # boxes on at least one axis. This is a proof for all triangles.
        gaps = {}
        for key,q in protect.items():
            sep = np.maximum(np.array(q['min'])-b[1], b[0]-np.array(q['max']))
            assert sep.max() > 0, (row['id'],key)
            gaps[key] = float(sep.max())
        measured.append(dict(id=row['id'],boundsCm=b.tolist(),separatingGapCm=gaps))
    packages=[dict(package=str(A),SHA256SUMS=sha(sums),files=len(actual))]
    write(E/'candidate-cpu.json',dict(passed=True,packages=packages,instances=8,triangles=total,measured=measured,
        exactAuthorReport=dict(path=str(A/'reports/build-report.json'),sha256=sha(A/'reports/build-report.json')),
        scope='Independent frozen identity, raw FBX/UV/normal parsing, native expected coordinates, budgets, all-triangle bounds and protected-box separation. Author exact contact distances remain separately attributed; native import and ordinary route pending.',
        installed=False,unrealVerified=False,gpuVerified=False))
    write(E/'main-review.json',dict(passed=True,packages=packages,textures=[],materialInstances={},sharedDependencies=[mi],parts=parts))
    write(E/'native-expected.json',expected)
    # Reuse the proven native import/reopen tools; only destination/count change.
    s=(L/'Tools/Rock568/import_main.py').read_text('utf-8')
    s=s.replace("E=L/'Automation/Evidence/Rock568'", "E=L/'Automation/Evidence/Connections574'").replace('Content/World428/Finish568','Content/World428/Finish572').replace('len(assets)==12','len(assets)==4')
    (T/'import_main.py').write_bytes(s.encode())
    s=(L/'Tools/Rock568/native_main.py').read_text('utf-8').replace("E=L/'Automation/Evidence/Rock568'", "E=L/'Automation/Evidence/Connections574'").replace("F='/Game/World428/Finish568'","F='/Game/World428/Finish572'")
    (T/'native_main.py').write_bytes(s.encode())
    print('4 meshes / 8 rows / 2808 triangles; raw identity and full protected-box separation passed.')


if __name__ == '__main__': main()
