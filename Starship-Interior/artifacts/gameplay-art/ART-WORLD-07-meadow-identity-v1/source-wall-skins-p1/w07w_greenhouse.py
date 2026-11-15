# ART-WORLD-07 candidate-wall-skins-p0, backup (Claude, MAIN533): read-only map of the CURRENT three meadow greenhouse shells / glazed roof strips
# (Meadow533/greenhouse-seeds.json, 24 parts) - source id -> FBX -> native mesh path / file SHA -> slot -> native MI path / SHA -> role - and the
# recovery-state chain: what the original generator (Starship-Interior/src/meadow_station.gd) switched, what the export baked, and whether any Unreal
# runtime code drives it now (text search over the runtime sources; every hit and the searched scope are recorded). Reuses the MAIN531 visibility
# data (no new render). No asset, material or state change. Usage: python w07w_greenhouse.py <visibility.json> <out json>
import sys, os, json, hashlib, glob, re
HERE = os.path.dirname(os.path.abspath(__file__)); GA = os.path.abspath(os.path.join(HERE, '..', '..')); GAME = os.path.abspath(os.path.join(GA, '..', '..', '..')); LAB = os.path.join(GAME, 'Starship-Unreal-Lab')
VISF, OUT = sys.argv[1], sys.argv[2]; jl = lambda p: json.load(open(p, encoding='utf-8-sig')); sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
SEEDS = jl(os.path.join(LAB, 'Automation', 'Evidence', 'Meadow533', 'greenhouse-seeds.json')); RW = os.path.join(LAB, 'SourceData', 'RuntimeWorld'); MAN = jl(os.path.join(RW, 'import-manifest.json')); MAT = {m['id']: m for m in MAN['materials']}
SHIPJ = jl(os.path.join(RW, 'ship.json')); VIS = jl(VISF); GD = os.path.join(GAME, 'Starship-Interior', 'src', 'meadow_station.gd')
def line(path, pat):
    for i, l in enumerate(open(path, encoding='utf-8'), 1):
        if pat in l: return i
ROLE = {'wmat_0015': 'greenhouse shell (Industrial Finish 858b87)', 'wmat_0016': 'glazed roof strip, generator "lit" state (657b60, emission c4b986 x 0.55)', 'wmat_0017': 'glazed roof strip, generator "dim" state (35473e, emission x 0.04) - bay 3, the recovery-driven bay'}
rows = []
for p in SEEDS['parts']:
    batch = p['fbx'].replace('.fbx', ''); mesh = os.path.join(LAB, 'Content', 'Wayfarer', 'Runtime', 'World', 'Meshes', '%s_%s.uasset' % (batch, p['id'])); s = p['slots'][0]
    mi = os.path.join(LAB, 'Content', 'Wayfarer', 'Runtime', 'World', 'Materials', 'MI_%s.uasset' % s); m = MAT[s]
    rows.append({'id': p['id'], 'sourceId': p['sourceId'], 'fbx': 'SourceData/RuntimeWorld/FBX/' + p['fbx'], 'nativeMesh': '/Game/Wayfarer/Runtime/World/Meshes/%s_%s' % (batch, p['id']), 'nativeMeshFile': {'exists': os.path.exists(mesh), 'sha256': sha(mesh) if os.path.exists(mesh) else None},
                 'slot': s, 'nativeMI': '/Game/Wayfarer/Runtime/World/Materials/MI_%s' % s, 'nativeMIFile': {'exists': os.path.exists(mi), 'sha256': sha(mi) if os.path.exists(mi) else None},
                 'sourceColour': [round(m['color'][c] * 255) for c in 'rgb'], 'sourceEmission': [round(m['emission'][c], 3) for c in 'rgb'], 'role': ROLE[s], 'boundsWorldCm': [p['boundsMin'], p['boundsMax']],
                 'visiblePx(MAIN531 frames)': {f: VIS['frames'][f]['parts'].get(p['id'], {}).get('px', 0) for f in VIS['frames']}})
label = [l for l in SHIPJ['labels'] if '三号温室' in l['text']][0]; lmi = os.path.join(LAB, 'Content', 'Wayfarer', 'Runtime', 'World', 'Materials', 'MI_label_%s.uasset' % label['id'])
PRIV = os.path.join(LAB, 'Plugins', 'WayfarerRuntime', 'Source', 'WayfarerRuntime'); PAT = re.compile(r'(?i)greenhouse|frontier|recovered|MeadowStatus|wmat_001[67]|三号温室')
hits = {}
for f in glob.glob(os.path.join(PRIV, '**', '*.*'), recursive=True):
    if not f.endswith(('.cpp', '.h', '.inl')): continue
    for i, l in enumerate(open(f, encoding='utf-8', errors='replace'), 1):
        if PAT.search(l): hits.setdefault(os.path.relpath(f, GAME).replace(os.sep, '/'), []).append(i)
NONVISUAL = ('Economy', 'Cargo', 'Catalog', 'Audit', 'Business', 'Delivery', 'ClientHUD', 'Session', 'Domain', 'Save', 'Gameplay', 'Order', 'Region', 'RelayProject', 'ViewTrade', 'FreightSecurity', 'Interface', 'Workbench', 'Fixture')
visualHits = {k: v for k, v in hits.items() if not any(x in k for x in NONVISUAL)}                # read by hand: Region / RelayProject / ViewTrade / FreightSecurity / Interface / Workbench / Fixture = economy, contract or UI text logic
res = {'schema': 'w07w-greenhouse/1', 'seeds': {'path': 'Starship-Unreal-Lab/Automation/Evidence/Meadow533/greenhouse-seeds.json', 'meaning': SEEDS['meaning']}, 'parts': rows,
       'counts': {s: sum(r['slot'] == s for r in rows) for s in ROLE}, 'allNativeMeshesPresent': all(r['nativeMeshFile']['exists'] for r in rows), 'allNativeMIsPresent': all(r['nativeMIFile']['exists'] for r in rows),
       'statusLabel': {'id': label['id'], 'bakedText': label['text'], 'nativeMI': '/Game/Wayfarer/Runtime/World/Materials/MI_label_%s' % label['id'], 'nativeMIFileExists': os.path.exists(lmi)},
       'recoveryChain': {
           'originalGenerator': {'file': 'Starship-Interior/src/meadow_station.gd', 'sha256': sha(GD), 'litDim': 'meadow_station.gd:%d-%d (lit 657b60 + emission c4b986 x 0.55 / dim 35473e, emission x 0.04)' % (line(GD, 'lit=StandardMaterial3D.new()'), line(GD, 'dim=lit.duplicate()')),
                                 'onlyBay3Switches': 'meadow_station.gd:%d (glazing.append only when i == 2)' % line(GD, 'if i==2:glazing.append(roof)'),
                                 'switch': 'meadow_station.gd:%d-%d: roofs lit when economy.frontier.phase == "recovered", else dim; status text shortage / restoring / recovered' % (line(GD, 'var recovered: bool'), line(GD, 'status.text="麦穗站 · 三号温室')),
                                 },
           'export': 'the Unity / RuntimeWorld export baked bay 3 in the shortage state: its 4 roof strips carry wmat_0017 (= dim) and label %s carries the shortage text; bays 1-2 carry wmat_0016 (= lit)' % label['id'],
           'unrealPhase': 'the economy keeps the same phases: WayfarerEconomy.cpp shortage -> restoring -> recovered (line %d)' % line(os.path.join(PRIV, 'Private', 'WayfarerEconomy.cpp'), 'Set(F,"phase","recovered")'),
           'unrealVisualDriver': 'none found: %d runtime source files mention greenhouse / frontier / recovered / MeadowStatus / wmat_0016-17 / 三号温室, all of them economy, cargo, catalog, HUD or audit code; no world / art / presentation file does' % len(hits),
           'hitsByFile': hits, 'visualFileHits': visualHits,
           'missingLink': 'nothing swaps MI_wmat_0017 -> MI_wmat_0016 on the 4 bay-3 roof strips or rewrites label %s when frontier.phase becomes "recovered"; after recovery the station keeps showing the shortage look and text' % label['id']},
       'notDone': 'no material, label, state or geometry change; no W02 module substituted', 'flags': {'installed': False, 'unrealVerified': False, 'gpuVerified': False}}
json.dump(res, open(OUT, 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
print('GH', res['counts'], res['allNativeMeshesPresent'], res['allNativeMIsPresent'], res['statusLabel'], len(hits), 'visual', visualHits)
print('VIS', sum(sum(r['visiblePx(MAIN531 frames)'].values()) for r in rows), [ (r['id'], r['visiblePx(MAIN531 frames)']) for r in rows if sum(r['visiblePx(MAIN531 frames)'].values())])
