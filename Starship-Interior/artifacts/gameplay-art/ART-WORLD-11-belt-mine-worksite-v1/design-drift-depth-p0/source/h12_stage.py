# 砾环 drift composition (Claude): stage design-drift-depth-p0 in <name>.building.
import sys, os, shutil, json, hashlib
sys.dont_write_bytecode = True
G = os.path.dirname(os.path.abspath(__file__))
D = r'C:\Users\A\Documents\ChatGPT\游戏\Starship-Interior\artifacts\gameplay-art\ART-WORLD-11-belt-mine-worksite-v1\design-drift-depth-p0.building'
assert not os.path.exists(D) and not os.path.exists(D[:-9])
for s in ('views', 'data', 'source'): os.makedirs(os.path.join(D, s))
cp = lambda a, b: shutil.copyfile(os.path.join(G, a), os.path.join(D, b))
cp('approach-near_composite_720.png', 'views/approach-near_composite_720.png'); cp('approach-far_composite_720.png', 'views/approach-far_composite_720.png')
cp('plan-section.png', 'views/plan-section.png'); cp('prev_native.png', 'views/near-before-after_native-crop.png')
cp('design_params.json', 'data/design-params.json'); cp('measure.json', 'data/measure.json'); cp('approach-near_composite_720.json', 'data/render-near.json'); cp('approach-far_composite_720.json', 'data/render-far.json')
for f in ('g1_scene.py', 'h1_design.py', 'h2_render.py', 'h11_section.py', 'h12_stage.py'): cp(f, 'source/' + f)
CAP = r'C:\Users\A\Documents\ChatGPT\游戏\Starship-Unreal-Lab\Automation\Evidence\BinFold715\normal\shipping\720'
json.dump({v: {"composite": "views/%s_composite_720.png" % v, "kind": "CPU composite over the real Shipping capture; unchanged pixels bit-identical",
               "baseFrame": "Starship-Unreal-Lab/Automation/Evidence/BinFold715/normal/shipping/720/%s.png" % v, "baseSha256": hashlib.sha256(open(os.path.join(CAP, v + '.png'), 'rb').read()).hexdigest()}
           for v in ('approach-near', 'approach-far')}, open(os.path.join(D, 'data', 'frame-sources.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
L = json.load(open(os.path.join(G, 'design_params.json')))['lamp']
open(os.path.join(D, 'data', 'lamp-patch.txt'), 'w', encoding='utf-8', newline='\n').write(
    '// Proposed added belt_mine work light (text only; the author edited no source). Same form as WayfarerOuterArt.cpp :398-400 ServiceLamp(Mount, Target, Candela, Range, Inner, Outer, Colour), station cm.\n'
    'ServiceLamp({%d,%d,%d},{%d,%d,%d},%d,%d,%d,%d,{1.f,.85f,.68f});\n' % (round(L['mount'][0] * 100), round(L['mount'][1] * 100), round(L['mount'][2] * 100), round(L['target'][0] * 100), round(L['target'][1] * 100), round(L['target'][2] * 100), L['candela'], L['radiusCm'], L['inner'], L['outer'])
    + '// Mount: %s\n' % L['support'])
print('staged')
