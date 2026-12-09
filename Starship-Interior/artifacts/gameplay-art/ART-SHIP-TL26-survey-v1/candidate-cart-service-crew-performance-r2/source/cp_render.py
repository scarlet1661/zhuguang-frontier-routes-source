# -*- coding: utf-8 -*-
# TL26 机务舱检修车: 轮机员检修表演 —— 作者侧 CPU 小样 (Claude, ZG-TL26-CART-SERVICE-CREW-PERFORMANCE.1)
#   plan:   <blender python> -B cp_render.py <ART dir> plan                      -> data/pieces_fix.npz, data/shots.json, data/render-plan.json
#   render: blender --background --factory-startup --python cp_render.py -- <ART dir> render <samples> <first> <count> [set]
# The scene builder of candidate-machinery-cart-return-a (r4_build_bl.py) is run unchanged on this package's pieces file; the skinned engineer (LOD0, own base-colour texture) is
# added by a render_pre handler from work/figure_fix.npz. 1280x720, Cycles CPU, 4 threads. Author preview, not a client run.
import sys, os, json, math, shutil
sys.dont_write_bytecode = True
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
AV = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
ART = os.path.abspath(AV[0]); MODE = AV[1]; OUT = os.path.join(ART, 'candidate-cart-service-crew-performance-r2'); RX = os.path.join(ART, 'candidate-cart-relay-exchange'); CAND = os.path.join(ART, 'candidate-machinery-cart-return-a'); P0 = os.path.join(ART, 'staging-p0'); R4 = os.path.join(CAND, 'source', 'r4_build_bl.py')
ENG = os.path.join(os.path.dirname(ART), 'ART-GP-006-NPC-engineer-v1', 'staging-p1-r3'); NPZ = os.path.join(OUT, 'data', 'pieces_fix.npz'); TAG = 'cp'
jl = lambda p: json.load(open(p, encoding='utf-8'))
FP = {'eye': [-371.928, -282.0, 148.622], 'target': [-376.2, -282.0, 86.0], 'hfov': 46.0, 'from': 'candidate-cart-relay-exchange/data/keys.json (service eye of its survey), unchanged'}
EXT = {'eye': [-215.0, -207.0, 165.0], 'target': [-345.0, -280.0, 80.0], 'hfov': 86.0, 'note': 'inside the machinery room, behind and to the left of the engineer (the wider side of the aisle), three-quarter view: body, feet and push bar; wide lens because the room is short'}
DOOR = {'eye': [-150.0, -270.0, 162.0], 'target': [-340.0, -280.0, 80.0], 'hfov': 50.0, 'from': 'door station of candidate-machinery-cart-return-a (eye unchanged), aimed at the cart'}
KEYS = [(0, 'parent pose (frame 112 of the 238 clock): standing behind the cart, hands off the bar'), (40, 'stepped in, both feet down'), (62, 'leaning over the push bar, hands above the box'), (74, 'unlock: right fingertips push the wing round'), (80, 'wing on its release stop'), (97, 'left fingertips lift the lid by the wing end'),
        (113, 'hand-over: right fingertips under the lip, left still on the wing'), (125, 'right hand has pushed the lid over to its stop'), (136, 'hand-over: left fingertips keep the lid, right hand leaves'), (152, 'right fingertips tip the grip upright'), (156, 'grip plate upright'), (170, 'grip plate in the web of the thumb'),
        (188, 'plug pulled 9 cm'), (196, 'turning it over: forearm rotates'), (210, 'key lug and blades to the eye: exchange trigger'), (286, 'grip pushed down'), (364, 'lock: right fingertips push the wing back'), (398, 'hands back, upright, before stepping out')]
def box_faces(lo, hi):
    x0, y0, z0 = lo; x1, y1, z1 = hi; c = [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0), (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]
    return [[c[i] for i in f] for f in ((0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7))]
def plan():
    from cp_core import Scene; from cp_grips import HOLD; from cp_perf import NF, MID, mech_of, SEG
    sc = Scene(ART, HOLD, 'fix'); G_, P_ = Scene.MOVING[3], Scene.MOVING[2]; Z = np.load(os.path.join(RX, 'data', 'pieces_relay.npz'), allow_pickle=False); n = Z['n'].astype(np.int64); off = np.r_[0, np.cumsum(n)]; part = Z['part'].astype(str); piece = Z['piece'].astype(str)
    keep = np.flatnonzero(~np.char.startswith(part, 'PV_') & (part != G_) & ~((part == P_) & (piece == 'mq_p_grip_lug'))); zg = str(Z['zone'][np.flatnonzero(part == G_)[0]]); zp = str(Z['zone'][np.flatnonzero(part == P_)[0]])
    add = [(G_, pc, zg, f) for pc, lo, hi in Scene.FIX_GRIP for f in box_faces(lo, hi)] + [(P_, 'mq_p_grip_lug', zp, f) for pc, lo, hi in Scene.FIX_EARS for f in box_faces(lo, hi)]
    np.savez_compressed(NPZ, n=np.r_[n[keep], np.full(len(add), 4)], pts=np.concatenate([Z['pts'][off[f]:off[f + 1]] for f in keep] + [np.array(a[3], Z['pts'].dtype) for a in add]), part=np.r_[part[keep], [a[0] for a in add]], piece=np.r_[piece[keep], [a[1] for a in add]],
                        zone=np.r_[Z['zone'].astype(str)[keep], [a[2] for a in add]], isNew=np.r_[Z['isNew'][keep], np.ones(len(add), bool)])
    T = {s['name']: s for s in jl(os.path.join(RX, 'data', 'shots.json'))['shots']}['k1_locked_mech']; base = dict(T['xf']); hide = [h for h in T['hide'] if h.startswith('PV_RollMark')]; SH = []; order = []
    def shot(name, p, cam, note):
        m = mech_of(p); xf = dict(base); xf.update({q: (sc.Mm @ sc.LOC[m][q]).tolist() for q in Scene.MOVING})
        return {'name': name, 'kind': 'look', 'eye': cam['eye'], 'target': cam['target'], 'hfov': cam['hfov'], 'tags': [TAG], 'state': T['state'], 'xf': xf, 'hide': hide, 'tint': [], 'exposure': 0.0, 'frame': p, 'mech': m, 'note': note}
    for p, what in KEYS:
        for v, cam in (('fp', FP), ('ext', EXT)): SH.append(shot('key_%s_%03d' % (v, p), p, cam, what)); order.append(SH[-1]['name'])
    for p in (0, 62, 136, 210): SH.append(shot('key_door_%03d' % p, p, DOOR, 'from the door station')); order.append(SH[-1]['name'])
    done = {p for p, _ in KEYS}
    for v, cam in (('fp', FP), ('ext', EXT)):
        for p in range(0, NF, 3 if v == 'fp' else 6): SH.append(shot('seq_%s_%03d' % (v, p), p, cam, 'performance frame %d' % p)); order.append(SH[-1]['name'])
    json.dump({'placements': {}, 'details': {}, 'follow': {}, 'shots': SH}, open(os.path.join(OUT, 'data', 'shots.json'), 'w', encoding='utf-8', newline='\n'), separators=(',', ':'))
    json.dump({'cameras': {'firstPerson': FP, 'threeQuarter': EXT, 'door': DOOR}, 'keys': [{'frame': p, 'what': w} for p, w in KEYS], 'order': order, 'sequenceStep': {'firstPerson': 3, 'threeQuarter': 6}, 'playback': 'first person 10 pictures per second (every third frame of the 30 fps performance), three-quarter 5 per second (every sixth): both clips run at real speed'}, open(os.path.join(OUT, 'data', 'render-plan.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
    # the as-built plate with the best pose the search found for the real mitten (it still crosses parts): pictures of what blocks
    from cp_grips import setup; from cp_tune import placement; from cp_core import hp
    o2, rig, sc2, HS = setup(ART, 'asbuilt'); q = jl(os.path.join(OUT, 'work', 'tune_asbuilt_pull.json')); q = q[[k for k in q if k.startswith('q(')][0]]; Mh = placement(rig, sc2, 'pull', q, HS)[1](60)
    np.savez_compressed(os.path.join(OUT, 'work', 'asbuilt_hand.npz'), V=hp(Mh, rig.V0)[None].astype(np.float32), hand=(rig.DOM == rig.bi('hand_r')))
    AS = []
    for nm, eye, tg, fov in (('asb_fp_empty', FP['eye'], FP['target'], 24.0), ('asb_fp', FP['eye'], FP['target'], 24.0), ('asb_right', [-362.0, -310.0, 114.0], [-378.0, -282.0, 88.0], 36.0)):
        xf = dict(base); xf.update({p_: (sc2.Mm @ sc2.LOC[60][p_]).tolist() for p_ in Scene.MOVING}); AS.append({'name': nm, 'kind': 'look', 'eye': eye, 'target': tg, 'hfov': fov, 'tags': [TAG], 'state': T['state'], 'xf': xf, 'hide': list(T['hide']), 'tint': [], 'exposure': 0.0, 'frame': 0, 'mech': 60, 'nofigure': nm.endswith('_empty')})
    json.dump({'placements': {}, 'details': {}, 'follow': {}, 'shots': AS}, open(os.path.join(OUT, 'data', 'shots_asbuilt.json'), 'w', encoding='utf-8', newline='\n'), separators=(',', ':'))
    print('CP_PLAN', len(SH), len(add), len(AS), flush=True)
def render():
    import bpy
    samples = int(AV[2]); first = int(AV[3]); count = int(AV[4]); ASB = len(AV) > 5 and AV[5] == 'asb'; SJ = os.path.join(OUT, 'data', 'shots_asbuilt.json' if ASB else 'shots.json'); SHS = {s['name']: s for s in jl(SJ)['shots']}; PL = {'order': list(SHS)} if ASB else jl(os.path.join(OUT, 'data', 'render-plan.json'))
    dest = lambda nm: os.path.join(OUT, 'blocker' if ASB else ('keys' if nm.startswith('key_') else 'seq'), nm + '.png'); raw = lambda nm: os.path.join(OUT, 'views', 'raw', 'M1_%s_look_%s.png' % (nm, TAG))
    def sweep(but=None):                                                                       # finished pictures leave views/raw at once, so a stopped launch loses nothing
        for nm in PL['order'][first:first + count]:
            if nm != but and os.path.exists(raw(nm)) and not os.path.exists(dest(nm)): os.makedirs(os.path.dirname(dest(nm)), exist_ok=True); shutil.move(raw(nm), dest(nm)); print('CP_FRAME', nm, flush=True)
    sweep(); todo = [nm for nm in PL['order'][first:first + count] if not os.path.exists(dest(nm))]
    if not todo: print('CP_SKIP', first, count, flush=True); return
    F = np.load(os.path.join(OUT, 'work', 'asbuilt_hand.npz' if ASB else 'figure_fix.npz')); V = F['V']; D = np.load(os.path.join(OUT, 'work', 'engineer_dump.npz'), allow_pickle=False); faces = D['loopV0'].astype(int).reshape(-1, 3); uv = D['uv0'].astype(float); zone = D['zone0'].astype(int); S3 = np.array([1.0, -1.0, 1.0]); ST = {}
    def build():
        mat = bpy.data.materials.new('MI_Engineer_preview'); mat.use_nodes = True; nt = mat.node_tree; bs = nt.nodes['Principled BSDF']; tx = nt.nodes.new('ShaderNodeTexImage'); tx.image = bpy.data.images.load(os.path.join(ENG, 'textures', 'T_Engineer_BaseColor.png')); nt.links.new(tx.outputs['Color'], bs.inputs['Base Color']); bs.inputs['Roughness'].default_value = 0.8
        for nm, sel in ((('Crew_Body', F['hand'][faces].all(1)),) if ASB else (('Crew_Body', ~np.isin(zone, (8, 9))), ('Crew_Head', np.isin(zone, (8, 9))))):
            fi = np.flatnonzero(sel); vi, inv = np.unique(faces[fi], return_inverse=True); me = bpy.data.meshes.new(nm); me.from_pydata((V[0][vi] * S3).tolist(), [], inv.reshape(-1, 3).tolist()); me.update(); l = me.uv_layers.new(name='UVMap'); l.data.foreach_set('uv', uv.reshape(-1, 3, 2)[fi].ravel()); me.polygons.foreach_set('use_smooth', [True] * len(me.polygons)); me.materials.append(mat)
            ob = bpy.data.objects.new(nm, me); bpy.context.scene.collection.objects.link(ob); ST[nm] = (ob, vi)
    @bpy.app.handlers.persistent
    def pre(scene, *a):
        nm = os.path.basename(scene.render.filepath); nm = nm[3:nm.rindex('_look_')] if '_look_' in nm else None
        if nm not in SHS: return
        sweep(nm)
        if not ST or ST['Crew_Body'][0].name not in bpy.data.objects: ST.clear(); build()
        p = SHS[nm]['frame']
        print('CP_FIGURE', nm, p, flush=True)
        for k, (ob, vi) in ST.items(): ob.data.vertices.foreach_set('co', (V[p][vi] * S3).astype(np.float64).ravel()); ob.data.update(); ob.hide_render = bool(SHS[nm].get('nofigure')) or (k == 'Crew_Head' and '_fp_' in nm)
    bpy.app.handlers.render_pre.append(pre); argv0 = sys.argv; sys.argv = [argv0[0], '--', P0, os.path.join(RX, 'data', 'pieces_relay.npz') if ASB else NPZ, OUT, TAG, 'render:%d:%s' % (samples, ','.join(todo)), SJ]
    try: exec(compile(open(R4, encoding='utf-8').read(), R4, 'exec'), {'__name__': '__main__', '__file__': R4})
    finally: sys.argv = argv0
    sweep()
if MODE == 'plan': plan()
else: render()
print('CP_DONE', MODE, flush=True)
