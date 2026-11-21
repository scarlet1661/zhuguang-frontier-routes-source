# 砾环右壁下段 N1-N3 (Claude): stage design-right-wall-shoulder-p0 in <name>.building (design draft only, no model).
import sys, os, shutil, json, hashlib
sys.dont_write_bytecode = True
G = os.path.dirname(os.path.abspath(__file__)); DR = os.path.join(os.path.dirname(G), 'drift')
D = r'C:\Users\A\Documents\ChatGPT\游戏\Starship-Interior\artifacts\gameplay-art\ART-WORLD-11-belt-mine-worksite-v1\design-right-wall-shoulder-p0.building'
assert not os.path.exists(D) and not os.path.exists(D[:-9])
for s in ('views', 'data', 'source'): os.makedirs(os.path.join(D, s))
def cp(a, b, base=G): shutil.copyfile(os.path.join(base, a), os.path.join(D, b))
cp('v13_near.png', 'views/approach-near_design-draft_720.png'); cp('v13_far_final.png', 'views/approach-far_design-draft_720.png')
cp('v13_section.png', 'views/section-y-70_design-draft.png'); cp('v13_native.png', 'views/near-before-after_native-crop.png'); cp('v13_far_zoom.png', 'views/far-before-after_zoom5x.png')
cp('params13.json', 'data/design-params.json'); cp('v13_near.json', 'data/render-near.json'); cp('v13_far.json', 'data/render-far.json'); cp('v13_far_final.json', 'data/far-hull-restore.json'); cp('v13_section.json', 'data/section.json')
for f in ('make_params11.py', 'l6_render.py', 's2_section.py', 'l7_native.py', 'l11_farzoom.py', 'l12_shipmask.py', 'l13_stage.py'): cp(f, 'source/' + f)
for f in ('g1_scene.py', 'g6_limit.py'): cp(f, 'source/' + f, DR)
CAP = r'C:\Users\A\Documents\ChatGPT\游戏\Starship-Unreal-Lab\Automation\Evidence\BinFold715\normal\shipping\720'
EV = r'C:\Users\A\Documents\ChatGPT\游戏\Starship-Unreal-Lab\Automation\Evidence\DriftCut719\right-wall'
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
fs = {v: {"design": "views/%s_design-draft_720.png" % v, "kind": "CPU design composite over the real Shipping capture; unchanged pixels bit-identical; labelled design draft",
          "baseFrame": "Starship-Unreal-Lab/Automation/Evidence/BinFold715/normal/shipping/720/%s.png" % v, "baseSha256": sha(os.path.join(CAP, v + '.png'))} for v in ('approach-near', 'approach-far')}
fs['approach-near']['briefBaseCrop'] = {"file": "Starship-Unreal-Lab/Automation/Evidence/DriftCut719/right-wall/approach-near-original.png", "sha256": sha(os.path.join(EV, 'approach-near-original.png')),
                                        "check": "identical to the full frame crop at (825,182) 420x271: 0 differing pixels"}
fs['approach-far']['hull'] = "the ship hull is in the capture but not in the CPU scene: hull pixels keep the original frame (data/far-hull-restore.json)"
json.dump(fs, open(os.path.join(D, 'data', 'frame-sources.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('staged')
