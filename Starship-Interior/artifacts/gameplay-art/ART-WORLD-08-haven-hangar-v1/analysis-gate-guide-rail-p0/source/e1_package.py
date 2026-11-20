# MAIN699 package (Claude): analysis-gate-guide-rail-p0.building (README written separately is kept), gate facts, SHA256SUMS.
# Usage: python e1_package.py <work dir> <photo.png> <lab dir> <pkg.building dir>
import sys, os, shutil, hashlib, json
WK, PH, LAB, PK = sys.argv[1:5]; sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
def cp(a, b):
    os.makedirs(os.path.dirname(os.path.join(PK, b)), exist_ok=True); shutil.copyfile(a if os.path.isabs(a) else os.path.join(WK, a), os.path.join(PK, b))
cp(PH, r'views\haven-glass_before_720.png'); cp(r'tr\haven-glass_after_720.png', r'views\haven-glass_after-grey-trial_720.png')
for f in ('section.png', 'plan.png', 'photo-labelled.png'): cp('out\\' + f, 'views\\' + f)
cp('review-sheet.png', r'views\review-sheet.png')
for f in ('trial.json', 'luminance.json'): cp('tr\\' + f, 'data\\' + f)
for f in ('r1_haven_idmap_bl.py', 'b1_rail_bl.py', 's1_figs.py', 'e1_package.py'): cp(f, 'source\\' + f)
M = json.load(open(os.path.join(LAB, 'SourceData', 'RuntimeWorld', 'import-manifest.json'), encoding='utf-8-sig')); P = {p['id']: p for p in M['parts']}
B = json.load(open(os.path.join(LAB, 'SourceData', 'RuntimeWorld', 'bindings.json'), encoding='utf-8-sig'))
haven = [h for h in B['hangars'] if h.get('port') == 'haven'][0]
row = lambda i: {'id': i, 'sourcePath': P[i]['sourcePath'], 'boundsMinCm': [round(v, 1) for v in P[i]['boundsMin']], 'boundsMaxCm': [round(v, 1) for v in P[i]['boundsMax']], 'slots': P[i]['slots']}
G = {'photo': {'path': 'Automation/Evidence/Access698/haven/720/haven-glass.png', 'sha256': sha(PH), 'camera': 'eye (1266.193, 2310.751, 515.188) cm, P -8.435337, Y -120.825222, fovH 76 (Access698/haven/720/captures.json)'},
     'gate': 'haven FreightHangar -x end, paired sliding pressure gates (aperture 28 x 16 m); the left leaf in the photo is group @Node3D@828',
     'movingLeaf828': [row(i) for i in ('wpart_00584', 'wpart_00587', 'wpart_00593', 'wpart_00590', 'wpart_00596')],
     'fixedFrame': [row(i) for i in ('wpart_00568', 'wpart_00571', 'wpart_00580')], 'lightStrip': row('wpart_00615'),
     'motion': {'unreal': 'Plugins/WayfarerRuntime/.../WayfarerWorld.cpp:132-134: aperture -> 1 when not docked here and within 38000 cm; leaves alternate -1/+1 x 1420 cm in local y with smoothstep',
                'leafOrder': haven['leaves'], 'leaf828': 'third in the list (I = 2) -> -1420 cm y: from y -1400..0 to y -2820..-1420, i.e. into the fixed frame 00568 / 00571',
                'godot': 'Starship-Interior/src/station_hangar.gd lines 64-78 and 118-124 (same 14.2 m slide, side * x)', 'docked': 'closed in the haven-glass (docked) view'}}
json.dump(G, open(os.path.join(PK, 'data', 'gate-facts.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
L = []
for r, _, fs in os.walk(PK):
    for f in fs:
        if f != 'SHA256SUMS.txt': p = os.path.join(r, f); L.append((os.path.relpath(p, PK).replace('\\', '/'), sha(p)))
L.sort(); open(os.path.join(PK, 'SHA256SUMS.txt'), 'w', encoding='utf-8', newline='\n').write(''.join('%s  %s\n' % (h, n) for n, h in L))
print('PKG_OK', len(L) + 1, sha(os.path.join(PK, 'SHA256SUMS.txt')))
