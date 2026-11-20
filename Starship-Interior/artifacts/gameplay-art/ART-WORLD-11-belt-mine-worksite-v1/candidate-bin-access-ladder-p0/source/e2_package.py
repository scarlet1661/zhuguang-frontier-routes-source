# MAIN691 package (Claude): candidate-bin-access-ladder-p0.building from the work dir (README written separately is kept), binding, SHA256SUMS.
# Usage: python e2_package.py <work dir> <photo.png> <pkg.building dir>
import sys, os, shutil, hashlib, json
WK, PH, PK = sys.argv[1:4]; sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
def cp(a, b):
    os.makedirs(os.path.dirname(os.path.join(PK, b)), exist_ok=True); shutil.copyfile(a if os.path.isabs(a) else os.path.join(WK, a), os.path.join(PK, b))
cp(r'tr\bin011-access-ladder.obj', r'obj\bin011-access-ladder.obj')
cp(PH, r'views\berth-wide_before_720.png'); cp(r'tr\berth-wide_after_720.png', r'views\berth-wide_after_720.png'); cp('review-sheet.png', r'views\review-sheet.png'); cp(r'tr\route-plan.png', r'views\route-plan.png')
for f in ('trial.json', 'route.json'): cp('tr\\' + f, 'data\\' + f)
for f in ('r1_idmap_bl.py', 'b1_ladder_bl.py', 'd1_route.py', 'e1_sheet.py', 'e2_package.py'): cp(f, 'source\\' + f)
T = json.load(open(os.path.join(WK, 'tr', 'trial.json'))); R = json.load(open(os.path.join(WK, 'tr', 'route.json'), encoding='utf-8'))
ob = os.path.join(PK, 'obj', 'bin011-access-ladder.obj'); env = T['envelope']
B = {'scope': '砾环 belt_mine, south ore bins 011 / 012 and the MAIN641 bridge; isolated review only (MAIN691)',
     'basis': {'assembly': 'installed desktop MAIN692 assembly 44198c15 (belt_mine rows identical to MAIN641 / BinBridge637 ends bundle)', 'siteGeometry': 'Automation/Evidence/Mouth620/bench/site.npz (site metres)',
               'bridge': 'Automation/Evidence/BinBridge637/ore-bin-bridge.obj + ends slots (study.json)', 'photo': 'Automation/Evidence/Foreground665/terminal/shipping/720/berth-wide.png (d43d1f79...)',
               'camera': 'eye site (109.82372, -109.82372, 39.4383) m, P -13.900670, Y 135, fovH 52, site root identity (phase-108.json)'},
     'newVisual': {'obj': 'obj/bin011-access-ladder.obj', 'sha256': sha(ob), 'triangles': T['triangles'], 'groups': T['byGroup'],
                   'frame': 'site metres, +Z up, same frame and winding as BinBridge637/ore-bin-bridge.obj (bin_bridge_asset.py reads it as-is: UE cm = OBJ x 100)',
                   'suggestedAsset': '/Game/World428/BinBridge637/SM_OreBinAccessLadder (private)',
                   'slots': [{'group': 'rail', 'use': 'stiles, rungs, cage hoops and straps, goosenecks', 'suggest': 'bridge Supports MI_mat_0237 (dark, reads on the yellow wall) or Guardrail MI_mat_0242'},
                             {'group': 'girder', 'use': 'wall brackets, deck foot plates', 'suggest': 'bridge Supports MI_mat_0237'}],
                   'row': {'id': 'belt_mine/ladder691', 'site': 'belt_mine', 'locationUeCm': [0, 0, 0], 'axes': 'same as belt_mine/bridge637 (the OBJ shares its frame)', 'scale': 1, 'forcedLod': 1,
                           'boundsUeCm': [[round(v * 100, 1) for v in env['min']], [round(v * 100, 1) for v in env['max']]]},
                   'collision': 'none (display only, like the bridge)'},
     'anchors': {'bottom': {'on': 'belt_mine/008 deck top z -2.05', 'footPlatesSiteM': [[*p, -2.05] for p in T['bottomAnchors']['footPlatesXY']], 'embedM': 0.01},
                 'wall': {'on': 'belt_mine/011 wall face azimuth -15 deg (apothem 9.659 m)', 'bracketsZ': '3.6 .. 25.2 every 2.4 m, one per stile', 'embedM': 0.01},
                 'top': {'on': 'belt_mine/011 roof', 'eaveZ': 26.05, 'stileTopZ': 27.15, 'goosenecksSiteM': [[*p, z] for p, z in zip(T['topAnchors']['goosenecksXY'], T['topAnchors']['roofZUnderGooseneck'])], 'maxEmbedM': T['checks']['maxRoofEmbedM']}},
     'route': R['path'], 'bridgeBoarding': R['bridgeBoarding'],
     'unchanged': ['bridge637, bin walls / roofs / hatches, guardrails, berth, decks, lights, exposure', 'installed assembly and desktop'],
     'rollback': 'do not add (or remove) the ladder row / asset; nothing installed is modified'}
json.dump(B, open(os.path.join(PK, 'data', 'binding.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
L = []
for r, _, fs in os.walk(PK):
    for f in fs:
        if f != 'SHA256SUMS.txt': p = os.path.join(r, f); L.append((os.path.relpath(p, PK).replace('\\', '/'), sha(p)))
L.sort(); open(os.path.join(PK, 'SHA256SUMS.txt'), 'w', encoding='utf-8', newline='\n').write(''.join('%s  %s\n' % (h, n) for n, h in L))
print('PKG_OK', len(L) + 1, sha(os.path.join(PK, 'SHA256SUMS.txt')), 'obj', sha(ob)[:8])
