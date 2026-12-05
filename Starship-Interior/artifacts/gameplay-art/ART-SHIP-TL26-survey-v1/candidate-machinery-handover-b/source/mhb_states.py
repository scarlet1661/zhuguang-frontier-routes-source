# TL26 machinery handover B, formal (Claude): every formal placements state on the formal scene (cart authored parked) must put every moving face where the study state put it
# (study scene, cart authored docked). Run BEFORE Blender: the frames pose these states. -> <work>/data/states-check.json
# Usage: python -B mhb_states.py <work dir (wMHB)>
import sys, os, json
sys.dont_write_bytecode = True
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import b2_kit as B
W = sys.argv[1]; j = os.path.join; LO = B.jl(j(W, 'data', 'layout.json')); GROUP = LO['formalParts']['group']; MOV = GROUP + [LO['module']['part']] + list(LO['module']['hooks'])
F = B.Pieces(j(W, 'data', 'pieces.npz')); S = B.Pieces(j(W, 'study', 'data', 'pieces_B.npz')); PF = B.jl(j(W, 'data', 'placements.json')); PS = B.jl(j(W, 'study', 'data', 'placements.json'))['states']
def world(C, st):
    out = []
    for f in np.flatnonzero(np.isin(C.part, MOV)):
        P = C.pts[C.off[f]:C.off[f + 1]].astype(float); M = st.get(C.part[f])
        if M is not None: M = np.asarray(M, float); P = P @ M[:3, :3].T + M[:3, 3]
        out.append(P)
    return np.concatenate(out)
PAIRS = {'latched': 'b_parked', 'cart_docked': 'b_ready', 'cart_stop': 'b_stop', 'cart_lifted': 'b_lifted', 'cart_out': 'b_out', 'cart_seated': 'b_seated', 'cart_rolled': 'b_rolled', 'cart_landed': 'b_landed'}
res = {k: {'study': s, 'maxDeviationCm': float(np.abs(world(F, PF['states'][k]) - world(S, PS[s])).max())} for k, s in PAIRS.items()}
alias = PF['aliases']['cart_parked'] == 'latched'; ok = all(v['maxDeviationCm'] < 1e-3 for v in res.values()) and alias
t1 = {m['id']: m for m in PF['mechanisms']}; comp = {}
dock = np.array(t1['service_cart']['states']['t1'], float)                                         # composing the mechanism t1 matrices must give the lifted state
for mid, p in (('cart_lift_shaft_f', LO['formalParts']['shaftFront']), ('cart_lift_shaft_r', LO['formalParts']['shaftRear']), ('cart_lift_link', LO['formalParts']['link']), ('cart_lift_strips', LO['formalParts']['strips'])):
    M = dock @ np.array(t1[mid]['states']['t1'], float); comp[mid] = float(np.abs(M - np.array(PF['states']['cart_lifted'][p], float)).max())
hinge = {mid: float(np.abs(B.rot_about(t1[mid]['axisPointUECm'], t1[mid]['axis'], t1[mid]['rangeDeg'][1]) - np.array(t1[mid]['states']['t1'], float)).max()) for mid in ('cart_latch', 'cart_lift_shaft_f', 'cart_lift_shaft_r')}   # t1 = the stated axis and angle
comp['hingeT1EqualsAxisAngle'] = hinge; comp['latchInRolledState'] = 'dropped (the study state b_rolled keeps the latch as on the cart; released only while leaving the dock)'
ok = ok and all(v < 1e-5 for k, v in comp.items() if k.startswith('cart_lift')) and all(v < 1e-4 for v in hinge.values())
json.dump({'states': res, 'mechanismT1ComposedWithDockEqualsLiftedState': comp, 'aliasCartParkedIsLatched': alias, 'ok': bool(ok)}, open(j(W, 'data', 'states-check.json'), 'w', encoding='utf-8', newline='\n'), indent=1)
print('MHB_STATES', ok, json.dumps(res), json.dumps(comp))
