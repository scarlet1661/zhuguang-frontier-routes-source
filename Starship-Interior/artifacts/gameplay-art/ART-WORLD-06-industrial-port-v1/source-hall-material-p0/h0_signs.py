# ART-WORLD-06 candidate-hall-material-p0 (Claude, MAIN498 backup): read-only check of the existing guidance in the industrial port hall -
# sign blades industrial_exchange/interior/021 and /022 and whatever marks the closed supply window. Nothing is written outside <work dir>.
# Usage: python h0_signs.py <work dir>
import sys, os, re
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.dont_write_bytecode = True; sys.path.insert(0, HERE); import h0_common as C, k6_fbxio as K
W = sys.argv[1]; CT = os.path.join(C.LAB, 'Content'); RT = os.path.join(C.LAB, 'Plugins', 'WayfarerRuntime', 'Source', 'WayfarerRuntime', 'Private')
ASM = os.path.join(CT, 'Industrial495', 'Data', 'assembly.json'); A = C.jl(ASM); rows = {r['id']: r for r in A['pieces']}
SIGN = os.path.join(C.W5, 'staging-p0', 'fbx', 'SM_W05_SignBlade.fbx'); d = K.read(SIGN); g = [n for n in d['top'] if n.name == 'Objects'][0].one('Geometry')
objs = [n for n in d['top'] if n.name == 'Objects'][0]; slots = [K.value(m.props[1]).split(b'\x00')[0].decode() for m in objs.find('Material')]
V = K.value(g.one('Vertices').props[0]).reshape(-1, 3); PVI = K.value(g.one('PolygonVertexIndex').props[0]); cor = np.where(PVI < 0, -PVI - 1, PVI).reshape(-1, 3); MI = K.value(g.one('LayerElementMaterial').one('Materials').props[0])
ln = g.one('LayerElementNormal'); NN = K.value(ln.one('Normals').props[0]).reshape(-1, 3); NC = (NN[K.value(ln.one('NormalsIndex').props[0])] if any(k.name == 'NormalsIndex' for k in ln.kids) else NN).reshape(-1, 3, 3)
face = {}
for f in range(len(cor)):                                                             # authored normals (not the cross product: raw -> UE swaps two axes)
    n = NC[f].mean(0)[[1, 0, 2]]; P = V[cor[f]][:, [1, 0, 2]]; a = np.linalg.norm(np.cross(P[1] - P[0], P[2] - P[0])) / 2
    out = float(np.dot(np.round(n), P.mean(0))) > 3.5                                # outside the 6 cm dark blade = visible; the inset's back face is buried
    k = (slots[MI[f]], tuple(np.round(n).astype(int).tolist()), out); face[k] = face.get(k, 0) + a
big = {k: round(v) for k, v in face.items() if v > 1000}; accent = [k[1] for k in big if k[0] == 'MI_W05_GreyAccent' and k[2]]; assert len(accent) == 1, big
MIA = os.path.join(CT, 'Station434', 'Materials', 'MI_W05_GreyAccent.uasset'); raw = open(MIA, 'rb').read(); refs = sorted(set(x.decode() for x in re.findall(rb'/Game/[A-Za-z0-9_/]+', raw)))
atlas = [os.path.relpath(os.path.join(r, f), CT) for r, _, fs in os.walk(CT) for f in fs if 'SignAtlas' in f or f.startswith('MI_W05P1')]
OUT = {'schema': 'w06-hall-signage/1', 'assembly': {'path': C.rel(ASM), 'sha256': C.sha(ASM), 'pieces': len(A['pieces'])}, 'mesh': {'asset': '/Game/Station434/Meshes/SM_W05_SignBlade', 'importedFrom': C.rel(SIGN), 'sha256': C.sha(SIGN),
       'uassetSha256': C.sha(os.path.join(CT, 'Station434', 'Meshes', 'SM_W05_SignBlade.uasset')), 'slots': slots, 'largeFacesCm2': {'%s %s %s' % (k[0], k[1], 'dark blade face' if k[0] == 'MI_W05_GreyDark' else ('visible panel' if k[2] else 'buried in the blade')): v for k, v in big.items()}},
       'faceMaterial': {'asset': '/Game/Station434/Materials/MI_W05_GreyAccent', 'sha256': C.sha(MIA), 'references': refs, 'note': 'parent M_Industrial has no texture parameter: the face is one flat colour'},
       'signAtlasInstalled': atlas, 'signs': {}}
for sid, place in (('industrial_exchange/interior/021', 'over the corridor doorway on the hall south wall (door X +-218, head Z 136)'), ('industrial_exchange/interior/022', 'over the two trade counters (counter front Y 10950)')):
    r = rows[sid]; M = np.array([r['xAxisUe'], r['yAxisUe'], r['zAxisUe']]).T; n = M @ np.array(accent[0]); z = r['locationUeCm'][2]
    OUT['signs'][sid] = {'locationUeCm': r['locationUeCm'], 'where': place, 'faceZRangeCm': [z - 22, z + 22], 'textOrGraphic': 'none - a plain light-ochre panel (MI_W05_GreyAccent) in a dark frame; no text, arrow, icon or atlas',
                         'readableFaceNormalUe': n.round(3).tolist(), 'readsFrom': 'the hall (+Y side), looking back toward the corridor' if n[1] > 0.5 else 'the entrance (-Y side), looking toward the counters', 'backFace': 'dark frame only'}
ids = sorted(rows); SRC = open(os.path.join(RT, 'WayfarerStationInterior.cpp'), encoding='utf-8').read().splitlines(); ECO = open(os.path.join(RT, 'WayfarerEconomy.cpp'), encoding='utf-8').read().splitlines(); SES = open(os.path.join(RT, 'WayfarerSession.cpp'), encoding='utf-8').read().splitlines()
line = lambda L, s: next(i + 1 for i, t in enumerate(L) if s in t)
OUT['supplyWindow'] = {'sign023': 'absent from the industrial assembly (the North Star row outer_hub/interior/023 over the supply window is not copied)', 'sign023Present': any(i.endswith('/023') for i in ids),
                       'opening': {'id': 'industrial_exchange/interior/p00', 'asset': rows['industrial_exchange/interior/p00']['asset'], 'locationUeCm': rows['industrial_exchange/interior/p00']['locationUeCm'], 'reads': 'blank wall panel, no text'},
                       'behindBlank': {'id': 'industrial_exchange/interior/009', 'asset': rows['industrial_exchange/interior/009']['asset'], 'note': 'the supply booth stays behind the blank and is not visible from the hall'}}
OUT['runtime'] = {'supplyPoint': {'file': 'WayfarerStationInterior.cpp', 'line': line(SRC, 'station_supply'), 'fact': 'station_supply is resolved only when !Industrial: no supply interaction at the industrial port'},
                  'tradePoint': {'file': 'WayfarerStationInterior.cpp', 'line': line(SRC, 'station_trade'), 'fact': 'station_trade (-316, 10901, -65) facing -Y for both sites'},
                  'refit': {'file': 'WayfarerEconomy.cpp', 'line': line(ECO, '本站没有改装设施'), 'fact': 'refit rejected at the industrial port'},
                  'orders': {'file': 'WayfarerSession.cpp', 'line': line(SES, '本站暂不提供委托'), 'fact': 'contracts rejected at the industrial port'}}
OUT['verdict'] = '无需修改'
OUT['why'] = 'Neither sign carries text or a graphic, so neither claims supply, manufacturing or berth service; the supply sign 023 is not in the industrial assembly and the opening is a blank; the runtime offers only the trade point here.'
OUT['watch'] = 'Both signs share the North Star mesh and MI_W05_GreyAccent. If the WORLD-05 candidate-material-p1 sign atlas (回船 / 服务 / 补给 rows) is ever installed on those shared assets, the industrial port inherits it; that would need a private sign instance for industrial_exchange then, not now.'
assert not OUT['supplyWindow']['sign023Present'] and not atlas and not any(x for x in refs if 'Texture' in x or '/T_' in x)
C.jd(OUT, os.path.join(W, 'signage-check.json')); print('H0_SIGNS', OUT['verdict'], {k: (v['readableFaceNormalUe'], v['readsFrom']) for k, v in OUT['signs'].items()})
