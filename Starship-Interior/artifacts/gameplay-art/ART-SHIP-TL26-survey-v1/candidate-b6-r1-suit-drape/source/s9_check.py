# ART-SHIP-TL26 TL26-BATCH-05 (Claude): checks of the vestibule equipment (suit locker, tool rack) built into SM_TL26_Interior_Crew.
#   kept      every polygon of the base ship outside the two replaced pieces is unchanged
#   envelope  all new geometry inside the two old boxes (= the kept collision boxes)
#   mount     what the new geometry crosses of the fixed ship (expected: only the deck the feet and the tray are let into)
#   seats     how each stowed item sits: let into its soft seat, clear of everything else
#   removal   each item can leave by the path its holder shows (keeper released), nothing in the way
#   sight     what the two engineering cameras show at 720p: pixels per item, hammer head / scoop blade apart, background through the rack
#   doors     new geometry against the doors and the ramp over their travel
#   mesh      degenerate limit, coplanar overlap
#   fbx       the reissued FBX against its base file (only when <work>/fbx exists)
# Usage: python g5_check.py <staging-p0> <base pieces.npz> <g2 package dir> <inspection-plan.json> <work dir>
import sys, os, json, math, collections
sys.dont_write_bytecode = True
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import b2_kit as K
import w1_view as V
P0, BASE, G2, PLAN, WORK = sys.argv[1:6]; jl = K.jl; IC = 'SM_TL26_Interior_Crew'
S = K.Pieces(os.path.join(WORK, 'data', 'pieces.npz')); S0 = K.Pieces(BASE); GJ = jl(os.path.join(WORK, 'data', 'group.json')); plan = jl(PLAN); MECH = {m_['id']: m_ for m_ in jl(os.path.join(P0, 'data', 'mechanisms.json'))['mechanisms']}; R = {}; OK = {}
pre = lambda *px: S.new & np.array([p.startswith(px) for p in S.piece]); T = lambda m, xf=None: S.tris(m, xf)[0]; r2 = lambda v: None if v is None else round(float(v), 3)
# ---------------------------------------------------------------- kept
drop = (S0.part == IC) & np.isin(S0.piece, GJ['reissue'][IC]['droppedPieces']); k0 = np.flatnonzero(~drop); k1 = np.flatnonzero(~S.new)
same = len(k0) == len(k1) and bool((S0.n[k0] == S.n[k1]).all()) and bool((S0.part[k0] == S.part[k1]).all()) and bool((S0.piece[k0] == S.piece[k1]).all()) and bool((S0.zone[k0] == S.zone[k1]).all())
if same: same = bool(np.array_equal(np.concatenate([S0.pts[S0.off[i]:S0.off[i + 1]] for i in k0]), np.concatenate([S.pts[S.off[i]:S.off[i + 1]] for i in k1])))
R['kept'] = {'basePolygons': int(len(S0.n)), 'droppedPolygons': int(drop.sum()), 'keptPolygonsIdentical': int(len(k1)) if same else 0, 'parts': len(set(S.part)), 'newPolygons': int(S.new.sum()), 'newOnlyIn': sorted(set(S.part[S.new]))}; OK['kept'] = same and set(S.part[S.new]) == {IC}
# ---------------------------------------------------------------- envelope
COL = jl(os.path.join(G2, 'data', 'collision-proposal.json')); bx = {b['name']: b for b in COL['furniture'] if b['name'] in ('suit_locker', 'tool_rack')}; ex = {}
JN = 'suit_junction'; isj = np.array([p.startswith(JN) for p in S.piece]); GAP = {'min': [693.7, -440.0, -0.6], 'max': [703.5, -386.0, 185.0]}         # the junction post stands in the 6 cm gap between the bulkhead box (X <= 694) and the locker box (X >= 700); its pocket reaches into the locker stile
for nm, m, b in (('suit_locker', pre('suit_') & ~isj, bx['suit_locker']), ('junction', pre(JN), GAP), ('tool_rack', pre('tool_'), bx['tool_rack'])):
    P = np.concatenate([S.pts[S.off[i]:S.off[i + 1]] for i in np.flatnonzero(m)]); lo, hi = np.array(b['min']), np.array(b['max']); ex[nm] = {'boxUECm': {'min': b['min'], 'max': b['max']}, 'newBoundsUECm': {'min': P.min(0).round(3).tolist(), 'max': P.max(0).round(3).tolist()}, 'outsideCm': r2(max(0.0, (lo - P.min(0)).max(), (P.max(0) - hi).max()))}
R['envelope'] = {**ex, 'collision': 'the proposal of candidate-b4-g2-helm-console is kept as it is (%d boxes); locker and rack stay inside their boxes. The junction post fills the gap between the box of bulkhead_duty (X <= 694) and the box of the locker (X >= 700), 6 cm wide: no capsule (radius 32) can enter it, so it needs no box' % COL['counts']['total']}
OK['envelope'] = all(v['outsideCm'] < 1e-6 for v in ex.values()) and S.new.sum() == pre('suit_', 'tool_').sum()
# ---------------------------------------------------------------- mount
MOV = {p for m_ in MECH.values() for p in m_.get('movingParts', [])}
fixed = ~S.new & ~np.isin(S.part, sorted(MOV)); TN, ON = S.tris(S.new); TFX, OFX = S.tris(fixed)
lo_n, hi_n = TN.reshape(-1, 3).min(0) - 1.0, TN.reshape(-1, 3).max(0) + 1.0; nb = (TFX.max(1) >= lo_n).all(1) & (TFX.min(1) <= hi_n).all(1); TFN, OFN = TFX[nb], OFX[nb]; cr = collections.Counter()
for g in sorted({S.part[i] + '/' + S.piece[i] for i in OFN}):
    mk = np.array([S.part[i] + '/' + S.piece[i] == g for i in OFN]); c = K.crossings(TN, TFN[mk])
    if c: cr[g] = c
def crossing_new_pieces(g):
    part, piece = g.split('/'); A = T(~S.new & (S.part == part) & (S.piece == piece)); out = {}
    for pc in sorted(set(S.piece[S.new])):
        c = K.crossings(T(S.new & (S.piece == pc)), A)
        if c: out[pc] = c
    return out
R['mount'] = {'fixedPartsTested': len(set(S.part[fixed])), 'crossingsByFixedPiece': dict(cr), 'newPiecesCrossing': {g: crossing_new_pieces(g) for g in cr}, 'expected': 'only Interior_Crew/deck: the four foot pads of the locker and the walls of the rack tray are let 0.6 cm into the deck, as the two old boxes were',
              'nearestOther': {}}
for nm, px in (('suit_locker', ('suit_',)), ('tool_rack', ('tool_',))):
    A = T(pre(*px)); best = (1e9, None); la, ha = A.reshape(-1, 3).min(0) - 40.0, A.reshape(-1, 3).max(0) + 40.0; nb2 = (TFX.max(1) >= la).all(1) & (TFX.min(1) <= ha).all(1); TF2, OF2 = TFX[nb2], OFX[nb2]
    for g in sorted({S.part[i] + '/' + S.piece[i] for i in OF2}):
        if g in cr: continue
        mk = np.array([S.part[i] + '/' + S.piece[i] == g for i in OF2]); d = K.tri_dist(A, TF2[mk])
        if d is not None and d < best[0]: best = (d, g)
    R['mount']['nearestOther'][nm] = {'piece': best[1], 'distanceCm': r2(best[0])}
oldbox = S0.tris((S0.part == IC) & (S0.piece == 'suit_locker'))[0]; oldl = K.crossings(oldbox, S0.tris((S0.part == IC) & (S0.piece == 'liner'))[0]); R['mount']['inheritedFromTheOldBox'] = {'oldLockerBoxCrossingsWithTheLiner': int(oldl), 'note': 'the upper back corner of the old locker box already stood through the round wall lining (behind the lining, out of sight); the new skin keeps that outline'}
R['mount']['expected'] += '; the junction post is let 0.3 cm into bulkhead_duty and 0.6 cm into the deck'
OK['mount'] = set(cr) <= {IC + '/deck', IC + '/liner', IC + '/bulkhead_duty'} and set(R['mount']['newPiecesCrossing'].get(IC + '/deck', {})) <= {'suit_locker_foot', 'tool_rack_tray', 'tool_rack_spine', 'suit_junction_post'} and set(R['mount']['newPiecesCrossing'].get(IC + '/liner', {})) <= {'suit_locker_skin'} and (IC + '/liner' not in cr or oldl > 0) \
    and set(R['mount']['newPiecesCrossing'].get(IC + '/bulkhead_duty', {})) <= {'suit_junction_post'}
# ---------------------------------------------------------------- seats
SEAT = [('helmet neck ring in the soft seat of the cradle', ('suit_helmet_neck_ring',), ('suit_locker_cradle_seat',), 'in'), ('neck ring to the rear stop', ('suit_helmet_neck_ring',), ('suit_locker_cradle_stop',), (0.3, 0.5)),
        ('helmet to the keeper (nose over the ring, body in front of it)', ('suit_helmet',), ('suit_locker_cradle_latch',), (0.15, 0.35)), ('helmet to the locker (lip, niche, skin, hood)', ('suit_helmet',), ('suit_locker_lip', 'suit_locker_niche', 'suit_locker_skin', 'suit_locker_hood'), (1.0, 9.0)),
        ('strap to the two staple bars', ('suit_locker_strap',), ('suit_locker_staple_rnd',), (0.2, 0.4)), ('strap to the shoulder rest', ('suit_locker_strap',), ('suit_locker_yoke',), (10.0, 30.0)), ('shoulder rest on the yoke', ('suit_locker_yoke_rest',), ('suit_locker_yoke',), 'in'),
        ('yoke gussets into the back of the tub', ('suit_locker_yoke_arm',), ('suit_locker_tub',), 'in'), ('dust tray to the lip of the bay (set back)', ('suit_locker_tray',), ('suit_locker_lip',), (1.5, 2.5)),
        ('hammer head in the soft rests of the fork', ('tool_hammer_head',), ('tool_rack_fork_rest',), 'in'), ('hammer shank to the fork slot', ('tool_hammer_neck',), ('tool_rack_fork',), (0.3, 0.7)), ('hammer grip in the soft rest of its clip', ('tool_hammer_grip',), ('tool_rack_hammer_clip_rest',), 'in'),
        ('hammer grip to the clip prongs', ('tool_hammer_grip',), ('tool_rack_hammer_clip',), (0.2, 0.6), ('tool_rack_hammer_clip_rest', 'tool_rack_hammer_clip_keeper')), ('hammer grip to its keeper', ('tool_hammer_grip',), ('tool_rack_hammer_clip_keeper',), (0.3, 0.8)),
        ('scoop blade in the soft block of the boot', ('tool_scoop_blade',), ('tool_rack_boot_rest',), 'in'), ('scoop blade to the boot (bottom, cheeks, lip)', ('tool_scoop_blade',), ('tool_rack_boot',), (0.3, 3.0), ('tool_rack_boot_rest',)),
        ('scoop grip in the soft rest of its clip', ('tool_scoop_grip',), ('tool_rack_scoop_clip_rest',), 'in'), ('scoop grip to the clip prongs', ('tool_scoop_grip',), ('tool_rack_scoop_clip',), (0.15, 0.6), ('tool_rack_scoop_clip_rest', 'tool_rack_scoop_clip_keeper')), ('scoop grip to its keeper', ('tool_scoop_grip',), ('tool_rack_scoop_clip_keeper',), (0.3, 0.9)),
        ('suit cloth over the rest pad (it lies on the pad; the gap stands for the cloth)', ('suit_soft_torso',), ('suit_locker_yoke_rest',), (0.2, 1.5)), ('suit under the strap (drawn in by it)', ('suit_soft_torso',), ('suit_locker_strap',), 'in'), ('suit against the buckle', ('suit_soft_torso',), ('suit_locker_buckle',), 'in'),
        ('trouser strands on the floor of the dust tray', ('suit_soft_leg',), ('suit_locker_tray',), 'in'), ('stem of the rest into the rest', ('suit_locker_yoke_stem',), ('suit_locker_yoke_rest',), 'in'), ('head of the stem on the lips of the hanger channel', ('suit_locker_yoke_stem_head',), ('suit_locker_hanger_lip',), 'in'), ('stem between the lips of the channel', ('suit_locker_yoke_stem_rnd',), ('suit_locker_hanger_lip',), (0.05, 0.3)),
        ('head of the stem to the cheeks and the stop of the channel', ('suit_locker_yoke_stem_head',), ('suit_locker_hanger_cheek', 'suit_locker_hanger_stop'), (0.1, 2.0)), ('hanger channel into the tub ceiling', ('suit_locker_hanger_cheek',), ('suit_locker_tub',), 'in'),
        ('stem to the neck dam of the suit', ('suit_locker_yoke_stem',), ('suit_soft_neck',), (0.3, 0.7)), ('suit to the locker (tub, lip, corner, skin)', ('suit_soft',), ('suit_locker_tub', 'suit_locker_lip', 'suit_locker_corner', 'suit_locker_skin'), (0.3, 6.0)),
        ('suit to the two staples', ('suit_soft',), ('suit_locker_staple',), (0.3, 5.0)), ('left wrist ring to lip and tub', ('suit_soft_cuff',), ('suit_locker_lip', 'suit_locker_tub'), (0.5, 4.0)), ('grab bar into the top and bottom of its pocket', ('suit_junction_grab',), ('suit_junction_pocket',), 'in'),
        ('hammer to scoop', ('tool_hammer',), ('tool_scoop',), (8.0, 40.0)), ('hammer to the spine (the gap the wall shows through)', ('tool_hammer',), ('tool_rack_spine', 'tool_rack_flange'), (3.0, 12.0)), ('scoop to the spine', ('tool_scoop',), ('tool_rack_spine', 'tool_rack_flange'), (10.0, 25.0))]
rows = []; okS = True
for row in SEAT:
    name, a, b, rule = row[:4]; skip = row[4] if len(row) > 4 else (); mb = pre(*b) & ~np.array([p.startswith(skip) if skip else False for p in S.piece]); A, Bt = T(pre(*a)), T(mb)
    if not len(A) or not len(Bt): rows.append({'what': name, 'skipped': 'not in this variant'}); continue
    d = K.tri_dist(A, Bt); c = K.crossings(A, Bt); good = (d == 0.0 and c > 0) if rule == 'in' else (rule[0] <= d <= rule[1]); okS &= bool(good); rows.append({'what': name, 'distanceCm': r2(d), 'crossings': int(c), 'rule': 'let into it' if rule == 'in' else 'clear by %.2f..%.2f cm' % rule, 'ok': bool(good)})
R['seats'] = rows; OK['seats'] = okS
# ---------------------------------------------------------------- removal
def path(item, steps, released):
    item = item if isinstance(item, tuple) else (item,); A = T(pre(*item)); rest, orest = S.tris(~pre(*item) & ~np.array([p.startswith(released) for p in S.piece]) & ~np.isin(S.part, sorted(MOV))); lo, hi = A.reshape(-1, 3).min(0), A.reshape(-1, 3).max(0); allv = np.array([s for s in steps]); lo2, hi2 = lo + allv.min(0) - 1.0, hi + allv.max(0) + 1.0
    nbm = (rest.max(1) >= lo2).all(1) & (rest.min(1) <= hi2).all(1); rest, orest = rest[nbm], orest[nbm]; tot = 0; worst = (1e9, None); hits = collections.Counter()
    for s in steps:
        B2 = A + np.array(s); c = K.crossings(B2, rest); tot += c
        if c:
            for pc in sorted(set(S.piece[orest])):
                cc = K.crossings(B2, rest[S.piece[orest] == pc])
                if cc: hits[pc] += cc
        if c == 0:
            d = K.tri_dist(B2, rest)
            if d < worst[0]: worst = (d, [round(float(v), 2) for v in s])
    return {'steps': len(steps), 'crossings': int(tot), 'nearestCm': r2(worst[0]), 'nearestAtOffsetUECm': worst[1], 'hits': dict(hits), 'releasedOrSoft': list(released)}
hel = [(0.0, 0.0, 0.5)] + [(0.0, float(y), 0.5) for y in range(1, 46)]
ham = [(0.0, 0.0, z) for z in (0.5, 1.0, 1.5, 2.0)] + [(0.0, -float(y), 2.0) for y in range(1, 36)]
sco = [(0.0, 0.0, z / 2.0) for z in range(1, 13)] + [(0.0, -float(y), 6.0) for y in range(1, 36)]
R['removal'] = {'helmet': {'path': 'keeper swung away, lift 0.5 cm off the soft seat, draw 45 cm towards the room (+Y)', **path('suit_helmet', hel, ('suit_locker_cradle_latch', 'suit_locker_cradle_seat'))},
                'hammer': {'path': 'keeper opened, lift 2 cm over the turned-up tips of the fork, draw 35 cm towards the room (-Y)', **path('tool_hammer', ham, ('tool_rack_hammer_clip_keeper', 'tool_rack_hammer_clip_rest', 'tool_rack_fork_rest'))},
                'scoop': {'path': 'keeper opened, lift 6 cm out of the boot, draw 35 cm towards the room (-Y)', **path('tool_scoop', sco, ('tool_rack_scoop_clip_keeper', 'tool_rack_scoop_clip_rest', 'tool_rack_boot_rest'))}}
sui = [(0.0, 0.0, z) for z in (0.4, 0.8, 1.2)] + [(0.0, float(y), 1.2) for y in range(1, 46)]
R['removal']['suit with its hanger'] = {'path': 'strap unbuckled, suit and hanger (rest, stem, head) lifted 1.2 cm over the detent of the channel, drawn 45 cm towards the room (+Y); taken as one rigid body',
                                        'softContactsLeftOut': 'the strap and its buckle (released) and the dust tray (the gathered legs are soft and lift over its 3.4 cm rim)', **path(('suit_soft', 'suit_locker_yoke'), sui, ('suit_locker_strap', 'suit_locker_buckle', 'suit_locker_tray'))}
OK['removal'] = all(v['crossings'] == 0 for v in R['removal'].values())
# ---------------------------------------------------------------- sight (coverage raster at the engineering cameras, 720p; ServiceDoor left out for the tool camera as in the client frame)
shots = {s['name']: s for s in plan['shots']}; W, H = 1280, 720; SI = {}
def cover(Sx, name, hide=()):
    sh = shots[name]; xf = {p: np.vstack([np.array(m, float).reshape(3, 4), [0, 0, 0, 1]]) for p, m in sh.get('transforms', {}).items()}; Tt, Oo = Sx.tris(~np.isin(Sx.part, ['SM_TL26_Glass'] + list(hide)), xf); cam = V.Cam(sh['eye'], sh['target'], sh['hfov'], W, H); return V.raster(cam, Tt, Oo)[0]
def groups(idb, Sx, table):
    out = {}
    for nm, px in table.items(): ids = np.flatnonzero(np.array([p.startswith(px) for p in Sx.piece]) & (Sx.part == IC)); m = np.isin(idb, ids); out[nm] = (int(m.sum()), m)
    return out
box_ = lambda m: None if not m.any() else [int(np.flatnonzero(m.any(0)).min()), int(np.flatnonzero(m.any(1)).min()), int(np.flatnonzero(m.any(0)).max()), int(np.flatnonzero(m.any(1)).max())]
ib0 = cover(S0, 'r2-entry-locker'); ib1 = cover(S, 'r2-entry-locker'); old = np.isin(ib0, np.flatnonzero((S0.part == IC) & (S0.piece == 'suit_locker')))
g = groups(ib1, S, {'visor': ('suit_helmet_visor_rnd',), 'visor rim': ('suit_helmet_visor_rim',), 'dome': ('suit_helmet_dome',), 'lamp and pivots': ('suit_helmet_lamp', 'suit_helmet_pivot'), 'collar': ('suit_helmet_collar',), 'neck ring': ('suit_helmet_neck_ring',), 'cradle': ('suit_locker_cradle_rnd', 'suit_locker_cradle_seat', 'suit_locker_cradle_stop'),
                    'keeper': ('suit_locker_cradle_latch',), 'shoulder rest': ('suit_locker_yoke',), 'strap, staples, buckle': ('suit_locker_strap', 'suit_locker_staple', 'suit_locker_buckle'), 'lip': ('suit_locker_lip',), 'tub and niche': ('suit_locker_tub', 'suit_locker_niche'), 'hood': ('suit_locker_hood',), 'dust tray': ('suit_locker_tray',), 'feet': ('suit_locker_foot',),
                    'suit torso': ('suit_soft_torso',), 'suit sleeves': ('suit_soft_sleeve', 'suit_soft_bellows'), 'trouser strands': ('suit_soft_leg',), 'wrist rings and tab': ('suit_soft_cuff',), 'suit neck ring and port': ('suit_soft_neck', 'suit_soft_port'), 'junction post': ('suit_junction_post',), 'handhold pocket': ('suit_junction_pocket',), 'grab bar': ('suit_junction_grab',), 'corner post and reveals': ('suit_locker_corner',)})
restpx = int(np.isin(ib1, np.flatnonzero((S.part == IC) & np.isin(S.piece, ['suit_locker_yoke', 'suit_locker_yoke_rest']))).sum())          # the pad and the metal under it, without the stem above the collar
SI['r2-entry-locker'] = {'oldBoxPixels': int(old.sum()), 'restPadAndMetalPixels': restpx, 'pixels': {k: v[0] for k, v in g.items()}, 'boxesPx': {k: box_(g[k][1]) for k in ('visor', 'neck ring', 'keeper', 'suit torso', 'wrist rings and tab', 'grab bar', 'handhold pocket')}, 'notInFrame': [k for k, v in g.items() if v[0] == 0]}
okL = g['visor'][0] >= 3000 and g['neck ring'][0] >= 800 and g['cradle'][0] >= 1500 and g['keeper'][0] >= 500 and g['strap, staples, buckle'][0] >= 1000 and g['suit torso'][0] >= 8000 and g['suit sleeves'][0] >= 1500 and g['wrist rings and tab'][0] >= 150 and g['grab bar'][0] >= 150 and restpx == 0 and g['trouser strands'][0] >= 1500        # the rest (pad and metal) must no longer show through the shoulders; the stem above the collar still shows
ib0 = cover(S0, 'r2-entry-tools', hide=('SM_TL26_ServiceDoor',)); ib1 = cover(S, 'r2-entry-tools', hide=('SM_TL26_ServiceDoor',)); old = np.isin(ib0, np.flatnonzero((S0.part == IC) & (S0.piece == 'tool_rack')))
g = groups(ib1, S, {'hammer head': ('tool_hammer_head',), 'hammer shank': ('tool_hammer_neck',), 'hammer grip': ('tool_hammer_grip',), 'scoop blade': ('tool_scoop_blade',), 'scoop shank and grip': ('tool_scoop_shank', 'tool_scoop_grip'), 'keepers': ('tool_rack_hammer_clip_keeper', 'tool_rack_scoop_clip_keeper'),
                    'frame': ('tool_rack_spine', 'tool_rack_flange', 'tool_rack_arm', 'tool_rack_tray'), 'fork, clips, boot': ('tool_rack_fork', 'tool_rack_hammer_clip', 'tool_rack_scoop_clip', 'tool_rack_boot')})
mine = np.isin(ib1, np.flatnonzero(S.new & np.array([p.startswith('tool_') for p in S.piece]))); through = old & ~mine; seen = collections.Counter((S.part[i].replace('SM_TL26_', '') + '/' + S.piece[i]) for i in ib1[through] if i >= 0)
hb, sb = box_(g['hammer head'][1]), box_(g['scoop blade'][1])
SI['r2-entry-tools'] = {'oldBoxPixels': int(old.sum()), 'pixels': {k: v[0] for k, v in g.items()}, 'boxesPx': {'hammer head': hb, 'scoop blade': sb, 'hammer grip': box_(g['hammer grip'][1])}, 'headAboveBladePx': None if not (hb and sb) else sb[1] - hb[3], 'pxPerCmAtTheRack': round(float(V.Cam(shots['r2-entry-tools']['eye'], shots['r2-entry-tools']['target'], 76, W, H).k / 258.0), 2),
                        'backgroundThroughTheOldSilhouette': {'pixels': int(through.sum()), 'shareOfTheOldBox': round(float(through.sum() / max(old.sum(), 1)), 3), 'whatShows': dict(seen.most_common(6))}, 'serviceDoor': 'left out, as in the client frame (the opening shows the platform); with the leaf drawn the same pixels show the leaf'}
okT = g['hammer head'][0] >= 300 and g['scoop blade'][0] >= 800 and g['hammer grip'][0] >= 150 and SI['r2-entry-tools']['headAboveBladePx'] is not None and SI['r2-entry-tools']['headAboveBladePx'] > 40 and SI['r2-entry-tools']['backgroundThroughTheOldSilhouette']['shareOfTheOldBox'] > 0.4
R['sight'] = {'method': 'nearest surface per pixel centre at the engineering camera (geometry, not brightness); 1280 x 720; poses of the engineering capture', **SI}; OK['sight'] = bool(okL and okT)
# ---------------------------------------------------------------- doors and ramp over their travel
DR = {}; okD = True; A = TN
def lerp(M0, M1, t): M0, M1 = np.array(M0, float), np.array(M1, float); return M0 + (M1 - M0) * t
for mid in [k for k, m_ in MECH.items() if set(m_.get('movingParts', [])) & {'SM_TL26_DoorDuty', 'SM_TL26_DoorHelm', 'SM_TL26_ServiceDoor'}]:
    for part, st in MECH[mid]['partTransforms'].items():
        Tp = S.part_tris(part); best = 1e9; c = 0
        for t in np.linspace(0, 1, 11): Tq = K.xform(Tp, lerp(st['t0'], st['t1'], t)); c += K.crossings(A, Tq); best = min(best, K.tri_dist(A, Tq))
        DR[part] = {'mechanism': mid, 'poses': 11, 'crossings': int(c), 'nearestCm': r2(best)}; okD &= c == 0
sh = shots['r2-entry-locker']; MT = {p: np.vstack([np.array(m, float).reshape(3, 4), [0, 0, 0, 1]]) for p, m in sh['transforms'].items()}; RU = 'SM_TL26_BoardingRamp'; ang = math.degrees(math.acos(max(-1.0, min(1.0, MT[RU][1, 1]))))
piv = np.linalg.lstsq(np.eye(3) - MT[RU][:3, :3], MT[RU][:3, 3], rcond=None)[0]; sgn = 1.0 if np.abs(K.rot_about(piv, [1, 0, 0], ang) - MT[RU]).max() < 1e-3 else -1.0; assert np.abs(K.rot_about(piv, [1, 0, 0], sgn * ang) - MT[RU]).max() < 1e-3
Tu, Tl = S.part_tris(RU), S.part_tris('SM_TL26_BoardingRampLower'); best = 1e9; c = 0; n = 0
for a in np.linspace(0, ang, 28): M = K.rot_about(piv, [1, 0, 0], sgn * a); Tq = np.concatenate([K.xform(Tu, M), K.xform(Tl, M)]); c += K.crossings(A, Tq); best = min(best, K.tri_dist(A, Tq)); n += 1
Tq = K.xform(Tl, MT['SM_TL26_BoardingRampLower']); c += K.crossings(A, Tq); best = min(best, K.tri_dist(A, Tq))
DR['boarding ramp (both flights)'] = {'foldDeg': round(ang, 4), 'poses': n + 1, 'crossings': int(c), 'nearestCm': r2(best)}; okD &= c == 0; R['doors'] = DR; OK['doors'] = bool(okD)
# ---------------------------------------------------------------- mesh
deg, cop = K.mesh_checks(S); R['mesh'] = {'newTriangles': int(len(TN)), 'smallestCross2': float(deg), 'degenerateLimit': 1e-8, 'coplanarOverlap': cop}; OK['mesh'] = deg > 1e-8 and not cop['pairsAbove1mm2']
# ---------------------------------------------------------------- fbx
if os.path.isdir(os.path.join(WORK, 'fbx')):
    FB, okF = K.fbx_checks(S, GJ['reissue'], WORK, lambda part: G2); R['fbx'] = FB; OK['fbx'] = okF
R['passed'] = OK; R['all'] = bool(all(OK.values())); json.dump(R, open(os.path.join(WORK, 'data', 'check.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1, default=lambda o: o.item() if hasattr(o, 'item') else str(o))
print('G5_CHECK', GJ['variant'], OK, 'ALL', R['all'])
for k in ('envelope', 'mount', 'removal', 'doors'): print(k, json.dumps(R[k], ensure_ascii=False)[:900])
for r_ in rows: print('  seat', r_)
print('sight', json.dumps(R['sight'], ensure_ascii=False)[:2400]); print('mesh', R['mesh'])
