# TL26 wardrobe B / record desk A / lab stool A, formal (Claude): shots file for one formal step, from the study cameras of preview-wardrobe-desk-stool (wd_shots.json),
# posed through the states of the work dir's data/placements.json (W: closed / open; S: parked / in use); D has no moving part.
# Usage: python -B fm_shots.py <W|D|S> <study wd_shots.json> <out shots json>
import sys, json, copy
sys.dont_write_bytecode = True
MODE, SRC, OUT = sys.argv[1:4]
S0 = {s['name']: s for s in json.load(open(SRC, encoding='utf-8'))['shots']}
def shot(name, new, xf=None, tint=None, note=''):
    s = copy.deepcopy(S0[name]); s.pop('tags', None); s['name'] = new; s['note'] = (s.get('note', '') + ' | ' + note).strip(' |')
    if xf: s['xf'] = xf
    if tint: s['tint'] = tint
    return s
if MODE == 'W':
    T = ['SM_TL26_WardrobeLeafFore', 'SM_TL26_WardrobeLeafAft']
    SH = [shot('w_full', 'w_full_closed', 'wardrobe_closed', note='formal, leaves as authored'), shot('w_full', 'w_full_open', 'wardrobe_open', note='formal, leaves posed by t1 of placements.json'),
          shot('w_obl', 'w_obl_closed', 'wardrobe_closed', T, 'grey, the two leaf parts tinted'), shot('w_obl', 'w_obl_half', 'wardrobe_half', T, 'grey, t = 45 deg by tHalf of placements.json'), shot('w_obl', 'w_obl_open', 'wardrobe_open', T, 'grey, open')]
elif MODE == 'D':
    SH = [shot('d_full', 'd_full_formal', note='formal'), shot('d_obl', 'd_obl_formal', note='formal, grey')]
else:
    T = ['SM_TL26_LabStool']
    SH = [shot('s_full', 's_full_parked', 'lab_stool_parked', note='formal, stool parked (as authored)'), shot('s_full', 's_full_use', 'lab_stool_in_use', note='formal, stool in use (t1)'),
          shot('s_obl', 's_obl_parked', 'lab_stool_parked', T, 'grey, stool part tinted'), shot('s_obl', 's_obl_use', 'lab_stool_in_use', T, 'grey, in use')]
json.dump({'placements': {}, 'details': {}, 'shots': SH}, open(OUT, 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1); print('SHOTS', [s['name'] for s in SH])
