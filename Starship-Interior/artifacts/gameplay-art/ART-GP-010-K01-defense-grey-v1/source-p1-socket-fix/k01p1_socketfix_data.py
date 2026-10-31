# ART-GP-010-P1-A socket fix (Claude): data/socket-fix.json - the native finding (Codex Turret250, copied with path + SHA), the file-level
# socket transforms before / after, the calibrated native model's prediction for both files, and what stays reused from staging-p1-material.
# Usage: python k01p1_socketfix_data.py <source dir> <游戏 root> <work dir>
import sys, os, json, hashlib
import numpy as np
SRC, ROOT, WORK = sys.argv[1:4]
sys.path.insert(0, SRC); sys.dont_write_bytecode = True
import k01p1_fbxcanon as C, k01d_design as D
GA = 'Starship-Interior/artifacts/gameplay-art/ART-GP-010-K01-defense-grey-v1/'
EVID = 'Starship-Unreal-Lab/Automation/Evidence/Turret250-20261030/retry-20261030-202222-8714d905/create-result.json'
OLD = os.path.join(ROOT, GA + 'staging-p1-material/fbx/SM_K01Def_barrels_LOD0.fbx'); NEW = os.path.join(WORK, 'fbx', 'SM_K01Def_barrels_LOD0.fbx')


def sha(p):
    return hashlib.sha256(open(p, 'rb').read()).hexdigest()


ev = json.load(open(os.path.join(ROOT, EVID), encoding='utf-8'))
native = {s['fbxName']: {'unrealName': s['unrealName'], 'positionCm': s['positionCm'], 'direction': s['direction']} for s in ev['sockets']}
out = {'schema': 'k01def-p1-socket-fix/1', 'request': 'ArtRequests MAIN250 E250-01: native sockets at the right place but facing -X; target (native scale 1, '
       'convert_scene / convert_scene_unit on, force_front_x_axis off) local forward +X within 0.01 deg, position (180, -9.5, 0) muzzle_l / (180, +9.5, 0) '
       'muzzle_r within 0.01 cm, full parent chain against the oracle; do not turn the barrels mesh or the model',
       'correction': 'the P1 claim "socket rotation identity = barrel +X" rested on the FBX-local identity only and was wrong natively; orientation here is a '
                     'CPU prediction, native result pending (Codex)',
       'nativeFinding': {'evidence': {'path': EVID, 'sha256': sha(os.path.join(ROOT, EVID))}, 'sockets': native,
                         'note': 'Unreal drops the SOCKET_ prefix on import (muzzle_l / muzzle_r = G2 muzzleId): expected behaviour'},
       'cause': 'the barrels mesh node carries the -Y-forward Lcl Rotation (0, 0, 180) of the accepted P0 / P1 export convention; the native '
                'importer keeps that turn on the socket rotation while the socket position comes out right',
       'fix': 'each SOCKET_ empty gets its own local Rz(180) (file Lcl Rotation (0, 0, +-180)); the mesh, its node transform, materials and every '
              'other file are unchanged', 'files': {}, 'target': {}}
for tag, path in (('frozen', OLD), ('fixed', NEW)):
    s, mr = C.sockets(path)
    out['files'][tag] = {'path': (GA + 'staging-p1-material/fbx/SM_K01Def_barrels_LOD0.fbx') if tag == 'frozen' else 'fbx/SM_K01Def_barrels_LOD0.fbx',
                         'sha256': sha(path), 'meshLclRotation': mr,
                         'sockets': {n: dict(v, predictedNative=C.native_socket(mr, v['t'], v['r'])) for n, v in sorted(s.items())}}
for n, p in D.muzzles().items():
    out['target']['SOCKET_' + n] = {'unrealName': n, 'positionCm': [float(p[0]), -float(p[1]), float(p[2])], 'direction': [1.0, 0.0, 0.0], 'up': [0.0, 0.0, 1.0]}
cal = {n: {'positionErrCm': float(np.abs(np.subtract(out['files']['frozen']['sockets'][n]['predictedNative']['positionCm'], native[n]['positionCm'])).max()),
           'directionErr': float(np.abs(np.subtract(out['files']['frozen']['sockets'][n]['predictedNative']['direction'], native[n]['direction'])).max())} for n in native}
out['calibration'] = {'what': 'the native model (k01p1_fbxcanon.native_socket) applied to the frozen file against the Codex measurement', 'errors': cal,
                      'ok': all(v['positionErrCm'] < 1e-4 and v['directionErr'] < 1e-6 for v in cal.values())}
pred = {n: {'positionErrCm': float(np.abs(np.subtract(v['predictedNative']['positionCm'], out['target'][n]['positionCm'])).max()),
            'directionErr': float(np.abs(np.subtract(v['predictedNative']['direction'], out['target'][n]['direction'])).max()),
            'upErr': float(np.abs(np.subtract(v['predictedNative']['up'], out['target'][n]['up'])).max())} for n, v in out['files']['fixed']['sockets'].items()}
out['predictionFixed'] = {'errors': pred, 'ok': all(v['positionErrCm'] < 1e-4 and v['directionErr'] < 1e-6 and v['upErr'] < 1e-6 for v in pred.values()),
                          'scope': 'CPU model calibrated on one native measurement; the native re-import is Codex\'s'}
out['canonicalDiff'] = C.diff(C.canon(OLD), C.canon(NEW))
json.dump(out, open(os.path.join(WORK, 'data', 'socket-fix.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('K01P1_SOCKETFIX_DATA', 'calibration', out['calibration']['ok'], 'prediction', out['predictionFixed']['ok'], 'diff', out['canonicalDiff'], flush=True)
sys.exit(0 if out['calibration']['ok'] and out['predictionFixed']['ok'] else 1)
