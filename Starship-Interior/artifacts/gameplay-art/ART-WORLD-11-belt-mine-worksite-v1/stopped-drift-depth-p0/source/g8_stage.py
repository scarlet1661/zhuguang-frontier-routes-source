# 砾环 drift composition (Claude): stage stopped-drift-depth-p0 (limit section only) in <name>.building.
import sys, os, shutil
sys.dont_write_bytecode = True
G = os.path.dirname(os.path.abspath(__file__))
D = r'C:\Users\A\Documents\ChatGPT\游戏\Starship-Interior\artifacts\gameplay-art\ART-WORLD-11-belt-mine-worksite-v1\stopped-drift-depth-p0.building'
assert not os.path.exists(D) and not os.path.exists(D[:-9])
for s in ('views', 'data', 'source'): os.makedirs(os.path.join(D, s))
cp = lambda a, b: shutil.copyfile(os.path.join(G, a), os.path.join(D, b))
cp('limit-section.png', 'views/limit-section.png')
cp('limit.json', 'data/limit.json'); cp('light_probe.json', 'data/light-probe.json'); cp('hole_rim.json', 'data/hole-rim.json')
for f in ('g1_scene.py', 'g3_hole.py', 'g4_light.py', 'g5_spot.py', 'g6_limit.py', 'g7_section.py', 'g8_stage.py'): cp(f, 'source/' + f)
print('staged')
