import sys, os, json
sys.dont_write_bytecode = True
import numpy as np
sys.path.insert(0, sys.argv[2])
from cp_core import *
from cp_grips import setup, LID
import cp_tune
out, rig, sc, HS = setup(sys.argv[1], 'fix'); np.set_printoptions(precision=1, suppress=True)
for b in sc.boxes:
    if b['part'] == LID: print(b['piece'], [(k, np.round(np.array(v, float), 1).tolist()) for k, v in b.items() if k not in ('part', 'piece', 'key') and not isinstance(v, str)])
for gt in (-3.5, 3.5):
    cp_tune.CASES['steady'] = dict(cp_tune.CASES['steady'], pt=(-293.8, -350.6, 85.0), A=(-0.3, 0.0, -0.95), N=(-0.95, 0.0, 0.3), g=(15.9, 0.0, gt))
    M = cp_tune.placement(rig, sc, 'steady', np.zeros(10), HS)[1](42); P = hp(M, HS['l'][0]); print(gt, 'min', P.min(0), 'max', P.max(0), 'wrist', hp(M, rig.H['hand_l']), 'pen', sc.sd(P, 42, sc.near(42, P.min(0) - 1, P.max(0) + 1)).min())
