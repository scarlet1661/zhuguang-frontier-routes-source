# MAIN702-p1 (Claude): east-side crossings (contact and 5 cm) and the clearance at the W1 / E1 zone edges, with the corrected in-triangle sampling
# of m1_heel.py (imported, not re-executed). Usage: python m1b_extra.py <MAIN701 src> <out json>
import sys, os, json, math
sys.dont_write_bytecode = True; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import m1_heel as M
M.setup(sys.argv[1]); M.build(); OUT = sys.argv[2]
ex = {'eastSide': {'contact_sampledDeg': M.bracket(-77.6, -76.8, 1e-7, 0.05)[0], 'contact_surfaceBoundDeg': M.bracket(-77.6, -76.8, M.BND2, 0.05)[0],
                   'contact_note': 'true contact end lies between contact_sampledDeg (sampled d > 0) and contact_surfaceBoundDeg (sampled d = surface bound 1.125 mm)',
                   'fiveCm_bracketDeg': M.bracket(-76.3, -75.7, 0.05, 0.05)[0],
                   'witness': {k: M.wit(v) for k, v in (('minus77p52', -77.52), ('minus76p191', -76.191), ('minus75p97', -75.97))}}, 'zoneEdges': {}}
for th in (-123.438, -121.6, -115.7, -110.699, -109.646, -106.528, -105.5, -99.364):
    ex['zoneEdges']['%.3f' % th] = M.wit(th)
json.dump(ex, open(OUT, 'w'), indent=1); print('EXTRA_OK', json.dumps(ex)[:1500])
