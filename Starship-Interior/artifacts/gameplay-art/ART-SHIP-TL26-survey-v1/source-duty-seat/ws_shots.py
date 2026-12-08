# TL26 duty watch seat study (Claude): shots (1280 x 720, same camera and lights for every tag).
#   ws_approach  material preview, the original B2_08_duty_approach camera (P0 duty_room_watch) used for DC_full_before_after: eye (300, -300, 162) -> (560, -150, 100), hfov 80, doors open
#   ws_rear      grey, author camera in the walk behind and to the lobby side of the seat (395, -335, 110) -> (520, -210, 50), hfov 64: the back, the support under the seat and the floor feet
# Tags: now (candidate-duty-console-b), WSA, WSB
# Usage: python -B ws_shots.py <out json>
import sys, json
sys.dont_write_bytecode = True
DOORS = {k: 't1' for k in ('door_helm', 'door_duty', 'door_rest', 'door_machinery', 'door_prep', 'door_neck_crew_a', 'door_neck_crew_b', 'door_neck_sample_a', 'door_neck_sample_b')}
T = ['now', 'WSA', 'WSB']
SH = [{'name': 'ws_approach', 'kind': 'look', 'eye': [300.0, -300.0, 162.0], 'target': [560.0, -150.0, 100.0], 'hfov': 80, 'tags': T, 'state': DOORS, 'note': 'original camera B2_08_duty_approach (as DC_full_before_after)'},
      {'name': 'ws_rear', 'kind': 'grey', 'eye': [395.0, -335.0, 110.0], 'target': [520.0, -210.0, 50.0], 'hfov': 64, 'tags': T, 'state': {}, 'hide': ['SM_TL26_Glass'], 'exposure': -1.6,
       'note': 'grey, author camera in the walk behind the seat on the lobby side (395, -335), eye 110: back, under-seat support, floor feet'}]
json.dump({'placements': {}, 'details': {}, 'shots': SH}, open(sys.argv[1], 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
print('WS_SHOTS ok')
