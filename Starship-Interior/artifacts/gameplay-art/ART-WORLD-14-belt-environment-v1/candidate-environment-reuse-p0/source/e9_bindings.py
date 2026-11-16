# ART-WORLD-14 candidate-environment-reuse-p0 (Claude, MAIN585, contract ART-WORLD-14-environment-material-reuse-main585.json): the binding table that reuses the two accepted
# private rock looks (RockC MAIN579 / RockMain MAIN583: UV0-only mesh + private macro + instance of the MAIN578 two-scale parent) on exactly the 14 RockC + 8 RockMain
# instances of environment571. No new mesh, texture or triangle. Per instance only DetailTiling / SecondTiling change, so the photo detail keeps its 3 m / 7.5 m period at the
# instance's own scale: tiling = uvMetresPerUnit * scale / period. The macro map stays at UV0 x 1 and therefore scales with the rock (stated per instance in the check).
# Everything is derived here from environment571.json and the two frozen packages, then compared with engineering's pre-filled reuse-inputs.json (must agree).
# Usage: python e9_bindings.py <out dir>
import sys, os, json, hashlib
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.dont_write_bytecode = True; sys.path.insert(0, HERE); import k6_fbxio as F
OUT = sys.argv[1]; os.makedirs(os.path.join(OUT, 'data'), exist_ok=True); os.makedirs(os.path.join(OUT, 'reports'), exist_ok=True)
GAME = os.path.abspath(os.path.join(HERE, '..', '..', '..', '..', '..')); LAB = os.path.join(GAME, 'Starship-Unreal-Lab'); GA = os.path.join(GAME, 'Starship-Interior', 'artifacts', 'gameplay-art')
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest(); jl = lambda p: json.load(open(p, encoding='utf-8-sig')); rel = lambda p: os.path.relpath(p, GAME).replace(os.sep, '/')
ap = lambda p: p if os.path.isabs(p) else os.path.join(GAME, *p.split('/'))
CONP = os.path.join(LAB, 'Docs', 'ArtContracts', 'ART-WORLD-14-environment-material-reuse-main585.json'); CT = jl(CONP)
for k in ('inputs', 'views', 'baselineReview'): assert sha(CT[k]['path']) == CT[k]['sha256'], k
assert os.path.normcase(os.path.join(CT['authorRoot'], CT['sourceDirectory'])) == os.path.normcase(HERE)
RI = jl(CT['inputs']['path']); assert sha(RI['layout']['path']) == RI['layout']['sha256']; LAY = jl(RI['layout']['path']); ENV = {i['id']: i for i in LAY['instances']}; PER = RI['detailPeriodsMetres']; assert PER == [3.0, 7.5]
REVIEW = jl(CT['baselineReview']['path']); assert REVIEW['status'] == 'accepted-installed-desktop'
checks = {}; models = {}
def geom(path):
    g = [k for k in [x for x in F.read(path)['top'] if x.name == 'Objects'][0].kids if k.name == 'Geometry'][0]; ar = lambda nd: F.value(nd.props[0]); ln = g.one('LayerElementNormal')
    return {'v': ar(g.one('Vertices')), 'i': ar(g.one('PolygonVertexIndex')), 'n': ar(ln.one('Normals')), 'ni': ar(ln.one('NormalsIndex')) if ln.find('NormalsIndex') else np.zeros(0),
            'uv': ar(g.one('LayerElementUV').one('UV'))[ar(g.one('LayerElementUV').one('UVIndex')).repeat(2) * 2 + np.tile([0, 1], len(ar(g.one('LayerElementUV').one('UVIndex'))))]}
OLDFBX = {'RockC': os.path.join(GA, 'ART-WORLD-13-belt-mine-rocks-v1', 'candidate-rocks-p0', 'fbx', 'SM_W04_Mine_RockC.fbx'), 'RockMain': os.path.join(GA, 'ART-WORLD-13-belt-mine-rocks-v1', 'candidate-rocks-p0', 'fbx', 'SM_W04_Mine_RockMain.fbx')}
for name, m in RI['models'].items():                                                    # the two accepted looks: every referenced file by SHA, recipe values read from the frozen packages
    for r_ in [m['sourceFBX'], m['package'], m['recipe'], m['macro']] + m['nativeFiles'] + m['photos']: assert sha(ap(r_['path'])) == r_['sha256'], r_['path']
    rc = jl(m['recipe']['path']); assert rc['uvMetresPerUnit'] == m['uvMetresPerUnit'] and rc['scalarsKeptAtParentDefault'] == m['unchangedScalars'] and rc['fixedGraphConstants'] == m['graphConstants']
    assert rc['physicalScale']['detailPeriodM'] == PER[0] and rc['physicalScale']['secondPeriodM'] == PER[1]
    assert abs(rc['scalarOverrides']['DetailTiling'] - m['uvMetresPerUnit'] / PER[0]) < 1e-3 and abs(rc['scalarOverrides']['SecondTiling'] - m['uvMetresPerUnit'] / PER[1]) < 1e-3
    a, b = geom(OLDFBX[name]), geom(m['sourceFBX']['path'])                               # swapping the visible mesh keeps the shape: same vertices / indices / normals, only UV0 differs
    same = {k: bool(a[k].shape == b[k].shape and np.array_equal(a[k], b[k])) for k in ('v', 'i', 'n', 'ni')}; assert all(same.values()) and not (a['uv'].shape == b['uv'].shape and np.array_equal(a['uv'], b['uv']))
    models[name] = {'S': m['uvMetresPerUnit'], 'mesh': m['nativeMesh'], 'material': m['nativeMaterial'], 'oldFbxSha256': sha(OLDFBX[name]), 'recipe': rc}
    checks['model ' + name] = {'acceptedMesh': m['nativeMesh'], 'acceptedMaterial': m['nativeMaterial'], 'uvMetresPerUnit': m['uvMetresPerUnit'], 'package': {'path': rel(m['package']['path']), 'sha256': m['package']['sha256']},
                               'referencedFilesBySha': len([m['sourceFBX'], m['package'], m['recipe'], m['macro']] + m['nativeFiles'] + m['photos']), 'geometryIdenticalToFinish568Source': same, 'onlyUv0Differs': True,
                               'macroSlabM': rc['macroHeightField']['slabsM'], 'macroGrooveWidthM': rc['macroHeightField']['groove']['widthM'], 'macroMetresPerTexelAtScale1': rc['physicalScale']['macroMetresPerTexel']}
want = sorted(i for i, e in ENV.items() if e['mesh'] in models); rest = sorted(i for i, e in ENV.items() if e['mesh'] not in models)
got = [i['id'] for i in RI['instances']]; assert sorted(got) == want and len(got) == len(set(got)) == 22 and sorted(RI['unaffectedIds']) == rest and len(rest) == 39
rows = []; per = []
for inp in RI['instances']:
    e = ENV[inp['id']]; md = models[e['mesh']]; S = md['S']; sc = e['scale']
    assert inp['current'] == e and inp['mesh'] == e['mesh'] and inp['scale'] == sc and e['sourceSHA'] == md['oldFbxSha256'] and e['material'].endswith('/MI_W13_RockMass') and e['asset'].endswith('/Finish568/Meshes/SM_W04_Mine_' + e['mesh'])
    ax = np.array([e['xAxisUe'], e['yAxisUe'], e['zAxisUe']]); assert np.allclose(ax @ ax.T, np.eye(3), atol=2e-6) and np.linalg.det(ax) > 0      # rigid placement: one uniform scale, no shear / mirror
    dt, st = S * sc / PER[0], S * sc / PER[1]; assert abs(dt - inp['DetailTiling']) < 1e-6 and abs(st - inp['SecondTiling']) < 1e-6, inp['id']
    assert inp['visualAsset'] == md['mesh'] and inp['material'] == md['material'] and inp['rollback'] == {'visualAsset': e['asset'], 'material': e['material']}
    rows.append({'id': e['id'], 'mesh': e['mesh'], 'visualAsset': md['mesh'], 'material': md['material'], 'DetailTiling': round(dt, 6), 'SecondTiling': round(st, 6), 'rollback': {'visualAsset': e['asset'], 'material': e['material']}})
    per.append({'id': e['id'], 'mesh': e['mesh'], 'layer': e['layer'], 'scale': sc, 'componentTag': inp['componentTag'], 'metresPerUvUnit': round(S * sc, 3), 'detailPeriodM': round(S * sc / dt, 6), 'secondPeriodM': round(S * sc / st, 6),
                'macroMetresPerTexel': round(S * sc / 1024, 3), 'macroSlabM': round(md['recipe']['macroHeightField']['slabsM'] * sc, 1), 'macroGrooveWidthM': round(md['recipe']['macroHeightField']['groove']['widthM'] * sc, 2),
                'currentAsset': e['asset'], 'currentSourceSha256': e['sourceSHA'], 'engineeringInputAgrees': True})
BIND = {'task': 'MAIN585', 'instances': rows}
json.dump(BIND, open(os.path.join(OUT, 'data', 'reuse-bindings.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
sc_ = lambda mesh: [p['scale'] for p in per if p['mesh'] == mesh]
CHK = {'schema': 'e9-check/1', 'task': 'MAIN585', 'allPass': True, 'contract': {'path': rel(CONP), 'sha256': sha(CONP)}, 'inputs': {k: {'path': rel(CT[k]['path']), 'sha256': CT[k]['sha256']} for k in ('inputs', 'views', 'baselineReview')},
       'layout': {'path': rel(RI['layout']['path']), 'sha256': RI['layout']['sha256']},
       'mapping': {'instances': len(rows), 'byMesh': {m: len(sc_(m)) for m in models}, 'idsExactlyTheRockCAndRockMainOfEnvironment571': True, 'noOmissionNoExtra': True, 'unaffectedRockBAndBoulder': len(rest), 'schemaKeysPerInstance': sorted(rows[0]),
                   'rollbackEqualsCurrentBinding': True, 'tilingRule': 'DetailTiling = uvMetresPerUnit * scale / 3.0, SecondTiling = uvMetresPerUnit * scale / 7.5 (derived here, equal to engineering reuse-inputs within 1e-6)',
                   'onlyScalarsChanged': ['DetailTiling', 'SecondTiling'], 'otherScalarsAndGraphConstants': 'as the accepted instances (unchangedScalars / graphConstants of reuse-inputs equal the frozen recipes)'},
       'models': {k[6:]: v for k, v in checks.items()}, 'placements': {'rigidUniformScale': True, 'note': 'every instance axis triple is orthonormal and right-handed, so one scale factor per instance describes the metric stretch of UV0'},
       'scaleRange': {m: [min(sc_(m)), max(sc_(m))] for m in models},
       'macroFollowsScale': {'rule': 'the macro map stays at UV0 x 1, so its slabs / grooves / tone regions are multiplied by the instance scale; only the photo detail is held at 3 m / 7.5 m',
                             'slabMRange': [min(p['macroSlabM'] for p in per), max(p['macroSlabM'] for p in per)], 'grooveWidthMRange': [min(p['macroGrooveWidthM'] for p in per), max(p['macroGrooveWidthM'] for p in per)],
                             'macroMetresPerTexelRange': [min(p['macroMetresPerTexel'] for p in per), max(p['macroMetresPerTexel'] for p in per)]},
       'budget': {'newMeshes': 0, 'newTextures': 0, 'addedTriangles': 0, 'additionalTextureMipMiB': 0, 'transientMaterialInstances': len(rows), 'texturesPerMaterial': 4, 'samplesPerMaterial': 7}, 'perInstance': per,
       'installed': False, 'unrealVerified': False, 'gpuVerified': False}
json.dump(CHK, open(os.path.join(OUT, 'reports', 'check.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
print('E9_BINDINGS', len(rows), CHK['mapping']['byMesh'], 'scale', CHK['scaleRange'], 'slab', CHK['macroFollowsScale']['slabMRange'], 'groove', CHK['macroFollowsScale']['grooveWidthMRange'], 'm/texel', CHK['macroFollowsScale']['macroMetresPerTexelRange'])
