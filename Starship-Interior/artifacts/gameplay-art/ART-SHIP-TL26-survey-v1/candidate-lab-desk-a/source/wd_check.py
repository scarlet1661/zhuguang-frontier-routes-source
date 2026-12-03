# TL26 three-group refinement study (Claude): checks of the wardrobe / desk / stool A-B variants against the current ship (now).
#   static    new faces against the rest of the ship: crossings per pair; intended only where a piece is seated into the deck / liner / aft wall by design (ANCHOR)
#   internal  crossings between new pieces: only the intended joints (INTENDED)
#   routes    every route of the layout (capsule r 32, h 178): margin to the new pieces, no worse than now (or >= 3)
#   liner     wardrobe: nothing deeper than 0.25 into the rest cabin liner line
#   swing     wardrobe A: the leaf (with pull, tongue, hinge knuckles) turned 0..90 deg in 5 deg steps; B: the fore leaf turned t, the aft leaf folded -2t about the fold axis
#             then turned with it (t 0..90 in 5 deg steps): crossings with everything fixed (hinge knuckles / pins / fold hinges around their axes excepted); swept plan reach
#   knee      desk: lowest new face over the knee zone (x 20..58, y 300..420) and the clear height under the front nosing / apron
#   stool     knee front (seat centre + 48) to the bench face x 334, foot rest height, seat height to the bench top
#   mesh      degenerate limit (UE drops |cross|^2 < 1e-8) and coplanar overlaps (> 1 mm^2 blocks)
# Usage: python -B wd_check.py <work dir (layout.json, <tag>/data/pieces.npz)> <now pieces.npz> <staging-p0 dir>
import sys, os, json, collections, math
import numpy as np
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import b2_kit as K
W, NOW, P0 = sys.argv[1:4]; LAY = K.jl(os.path.join(W, 'layout.json')); L0 = K.jl(os.path.join(P0, 'data', 'layout.json'))
ROUTES = sorted(L0['routes']); L0r = dict(L0, routes={k: dict(v, points=[list(p)[:2] for p in v['points']]) for k, v in L0['routes'].items()})
IC, IS = 'SM_TL26_Interior_Crew', 'SM_TL26_Interior_Sample'
GROUP = {'W': (IC, ['wardrobe']), 'D': (IS, ['lab_desk']), 'S': (IS, ['lab_stool'])}
ANCHOR = {'wardrobe_end_aft', 'wardrobe_end_fore', 'wardrobe_kick', 'wardrobe_cleat', 'wardrobe_scribe_bead_rnd', 'wardrobe_crown', 'wardrobe_crown_bead_rnd', 'wardrobe_back', 'wardrobe_top',
          'lab_desk_wall_rail', 'lab_desk_leg_web', 'lab_desk_leg_flange', 'lab_desk_leg_foot', 'lab_desk_cable_gland_rnd', 'lab_desk_top', 'lab_desk_trough',
          'lab_stool_base', 'lab_stool_dock_foot', 'lab_stool_frame_rnd'}
r2 = lambda v: None if v is None else round(float(v), 2)
EXEMPT = {'WAo': 'all', 'WBo': 'all', 'SAp': ['R1_sample'], 'SBp': ['R1_sample']}
WHY = {'WAo': 'door held open (transient): margins reported as the space cost, not a pass / fail', 'WBo': 'door held open (transient): margins reported as the space cost, not a pass / fail',
       'SAp': 'R1_sample is the sample carrier path; its last leg runs over the bench top at z 92..97 (x 366..367), its plan capsule r 32 already reaches the bench face x 334; the parked seat top is 60, 32 below the path', 'SBp': 'as SAp'}
def near(T, lo, hi, pad): return np.all(T.max(1) >= lo - pad, 1) & np.all(T.min(1) <= hi + pad, 1)
def pairset(L): return {tuple(sorted(p)) for p in L}
IW = ['wardrobe_end_aft wardrobe_top', 'wardrobe_end_aft wardrobe_crown', 'wardrobe_end_fore wardrobe_crown', 'wardrobe_end_fore wardrobe_top', 'wardrobe_crown wardrobe_top',
      'wardrobe_crown wardrobe_crown_bead_rnd', 'wardrobe_crown_bead_rnd wardrobe_end_aft', 'wardrobe_crown_bead_rnd wardrobe_end_fore', 'wardrobe_end_aft wardrobe_scribe_bead_rnd',
      'wardrobe_back wardrobe_end_aft', 'wardrobe_back wardrobe_end_fore', 'wardrobe_back wardrobe_top', 'wardrobe_back wardrobe_floor', 'wardrobe_back wardrobe_divider', 'wardrobe_back wardrobe_shelf',
      'wardrobe_back wardrobe_shelf_top', 'wardrobe_end_aft wardrobe_floor', 'wardrobe_end_fore wardrobe_floor', 'wardrobe_end_aft wardrobe_shelf_top', 'wardrobe_end_fore wardrobe_shelf',
      'wardrobe_divider wardrobe_shelf', 'wardrobe_divider wardrobe_shelf_top', 'wardrobe_divider wardrobe_floor', 'wardrobe_divider wardrobe_top', 'wardrobe_kick wardrobe_floor',
      'wardrobe_end_aft wardrobe_kick', 'wardrobe_end_fore wardrobe_kick', 'wardrobe_cleat wardrobe_cleat', 'wardrobe_cleat wardrobe_cleat_bolt_rnd', 'wardrobe_cleat wardrobe_end_aft', 'wardrobe_cleat wardrobe_end_fore',
      'wardrobe_fiddle wardrobe_shelf', 'wardrobe_fiddle wardrobe_end_fore', 'wardrobe_divider wardrobe_fiddle', 'wardrobe_folded wardrobe_shelf', 'wardrobe_rod_rnd wardrobe_rod_socket_rnd', 'wardrobe_back wardrobe_rod_socket_rnd',
      'wardrobe_rod_drop wardrobe_rod_socket_rnd', 'wardrobe_rod_drop wardrobe_shelf_top', 'wardrobe_hanger_rnd wardrobe_hanger_rnd', 'wardrobe_hanger_rnd wardrobe_rod_rnd', 'wardrobe_garment wardrobe_hanger_rnd',
      'wardrobe_strap wardrobe_strap_anchor', 'wardrobe_strap wardrobe_strap_buckle', 'wardrobe_end_aft wardrobe_strap_anchor', 'wardrobe_divider wardrobe_strap_anchor',
      'wardrobe_rebate_stop wardrobe_rebate_stop', 'wardrobe_end_aft wardrobe_rebate_stop', 'wardrobe_end_fore wardrobe_rebate_stop', 'wardrobe_rebate_stop wardrobe_top', 'wardrobe_floor wardrobe_rebate_stop',
      'wardrobe_end_aft wardrobe_strike', 'wardrobe_strike wardrobe_tongue', 'wardrobe_end_aft wardrobe_tongue',
      'wardrobe_door wardrobe_pull_pad', 'wardrobe_pull_pad wardrobe_pull_rnd', 'wardrobe_door wardrobe_tongue', 'wardrobe_door wardrobe_hinge_rnd',
      'wardrobe_leaf_aft wardrobe_pull_pad', 'wardrobe_leaf_aft wardrobe_tongue', 'wardrobe_guide_pin_rnd wardrobe_leaf_aft', 'wardrobe_guide_pin_rnd wardrobe_track', 'wardrobe_fold_hinge_rnd wardrobe_leaf_aft',
      'wardrobe_fold_hinge_rnd wardrobe_leaf_fore', 'wardrobe_leaf_fore wardrobe_pivot_pin_rnd', 'wardrobe_pivot_block wardrobe_pivot_pin_rnd', 'wardrobe_pivot_pin_rnd wardrobe_track',
      'wardrobe_end_fore wardrobe_track', 'wardrobe_end_aft wardrobe_track', 'wardrobe_track wardrobe_top', 'wardrobe_rebate_stop wardrobe_track', 'wardrobe_end_fore wardrobe_pivot_block',
      'wardrobe_floor wardrobe_pivot_block', 'wardrobe_pivot_block wardrobe_rebate_stop',
      'wardrobe_hinge_leaf wardrobe_hinge_rnd', 'wardrobe_hinge_plate wardrobe_hinge_rnd', 'wardrobe_door wardrobe_hinge_plate', 'wardrobe_end_fore wardrobe_hinge_leaf', 'wardrobe_pivot_pin_rnd wardrobe_top']
ID = ['lab_desk_nosing lab_desk_top', 'lab_desk_cable_riser lab_desk_top', 'lab_desk_apron lab_desk_leg_web', 'lab_desk_trough lab_desk_top', 'lab_desk_bracket lab_desk_bracket_flange', 'lab_desk_bracket lab_desk_top', 'lab_desk_bracket lab_desk_wall_rail',
      'lab_desk_bracket_flange lab_desk_wall_rail', 'lab_desk_bracket lab_desk_trough', 'lab_desk_cable_gland_rnd lab_desk_wall_rail', 'lab_desk_cable_gland_rnd lab_desk_trough', 'lab_desk_grommet_rnd lab_desk_top',
      'lab_desk_dock_base lab_desk_top', 'lab_desk_dock_back lab_desk_dock_base', 'lab_desk_dock_base lab_desk_dock_lip', 'lab_desk_board lab_desk_board_clip', 'lab_desk_dock_back lab_desk_dock_clip',
      'lab_desk_board lab_desk_dock_clip', 'lab_desk_board_clip lab_desk_dock_clip', 'lab_desk_wall_rail lab_desk_top',
      'lab_desk_leg_flange lab_desk_leg_web', 'lab_desk_leg_foot lab_desk_leg_web', 'lab_desk_leg_flange lab_desk_leg_foot', 'lab_desk_leg_bolt_rnd lab_desk_leg_foot', 'lab_desk_leg_flange lab_desk_top',
      'lab_desk_leg_web lab_desk_top', 'lab_desk_pocket_ledge lab_desk_pocket_plate', 'lab_desk_pocket_plate lab_desk_pocket_spacer', 'lab_desk_pocket_ledge lab_desk_pocket_spacer', 'lab_desk_leg_web lab_desk_pocket_ledge',
      'lab_desk_leg_web lab_desk_pocket_spacer', 'lab_desk_board lab_desk_pocket_ledge', 'lab_desk_leg_web lab_desk_pocket_catch', 'lab_desk_pocket_catch lab_desk_pocket_plate', 'lab_desk_apron lab_desk_top',
      'lab_desk_apron lab_desk_leg_flange', 'lab_desk_apron lab_desk_bracket', 'lab_desk_apron lab_desk_bracket_flange', 'lab_desk_leg_foot lab_desk_cable_gland_rnd', 'lab_desk_cable_riser lab_desk_leg_foot',
      'lab_desk_cable_riser lab_desk_trough', 'lab_desk_cable_gland_rnd lab_desk_cable_riser', 'lab_desk_leg_flange lab_desk_trough', 'lab_desk_leg_web lab_desk_trough', 'lab_desk_leg_flange lab_desk_wall_rail',
      'lab_desk_nosing lab_desk_leg_flange', 'lab_desk_nosing lab_desk_leg_web', 'lab_desk_nosing lab_desk_apron', 'lab_desk_leg_web lab_desk_nosing']
ISt = ['lab_stool_base lab_stool_post_rnd', 'lab_stool_post_rnd lab_stool_ring_collar_rnd', 'lab_stool_ring_collar_rnd lab_stool_ring_spoke_rnd', 'lab_stool_foot_ring_rnd lab_stool_ring_spoke_rnd',
       'lab_stool_hub_rnd lab_stool_post_rnd', 'lab_stool_hub_plate_rnd lab_stool_hub_rnd', 'lab_stool_gusset lab_stool_hub_rnd', 'lab_stool_gusset lab_stool_hub_plate_rnd', 'lab_stool_gusset lab_stool_shell',
       'lab_stool_hub_plate_rnd lab_stool_shell', 'lab_stool_cushion_rnd lab_stool_shell', 'lab_stool_gusset lab_stool_post_rnd', 'lab_stool_hub_plate_rnd lab_stool_post_rnd',
       'lab_stool_frame_rnd lab_stool_frame_rnd', 'lab_stool_dock_foot lab_stool_frame_rnd', 'lab_stool_cross_rnd lab_stool_frame_rnd', 'lab_stool_footrest_rnd lab_stool_frame_rnd',
       'lab_stool_footrest_rnd lab_stool_footrest_sleeve_rnd', 'lab_stool_frame_rnd lab_stool_seat_clip', 'lab_stool_seat_clip lab_stool_shell', 'lab_stool_cushion lab_stool_shell']
INTENDED = {'W': pairset([p.split() for p in IW]), 'D': pairset([p.split() for p in ID]), 'S': pairset([p.split() for p in ISt])}
WL = [(-93.4, 0.0), (-80.7, 34.3), (-74.0, 85.0), (-80.7, 135.7), (-100.3, 183.0), (-115.0, 205.0), (-131.4, 223.6), (-172.0, 254.7)]
def wall_y(z): return np.interp(z, [p[1] for p in WL], [p[0] for p in WL])
R = {}
S0 = K.Pieces(NOW); PART0 = S0.part.astype(str); PCE0 = S0.piece.astype(str)
R['now'] = {}
for g, (pt, pcs) in GROUP.items():
    S0.new = (PART0 == pt) & np.isin(PCE0, pcs); R['now'][g] = K.route_margins(S0, L0r, ROUTES, [pt])
print('now routes', {g: {k: v['marginToCapsuleCm'] for k, v in r.items() if v['nearestNewPiece']} for g, r in R['now'].items()}, flush=True)
def swing_sets(S, tag):
    """moving faces (dict name -> mask) and the pose function for the wardrobe swing study"""
    pc = S.piece.astype(str); new = S.new
    if tag == 'WA':
        mv = new & np.isin(pc, ['wardrobe_door', 'wardrobe_pull_pad', 'wardrobe_pull_rnd', 'wardrobe_tongue', 'wardrobe_hinge_rnd', 'wardrobe_hinge_plate'])
        def pose(T, deg, idx): return K.xform(T, K.rot_about(np.array([160.05, -152.9, 0.0]), [0, 0, 1], deg))
        return {'all': mv}, pose
    leaf1 = new & np.isin(pc, ['wardrobe_leaf_aft', 'wardrobe_pull_pad', 'wardrobe_pull_rnd', 'wardrobe_tongue', 'wardrobe_guide_pin_rnd'])
    leaf2 = new & np.isin(pc, ['wardrobe_leaf_fore'])
    def pose(T, deg, which):
        if which == 'aft': T = K.xform(T, K.rot_about(np.array([111.0, -150.1, 0.0]), [0, 0, 1], -2 * deg))
        return K.xform(T, K.rot_about(np.array([158.8, -151.1, 0.0]), [0, 0, 1], deg))
    return {'aft': leaf1, 'fore': leaf2}, pose
def swing(S, tag):
    sets, pose = swing_sets(S, tag); pc = S.piece.astype(str); movall = np.zeros(len(S.n), bool)
    for m in sets.values(): movall |= m
    TF, OF = S.tris(~movall & ~np.isin(S.part.astype(str), ['SM_TL26_Glass'])); mF = near(TF, np.array([40.0, -280.0, -5.0]), np.array([180.0, -100.0, 200.0]), 0.0); TF, OF = TF[mF], OF[mF]
    cr = collections.Counter(); unexpected = collections.Counter(); reach = 0.0; ex = {('wardrobe_hinge_rnd', '*'), ('wardrobe_pivot_pin_rnd', '*'), ('wardrobe_fold_hinge_rnd', '*'), ('wardrobe_tongue', 'wardrobe_end_aft'), ('wardrobe_tongue', 'wardrobe_strike'), ('wardrobe_guide_pin_rnd', 'wardrobe_track'), ('wardrobe_hinge_rnd', 'wardrobe_hinge_leaf')}
    TM = {k: S.tris(m) for k, m in sets.items()}
    for deg in np.arange(0.0, 90.0001, 5.0):
        PO = {k: (pose(T, deg, k), O) for k, (T, O) in TM.items()}
        for k, (T, O) in PO.items():
            reach = min(reach, float(T[:, :, 1].min()) + 152.0)
            for mp in sorted(set(pc[O].tolist())):
                A = T[pc[O] == mp]; m = near(TF, A.reshape(-1, 3).min(0), A.reshape(-1, 3).max(0), 0.5)
                for fp in sorted(set(pc[OF[m]].tolist())):
                    c = K.crossings(A, TF[m][pc[OF[m]] == fp])
                    if c:
                        cr['%s x %s' % (mp, fp)] += c
                        if (fp, '*') not in ex and (mp, fp) not in ex and not (deg == 0.0 and (mp, fp) in {('wardrobe_tongue', 'wardrobe_end_aft'), ('wardrobe_tongue', 'wardrobe_strike'), ('wardrobe_guide_pin_rnd', 'wardrobe_track'), ('wardrobe_hinge_rnd', 'wardrobe_hinge_leaf')}): unexpected['%s x %s @%d' % (mp, fp, deg)] += c
        if len(PO) == 2:
            (Ta, Oa), (Tf, Of) = PO['aft'], PO['fore']; a = Ta[pc[Oa] == 'wardrobe_leaf_aft']; c = K.crossings(a, Tf)
            if c: cr['wardrobe_leaf_aft x wardrobe_leaf_fore'] += c; unexpected['wardrobe_leaf_aft x wardrobe_leaf_fore @%d' % deg] += c
    return {'stepsDeg': 5.0, 'poses': 19, 'crossings': dict(cr), 'unexpected': dict(unexpected), 'reachInFrontOfCarcassCm': r2(-reach), 'ok': not unexpected}
for tag in ('WA', 'WAo', 'WB', 'WBo', 'DA', 'DB', 'SAu', 'SAp', 'SBu', 'SBp'):
    g = tag[0]; S = K.Pieces(os.path.join(W, tag, 'data', 'pieces.npz')); pc = S.piece.astype(str); new = S.new; TN, ON = S.tris(new); TO, OO = S.tris(~new); r = {}
    names = sorted(set(pc[new].tolist())); grp = {nm: TN[pc[ON] == nm] for nm in names}
    lo, hi = TN.reshape(-1, 3).min(0), TN.reshape(-1, 3).max(0); mN = near(TO, lo, hi, 2.0); TOn = TO[mN]; OOn = OO[mN]; st = {}
    for nm in names:
        gg = grp[nm]; m = near(TOn, gg.reshape(-1, 3).min(0), gg.reshape(-1, 3).max(0), 1.0)
        for op in sorted(set(pc[OOn[m]].tolist())):
            c = K.crossings(gg, TOn[m][pc[OOn[m]] == op])
            if c: st['%s x %s' % (nm, op)] = {'crossings': c, 'intended': nm in ANCHOR}
    r['static'] = {'pairs': st, 'ok': all(v['intended'] for v in st.values())}
    it = {}
    for i, a in enumerate(names):
        for b in names[i:]:
            if a == b and not a.endswith('_rnd') and a not in ('wardrobe_cleat', 'wardrobe_rebate_stop'): continue
            c = K.crossings(grp[a], grp[b]) if a != b else 0
            if c: it['%s x %s' % (a, b)] = {'crossings': c, 'intended': tuple(sorted((a, b))) in INTENDED[g]}
    r['internal'] = {'pairs': it, 'ok': all(v['intended'] for v in it.values())}
    pt = GROUP[g][0]; rm = K.route_margins(S, L0r, ROUTES, [pt]); r['routes'] = {k: v for k, v in rm.items()}
    ex_ = EXEMPT.get(tag, []); r['routesExempt'] = {'routes': ex_, 'why': WHY.get(tag)} if ex_ else None
    rok = all(rm[k]['marginToCapsuleCm'] >= min(R['now'][g][k]['marginToCapsuleCm'], 3.0) - 1e-6 for k in rm if not (ex_ == 'all' or k in ex_)); r['routesOk'] = rok
    r['routesNear'] = {k: r2(v['marginToCapsuleCm']) for k, v in rm.items() if v['marginToCapsuleCm'] < 60}
    r['routesNearNow'] = {k: r2(R['now'][g][k]['marginToCapsuleCm']) for k in r['routesNear']}
    V = TN.reshape(-1, 3)
    if g == 'W':
        into = float((V[:, 1] - wall_y(V[:, 2])).max()); r['liner'] = {'maxIntoLinerCm': r2(into), 'ok': into <= 0.25}
        if not tag.endswith('o'): r['swing'] = swing(S, tag)
    if g == 'D':
        m = (V[:, 0] > 20.0) & (V[:, 1] > 300.0) & (V[:, 1] < 420.0) & (V[:, 2] < 73.6); mf = (V[:, 0] > 44.0) & (V[:, 2] < 73.6) & (V[:, 1] > 280.0) & (V[:, 1] < 425.0)
        r['knee'] = {'lowestNewUnderTopKneeZone': r2(V[m, 2].min()) if m.any() else None, 'clearUnderFrontCm': r2(V[mf, 2].min()) if mf.any() else None,
                     'floorPiecesInKneeZone': sorted(set(pc[ON][np.any((TN[:, :, 0] > 20) & (TN[:, :, 1] > 300) & (TN[:, :, 1] < 420) & (TN[:, :, 2] < 60), 1)].tolist()))}
    if g == 'S':
        xc = LAY[tag]['centre'][0]; front = float(V[:, 0].max())
        r['stool'] = {'seatCentreX': xc, 'kneeFrontX': xc + 48.0, 'kneeToBenchFaceCm': r2(334.0 - (xc + 48.0)), 'frontMostX': r2(front), 'gapToBenchFaceCm': r2(334.0 - front),
                      'seatTop': r2(V[:, 2].max()), 'benchTopMinusSeat': r2(90.0 - V[:, 2].max()), 'footSupportZ': 24.0 if tag[1] == 'A' else 16.0}
    mc, cop = K.mesh_checks(S); r['mesh'] = {'minCross2': mc, 'coplanar': cop, 'ok': mc >= 1e-8 and not cop.get('pairsAbove1mm2')}
    r['ok'] = r['static']['ok'] and r['internal']['ok'] and rok and r['mesh']['ok'] and r.get('liner', {}).get('ok', True) and r.get('swing', {}).get('ok', True)
    R[tag] = r
    print(tag, 'ok', r['ok'], 'routesOk', rok, r['routesNear'], 'now', r['routesNearNow'], '\n static not intended', {k: v['crossings'] for k, v in st.items() if not v['intended']},
          '\n static intended', {k: v['crossings'] for k, v in st.items() if v['intended']}, '\n internal not intended', {k: v['crossings'] for k, v in it.items() if not v['intended']},
          '\n', {k: r[k] for k in ('liner', 'swing', 'knee', 'stool') if k in r}, '\n mesh', r['mesh'], flush=True)
R['allPassed'] = all(R[t]['ok'] for t in R if t != 'now')
json.dump(R, open(os.path.join(W, 'check.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1, default=lambda o: o.item() if hasattr(o, 'item') else str(o))
print('ALL', R['allPassed'])
