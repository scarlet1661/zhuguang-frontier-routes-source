import sys, os
sys.dont_write_bytecode = True
import numpy as np
np.set_printoptions(precision=1, suppress=True, linewidth=200)
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'source'))
from cp_core import *
from cp_grips import setup
out, rig, sc, HS = setup(os.path.abspath(sys.argv[1]), 'fix')
for i, b in enumerate(sc.boxes):
    Mw = sc.M(b['key'], 0); c = np.array([[x, y, z] for x in (b['lo'][0], b['hi'][0]) for y in (b['lo'][1], b['hi'][1]) for z in (b['lo'][2], b['hi'][2])]); w = hp(Mw, c); lo, hi = w.min(0), w.max(0)
    if hi[0] > -400 and lo[0] < -350 and hi[1] > -275 and lo[1] < -235 and hi[2] > 80 and hi[2] < 125: print(sc.name(i), lo, hi)