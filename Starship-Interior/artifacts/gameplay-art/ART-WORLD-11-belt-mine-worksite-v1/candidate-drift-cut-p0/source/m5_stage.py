# 砾环 drift cut faces (Claude): stage candidate-drift-cut-p0 in <name>.building (FBX, verification views, binding row, lamp patch,
# per-element collision proxies, rollback, checks, sources).
import sys, os, shutil, json, hashlib
sys.dont_write_bytecode = True
import numpy as np
G = os.path.dirname(os.path.abspath(__file__)); M = os.path.join(G, 'm')
D = r'C:\Users\A\Documents\ChatGPT\游戏\Starship-Interior\artifacts\gameplay-art\ART-WORLD-11-belt-mine-worksite-v1\candidate-drift-cut-p0.building'
assert not os.path.exists(D) and not os.path.exists(D[:-9])
for s in ('fbx', 'views', 'data', 'source'): os.makedirs(os.path.join(D, s))
cp = lambda a, b: shutil.copyfile(a, os.path.join(D, b))
cp(os.path.join(M, 'fbx', 'SM_MineDriftCut717.fbx'), 'fbx/SM_MineDriftCut717.fbx')
for v in ('approach-near', 'approach-far'): cp(os.path.join(M, '%s_model_720.png' % v), 'views/%s_model_720.png' % v); cp(os.path.join(M, '%s_model_720.json' % v), 'data/render-%s.json' % v)
cp(os.path.join(M, 'plan-section.png'), 'views/plan-section.png'); cp(os.path.join(M, 'near-before-after_native-crop.png'), 'views/near-before-after_native-crop.png')
for a, b in (('fbx-report.json', 'fbx-report.json'), ('coplanar-check.json', 'coplanar-check.json'), ('embed-check.json', 'embed-check.json'), ('measure.json', 'measure.json')): cp(os.path.join(M, a), 'data/' + b)
cp(os.path.join(G, 'design_params.json'), 'data/design-params.json')
for f in ('g1_scene.py', 'h1_design.py', 'h2_render.py', 'h11_section.py', 'm1_build_bl.py', 'm2_fbx.py', 'm3_check.py', 'm4_design_from_final.py', 'm5_stage.py', 'g6_limit.py'): cp(os.path.join(G, f), 'source/' + f)
PR = json.load(open(os.path.join(G, 'design_params.json'))); rep = json.load(open(os.path.join(M, 'fbx-report.json'), encoding='utf-8'))
CAP = r'C:\Users\A\Documents\ChatGPT\游戏\Starship-Unreal-Lab\Automation\Evidence\BinFold715\normal\shipping\720'
json.dump({v: {"view": "views/%s_model_720.png" % v, "kind": "CPU composite of the delivered FBX + proposed lamp over the real Shipping capture; unchanged pixels bit-identical",
               "baseFrame": "Starship-Unreal-Lab/Automation/Evidence/BinFold715/normal/shipping/720/%s.png" % v, "baseSha256": hashlib.sha256(open(os.path.join(CAP, v + '.png'), 'rb').read()).hexdigest()} for v in ('approach-near', 'approach-far')},
          open(os.path.join(D, 'data', 'frame-sources.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
# per-element collision proxies: one convex prism per slab segment (site m and station cm)
prox = []
for key in ('shoulder', 'backwall'):
    s = PR[key]; P = np.array(s['plan'], float); Q = P + np.array(s['backDir']) * s['depth']; zt = np.array(s['ztop'], float)
    for i in range(len(P) - 1):
        pts = [[*P[i], s['z0']], [*P[i + 1], s['z0']], [*P[i], zt[i]], [*P[i + 1], zt[i + 1]], [*Q[i], s['z0']], [*Q[i + 1], s['z0']], [*Q[i], zt[i] + 2], [*Q[i + 1], zt[i + 1] + 2]]
        prox.append(dict(part=key, segment=i, convexHullSiteM=pts, convexHullStationCm=(np.array(pts) * 100).round(1).tolist()))
json.dump(dict(note='optional query collision for belt_mine/drift717: one convex hull per slab segment (per-element, no padded group box); the display mesh itself carries no collision', proxies=prox),
          open(os.path.join(D, 'data', 'collision-proxies.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
L = PR['lamp']
open(os.path.join(D, 'data', 'lamp-patch.txt'), 'w', encoding='utf-8', newline='\n').write(
    '// Proposed added belt_mine work light (text only; the author edited no source). Same form as WayfarerOuterArt.cpp :398-400 ServiceLamp(Mount, Target, Candela, Range, Inner, Outer, Colour), station cm.\n'
    'ServiceLamp({%d,%d,%d},{%d,%d,%d},%d,%d,%d,%d,{1.f,.85f,.68f});\n' % (round(L['mount'][0] * 100), round(L['mount'][1] * 100), round(L['mount'][2] * 100), round(L['target'][0] * 100), round(L['target'][1] * 100), round(L['target'][2] * 100), L['candela'], L['radiusCm'], L['inner'], L['outer'])
    + '// Mount: %s\n' % L['support'])
binding = {
    "newRow": {"id": "belt_mine/drift717", "site": "belt_mine", "asset": "/Game/Inspection717/SM_MineDriftCut717 (proposed private path)", "locationUeCm": [0, 0, 0], "xAxisUe": [1, 0, 0], "yAxisUe": [0, 1, 0], "zAxisUe": [0, 0, 1], "scale": 1, "forcedLod": 1,
               "frame": "same raw frame and identity row as foundation574/rock00 (Foreground660): raw cm = site m [y, x, z] x 100"},
    "fbx": {"file": "fbx/SM_MineDriftCut717.fbx", "sha256": rep['sha256'], "triangles": rep['triangles']},
    "slots": [{"index": 0, "fbxSlot": "MI_W13_RockMass", "material": "/Game/World428/RockStation614/MI_CavernNaturalPhoto", "faces": "top / back / bottom (mostly buried)"},
              {"index": 1, "fbxSlot": "MI_W11_CutFace", "material": "/Game/World428/RockStation613/MI_CavernCut", "faces": "front cut faces and end caps"}],
    "lamp": "data/lamp-patch.txt (one added ServiceLamp; existing lamps unchanged)",
    "collision": "display mesh has none; optional per-element convex proxies in data/collision-proxies.json",
    "engineering": "WayfarerOuterArt.cpp belt_mine branch: add the row id + exact path to the whitelist as for belt_mine/ladder691 (:41-42); add the lamp line next to :398-400",
    "unchanged": ["Foreground660 mother rock, north-wall624, all belt_mine rows, buoys 020-025 and the central passage", "route, berth, camera, exposure, existing lamps L1 / L2 / side light"],
    "rollback": "remove the row belt_mine/drift717 and the added ServiceLamp line; no installed asset is modified"}
json.dump(binding, open(os.path.join(D, 'data', 'binding.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('staged', rep['sha256'][:8])
