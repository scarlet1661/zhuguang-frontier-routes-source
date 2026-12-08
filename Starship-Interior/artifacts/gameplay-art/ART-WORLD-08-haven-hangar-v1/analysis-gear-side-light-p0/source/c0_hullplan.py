# MAIN687 hull plan profile (Claude): K-01 exterior shell parts only (manifest name starting Hull_ / Cockpit_), per 50 cm x slice the y extent of
# vertices above z -100. Usage: python c0_hullplan.py <src dir> <out json>
import sys, os, json, numpy as np
sys.dont_write_bytecode = True; sys.path.insert(0, sys.argv[1]); import k1_fbx
SD = r'C:\Users\A\Documents\ChatGPT\游戏\Starship-Unreal-Lab\SourceData'; MAN = json.load(open(os.path.join(SD, 'import-manifest.json'), encoding='utf-8-sig'))
sel = [p for p in MAN['parts'] if p.get('fbx') and (p['name'].startswith('Hull_') or p['name'].startswith('Cockpit_'))]; by = {}
for p in sel: by.setdefault(p['fbx'], []).append(p)
Vs = []
for fb, pl in by.items():
    mm = k1_fbx.batch_models(os.path.join(SD, 'FBX', fb), wanted={p['id'] for p in pl})
    for p in pl:
        if p['id'] in mm: Vs.append(mm[p['id']]['V'] * [100, -100, 100] + p['origin'])
V = np.concatenate(Vs); prof = []
for x in np.arange(np.floor(V[:, 0].min() / 50) * 50, V[:, 0].max() + 50, 50):
    m = (V[:, 0] >= x - 25) & (V[:, 0] < x + 25) & (V[:, 2] > -100)
    if m.any(): prof.append([float(x), float(V[m, 1].min()), float(V[m, 1].max())])
json.dump({'hullPlanProfile': prof, 'parts': len(sel)}, open(sys.argv[2], 'w')); print('HULLPLAN_OK', len(sel), len(prof))
