# TL26 helm side locker study (Claude): shots (1280 x 720, same camera and lights for every tag).
#   hl_walkin  material preview, original camera r2-helm-walk-in (TL26Batch04Scope inspection plan): eye (922, -289, 155) -> (1105, -255, 76), hfov 76, all doors t1
#   hl_stand   material preview + grey, standing beside the jump seat on the helm side (floor point (1100, -370), capsule clear of console and locker), eye 160:
#              (1100, -370, 160) -> (1005, -428, 26), hfov 74 - locker front fore of the seat, the fore end, the jump seat on the left
#   hl_detail  grey close-up from a crouch at the same spot: (1105, -372, 95) -> (1035, -425, 28), hfov 62
# Tags: now (candidate-duty-window-lining-b), A, A_open, B, B_open (the _open tags carry the half-open poses in their own pieces)
# Usage: python -B hl_shots.py <out json>
import sys, json
sys.dont_write_bytecode = True
DOORS = {k: 't1' for k in ('door_helm', 'door_duty', 'door_rest', 'door_machinery', 'door_prep', 'door_neck_crew_a', 'door_neck_crew_b', 'door_neck_sample_a', 'door_neck_sample_b')}
T = ['now', 'A', 'A_open', 'B', 'B_open']
SH = [{'name': 'hl_walkin', 'kind': 'look', 'eye': [922.0, -289.0, 155.0], 'target': [1105.0, -255.0, 76.0], 'hfov': 76, 'tags': ['now', 'A', 'B'], 'state': DOORS, 'note': 'original camera r2-helm-walk-in'},
      {'name': 'hl_stand', 'kind': 'look', 'eye': [1100.0, -370.0, 160.0], 'target': [1005.0, -428.0, 26.0], 'hfov': 74, 'tags': ['now', 'A', 'B'], 'state': DOORS,
       'note': 'standing beside the jump seat on the helm side, eye 160: locker front fore of the seat, fore end, jump seat (closed state, original size)'},
      {'name': 'hl_stand', 'kind': 'grey', 'eye': [1100.0, -370.0, 160.0], 'target': [1005.0, -428.0, 26.0], 'hfov': 74, 'tags': T, 'state': DOORS, 'exposure': -1.0,
       'note': 'grey, same standing camera: closed and half-open'},
      {'name': 'hl_detail', 'kind': 'grey', 'eye': [1105.0, -372.0, 95.0], 'target': [1035.0, -425.0, 28.0], 'hfov': 62, 'tags': T, 'state': DOORS, 'exposure': -1.0,
       'note': 'grey close-up from a crouch at the same floor point: hinge, pull, stops, rails'}]
json.dump({'placements': {}, 'details': {}, 'shots': SH}, open(sys.argv[1], 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
print('HL_SHOTS ok')
