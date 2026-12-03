# TL26 duty console study (Claude): shots (1280 x 720, same camera and lights for every tag).
#   dt_approach  material preview, the original B2_08_duty_approach camera (P0 duty_room_watch): eye (300, -300, 162) -> (560, -150, 100), hfov 80, all doors open as in B2
#   dt_seated    material preview, the original B2_08_duty_seated camera: eye (520, -206, 118) -> (505, -112, 92), hfov 76
#   dt_obl       grey, whole ship, author camera in front of the lobby corner, looking onto and under the top: corner grip, support, clipboard holder, screen joint
# Tags: now (current ship), DTA, DTB
# Usage: python -B dt_shots.py <out json>
import sys, json
sys.dont_write_bytecode = True
DOORS = {k: 't1' for k in ('door_helm', 'door_duty', 'door_rest', 'door_machinery', 'door_prep', 'door_neck_crew_a', 'door_neck_crew_b', 'door_neck_sample_a', 'door_neck_sample_b')}
T = ['now', 'DTA', 'DTB']
SH = [{'name': 'dt_approach', 'kind': 'look', 'eye': [300.0, -300.0, 162.0], 'target': [560.0, -150.0, 100.0], 'hfov': 80, 'tags': T, 'state': DOORS, 'note': 'original camera B2_08_duty_approach'},
      {'name': 'dt_seated', 'kind': 'look', 'eye': [520.0, -206.0, 118.0], 'target': [505.0, -112.0, 92.0], 'hfov': 76, 'tags': T, 'state': {}, 'note': 'original camera B2_08_duty_seated'},
      {'name': 'dt_obl', 'kind': 'grey', 'eye': [400.0, -225.0, 118.0], 'target': [505.0, -128.0, 66.0], 'hfov': 60, 'tags': T, 'state': {}, 'hide': ['SM_TL26_Glass'], 'exposure': -1.0,
       'note': 'grey, author camera in front of the lobby corner (400, -225), eye 118: the corner grip, the support under the top, the clipboard holder, the screen joint'}]
json.dump({'placements': {}, 'details': {}, 'shots': SH}, open(sys.argv[1], 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
print('DT_SHOTS ok')
