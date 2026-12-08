"""Read-only MAIN530 identity and independent conservative frustum check."""
from pathlib import Path
import hashlib
import json
import math
import numpy as np

LAB = Path(__file__).resolve().parents[2]
ROOT = LAB.parent
ART = ROOT / 'Starship-Interior/artifacts/gameplay-art'
PKG = ART / 'ART-WORLD-07-meadow-identity-v1/proposal-p0'
BASE = ART / 'ART-WORLD-02-near-stations-v1/staging-p1'
OUT = LAB / 'Automation/Evidence/Meadow531'

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def read(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))

def triangles(path):
    vertices, faces = [], []
    for line in path.read_text(encoding='utf-8').splitlines():
        if line.startswith('v '):
            vertices.append(list(map(float, line.split()[1:4])))
        elif line.startswith('f '):
            f = [int(x.split('/')[0])-1 for x in line.split()[1:]]
            faces.extend((f[0], f[i], f[i+1]) for i in range(1, len(f)-1))
    return np.asarray(vertices)[np.asarray(faces)]

def possible_triangles(tris, eye, look):
    # A triangle is outside if all three corners fail the SAME frustum plane.
    # This is conservative, unlike testing whether any vertex is in the image.
    eye, look = np.asarray(eye), np.asarray(look)
    forward = look-eye
    forward /= np.linalg.norm(forward)
    right = np.cross(forward, [0., 0., 1.])
    right /= np.linalg.norm(right)
    up = np.cross(right, forward)
    d = tris-eye
    x, y, z = d@right, d@up, d@forward
    h = math.tan(math.radians(26))
    v = h*720/1280
    outside = ((z < .5).all(1) | (x < -z*h).all(1) | (x > z*h).all(1)
               | (y < -z*v).all(1) | (y > z*v).all(1))
    return int((~outside).sum())

def main():
    expected = '849baf3f3c853e500e0a060311adf1036e8dab79c8573f8c9edcdf383ecee215'
    assert sha(PKG/'SHA256SUMS.txt') == expected
    entries = {}
    for line in (PKG/'SHA256SUMS.txt').read_text().splitlines():
        digest, name = line.split(None, 1)
        name = name.lstrip('* ')
        path = (PKG/name).resolve()
        assert path.is_relative_to(PKG.resolve())
        assert sha(path) == digest, name
        entries[name] = digest
    assert {p.relative_to(PKG).as_posix() for p in PKG.rglob('*') if p.is_file()} == set(entries)|{'SHA256SUMS.txt'}
    contract = read(LAB/'Docs/ArtContracts/ART-WORLD-07-meadow-identity-main530.json')
    for item in contract['inputs']:
        assert sha(ROOT/item['path']) == item['sha256'], item['path']
    k = read(BASE/'data/keyframes.json')
    native_path = ROOT/k['sources']['default']['path']
    assert sha(native_path) == k['sources']['default']['sha256']
    native = read(native_path)
    tris = np.concatenate([triangles(BASE/f'obj/SM_W02_Meadow_{n}_LOD0.obj') for n in ('GreenhouseA', 'GreenhouseA_Glass', 'GreenhouseA_Mirrors')])
    frames = [(f['id'],f['cameraSiteM'],f['lookAtSiteM']) for f in k['frames'] if f['station']=='meadow']
    mb = k['minimumBoomFrames']['meadow']
    frames.append(('minimum-boom', mb['cameraSiteM'], np.asarray(mb['shipSiteM'])+[0,0,1]))
    sweep = next(s for s in native['stations'] if s['id']=='meadow')['arrivalFrames']
    for i,f in enumerate(sweep):
        c,p = f['cameraSiteUEcm'],f['positionUEcm']
        frames.append((f'arrival-{i}', [c[1]/100,c[0]/100,c[2]/100], [p[1]/100,p[0]/100,p[2]/100+1]))
    possible = {name: possible_triangles(tris, eye, look) for name,eye,look in frames}
    count = sum(v>0 for v in possible.values())
    result = {
        'task':'MAIN531 review MAIN530', 'packageSha256':expected,
        'files':len(entries)+1, 'hashedFiles':len(entries), 'sourceReferences':len(contract['inputs']),
        'independentFrustum':{'triangles':len(tris),'frames':len(frames),'framesWithPotentialIntersection':count,
          'maxPotentialTriangles':max(possible.values()),'nonzero':{k:v for k,v in possible.items() if v},
          'method':'Conservative whole-triangle rejection by five frustum planes; no visibility conclusion from zero in-frame vertices alone.'},
        'decision': 'Accept stopping A production at these historical cameras' if count==0 else 'Vertex-only proof insufficient; inspect nonzero triangle candidates before drawing invisibility conclusion',
        'limitations':[
          'Historical camera records only; not current C03 native visibility.',
          'units-visible.json omits the installed station core and ship. Habitation/B counts are an upper bound, not verified exposed pixels.',
          'scope.json suggests three _LOD asset paths, but runtime loads one unsuffixed asset with three internal LODs.',
          'Private glass MI plus mask requires parent-material capability evidence; not authorized by this proposal.'],
        'authorRepairRequired':False, 'repackageRequired':False,
        'installed':False,'unrealVerified':False,'gpuVerified':False,
        'unchangedPackage':all(sha(PKG/n)==s for n,s in entries.items()) and sha(PKG/'SHA256SUMS.txt')==expected,
    }
    OUT.mkdir(parents=True,exist_ok=True)
    (OUT/'review-main530.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({k:result[k] for k in ('files','sourceReferences','independentFrustum','decision','unchangedPackage')},ensure_ascii=False))

if __name__=='__main__':
    main()
