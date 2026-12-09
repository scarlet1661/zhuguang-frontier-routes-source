import sys, os, json
sys.dont_write_bytecode = True
import numpy as np
sys.path.insert(0, sys.argv[2])
from cp_core import *
from cp_grips import setup
from cp_tune import placement
Q = 'q(roll, pitch, yaw deg; hand anchor shift along, to palm, to thumb cm; world shift cm)'
out, rig, sc, HS = setup(sys.argv[1], 'fix'); f = {n: placement(rig, sc, n, json.load(open(os.path.join(out, 'work', 'tune_fix_%s.json' % n), encoding='utf-8'))[Q], HS)[1] for n in ('steady', 'pull', 'raise', 'fold', 'carry')}
def apart(a, ma, b, mb): A_ = hp(f[a](ma), HS['l'][0][::3]); B_ = hp(f[b](mb), HS['r'][0][::3]); return round(float(np.sqrt(((A_[:, None] - B_[None]) ** 2).sum(-1)).min()), 2)
print('pull', [(m, apart('steady', 42, 'pull', m)) for m in range(60, 101, 4)]); print('raise', [(m, apart('steady', 42, 'raise', m)) for m in (51, 55, 60)], 'fold', [(m, apart('steady', 42, 'fold', m)) for m in (51, 55, 60)], 'carry', apart('steady', 42, 'carry', 42))
