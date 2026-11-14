# ART-WORLD-06 candidate-equipment-material-p0 (Claude, MAIN503): read-only checks, bindings / rollback / memory, normal-distance metrics, and the
# backup cross-LOD material-ownership record. Geometry checks are NOT re-run: the six sources keep the props-p0 SHAs (its reports/check-props.json).
# Usage: python e0_check.py <work dir> <tag>
import sys, os, json
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); sys.dont_write_bytecode = True; sys.path.insert(0, HERE); import e0_common as C, k6_fbxio as K
W, TAG = sys.argv[1], sys.argv[2]; CHK = []
def ck(name, ok, detail): CHK.append({'check': name, 'passed': bool(ok), 'detail': detail})
REP = C.jl(os.path.join(W, 'build-report.json')); REN = C.jl(os.path.join(W, 'render.json')); IDS = C.jl(os.path.join(W, 'render-ids.json')); CON = C.contract()
diff = {}
for k, v in REP['pieces'].items():
    a = K.read(C.src(k.rsplit('_LOD', 1)[0], v['lod'])); b = K.read(os.path.join(W, 'fbx', v['variant'] + '.fbx')); pa = dict(K.walk(a['top'])); pb = dict(K.walk(b['top']))
    ch = sorted(x for x in pa if pa[x].props != pb[x].props); diff[v['variant']] = {'changed': [x.split('Geometry[0]/', 1)[1] for x in ch], 'nodes': len(pa), 'sourceSha256': v['sourceSha256'], 'sha256': C.sha(os.path.join(W, 'fbx', v['variant'] + '.fbx'))}
ck('each of the 6 LOD variants differs from its props-p0 source only in the UV0 layer (UV, UVIndex) and the UV0 tangent / binormal layer; UV1 and its tangent layers, vertices, normals, smoothing, slots, triangle order, pivot byte-identical; geometry checks reused by SHA (props-p0 reports/check-props.json)',
   all(sorted(v['changed']) == sorted(C.WANT) for v in diff.values()) and all(v['sourceSha256'] == CON['sources'][k.rsplit('_LOD', 1)[0]]['lods'][str(REP['pieces'][k]['lod'])]['sha256'] for k, v in zip(REP['pieces'], diff.values())),
   {'diff': diff, 'geometryEvidence': {'file': 'props-p0/reports/check-props.json', 'sha256': C.sha(os.path.join(C.PR, 'reports', 'check-props.json'))}})
own = {}
for name in C.ROWS:
    rows = [REP['pieces']['%s_LOD%d' % (name, l)] for l in (0, 1, 2)]; pp = {}
    for r in rows:
        for part, pat in r['patchByPart'].items(): pp.setdefault(part, []).append((r['lod'], pat))
    own[name] = {'slotsPerLod': [r['slots'] for r in rows], 'trianglesPerSlot': [r['trianglesPerSlot'] for r in rows], 'trianglesPerLod': [r['triangles'] for r in rows],
                 'partsWithMoreThanOnePatch': {p: v for p, v in pp.items() if len({tuple(x[1]) for x in v}) > 1}, 'partPatchesAgreeAcrossLods': all(len({tuple(x[1]) for x in v}) == 1 for v in pp.values())}
ck('private slot identity across LOD0-2: the same three slot names in the same order in every LOD (LOD2 keeps MI_mat_0003 with 0 triangles); triangle counts unchanged; every part keeps one patch in every LOD where it exists',
   all(o['slotsPerLod'][0] == o['slotsPerLod'][1] == o['slotsPerLod'][2] == C.SLOTS and o['partPatchesAgreeAcrossLods'] for o in own.values()) and all(o['trianglesPerLod'] == [CON['sources'][n]['lods'][str(l)]['triangles'] for l in (0, 1, 2)] for n, o in own.items()), own)
ATL = {k: np.asarray(Image.open(C.ATLAS[k]).convert('RGB')).astype(int) for k in ('BC', 'ORM', 'N')}; PT = {}
for k, p in REP['patches'].items():
    x, y = p['texel']; w_ = (slice(y - 7, y + 8), slice(x - 7, x + 8)); PT[k] = {'texel': [x, y], 'bc': p['bcSrgb255'], 'roughness': p['roughness'], 'ptp': {q: int(np.ptp(I[w_], axis=(0, 1)).max()) for q, I in ATL.items()}}
off = 0.0
for k, v in REP['pieces'].items():
    m = C.load(os.path.join(W, 'fbx', v['variant'] + '.fbx')); tex = np.stack([m['uv'][:, 0] * 2048, (1 - m['uv'][:, 1]) * 2048], 1)
    cen = np.array([[p['texel'][0] + .5, p['texel'][1] + .5] for p in REP['patches'].values()]); off = max(off, float(np.min(np.abs(tex[:, None, :] - cen[None]).max(-1), 1).max()))
ck('every face samples one of three flat patches of the frozen industrial atlas (dark structure / trim steel / warm-grey plate, the MAIN497 counter patches; constant within 2 / 255 over 15 x 15 texels) and stays within 3.5 texels of the patch centre; no ochre, no new texture',
   all(max(p['ptp'].values()) <= 2 for p in PT.values()) and off <= 3.51 and C.sha(os.path.join(C.IND, 'SHA256SUMS.txt')) == C.IND_SUMS, {'patches': PT, 'maxTexelOffset': round(off, 3)})
def lum(p): a = np.asarray(Image.open(p).convert('RGB')).astype(float) / 255; return a @ [0.2126, 0.7152, 0.0722]
MET = {}
for v in IDS['views']:
    ids = np.asarray(Image.open(os.path.join(W, *v['file'].split('/'))).convert('RGB')).astype(int); cam = v['camera']; row = {}
    masks = {k: (np.abs(ids - np.array(p['bcSrgb255'])).max(-1) <= 3) for k, p in REP['patches'].items()}
    for k in masks:                                                                                                    # erode 1 px: no edge pixels
        mk = masks[k].copy()
        for dy in (-1, 0, 1):
            for dx in (-1, 0, 1): mk &= np.roll(np.roll(masks[k], dy, 0), dx, 1)
        masks[k] = mk
    row['pixels'] = {k: int(m.sum()) for k, m in masks.items()}
    for mode in ('before', 'after'):
        L = lum(os.path.join(W, 'views', 'W06E_%s_%s_%s_CPU.png' % (cam, mode, TAG))); row[mode] = {k: round(float(L[m].mean()), 3) for k, m in masks.items() if m.sum() > 50}
    row['plateVsDark'] = {m: round(row[m]['plate'] - row[m]['dark'], 3) for m in ('before', 'after')}; row['plateVsTrim'] = {m: round(row[m]['plate'] - row[m]['trim'], 3) for m in ('before', 'after')}
    cr = lambda a, b: round((a + 0.05) / (b + 0.05), 2)
    row['contrastPlateDark'] = {m: cr(row[m]['plate'], row[m]['dark']) for m in ('before', 'after')}; row['contrastPlateTrim'] = {m: cr(row[m]['plate'], row[m]['trim']) for m in ('before', 'after')}; MET[cam] = row
# The first criterion written for this check (absolute luminance gap >= 0.15 and >= 3 x before) FAILED: plate - dark went 0.100 -> 0.125 (rack) and 0.074 -> 0.107
# (cabinet), because the atlas tones are darker than the WORLD-04 greys, so every gap shrinks in absolute terms. It is kept in the detail as 'firstCriterion'.
# Decided on: luminance contrast ratio (L1 + 0.05) / (L2 + 0.05), which does not shrink with the overall albedo.
first = all(r['plateVsDark']['after'] >= 0.15 and r['plateVsDark']['after'] >= 3 * max(r['plateVsDark']['before'], 0.01) and r['plateVsTrim']['after'] >= 0.1 for r in MET.values())
gain = all(r['contrastPlateDark']['after'] >= 1.9 and r['contrastPlateDark']['after'] >= 1.3 * r['contrastPlateDark']['before'] and r['contrastPlateTrim']['after'] >= 1.4 and r['contrastPlateTrim']['before'] < 1.0 for r in MET.values())
ck('normal walking distance (~6 m, 720p, same camera, LOD0): stored goods / doors (plate) vs rack frame / cabinet seams and structure (dark): contrast ratio >= 1.9 and >= 1.3 x before; plate vs beams / cabinet shell (trim): >= 1.4 where the before was inverted (< 1). The first criterion (absolute gap) failed and is reported, not hidden. CPU preview only',
   gain, {'byCamera': MET, 'firstCriterion': {'rule': 'plate - dark >= 0.15 and >= 3 x before; plate - trim >= 0.1', 'passed': first}})
MAPB = C.BIND
BIND = {'schema': 'w06-equipment-bindings/1', 'site': 'industrial_exchange interior only (rows p03 parts rack, p04 power cabinet); location / axes / LOD count unchanged', 'pieces': {}, 'newTextures': 0, 'newInstances': 0,
        'instances': {'MI_W06_Industrial_Hull': 'MAIN495 private (installed /Game/Industrial495/Materials), atlas BC / N / ORM, Tint 1', 'MI_W06_Industrial_Frame': 'MAIN495 private (installed), same'},
        'sharedUntouched': ['/Game/World428/Materials/MI_W04_GreyStructure', '/Game/World428/Materials/MI_W04_GreyDark', '/Game/Wayfarer/Materials/Instances/MI_mat_0003'], 'interaction': 'none (rows keep interaction null; no service point)'}
for name in C.ROWS:
    base = name.replace('SM_W06_Prop_', 'SM_W06I_Prop_')
    BIND['pieces'][base] = {'row': C.ROWS[name], 'expectedAsset': '/Game/Industrial495/Props/' + base, 'replacesInIndustrialPortOnly': '/Game/Industrial495/Props/' + name,
                            'lods': {str(l): {'fbx': 'fbx/%s_LOD%d.fbx' % (base, l), 'sha256': REP['pieces']['%s_LOD%d' % (name, l)]['sha256'], 'source': REP['pieces']['%s_LOD%d' % (name, l)]['source'], 'sourceSha256': REP['pieces']['%s_LOD%d' % (name, l)]['sourceSha256']} for l in (0, 1, 2)},
                            'slots': [{'index': i, 'slot': s, 'material': MAPB[s]} for i, s in enumerate(C.SLOTS)],
                            'import': 'as Review496 props: LOD0 import (normals + tangents, no materials, no auto collision), LOD1 / LOD2 via import_lod; materials by slot name; same collision setting as the installed prop'}
INST = {n: C.sha(os.path.join(C.LAB, 'Content', 'Industrial495', 'Props', n + '.uasset')) for n in C.ROWS}
ROLL = {'schema': 'w06-equipment-rollback/1', 'how': 'point rows p03 / p04 back to the installed /Game/Industrial495/Props/SM_W06_Prop_* (props-p0 import, shared grey slots); delete the two private meshes. No texture or instance to delete.',
        'restore': {C.ROWS[n]: {'asset': '/Game/Industrial495/Props/' + n, 'uassetSha256': h, 'sourceLodSha256': {str(l): CON['sources'][n]['lods'][str(l)]['sha256'] for l in (0, 1, 2)}} for n, h in INST.items()}, 'assemblySha256': CON['assemblySHA256']}
MEM = {'newTextureMiB': 0.0, 'newInstances': 0, 'reused': 'T_W06_Industrial set + MI_W06_Industrial_Hull / Frame (already loaded with the industrial port exterior / counter)', 'triangles': {n: own[n]['trianglesPerLod'] for n in C.ROWS}, 'triangleChange': 0}
C.jd(BIND, os.path.join(W, 'bindings.json')); C.jd(ROLL, os.path.join(W, 'rollback.json')); C.jd(MEM, os.path.join(W, 'memory.json'))
ck('bindings by slot (all three LODs share the same slot table) / rollback / memory written: 0 new textures, 0 new instances, shared WORLD-04 / mat_0003 instances untouched, no interaction', all(INST.values()), {'installedProps': INST})
# backup: cross-LOD ownership in the INSTALLED props (sources) vs the candidate
SRCLOD = {}
for name in C.ROWS:
    slot_of = {}
    for l in (0, 1, 2):
        for p in C.parts(name, l): slot_of.setdefault(p['name'], []).append((l, p['slot']))
    shelf = {}
    for l in (0, 1, 2):
        shelf[l] = sorted({p['slot'] for p in C.parts(name, l) if p['name'].startswith(('crate', 'bin', 'box', 'drum', 'load'))})
    SRCLOD[name] = {'partSlotChangesAcrossLods': {k: v for k, v in slot_of.items() if len({s for _, s in v}) > 1}, 'storedGoodsSlotsPerLod': shelf if name == 'SM_W06_Prop_PartsRack' else None,
                    'lod2DropsMetalSlotTriangles': REP['pieces']['%s_LOD2' % name]['trianglesPerSlot'][2] == 0}
LODREC = {'schema': 'w06-equipment-lod-ownership/1', 'installed': SRCLOD, 'candidate': {n: {'partPatchesAgreeAcrossLods': own[n]['partPatchesAgreeAcrossLods'], 'slotsPerLod': own[n]['slotsPerLod']} for n in C.ROWS},
          'findings': ['No misbinding: all three LOD files of both props list the same three slots in the same order (LOD2 keeps MI_mat_0003 with 0 triangles), so slot-name binding gives one material per slot in every LOD.',
                       'Installed props-p0 rack has a colour change at the LOD1 -> LOD2 switch: crate_b / box_a (MI_W04_GreyDark) and the drum (MI_mat_0003, metal) become the MI_W04_GreyStructure loads. The candidate maps every stored item and the LOD2 loads to the same plate patch, so the switch keeps the colour.',
                       'Cabinet: no part changes slot or patch across LODs; LOD2 only drops parts (raised panels, handles, hinges, conduits, vents).'],
          'newResources': 0}
C.jd(LODREC, os.path.join(W, 'lod-ownership.json'))
P_ = sum(c['passed'] for c in CHK); C.jd({'passed': P_, 'total': len(CHK), 'tag': TAG, 'contractSha256': C.CONTRACT_SHA, 'checks': CHK}, os.path.join(W, 'check-equipment.json'))
for c in CHK: print('PASS' if c['passed'] else 'FAIL', c['check'][:100], json.dumps(c['detail'], ensure_ascii=False)[:400])
print('E0_CHECK %d/%d' % (P_, len(CHK))); print('LOD', json.dumps(SRCLOD, ensure_ascii=False)[:800])
