# ART-SHIP-TL26 TL26-BATCH-04 group 1c (Claude): writes w1_shots.json - the engineering cameras of Evidence/TL26Batch04RampG1b for the pairs
# "candidate-b4-g1b | with the sill lip", and two material previews of the lip. Usage: python w1_shots.py <candidate-b4-g1a-ramp-touchdown dir> <out.json>
import sys, json
G1A, OUT = sys.argv[1:3]; m = json.load(open(G1A + '/data/mechanism-proposal.json', encoding='utf-8')); low = [c['to'] for c in m['change'] if c['field'].endswith('BoardingRampLower.t1')][0]
E = 'engineering camera of Evidence/TL26Batch04RampG1b/originals.json'; ES = 'engineering camera of Evidence/TL26Batch04RampG1b/standing/originals.json'
shots = [
    {'name': 'sill_inside', 'kind': 'grey', 'eye': [812, -408, 30], 'target': [790, -457, -4], 'hfov': 34, 'state': {}, 'note': E + ' (sill_inside): door closed, from the vestibule down on to the sill'},
    {'name': 'standing_sill', 'kind': 'grey', 'eye': [799, -268, 115], 'target': [790, -445, 22], 'hfov': 76, 'state': {}, 'note': ES + ' (standing-sill): door closed, standing in the vestibule and looking down at the foot of the door'},
    {'name': 'sill_outside', 'kind': 'grey', 'eye': [815, -520, 12], 'target': [790, -459.4, -6], 'hfov': 26, 'state': {}, 'note': E + ' (sill_outside): door closed, from outside on to the hinge line at the sill'},
    {'name': 'sill_inside_mat', 'kind': 'mat', 'tags': ['cand'], 'eye': [812, -408, 30], 'target': [790, -457, -4], 'hfov': 34, 'state': {}, 'note': 'the sill_inside camera once more with the swatch material: door closed'},
    {'name': 'sill_open_mat', 'kind': 'mat', 'tags': ['cand'], 'eye': [790, -385, 95], 'target': [790, -455, -4], 'hfov': 60, 'state': {'boarding_ramp': 't1'}, 'xf': {'SM_TL26_BoardingRampLower': low},
     'note': 'author view: ramp down (lower flight at the 107.5 cm travel of candidate-b4-g1a), standing in the vestibule in front of the open door and looking down: deck edge, the lip on the sill face, the ramp beyond'}]
json.dump({'details': {}, 'shots': shots}, open(OUT, 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1); print('W1_SHOTS', len(shots))
