# TL26-B9 formal A (Claude): k1_shots.json plus the formal block (low meshes dir, textures dir) for k2_build_bl.py. Usage: python k2_shots.py <k1_shots.json> <low dir> <textures dir> <out json>
import json, sys
j = json.load(open(sys.argv[1], encoding='utf-8')); j['cores']['formal'] = {'low': sys.argv[2], 'tex': sys.argv[3]}
json.dump(j, open(sys.argv[4], 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1); print('ok')