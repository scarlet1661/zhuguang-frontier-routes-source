"""Complete the delivered package/texture identity check; reuse the passed mesh scope."""
import json, sys
from pathlib import Path
import numpy as np
from PIL import Image
sys.dont_write_bytecode = True
from check_scope import context, E, L, shared
sha = shared.sha
P = L.parent/'Starship-Interior/artifacts/gameplay-art/ART-K01-01-exterior-refinement-v1/candidate-hood-surface-p6'
read = lambda p: json.loads(p.read_bytes())
def write(p, v): p.write_bytes((json.dumps(v, ensure_ascii=False, indent=2)+'\n').encode())

def main():
    assert not (E/'cpu.json').exists()
    assert sha(P/'SHA256SUMS.txt') == 'e52994d07ff5e9e7d4e2b7fb80e99e65a898ce56c07cb904b60d826cfbf6665e'
    files = {}
    for line in (P/'SHA256SUMS.txt').read_text('utf8').splitlines():
        digest, name = line.split(maxsplit=1); name = name.lstrip('*'); path = (P/name).resolve()
        assert path.is_relative_to(P.resolve()) and sha(path) == digest
        files[name] = digest
    assert {p.relative_to(P).as_posix() for p in P.rglob('*') if p.is_file()} == set(files)|{'SHA256SUMS.txt'}
    scope = read(E/'candidate-scope.json'); assert scope['passed'] and scope['authorCandidateChecked']
    q, f, _ = context(); b = read(P/'binding.json')
    assert b['contract']['sha256'] == scope['contractSHA']
    assert sha(L/'Content/Wayfarer/Meshes/batch_013_part_02463.uasset') == b['native']['sha256']
    mesh = f.batch_models(P/b['fbx'], wanted={'part_02463'})['part_02463']
    assert mesh['slots'] == [r['slot'] for r in b['slots']]
    assert np.all(mesh['sizes'] == 3) and np.all(mesh['mat'][303:418] == 2)
    uv = mesh['UV']['UVMap'].reshape(-1,3,2)
    assert np.all((uv[303:418] >= 0) & (uv[303:418] <= 1))
    textures = {}
    for name, row in b['textures'].items():
        path = P/row['file']; assert sha(path) == row['sha256']
        with Image.open(path) as im:
            assert im.size == (1024,1024) and im.mode == 'RGB'
            px = np.asarray(im)
            if name.endswith('_ORM'): assert np.all(px[:,:,0] == 255) and np.all(px[:,:,2] == 0)
        textures[name] = dict(path=str(path), sha256=sha(path), size=[1024,1024])
    np.savez(E/'expected.npz', positions=mesh['V'][mesh['corners']].reshape(-1,3,3),
             normals=mesh['N'].reshape(-1,3,3), uv0=uv, materials=mesh['mat'])
    write(E/'cpu.json', dict(passed=True, package=dict(path=str(P/'SHA256SUMS.txt'),sha256=sha(P/'SHA256SUMS.txt')),
        files=files, contentFiles=len(files), totalFiles=len(files)+1,
        countCorrection='handoff files=29 refers to content; with SHA256SUMS.txt the total is 30',
        scopeReport=dict(path=str(E/'candidate-scope.json'),sha256=sha(E/'candidate-scope.json')),
        triangles=1222, selectedTriangles=115, slots=mesh['slots'], textures=textures,
        installed=False, unrealVerified=False, gpuVerified=False))
    progress=read(E/'progress.json'); progress.update(status='candidate-cpu-accepted-awaiting-native',
        noProgressTurns=0, currentGoalTurn='progress: frozen candidate verified; new material scope and package identity passed',
        blockingCondition=None, next='isolated import/reopen, then ordinary 720 benefit gate')
    write(E/'progress.json',progress)
    print(dict(passed=True, contentFiles=len(files), totalFiles=len(files)+1, triangles=1222, selectedFaces=115))

if __name__ == '__main__': main()
