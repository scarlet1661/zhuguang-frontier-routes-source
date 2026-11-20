# ART-WORLD-13 greybox-c00-cluster-p0 (Claude): survey. Rows of the involved instances, their raw display FBX (C00 = published notch display,
# others = installed Finish568 sources), raw -> site mapping checked against the native import, MAIN713 approach-far camera, the key light fitted
# on the real frame in MAIN669 (towards light UE (0.878, -0.252, 0.407), L = 27 + 147.5 max(0, n.s), r2 0.903) and the protected paths.
# Usage: python k8_survey.py <out dir>
import sys, os, json, hashlib, math
sys.dont_write_bytecode = True
import numpy as np
from pathlib import Path
LAB = Path(r'C:\Users\A\Documents\ChatGPT\游戏\Starship-Unreal-Lab'); GA = LAB.parent / 'Starship-Interior/artifacts/gameplay-art/ART-WORLD-13-belt-mine-rocks-v1'
sys.path.insert(0, str(LAB / 'Tools')); sys.path.insert(0, str(LAB / 'Tools/Outer561'))
from Foundation574.check_views import ue_basis, xyz
from review import unpack
OUT = Path(sys.argv[1]); OUT.mkdir(parents=True, exist_ok=True)
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
fl = lambda v: [float(x) for x in v]
E = LAB / 'Automation/Evidence'; SHOT = E / 'Notch713/normal/shipping/720'
caps = json.load(open(SHOT / 'captures.json', encoding='utf-8-sig')); shots = {s['file']: s for s in caps['samples']}; s = shots['approach-far.png']
basis = ue_basis(xyz(s['rotation'])) @ ue_basis(xyz(s['siteRoot'].split('|')[1])).T
layout = json.load(open(LAB / 'Content/World428/Data/environment571.json', encoding='utf-8-sig')); rows = {r['id']: r for r in layout['instances']}
SRC = {'RockMain': GA / 'candidate-rocks-p0/fbx/SM_W04_Mine_RockMain.fbx', 'RockB': GA / 'candidate-rocks-p0/fbx/SM_W04_Mine_RockB.fbx',
       'Boulder': GA / 'candidate-rocks-p0/fbx/SM_W04_Mine_Boulder.fbx', 'RockC': GA / 'candidate-rocks-p0/fbx/SM_W04_Mine_RockC.fbx'}
NOTCH = GA / 'candidate-c00-rim-notch-p0/fbx/SM_W04_Mine_RockMain_C00Notch.fbx'
native = {p['asset']: np.concatenate([np.array(q['vertices'])[np.array(q['indices']).reshape(-1, 3)] for q in p['sections']]) for p in json.load(open(E / 'Rock568/native-main/reload.json', encoding='utf-8-sig'))['parts']}
INV = ['C00', 'C01', 'C02', 'C08', 'C09', 'C10']   # D10 stays as installed (engineering supplement 15:04: "D10 留在原位")
out = {'camera': dict(file='approach-far.png', image=str(SHOT / 'approach-far.png'), imageSha=caps['images']['approach-far.png'], eyeCm=fl(xyz(s['siteCameraCm'])), basis=basis.tolist(), fov=s['fov'],
                      rotation=s['rotation'], siteRoot=s['siteRoot']),
       'light': dict(towardsLightUe=[0.878, -0.252, 0.407], a=27.0, b=147.5, source='candidate-c00-rim-notch-p0/data/notch-metrics.json fittedLight (MAIN669 approach-far real frame, r2 0.903)'),
       'instances': {}, 'route': {k: fl(xyz(v['siteCameraCm'])) for k, v in shots.items()}}
for i in INV:
    r = rows[i]; kind = r['asset'].split('_')[-1]; fbx = NOTCH if r.get('visualAsset', '').endswith('C00Notch') else SRC[kind]
    AX = np.array([r[k + 'AxisUe'] for k in 'xyz']); site = lambda T: T[..., [1, 0, 2]] @ AX * r['scale'] + r['locationUeCm']
    um = unpack(fbx); raw = um['tris']; src = unpack(SRC[kind])['tris']
    np.savez_compressed(OUT / (i + '_src.npz'), W=(np.array(r['locationUeCm']) + um['vertices'][:, [1, 0, 2]] * r['scale'] @ AX) / 100.0, T=um['indices'])
    nat = native[r['asset']][:, :, [1, 0, 2]] * [-1, 1, 1] @ AX * r['scale'] + r['locationUeCm']
    chk = float(np.abs(np.sort(site(src).reshape(-1, 3), 0) - np.sort(nat.reshape(-1, 3), 0)).max())
    out['instances'][i] = dict(row=r, kind=kind, displayFbx=str(fbx), displaySha=sha(fbx), sourceFbx=str(SRC[kind]), sourceSha=sha(SRC[kind]), triangles=int(len(raw)), rawToNativeMaxCm=round(chk, 4),
                               queryAsset=('/Game/Inspection669Contact/SM_C00Notch_Query' if i == 'C00' else '/Game/World428/Placed/SM_W04_Mine_' + kind),
                               shareCount=sum(1 for q in layout['instances'] if q['asset'] == r['asset']))
    print(i, kind, len(raw), 'raw->native max cm', round(chk, 4), 'shares', out['instances'][i]['shareCount'])
pc = json.load(open(E / 'Environment669/contact-fit/cases.json', encoding='utf-8-sig')); hull = json.load(open(E / 'Environment669/manual-clearance/mesh-sweep.json', encoding='utf-8-sig'))['hullHalfCm']
out['passage'] = dict(cases={k: dict(a=v['a'], b=v['b'], expectedContactM=v['new']) for k, v in pc.items()}, hullHalfCm=hull, source='Environment669/contact-fit/cases.json + manual-clearance/mesh-sweep.json; MAIN713 normal manual.json passed 4/4')
json.dump(out, open(OUT / 'survey.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('ok')
