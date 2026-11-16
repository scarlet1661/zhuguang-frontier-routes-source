# ART-WORLD-14 MAIN577 stage 3 backup (Claude, read-only): scale anchors around the central berth - the loading gantry belt_mine/000 and the row the contract
# names as ore storage, belt_mine/004. Reads the current World428 assembly (contract source, by SHA), the installed uasset files (SHA only), the frozen source FBX
# geometry as placed in the MAIN563 m1 scene (b4_gaps.load) and the existing MAIN577 r2 ordinary berth image (path / SHA only). No geometry, texture or render.
# Output: one source / SHA / dimension / view table. A discontinuity is only listed when a valid human or cargo reference exists in the normal view.
# Usage: python p7_anchors.py <m1 dir> <out json>
import sys, os, json, hashlib
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.dont_write_bytecode = True
M1, OUTJ = sys.argv[1:3]
GA = os.path.abspath(os.path.join(HERE, '..', '..')); GAME = os.path.abspath(os.path.join(GA, '..', '..', '..')); LAB = os.path.join(GAME, 'Starship-Unreal-Lab')
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest(); jl = lambda p: json.load(open(p, encoding='utf-8-sig')); rel = lambda p: os.path.relpath(p, GAME).replace(os.sep, '/')
CONP = os.path.join(LAB, 'Docs', 'ArtContracts', 'ART-WORLD-14-pad-supports-main577.json'); CT = jl(CONP)
for s in CT['sources']: assert sha(s['path']) == s['sha256'], s['path']
SRC = {s['path'] for s in CT['sources']}
ASMP = os.path.join(LAB, 'Content', 'World428', 'Data', 'assembly.json'); assert ASMP in SRC; ASM = jl(ASMP); PIECES = {r['id']: r for r in ASM['pieces']}
EQP = os.path.join(LAB, 'Automation', 'Evidence', 'Surface577', 'originals-equipment-for-claude.json'); assert EQP in SRC; EQ = jl(EQP)
sys.path.insert(0, os.path.join(GA, 'ART-WORLD-14-belt-environment-v1', 'source-backup-p0')); import b4_gaps as G
SCN, ROWS, GEO = G.load(M1)
SOURCES = {'belt_mine/000': os.path.join(GA, 'ART-WORLD-11-belt-mine-worksite-v1', 'candidate-main-p0', 'fbx', 'SM_W04_Mine_LoaderGantry.fbx'),
           'belt_mine/004': os.path.join(GA, 'ART-WORLD-11-belt-mine-worksite-v1', 'candidate-cutface-p0', 'fbx', 'SM_W04_Mine_CutFace.fbx')}
def uassets(asset):
    name = asset.rsplit('/', 1)[1]; out = []
    for sub in ('Placed', os.path.join('Finish563', 'Meshes')):
        p = os.path.join(LAB, 'Content', 'World428', sub, name + '.uasset')
        if os.path.exists(p): out.append({'path': rel(p), 'sha256': sha(p)})
    return out
img = [i for i in EQ['images'] if i['height'] == 720 and i['state'] == 'berth-connections-after'][0]; assert sha(img['path']) == img['sha256']
rows = []
for rid in ('belt_mine/000', 'belt_mine/004'):
    pr = PIECES[rid]; T = GEO[rid]; V = T.reshape(-1, 3); lo, hi = V.min(0), V.max(0); c = T.mean(1)
    rec = {'row': rid, 'contractRole': CT['backup']['target'], 'asset': pr['asset'], 'installedUassets': uassets(pr['asset']), 'sourceFbx': {'path': rel(SOURCES[rid]), 'sha256': sha(SOURCES[rid])},
           'locationUeCm': pr['locationUeCm'], 'boundsUeCm': pr['boundsUeCm'], 'sceneTriangles': int(len(T)), 'sizeM': ((hi - lo) / 100).round(2).tolist()}
    if rid == 'belt_mine/000':
        span = T[(np.abs(c[:, 0]) < 3000) & (c[:, 2] > 600)]; rec['clearUnderTopStructureM'] = round(float((span.reshape(-1, 3)[:, 2].min() - pr['locationUeCm'][2]) / 100), 2)
        rec['nearestPadEdgeM'] = round(float((lo[1] - 6000) / 100), 2); rec['what'] = 'gantry legs, top beam, hopper / chute (wear plates), rails; no stair, ladder, walkway, guardrail, door or container in the mesh'
    else:
        rec['what'] = 'SM_W04_Mine_CutFace: the natural cut rock face north of the crusher (MAIN563 cut-face retexture), not an ore store; the ore storage bins are belt_mine/010-012 (SM_W04_Mine_OreBin), visible right of the berth image'
    rows.append(rec)
REP = {'schema': 'p7-anchors/1', 'task': 'MAIN577 stage 3 backup (read-only)', 'contract': {'path': rel(CONP), 'sha256': sha(CONP)}, 'assembly': {'path': rel(ASMP), 'sha256': sha(ASMP)},
       'view': {'image': rel(img['path']), 'sha256': img['sha256'], 'state': img['state'], 'height': 720, 'source': 'MAIN577 r2 ordinary client (existing image, not re-rendered)'},
       'rows': rows,
       'humanOrCargoReferences': {'inView': [], 'checked': 'the berth image shows the parked ship, the gantry (left), the cut face and the ore bins (right); no person, door, hatch opening, stair, ladder, walkway, guardrail, crate or container is modelled at the berth, and the hold units (24 U) have no in-scene size'},
       'discontinuities': [], 'decision': 'none recorded: no valid human or cargo reference in the normal berth view, so no access / guardrail / cargo-scale discontinuity can be established; industrial size alone is not a mismatch (contract stop rule). No remodel, no diagram.',
       'dataNote': 'the contract calls belt_mine/004 ore storage; the current assembly row 004 is SM_W04_Mine_CutFace (the cut rock face). Recorded as found, nothing changed.', 'newGeometry': 0, 'newTextures': 0, 'newRenders': 0}
json.dump(REP, open(OUTJ, 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
for r in rows: print(r['row'], r['asset'], r['sizeM'], r.get('clearUnderTopStructureM'), r.get('nearestPadEdgeM'), [u['sha256'][:8] for u in r['installedUassets']])
