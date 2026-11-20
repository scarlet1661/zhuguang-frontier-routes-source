# MAIN698 backup (Claude, read-only): where the 0.40 m pad -> deck step is on the MAIN691 route and whether any installed piece forms a step there.
# Usage: python s2_step.py <site.npz> <MAIN691 route.json> <out json>
import sys, json
import numpy as np
S = np.load(sys.argv[1]); R = json.load(open(sys.argv[2], encoding='utf-8')); OUT = sys.argv[3]
B = S['berth'].reshape(-1, 3); D = S['008'].reshape(-1, 3)
found = {}
for k in S.keys():
    T = S[k].reshape(-1, 3, 3); c = T.mean(1); zmn = T[:, :, 2].min(1); zmx = T[:, :, 2].max(1)
    m = (zmx > -2.04) & (zmn < -1.66) & (((np.abs(c[:, 1] + 60) < 3) & (np.abs(c[:, 0]) < 75)) | ((np.abs(c[:, 0] - 70) < 3) & (c[:, 1] < -55)))
    if m.any(): found[k] = int(m.sum())
legs = {l['to']: l for l in R['legs']}
rep = {'padTopZ': -1.65, 'padTopNote': 'site.npz berth quad x -70..70, y -60..60; engineering scripts set it to -1.655 (pad underside -2.155 per MAIN670 facts)',
       'deck008TopZ': float(D[:, 2].max()), 'deck008Extent': {'x': [float(D[:, 0].min()), float(D[:, 0].max())], 'y': [float(D[:, 1].min()), float(D[:, 1].max())]},
       'stepHeightM': round(float(-1.65 - D[:, 2].max()), 3), 'stepLine': 'pad south edge y = -60, x -70..70 (deck 008 begins at y -60); east of the pad (x > 70, y -60..60) there is no deck, so that edge is not a walk step',
       'routeCrossing': R['path'][0]['siteM'][:2], 'distanceStepToLadderFootM': round(legs['between bins 011 / 012']['planM'] + legs['ladder foot (deck 008)']['planM'], 1),
       'installedPiecesSpanningTheStep': found or 'none (no triangle spans z -2.04 .. -1.66 within 3 m of the south / east pad edges in the installed belt_mine rows)',
       'pad577BaseS': {'y': [-58.5, -47.5], 'zTop': -2.15, 'note': 'support under the pad, not a tread'},
       'ladderFoot': 'foot plates on deck 008 top -2.05; first rung at -1.75 (0.30 m pitch) - no 0.40 m step at the ladder foot',
       'berthWide': 'the pad south edge and the step are outside the berth-wide frame (MAIN691 route.json)'}
json.dump(rep, open(OUT, 'w', encoding='utf-8'), indent=1, ensure_ascii=False); print('STEP_OK', json.dumps(rep, ensure_ascii=False)[:400])
