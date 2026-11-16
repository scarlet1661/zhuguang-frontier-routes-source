# ART-WORLD-11 candidate-connections-p1 (Claude, MAIN577 backup): freeze once - the two j5 FBX (conveyor 001, crusher 002), binding.json (replacement / slots / query /
# joints / rollback), the build / Blender / render reports and the one berth-wide CPU pair. Usage: python j5_package.py <work dir>
import sys, os, json, hashlib
HERE = os.path.dirname(os.path.abspath(__file__)); sys.dont_write_bytecode = True; sys.path.insert(0, HERE); import w6_freeze as WF
WORK = sys.argv[1]; GAME = os.path.abspath(os.path.join(HERE, '..', '..', '..', '..', '..')); LAB = os.path.join(GAME, 'Starship-Unreal-Lab')
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest(); jl = lambda p: json.load(open(p, encoding='utf-8-sig')); rel = lambda p: os.path.relpath(p, GAME).replace(os.sep, '/')
CONP = os.path.join(LAB, 'Docs', 'ArtContracts', 'ART-WORLD-14-surface-readability-main577.json'); CT = jl(CONP); BK = CT['backup']; O = BK['output']
PKG = os.path.join(O['root'], O['candidate']); assert os.path.normcase(os.path.join(O['root'], O['source'])) == os.path.normcase(HERE)
TOP = WF.guard_top(LAB, ['## MAIN577'])
REP = jl(os.path.join(WORK, 'build-report.json')); CHK = jl(os.path.join(WORK, 'check-blender.json')); RR = jl(os.path.join(WORK, 'views', 'render-report.json'))
assert REP['contract']['sha256'] == sha(CONP) and CHK['allPass'] and REP['coplanar']['overlapsOver1mm2'] == 0 and not REP['joints']['unexpected'] and set(RR['views']) == {'berth-wide'}
assert REP['totals']['addedTriangles'] <= BK['limits']['extraTrianglesTotalMax']
for p in REP['pieces'].values(): assert sha(os.path.join(WORK, *p['fbx'].split('/'))) == p['sha256'] and p['sourcePolygonsKeptExactly'] and p['outsideEnvelopeMaxCm'] < 1e-6
binding = {'schema': 'j5-binding/1', 'task': 'MAIN577 backup', 'contract': {'path': rel(CONP), 'sha256': sha(CONP)},
           'pieces': [{'row': row, 'mesh': p['mesh'], 'installedAsset': p['installedAsset'], 'candidateAsset': '/Game/World428/Surface577/Meshes/' + p['mesh'], 'fbx': p['fbx'], 'fbxSha256': p['sha256'],
                       'source': p['source'], 'triangles': '%d -> %d (+%d)' % (p['trianglesBefore'], p['trianglesAfter'], p['added']), 'transform': 'unchanged (same pivot / node; members inside the original envelope)',
                       'slots': [{'index': 0, 'slot': 'MI_W04_GreyStructure', 'material': BK['materialBinding']['MI_W04_GreyStructure']}, {'index': 1, 'slot': 'MI_W04_GreyDark', 'material': BK['materialBinding']['MI_W04_GreyDark']}],
                       'members': p['members']} for row, p in REP['pieces'].items()],
           'newTextures': 0, 'privateMaterialInstances': 0, 'query': 'old query components unchanged; only the Finish563 visual layer is replaced (new members are visual; engineering decides any query)',
           'joints': REP['joints'], 'rollback': 'point belt_mine/001 and /002 visuals back to /Game/World428/Finish563/Meshes/ (the installed meshes); query untouched'}
json.dump(binding, open(os.path.join(WORK, 'binding.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
files = {'binding.json': os.path.join(WORK, 'binding.json')}
for p in REP['pieces'].values(): files[p['fbx']] = os.path.join(WORK, *p['fbx'].split('/'))
for s in ('before', 'after'): files['views/J5B_berth-wide_%s.png' % s] = os.path.join(WORK, 'views', 'J5B_berth-wide_%s.png' % s)
for f in ('build-report.json', 'check-blender.json'): files['reports/' + f] = os.path.join(WORK, f)
files['reports/render-report.json'] = os.path.join(WORK, 'views', 'render-report.json')
SRC = ['j5_build.py', 'j5_render.py', 'j5_check_bl.py', 'j5_package.py', 'k6_fbxio.py', 'w6_freeze.py', 'j5_README_connections.md']
for f in SRC: files['source/' + f] = os.path.join(HERE, f)
man = {'package': 'ART-WORLD-11-belt-mine-worksite-v1/candidate-connections-p1', 'task': 'MAIN577 backup (Claude)', 'attempt': '1 of 2 (stopped: visible frame / joint gain at the berth camera)', 'artRequestsTop': TOP,
       'artRequestsSha256': sha(os.path.join(LAB, 'Docs', 'ArtRequests.md')), 'contract': {'path': rel(CONP), 'sha256': sha(CONP)},
       'sourceDirectory': 'ART-WORLD-11-belt-mine-worksite-v1/source-connections-p1', 'sourceSha256': {f: sha(os.path.join(HERE, f)) for f in SRC},
       'budget': {'addedTriangles': '%d / %d' % (REP['totals']['addedTriangles'], BK['limits']['extraTrianglesTotalMax']), 'newTextures': 0, 'privateMIs': '0 / %d' % BK['limits']['privateMaterialInstancesMax']},
       'cpuPairs720': '1 / %d' % CT['stops']['backupCpuPairs720Max'], 'installed': False, 'unrealVerified': False, 'gpuVerified': False, 'cpuPreviewOnly': True}
h, n = WF.freeze(PKG, files, man, os.path.join(HERE, 'j5_README_connections.md'))
print('FROZEN', PKG, 'SHA256SUMS', h, 'files', n)
