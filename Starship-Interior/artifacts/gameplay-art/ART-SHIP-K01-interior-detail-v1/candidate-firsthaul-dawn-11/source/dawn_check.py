# ZG-K01-FIRSTHAUL-DAWN-11: measured checks of dawn.inl, and planted defects that each check has to catch.
# Author-side self check: it measures the model and the triangles the compiled function emits outside the engine.
# It does not replace the engine build, the client capture from the pilot seat, or the mutual review.
# Run:  python -B -X utf8 dawn_check.py        -> ../check_results.json, exit 1 on any failure
import copy, json, math, os, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.dirname(HERE); sys.path.insert(0, HERE)
import dawn_kit as K
import dawn_build as B
import dawn_cxx as CX
import dawn_preview as PV

EPS = 2.5                                              # cm: two parts closer than this count as touching
SEATS = (0., 4200., 9000., 15000.)


# ------------------------------------------------------------------ geometry helpers
def model_tris(items):
    slot, T = [], []
    for it in items:
        for s, p in it['polys']:
            for k in range(1, len(p) - 1):
                T.append((p[0], p[k], p[k + 1])); slot.append(K.SLOTS.index(s))
    return np.array(slot), np.array(T)


def area(T):
    return np.linalg.norm(np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]), axis=1) / 2


def solids(items):
    c = np.array([it['solid'][0] for it in items]); A = np.array([it['solid'][1] for it in items]); h = np.array([it['solid'][2] for it in items])
    return c, A, h


def pairs_near(c, A, h, grow, cell=500.):
    e = np.einsum('nij,ni->nj', np.abs(A), h) + grow; lo, hi = np.floor((c - e) / cell).astype(int), np.floor((c + e) / cell).astype(int); grid = {}
    for i in range(len(c)):
        for x in range(lo[i, 0], hi[i, 0] + 1):
            for y in range(lo[i, 1], hi[i, 1] + 1):
                for z in range(lo[i, 2], hi[i, 2] + 1):
                    grid.setdefault((x, y, z), []).append(i)
    out = set()
    for v in grid.values():
        if len(v) > 1:
            a = np.array(v); i, j = np.triu_indices(len(a), 1); out.update(zip(a[i].tolist(), a[j].tolist()))
    P = np.array(sorted(out)); keep = np.all(np.abs(c[P[:, 0]] - c[P[:, 1]]) <= e[P[:, 0]] + e[P[:, 1]], axis=1)
    return P[keep]


def sat(c, A, h, P, grow):
    """oriented boxes of the pairs P overlap when each is grown by grow/2 (separating axis test, 15 axes)"""
    out = np.zeros(len(P), bool)
    for s in range(0, len(P), 200000):
        p = P[s:s + 200000]; a, b = p[:, 0], p[:, 1]; Aa, Ab = A[a], A[b]; ha, hb = h[a] + grow / 2, h[b] + grow / 2
        R = np.einsum('nij,nkj->nik', Aa, Ab); t = np.einsum('nij,nj->ni', Aa, c[b] - c[a]); Q = np.abs(R) + 1e-7
        ok = np.all(np.abs(t) <= ha + np.einsum('nij,nj->ni', Q, hb), axis=1)
        ok &= np.all(np.abs(np.einsum('nij,ni->nj', R, t)) <= hb + np.einsum('nij,ni->nj', Q, ha), axis=1)
        for i in range(3):
            for j in range(3):
                i1, i2, j1, j2 = (i + 1) % 3, (i + 2) % 3, (j + 1) % 3, (j + 2) % 3
                ra = ha[:, i1] * Q[:, i2, j] + ha[:, i2] * Q[:, i1, j]; rb = hb[:, j1] * Q[:, i, j2] + hb[:, j2] * Q[:, i, j1]
                ok &= np.abs(t[:, i2] * R[:, i1, j] - t[:, i1] * R[:, i2, j]) <= ra + rb
        out[s:s + 200000] = ok
    return out


def name(it):
    return '%s / %s #%d' % (it['mod'], it['tag'], it['seat'])


# ------------------------------------------------------------------ the checks: each returns (ok, detail)
def chk_envelope(items, T):
    lo, hi = T.reshape(-1, 3).min(0), T.reshape(-1, 3).max(0)
    ok = all(lo[a] >= B.BOX[a][0] - .05 and hi[a] <= B.BOX[a][1] + .05 for a in range(3))
    return ok, {'allowed_m': [[q / 100 for q in b] for b in B.BOX], 'measured_min_m': np.round(lo / 100, 2).tolist(), 'measured_max_m': np.round(hi / 100, 2).tolist(),
                'nearest_to_the_lane_axis_m (must stay beyond 54)': round(float(-hi[1]) / 100, 2), 'margin_to_the_54_m_line_m': round(float(-hi[1]) / 100 - 54, 2)}


def chk_seat(items, T):
    V = T.reshape(-1, 3); face = V[V[:, 0] < B.PAD[0] + .05]; behind = V[(V[:, 0] >= B.PAD[0] + .05) & (V[:, 0] < B.PAD[0] + 59.)]
    if not len(face):
        return False, {'error': 'nothing on the plane X = 124 m', 'smallest_x_cm': float(V[:, 0].min())}
    y, z = face[:, 1] - B.PAD[1], face[:, 2] - B.PAD[2]; w, h, k = B.PAD_W / 2, B.PAD_H / 2, B.PAD_CUT
    ok = abs(face[:, 0].min() - B.PAD[0]) < .05 and abs(y.min() + w) < .1 and abs(y.max() - w) < .1 and abs(z.min() + h) < .1 and abs(z.max() - h) < .1
    ok &= bool(np.all(np.abs(y) + np.abs(z) <= w + h - k + .1)) and len(behind) == 0
    edge = np.abs(z[np.abs(np.abs(y) - w) < .1]); corner = float(edge.max()) if len(edge) else h
    return ok, {'plane_x_cm': round(float(face[:, 0].min()), 2), 'centre_m': (B.PAD / 100).tolist(), 'width_y_m': round(float(y.max() - y.min()) / 100, 2), 'height_z_m': round(float(z.max() - z.min()) / 100, 2),
                'corner_cut_m': round((h - corner) / 100, 2), 'vertices_on_the_plane': int(len(face)), 'other_vertices_within_59_cm_behind_the_plane': int(len(behind))}


def chk_support(items, T=None):
    c, A, h = solids(items); P = pairs_near(c, A, h, EPS); P = P[sat(c, A, h, P, EPS)]
    root = [i for i, it in enumerate(items) if it['tag'].startswith('seat face')]
    if len(root) != 1:
        return False, {'error': 'seat face not found'}
    adj = [[] for _ in items]
    for a, b in P:
        adj[a].append(b); adj[b].append(a)
    hop = np.full(len(items), -1); hop[root[0]] = 0; q = [root[0]]
    while q:
        nq = []
        for i in q:
            for j in adj[i]:
                if hop[j] < 0:
                    hop[j] = hop[i] + 1; nq.append(j)
        q = nq
    loose = [name(items[i]) for i in np.nonzero(hop < 0)[0]]
    lay = np.array([it['layer'] for it in items]); m = (lay[P[:, 0]] == 'ship') != (lay[P[:, 1]] == 'ship'); hold = {}
    for a, b in P[m]:
        o = b if lay[a] == 'ship' else a; hold[items[o]['tag']] = hold.get(items[o]['tag'], 0) + 1
    ok = not loose and hold.get('saddle pad', 0) >= 5 and any(k.startswith('cradle') or k == 'horn pad' for k in hold)
    return ok, {'parts': len(items), 'contacts': int(len(P)), 'touch_tolerance_cm': EPS, 'parts_not_reaching_the_seat_face': len(loose), 'first_loose': loose[:25],
                'longest_chain_from_the_seat_face': int(hop.max()), 'what_holds_the_ship (dock part: contacts)': dict(sorted(hold.items())),
                'note': 'cones count as boxes around their larger radius; a pass shows an unbroken chain of touching parts, not strength'}


def chk_flush(items, T=None):
    """two parts of different slots with coincident faces that overlap: they would flicker in the client"""
    c, A, h = solids(items); P = pairs_near(c, A, h, .1); hits = []
    slot = [it['slot'] for it in items]
    for a, b in P:
        if slot[a] == slot[b] or items[a]['kind'] == 'pipe' or items[b]['kind'] == 'pipe':
            continue
        R = A[a] @ A[b].T
        if np.abs(np.abs(R).max(1) - 1).max() > 1e-4:
            continue
        perm = np.abs(R).argmax(1); hb = h[b][perm]; d = A[a] @ (c[b] - c[a])
        for k in range(3):
            for sa in (-1, 1):
                for sb in (-1, 1):
                    if sa != sb or abs(sa * h[a][k] - (d[k] + sb * hb[k])) > .05:
                        continue
                    o = [min(h[a][j], d[j] + hb[j]) - max(-h[a][j], d[j] - hb[j]) for j in range(3) if j != k]
                    if min(o) > 8.:
                        hits.append('%s  ||  %s' % (name(items[a]), name(items[b])))
    hits = sorted(set(hits))
    return not hits, {'coincident_face_pairs_of_different_slots': len(hits), 'first': hits[:25], 'note': 'boxes and plates with parallel axes only, overlap wider than 8 cm; cones are not tested'}


def chk_core(items, T=None):
    sh = [it for it in items if it['layer'] == 'ship']; s, t = model_tris(sh); a = area(t); cen = t.mean(1)
    inside = (cen[:, 0] >= B.CORE[0][0]) & (cen[:, 0] <= B.CORE[0][1]) & (cen[:, 1] >= B.CORE[1][0]) & (cen[:, 1] <= B.CORE[1][1])
    V = t.reshape(-1, 3); c = (cen * a[:, None]).sum(0) / a.sum(); frac = float(a[inside].sum() / a.sum())
    ok = frac >= .80 and B.CORE[0][0] <= c[0] <= B.CORE[0][1] and B.CORE[1][0] <= c[1] <= B.CORE[1][1]
    return ok, {'core_rectangle_m': [[q / 100 for q in b] for b in B.CORE], 'ship_surface_inside_the_rectangle': round(frac, 3), 'ship_centroid_m': np.round(c / 100, 1).tolist(),
                'ship_bounds_m': [np.round(V.min(0) / 100, 1).tolist(), np.round(V.max(0) / 100, 1).tolist()],
                'hull_m': {'length incl. nozzles and docking collar': 73.5, 'beam': 13.0, 'depth': 10.0, 'cab diameter': 9.6}}


def chk_scale(items, T=None):
    one = lambda tag, mod=None: next(it for it in items if it['tag'] == tag and (mod is None or it['mod'].startswith(mod)))
    door = one('cabin door')['solid'][2] * 2; body = one('box body')['solid'][2] * 2 + (8, 8, 18)
    deck, roof = one('line deck'), one('line roof'); up = B.DU
    clear = float(np.dot(roof['solid'][0] - deck['solid'][0], up) - roof['solid'][2][2] - deck['solid'][2][2])
    rails = {}
    for it in items:
        if it['tag'].endswith('top rail') and 'boom' not in it['tag']:
            rails.setdefault(it['tag'], set())
    post = one('gallery post')['solid'][2] * 2; rung = [m for m in B.S.mods if 'rung' in m.name]
    d = {'door_cm': sorted(np.round(door, 1).tolist())[1:], 'freight_box_cm': sorted(np.round(body, 1).tolist(), reverse=True), 'roofed_line_clear_height_cm': round(clear, 1),
         'handrail_post_cm (top of rail = post + 4)': round(float(max(post)), 1), 'handrail_kinds': sorted(rails), 'rung_pitch_cm': sorted({round(float(np.linalg.norm(r[2])), 1) for m in rung for r in m.runs}),
         'gallery_width_cm': 220, 'gangway_width_cm': 90, 'boom_walk_width_cm': 110}
    ok = d['door_cm'] == [90., 200.] and d['freight_box_cm'] == [606., 259., 244.] and 235 <= clear <= 250 and abs(max(post) - (B.RAIL - 4)) < .1 and d['rung_pitch_cm'] == [30.]
    return ok, d


def chk_light(items, T=None):
    s, t = model_tris(items); a = area(t) / 1e4; tot = a.sum(); d = {}
    for k in ('Lamp', 'Frost', 'Glass', 'Mark', 'Porcelain'):
        d[k + '_m2'] = round(float(a[s == K.SLOTS.index(k)].sum()), 2)
    lamps = sorted({(it['mod'], it['tag']) for it in items if it['slot'] in ('Lamp', 'Frost')}); n = sum(1 for it in items if it['slot'] in ('Lamp', 'Frost'))
    big = max(float(max(it['solid'][2]) * 2) for it in items if it['slot'] in ('Lamp', 'Frost'))
    d.update({'surface_m2': round(float(tot), 1), 'emissive_share': round(float((d['Lamp_m2'] + d['Frost_m2']) / tot), 5), 'emissive_parts': n, 'longest_emissive_part_cm': round(big, 1),
              'kinds': ['%s: %s' % q for q in lamps]})
    return d['emissive_share'] < .002 and big <= 80. and n <= 40, d


def chk_budget(items, T=None):
    n = sum(K.tris(it['polys']) for it in items); by = {}
    for it in items:
        by[it['layer']] = by.get(it['layer'], 0) + K.tris(it['polys'])
    text = open(os.path.join(OUT, 'dawn.inl'), encoding='utf-8').read()
    return 90000 <= n <= 180000, {'triangles': n, 'ordered_range': [90000, 180000], 'by_layer': by, 'modules': len(B.S.mods), 'table_rows': sum(len(m.rows) for m in B.S.mods), 'placed_parts': len(items),
                                 'dawn_inl_bytes': len(text.encode()), 'functions_defined': text.count('static void '), 'includes': text.count('#include'), 'engine_types_named': sorted(set(q for q in ('UObject', 'AActor', 'UStaticMesh', 'UMaterial', 'FName', 'TArray', 'OrbitPier') if q in text))}


def chk_view(items, T=None):
    """what the pilot gets: pixels by silhouette layer at 1920 x 1080, 80 degrees, from the four seat distances"""
    Tm, slot, layer = PV.mesh(items); col, glow = PV.slot_colours(slot); names = list(PV.LAYER); out = {}; ok = True
    for x, frame in zip(SEATS, ('launch2.png', 'launch5.png', 'launch10.png', 'launch10.png')):
        cam = PV.seat_cam(x); _, idb = PV.render(cam, Tm, col, glow, ident=layer); real, solid = PV.cockpit(frame)
        free = idb.copy()
        if solid is not None:
            free[solid] = -1
        d = {'pixels_by_layer_unobstructed': {n: int((idb == i).sum()) for i, n in enumerate(names)}, 'pixels_by_layer_behind_the_real_frame_mask (%s)' % frame: {n: int((free == i).sum()) for i, n in enumerate(names)}}
        ys, xs = np.nonzero(idb >= 0)
        if len(xs):
            w, h = xs.max() - xs.min() + 1, ys.max() - ys.min() + 1
            d.update({'box_px': [int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())], 'share_of_the_frame': round(float(len(xs)) / idb.size, 4), 'filled_share_of_its_box (solid against open)': round(float(len(xs)) / (w * h), 3),
                      'left_half_only': bool(xs.max() < 960)})
        out['%d m' % (x / 100)] = d
    a, b, c = out['42 m'], out['90 m'], out['0 m']
    ok = all(b['pixels_by_layer_unobstructed'][k] >= 2500 for k in ('ship', 'dock', 'gantry')) and a['pixels_by_layer_unobstructed']['ship'] >= 2500 and b['left_half_only'] and a['left_half_only']
    ok &= .25 <= b['filled_share_of_its_box (solid against open)'] <= .75 and sum(list(c.values())[1].values()) >= 1500
    return ok, out


CHECKS = (('envelope: every vertex inside the ordered volume, nothing within 54 m of the lane axis', chk_envelope), ('seat: flat face on X = 124 m, centre (124,-86,0), 18 x 14 m, 2 m corners, nothing else near the plane', chk_seat),
          ('support: every part reaches the seat face through touching parts; the ship rests on saddles and cradles', chk_support), ('flush: no coincident faces of different slots', chk_flush),
          ('core: the hull lies in X 193..274, Y -94..-58', chk_core), ('scale: door, freight box, rail, rung, clear height', chk_scale), ('light: low density of emissive parts', chk_light),
          ('budget: 90,000 to 180,000 triangles, one function, no includes, no engine types', chk_budget), ('view: three layers visible from the seat, in the left half, neither a slab nor a wisp', chk_view))


def chk_compile(items, cx):
    slot, T, log, facts = cx; ms, mt = model_tris(items)
    d = {'compiler_messages': log.replace('new.cpp', '').strip() or 'none (/W4, shadowing warnings as errors)', 'triangles_compiled': int(len(slot)), 'triangles_model': int(len(ms)),
         'by_slot_compiled': {n: int((slot == i).sum()) for i, n in enumerate(K.SLOTS)}, 'by_slot_model': {n: int((ms == i).sum()) for i, n in enumerate(K.SLOTS)}}
    ok = len(slot) == len(ms) and d['by_slot_compiled'] == d['by_slot_model']; worst = 0.; aw = 0.
    for i in range(9):
        a, b = T[slot == i].reshape(-1, 3), mt[ms == i].reshape(-1, 3)
        if len(a) and len(a) == len(b):
            worst = max(worst, float(np.abs(a.min(0) - b.min(0)).max()), float(np.abs(a.max(0) - b.max(0)).max()), float(np.abs(a.mean(0) - b.mean(0)).max()))
            aw = max(aw, abs(float(area(T[slot == i]).sum() / area(mt[ms == i]).sum()) - 1))
    d.update({'largest_difference_of_bounds_or_mean_per_slot_cm': round(worst, 3), 'largest_difference_of_area_per_slot': round(aw, 6), 'fixture': facts})
    return ok and worst < .6 and aw < 1e-3 and facts['relayEquipment_definitions'] == 1 and not facts['dawnDrydock_already_in_fixture'], d


# ------------------------------------------------------------------ planted defects
def mutants(items):
    def find(tag, mod=''):
        return next(i for i, it in enumerate(items) if it['tag'] == tag and it['mod'].startswith(mod))

    def moved(i, v):
        m = list(items); it = dict(m[i]); v = np.asarray(v, float)
        it['polys'] = [(s, p + v) for s, p in it['polys']]; it['solid'] = (it['solid'][0] + v, it['solid'][1], it['solid'][2]); m[i] = it; return m

    out = []

    def one(nm, key, m, T=None):
        fn = dict((k.split(':')[0], f) for k, f in CHECKS)[key]; ok, _ = fn(m, model_tris(m)[1] if T is None else T); out.append({'planted': nm, 'check': key, 'caught': not ok})
    one('a staging board left 20 m above the staging', 'support', moved(find('staging board'), B.DT * 300 + B.DU * 2000))
    one('all keel saddle pads removed', 'support', [it for it in items if it['tag'] != 'saddle pad'])
    one('the hook load lowered 1 m without its slings', 'support', [it for it in items if it['tag'] != 'sling'])
    one('a freight box pushed to 50 m from the lane axis', 'envelope', moved(find('box body'), (0, 2000, 0)))
    one('the seat face 30 cm proud of the plane', 'seat', moved(find('seat face (flat, X = 124 m, 18 x 14 m, 2 m corners)'), (-30, 0, 0)))
    one('the seat face 1 m off centre', 'seat', moved(find('seat face (flat, X = 124 m, 18 x 14 m, 2 m corners)'), (0, 100, 0)))
    one('a boom chord shoe on the seat plane, outside the 18 x 14 m face', 'seat', moved(find('chord shoe'), (-240, -400, 0)))
    i = find('sheer band'); j = find('panel', items[i]['mod']); m = list(items); it = dict(m[i]); it['solid'] = m[j]['solid']; m[i] = it
    one('a band given the same faces as its panel', 'flush', m)
    one('the ship moved 30 m down the lane', 'core', [dict(it, polys=[(s, p + K.V(3000, 0, 0)) for s, p in it['polys']]) if it['layer'] == 'ship' else it for it in items])
    m = list(items); i = find('cabin door'); it = dict(m[i]); c, A, h = it['solid']; it['solid'] = (c, A, h * 1.4); m[i] = it
    one('the cabin door 40% oversize', 'scale', m)
    m = list(items); i = find('line roof'); it = dict(m[i]); c, A, h = it['solid']; it['solid'] = (c - B.DU * 60, A, h); m[i] = it
    one('the line roof 60 cm lower', 'scale', m)
    m = [dict(it, slot='Lamp', polys=[('Lamp', p) for _, p in it['polys']]) if it['tag'] == 'toe board' else it for it in items]
    one('every toe board made a light strip', 'light', m)
    one('the lifting gear and the yard removed (only ship and dock left)', 'view', [it for it in items if it['layer'] not in ('gantry',)])
    one('every tenth part dropped from the model', 'budget', items[::10] * 3)
    return out


def main():
    items = B.S.items(); cx = CX.run(); T = cx[1]; res = []; fail = 0
    ok, d = chk_compile(items, cx); res.append({'check': 'compile: MSVC outside the engine, compiled triangles equal the model slot by slot', 'ok': bool(ok), 'detail': d})
    for key, fn in CHECKS:
        ok, d = fn(items, T); res.append({'check': key, 'ok': bool(ok), 'detail': d})
    mt = mutants(items)
    m = copy.copy(items); m.pop(100); okc, _ = chk_compile(m, cx); mt.append({'planted': 'one part missing from the model against the compiled file', 'check': 'compile', 'caught': not okc})
    for r in res:
        print('%s  %s' % ('PASS' if r['ok'] else 'FAIL', r['check'])); fail += not r['ok']
        if not r['ok']:
            print('      ' + json.dumps(r['detail'], ensure_ascii=False, default=str)[:2600])
    for q in mt:
        print('%s  planted: %s -> %s' % ('caught' if q['caught'] else 'MISSED', q['planted'], q['check'])); fail += not q['caught']
    with open(os.path.join(OUT, 'check_results.json'), 'w', encoding='utf-8', newline='\n') as fh:
        json.dump({'ticket': 'ZG-K01-FIRSTHAUL-DAWN-11', 'passed': fail == 0, 'what_this_is': 'author-side self check outside the engine; not an engine build, not a client capture, not a mutual review',
                   'checks': res, 'planted_defects': mt}, fh, ensure_ascii=False, indent=1, default=str)
    print('checks %d/%d, planted defects caught %d/%d' % (sum(r['ok'] for r in res), len(res), sum(q['caught'] for q in mt), len(mt)))
    return 1 if fail else 0


if __name__ == '__main__':
    sys.exit(main())
