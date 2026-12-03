# TL26 rest cabin wash cell study (Claude): shots for now / A / B (tags now, A, B; same camera, exposure 0 and 1280 x 720 for every tag).
#   full    material preview, R3 waypoint inside the rest door (110, -270), standing eye 162 cm (staging-p0 eyeStanding), looking aft-starboard at the wash cell;
#           from wc_cams.py the forward face x -100 is seen there 31 deg off its normal (97 % of its samples visible) and a z 85 basin plane in front of it at 18.8 deg depression, no occluder
#   close   material preview, author close-up from the open floor beside the stand pad (-15, -210, 148), hfov 55: nozzle, bowl floor, drain and pad in one frame
# Usage: python -B wc_shots.py <cams_now.json> <out json>
import sys, json
sys.dont_write_bytecode = True
C = json.load(open(sys.argv[1], encoding='utf-8')); E = {tuple(a['eye'][:2]): a for a in C['eyes']}; a = E[(110.0, -270.0)]
assert a['faceX']['share'] >= 0.95 and a['basinFwd']['share'] == 1.0, a['faceX']
TAGS = ['now', 'A', 'B']
SH = [{'name': 'full', 'kind': 'look', 'eye': [110.0, -270.0, 162.0], 'target': [-125.0, -140.0, 75.0], 'hfov': 70, 'tags': TAGS,
       'note': 'R3 waypoint just inside the rest door, standing eye 162, looking aft-starboard at the wash cell (author camera on the route, not a client camera)'},
      {'name': 'close', 'kind': 'look', 'eye': [-15.0, -210.0, 148.0], 'target': [-125.0, -140.0, 100.0], 'hfov': 55, 'tags': TAGS,
       'note': 'author close-up from the open floor beside the stand pad, same for every tag'}]
json.dump({'placements': {}, 'details': {}, 'shots': SH, 'chosen': {'fromCams': {k: a[k] for k in ('eye', 'faceX', 'faceY', 'basinFwd', 'basinNiche')}}},
          open(sys.argv[2], 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
print('WC_SHOTS ok')
