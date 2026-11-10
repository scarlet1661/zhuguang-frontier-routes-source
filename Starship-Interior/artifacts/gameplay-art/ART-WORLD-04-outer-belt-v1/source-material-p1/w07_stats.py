import sys, os, json
import numpy as np
from PIL import Image
R, tag = sys.argv[1], sys.argv[2]; out = {}
for s in ('outer_hub', 'belt_mine', 'silent_relay'):
    a = np.asarray(Image.open(os.path.join(R, 'staging-p0', 'frames', 'W04P0_%s_arrival.png' % s)).convert('RGB')).astype(int); b = np.asarray(Image.open(os.path.join(R, 'work-material-p1', 'frames', 'W04P1_%s_arrival_after.png' % s)).convert('RGB')).astype(int)
    d = np.abs(a - b).max(-1); obj = (np.abs(a - a[5, 5]).max(-1) > 6) | (np.abs(b - b[5, 5]).max(-1) > 6); sat = lambda x: float((x.max(-1) - x.min(-1))[obj].mean())
    out[s] = {'objectPixels': int(obj.sum()), 'changedOver12Pct': round(100.0 * float((d[obj] > 12).mean()), 1), 'changedOver30Pct': round(100.0 * float((d[obj] > 30).mean()), 1), 'meanChromaBefore': round(sat(a), 1), 'meanChromaAfter': round(sat(b), 1)}
    print(s, out[s])
p = os.path.join(R, 'work-material-p1', 'data', 'attempts.json'); J = json.load(open(p, encoding='utf-8')) if os.path.exists(p) else {}; J[tag] = out; json.dump(J, open(p, 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)