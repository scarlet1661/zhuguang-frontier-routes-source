# TL26 prep glovebox glove ports (Claude): shots for m1_build_bl.py, tags now (rack faces B ship), A, B.
#   prep_gloves = batch 03 camera 07_prep_gloves (B3_07_prep_gloves, the operator square in front of the glovebox), batch 03 preview light, exposure 0, 1280 x 720
#   grey_left (close, front left of the left port) and grey_both (both ports from the front left): grey model, studio light
# Usage: python g1_shots.py <out json>
import json, sys
KEY = {'pos': [556.0, 330.0, 152.0], 'at': [598.5, 375.0, 101.0], 'size': 120.0, 'w': 90000.0}; FILL = {'pos': [556.0, 430.0, 112.0], 'at': [598.5, 385.0, 101.0], 'size': 200.0, 'w': 25000.0}
shots = [{'name': 'prep_gloves', 'kind': 'mat', 'eye': [545, 381.5, 162], 'target': [606, 381.5, 108], 'hfov': 62, 'state': {}, 'note': 'batch 03 camera 07_prep_gloves: the operator square in front of the glovebox'},
         {'name': 'grey_left', 'kind': 'grey', 'eye': [570.0, 334.0, 114.0], 'target': [598.6, 363.5, 101.0], 'hfov': 44, 'state': {}, 'grey': 'mid', 'light': 'studio', 'key': KEY, 'fill': FILL, 'note': 'grey, close at the left port from the front left: cuff, ring / clamp and panel layers'},
         {'name': 'grey_both', 'kind': 'grey', 'eye': [552.0, 342.0, 128.0], 'target': [598.6, 382.0, 100.0], 'hfov': 56, 'state': {}, 'grey': 'mid', 'light': 'studio', 'key': KEY, 'fill': FILL, 'note': 'grey, both ports from the front left'}]
json.dump({'placements': {}, 'details': {}, 'shots': shots}, open(sys.argv[1], 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1); print([s['name'] for s in shots])