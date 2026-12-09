import sys, os, json
sys.path.insert(0, sys.argv[2]); import numpy as np
from cp_core import *; from cp_grips import setup, gaps; from cp_tune import placement, CASES
out, rig, sc, HS = setup(sys.argv[1], 'fix')
for nm in ('unlock','liftpush','carry','steady','raise','pull','fold','lock'):
    q = json.load(open(os.path.join(out,'work','tune_fix_%s.json'%nm)))['q(roll, pitch, yaw deg; hand anchor shift along, to palm, to thumb cm; world shift cm)']; k, f = placement(rig, sc, nm, q); fr = CASES[nm]['frames']
    print(nm, k, [(m, gaps(rig, sc, HS, k, f(m), m)[:2]) for m in (fr[0], fr[-1])])
