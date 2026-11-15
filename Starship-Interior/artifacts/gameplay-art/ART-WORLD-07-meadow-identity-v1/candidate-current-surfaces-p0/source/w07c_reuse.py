# ART-WORLD-07 candidate-current-surfaces-p0, backup (Claude, MAIN531): read-only replacement / reuse table for the current meadow FreightCore region
# (the selected part and the visible pool parts that touch it): source node -> FBX node -> native mesh path / file SHA -> material slots -> who else
# uses the same source mesh or the same material slot in other ports (SourceData/RuntimeWorld ship.json parts). Explains why the change must bind a
# meadow-only private MI. Ambiguities stay listed as gaps. No render, no geometry test. Usage: python w07c_reuse.py <visibility.json> <out json>
import sys, os, json, hashlib
HERE = os.path.dirname(os.path.abspath(__file__)); GA = os.path.abspath(os.path.join(HERE, '..', '..')); GAME = os.path.abspath(os.path.join(GA, '..', '..', '..')); LAB = os.path.join(GAME, 'Starship-Unreal-Lab')
VISF, OUT = sys.argv[1], sys.argv[2]; jl = lambda p: json.load(open(p, encoding='utf-8-sig')); sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
POOL = {p['id']: p for p in jl(os.path.join(LAB, 'Automation', 'Evidence', 'Meadow531', 'current-parts.json'))['parts']}
SHIPJ = jl(os.path.join(LAB, 'SourceData', 'RuntimeWorld', 'ship.json')); SP = {p['id']: p for p in SHIPJ['parts']}; MAN = {p['id']: p for p in jl(os.path.join(LAB, 'SourceData', 'RuntimeWorld', 'import-manifest.json'))['parts']}
VIS = jl(VISF); visible = {k for f in VIS['frames'].values() for k in f['parts']}
region = ['wpart_01464'] + sorted(k for k in visible if k in POOL and k != 'wpart_01464' and POOL[k]['fbx']['path'] == POOL['wpart_01464']['fbx']['path'] or (k in POOL and k.startswith('wpart_014') and k in visible and k != 'wpart_01464'))
port = lambda pid: (SP[pid]['sourceId'].split('/')[1] if SP.get(pid, {}).get('sourceId', '').startswith('world/') and len(SP[pid]['sourceId'].split('/')) > 2 else SP.get(pid, {}).get('sourceId', ''))
bymesh, bymat = {}, {}
for p in SHIPJ['parts']:
    if p.get('mesh'): bymesh.setdefault(p['mesh'], []).append(p['id'])
    for m in p.get('materials', []): bymat.setdefault(m, []).append(p['id'])
rows = []
for pid in dict.fromkeys(region):
    p = POOL[pid]; nf = os.path.join(GAME, *p['nativeFile']['path'].split('/')); same_mesh = [q for q in bymesh.get(p['sourceMesh'], []) if q != pid]
    slot_users = {s: {'parts': len(bymat.get(s, [])), 'ports': sorted({port(q) for q in bymat.get(s, [])})} for s in p['slots']}
    rows.append({'id': pid, 'selected': pid == 'wpart_01464', 'sourceId': p['sourceId'], 'sourceMesh': p['sourceMesh'], 'fbx': p['fbx'], 'fbxNode': p['fbxNode'], 'nativeAsset': p['nativeAsset'],
                 'nativeFile': {'path': p['nativeFile']['path'], 'sha256': p['nativeFile']['sha256'], 'presentAndMatching': os.path.exists(nf) and sha(nf) == p['nativeFile']['sha256']},
                 'slots': p['slots'], 'sameSourceMeshElsewhere': [{'id': q, 'sourceId': SP[q]['sourceId']} for q in same_mesh], 'slotUsers': slot_users,
                 'binding': 'meadow-only private MI on this mesh asset (the slot material is shared by %d parts in %s)' % (slot_users[p['slots'][0]]['parts'], ', '.join(slot_users[p['slots'][0]]['ports'])) if pid == 'wpart_01464' else 'unchanged (read-only context)'})
gaps = ['ship.json lists the source prefab nodes; whether the native import merged any identical meshes into one asset is not visible from source data (each pool part has its own native .uasset here)',
        'the native material instance currently bound to wmat_0001 on this asset is not recorded in the MAIN531 inputs - engineering confirms it before swapping to MI_W07_Meadow_FreightCore',
        'function of the adjoining wmat_0004 slabs (wpart_01475 / 01480 / 01481 / 01483 / 01485) is not stated in source names - left untouched as possible doors']
res = {'schema': 'w07c-reuse/1', 'region': list(dict.fromkeys(region)), 'rows': rows, 'rollback': 'rebind slot 0 of /Game/Wayfarer/Runtime/World/Meshes/batch_008_wpart_01464 to its previous material and re-import the original batch_008.fbx node (SHA 397fd05d...) - or simply keep the original asset; no other asset is touched',
       'instanceOnlyIntegration': 'import fbx/batch_008.fbx node wpart_01464 only (UV0 + its tangents changed), create MI_W07_Meadow_FreightCore from M_C03_Exterior with the two textures, assign it to slot 0 of that single mesh asset; shared materials stay as they are', 'gaps': gaps}
json.dump(res, open(OUT, 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
for r in rows: print(r['id'], r['selected'], r['sourceMesh'], 'sameMesh', len(r['sameSourceMeshElsewhere']), 'slots', {k: (v['parts'], v['ports'][:6]) for k, v in r['slotUsers'].items()}, r['nativeFile']['presentAndMatching'])
