# TL26 duty observation-window lining study (Claude): shots (1280 x 720, same camera and lights for every tag).
#   ow_approach  material preview, original camera B2_08_duty_approach: eye (300, -300, 162) -> (560, -150, 100), hfov 80, all doors t1
#   ow_seated    material preview, original camera B2_08_duty_seated: eye (520, -206, 118) -> (505, -112, 92), hfov 76
#   ow_seam      grey, author camera inside the 20 cm seam behind the console top, under the top, looking fore along the wall: sill run, fore jamb foot, strut landing (450, -92, 58) -> (600, -83, 38), hfov 75 (glass shown)
#   ow_end       grey, author camera past the fore end of the console, low, looking aft along the wall: fore strut landing, sill run, lower fore jamb (640, -150, 75) -> (585, -86, 38), hfov 60
# Tags: now (candidate-duty-seat-b), OWA, OWB
# Usage: python -B ow_shots.py <out json>
import sys, json
sys.dont_write_bytecode = True
DOORS = {k: 't1' for k in ('door_helm', 'door_duty', 'door_rest', 'door_machinery', 'door_prep', 'door_neck_crew_a', 'door_neck_crew_b', 'door_neck_sample_a', 'door_neck_sample_b')}
T = ['now', 'OWA', 'OWB']
SH = [{'name': 'ow_approach', 'kind': 'look', 'eye': [300.0, -300.0, 162.0], 'target': [560.0, -150.0, 100.0], 'hfov': 80, 'tags': T, 'state': DOORS, 'note': 'original camera B2_08_duty_approach'},
      {'name': 'ow_seated', 'kind': 'look', 'eye': [520.0, -206.0, 118.0], 'target': [505.0, -112.0, 92.0], 'hfov': 76, 'tags': T, 'state': {}, 'note': 'original camera B2_08_duty_seated'},
      {'name': 'ow_seam', 'kind': 'grey', 'eye': [450.0, -92.0, 58.0], 'target': [600.0, -83.0, 38.0], 'hfov': 75, 'tags': T, 'state': {}, 'exposure': -1.0,
       'note': 'grey, author camera inside the seam behind the console top (under the top, by the aft frame) looking fore along the wall: sill run, fore jamb foot, strut landing; glass shown'},
      {'name': 'ow_end', 'kind': 'grey', 'eye': [640.0, -150.0, 75.0], 'target': [585.0, -86.0, 38.0], 'hfov': 60, 'tags': T, 'state': {}, 'hide': ['SM_TL26_Glass'], 'exposure': -1.0,
       'note': 'grey, author camera past the fore end of the console looking aft along the wall: fore strut landing, sill run, lower fore jamb'}]
json.dump({'placements': {}, 'details': {}, 'shots': SH}, open(sys.argv[1], 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
print('OW_SHOTS ok')
