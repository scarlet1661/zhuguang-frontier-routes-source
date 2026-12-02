# TL26 import prep (Claude, read only): every part of engineering's last isolated assembly (TL26HelmSeatB7R1 selection "after") against the newest author FBX
# of the same name in the TL26 packages; plus the Interior_Sample of each client capture set (which file the base frames show).
# Usage: python -B r1_parts.py <out json>
import sys, os, json, hashlib, glob
sys.dont_write_bytecode = True
ART = r'C:\Users\A\Documents\ChatGPT\游戏\Starship-Interior\artifacts\gameplay-art\ART-SHIP-TL26-survey-v1'
EV = r'C:\Users\A\Documents\ChatGPT\游戏\Starship-Unreal-Lab\Automation\Evidence'
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
sel = json.load(open(os.path.join(EV, 'TL26HelmSeatB7R1', 'selection.json'), encoding='utf-8'))['after']
newest = {}
for f in glob.glob(os.path.join(ART, 'candidate-*', 'fbx', '*.fbx')) + glob.glob(os.path.join(ART, 'staging-*', 'fbx', '*.fbx')):
    pkg = f.split(os.sep)[-3]; part = os.path.basename(f)[:-4]; t = os.path.getmtime(os.path.join(ART, pkg, 'SHA256SUMS.txt'))
    if part not in newest or t > newest[part][0]: newest[part] = (t, pkg, f)
rows = {}
for part, s in sorted(sel.items()):
    t, pkg, f = newest.get(part, (0, None, None)); h = sha(f) if f else None
    rows[part] = {'engineering': {'pack': s['pack'], 'sha256': s['sha256'][:8], 'triangles': s['triangles']}, 'newestAuthor': {'pack': pkg, 'sha256': h[:8] if h else None},
                  'same': h == s['sha256']}
extra = sorted(set(newest) - set(sel))
caps = {}
for d in sorted(glob.glob(os.path.join(EV, 'TL26*', 'selection.json')) + glob.glob(os.path.join(EV, 'TL26*', '*', 'selection.json'))):
    S = json.load(open(d, encoding='utf-8'))
    caps[os.path.relpath(d, EV)] = {k: (S[k]['SM_TL26_Interior_Sample']['pack'], S[k]['SM_TL26_Interior_Sample']['sha256'][:8]) for k in ('before', 'after') if k in S and 'SM_TL26_Interior_Sample' in S[k]}
out = {'parts': rows, 'authorPartsNotInAssembly': extra, 'interiorSampleByCaptureSet': caps}
json.dump(out, open(sys.argv[1], 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
for p, r in rows.items():
    if not r['same']: print('DIFF', p, r)
print('SAME', sum(r['same'] for r in rows.values()), 'of', len(rows), 'extra', extra)
for k, v in caps.items(): print('CAP', k, v)
