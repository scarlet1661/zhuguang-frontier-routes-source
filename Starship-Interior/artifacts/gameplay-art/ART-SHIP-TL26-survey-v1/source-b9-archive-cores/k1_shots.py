# TL26 archive cores (Claude): shots + rock materials for k1_build_bl.py.
#   archive_near_open  = camera B2_06_archive_near of batches 02 / 03 (eye (265, 420, 162) -> (262, 500, 122), hfov 70), cassette at full travel, both bars open
#   frac_main / frac_ctrl = fracture close views of the same state (eye in front of and above the gap between the cores, each looking at one broken end)
# Lighting: the batch 03 preview rig (sun, grey world, room point lights), exposure 0, as the B3 archive frames.
# Usage: python k1_shots.py <cores dir> <out shots.json>
import json, sys, os
CD, OUT = sys.argv[1:3]
OPEN = 'archive_full_bars_open'
shots = [{'name': 'archive_near_open', 'kind': 'mat', 'eye': [265, 420, 162], 'target': [262, 500, 122], 'hfov': 70, 'xf': OPEN, 'note': 'camera B2_06_archive_near, cassette at full travel (28 cm), both hold-down bars open'},
         {'name': 'frac_main', 'kind': 'mat', 'eye': [272.0, 481.0, 113.0], 'target': [254.0, 486.8, 101.0], 'hfov': 40, 'xf': OPEN, 'note': 'close view of the master sample broken end (+X end) from the gap between the cores, above the cassette walls (z 109); same state and light'},
         {'name': 'frac_ctrl', 'kind': 'mat', 'eye': [257.2, 481.0, 113.0], 'target': [275.2, 486.8, 101.0], 'hfov': 40, 'xf': OPEN, 'note': 'close view of the control core broken end (-X end) from the gap between the cores, above the cassette walls (z 109); same state and light'}]
MAT = {'A': {'grainCm': 0.035, 'grainTone': 0.07, 'note': 'light laminated rock: cream / buff / silty laminae, two whitish beds',
             'side': {'tone': 0.86, 'rough': 0.58, 'bump': {'drillPeriodCm': 0.09, 'drillStrength': 0.05, 'noiseCm': 0.05, 'noiseStrength': 0.10}, 'note': 'drilled surface: a little darker, smoother, faint circular scoring'},
             'fracture': {'tone': 1.04, 'rough': 0.90, 'bump': {'noiseCm': 0.06, 'noiseStrength': 0.22}, 'note': 'fresh break: brighter, granular'},
             'end': {'tone': 0.90, 'rough': 0.62, 'bump': {'noiseCm': 0.05, 'noiseStrength': 0.08}, 'note': 'drilled / sawn end and its worn chamfer'}},
       'B': {'grainCm': 0.02, 'grainTone': 0.05, 'vein': [0.82, 0.80, 0.74], 'veinRough': 0.45, 'note': 'dark fine-grained rock; one light vein crosses both broken ends',
             'side': {'tone': 0.92, 'rough': 0.48, 'veinTone': 0.85, 'bump': {'drillPeriodCm': 0.09, 'drillStrength': 0.04, 'noiseCm': 0.04, 'noiseStrength': 0.05}, 'note': 'drilled surface: smooth, slight sheen, circular scoring'},
             'fracture': {'tone': 1.22, 'rough': 0.80, 'veinTone': 1.0, 'bump': {'noiseCm': 0.045, 'noiseStrength': 0.14}, 'note': 'fresh break: lighter grey, fine and matte'},
             'end': {'tone': 0.95, 'rough': 0.55, 'veinTone': 0.85, 'bump': {'noiseCm': 0.04, 'noiseStrength': 0.05}, 'note': 'drilled / sawn end and its worn chamfer'}}}
json.dump({'placements': {}, 'details': {}, 'cores': {'spec': os.path.join(CD, 'cores.json'), 'materials': MAT}, 'shots': shots}, open(OUT, 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1); print([s['name'] for s in shots])
