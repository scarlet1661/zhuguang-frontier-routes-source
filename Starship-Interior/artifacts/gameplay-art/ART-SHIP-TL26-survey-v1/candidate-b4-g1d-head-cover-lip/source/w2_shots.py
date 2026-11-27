# ART-SHIP-TL26 TL26-BATCH-04 group 1d (Claude): writes w2_shots.json - the engineering cameras of Evidence/TL26Batch04RampG1b at the head of the door for the
# pairs "candidate-b4-g1c | with the head lip", and two material previews. Usage: python w2_shots.py <candidate-b4-g1a-ramp-touchdown dir> <out.json>
import sys, json
G1A, OUT = sys.argv[1:3]; m = json.load(open(G1A + '/data/mechanism-proposal.json', encoding='utf-8')); low = [c['to'] for c in m['change'] if c['field'].endswith('BoardingRampLower.t1')][0]
E = 'engineering camera of Evidence/TL26Batch04RampG1b/originals.json'; ES = 'engineering camera of Evidence/TL26Batch04RampG1b/standing/originals.json'
shots = [
    {'name': 'head_inside', 'kind': 'grey', 'eye': [812, -395, 172], 'target': [790, -435, 211], 'hfov': 34, 'state': {}, 'note': E + ' (head_inside): door closed, from the vestibule up to the head of the door'},
    {'name': 'standing_head', 'kind': 'grey', 'eye': [799, -268, 115], 'target': [790, -445, 185], 'hfov': 76, 'state': {}, 'note': ES + ' (standing-head): door closed, standing in the vestibule and looking up at the head of the door'},
    {'name': 'head_outside', 'kind': 'grey', 'eye': [815, -500, 190], 'target': [790, -436.2, 213.4], 'hfov': 26, 'state': {}, 'note': E + ' (head_outside): door closed, from outside on to the head of the door'},
    {'name': 'head_inside_mat', 'kind': 'mat', 'tags': ['cand'], 'eye': [812, -395, 172], 'target': [790, -435, 211], 'hfov': 34, 'state': {}, 'note': 'the head_inside camera once more with the swatch material: door closed'},
    {'name': 'head_open_mat', 'kind': 'mat', 'tags': ['cand'], 'eye': [790, -372, 150], 'target': [790, -428, 204], 'hfov': 60, 'state': {'boarding_ramp': 't1'}, 'xf': {'SM_TL26_BoardingRampLower': low},
     'note': 'author view: ramp down (lower flight at the 107.5 cm travel of candidate-b4-g1a), standing in the vestibule in front of the open door and looking up at the head of the opening with the lip hanging from it'}]
json.dump({'details': {}, 'shots': shots}, open(OUT, 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1); print('W2_SHOTS', len(shots))
