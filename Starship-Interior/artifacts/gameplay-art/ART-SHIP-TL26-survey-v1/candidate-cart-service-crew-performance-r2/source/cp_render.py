# -*- coding: utf-8 -*-
# TL26 机务舱检修车: 轮机员检修表演 —— 作者侧 CPU 小样 (Claude, ZG-TL26-CART-SERVICE-CREW-PERFORMANCE.1; rework R2)
#   plan:   <blender python> -B cp_render.py <ART dir> plan                      -> data/shots.json, data/render-plan.json, work/figure_r1cmp.npz   (needs data/pieces_fix.npz of cp_gripfix.py, data/eye_curve.json and work/figure_fix.npz of cp_check.py)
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
FP = {'eye': 'data/eye_curve.json eye[frame]: the eye of the figure, frame by frame', 'target': [-378.2, -282.0, 86.0], 'hfov': 46.0, 'head': 'not drawn', 'was(R1)': {'eye': [-371.928, -282.0, 148.622], 'target': [-376.2, -282.0, 86.0], 'note': 'fixed service eye of the block-dummy survey, 9..13 cm above and behind the eye of the figure'}}
EXT = {'eye': [-215.0, -207.0, 165.0], 'target': [-345.0, -280.0, 80.0], 'hfov': 86.0, 'note': 'inside the machinery room, behind and to the left of the engineer (the wider side of the aisle), three-quarter view: body, feet and push bar; wide lens because the room is short'}
DOOR = {'eye': [-150.0, -270.0, 162.0], 'target': [-340.0, -280.0, 80.0], 'hfov': 50.0, 'from': 'door station of candidate-machinery-cart-return-a (eye unchanged), aimed at the cart'}
KEYS = [(0, 'parent pose (frame 112 of the 238 clock): standing behind the cart, hands off the bar'), (40, 'stepped in, both feet down'), (62, 'leaning over the push bar, hands above the box'), (74, 'unlock: right fingertips push the wing round'), (80, 'wing on its release stop'), (97, 'left fingertips lift the lid by the wing end'),
        (111, 'hand-over: right fingertips under the lip, left still on the wing'), (125, 'right hand takes the lid over, left hand on its way to the edge'), (136, 'both hands on the open lid'), (152, 'right hand on edge tips the grip upright'), (156, 'grip plate upright'), (170, 'grip plate in the web of the thumb'),
        (188, 'plug pulled 9 cm'), (196, 'turning it over: forearm rotates'), (210, 'key lug and blades to the eye: exchange trigger'), (286, 'right hand on edge pushes the grip over'), (316, 'closing: right hand lets the lid down, left hand on its way to the wing end'), (340, 'closing: left fingertips lower the lid by the wing end'),
        (352, 'left hand lifts off, right hand comes in from the right'), (360, 'lock: right hand on edge beside the latch, fingertips on the wing'), (366, 'lock: wing going round, left hand resting on the return socket'), (370, 'wing home: locked'), (398, 'hands back, upright, before stepping out')]
CMP = [(210, 'look: key lug and blades to the eye'), (316, 'closing the lid, first part'), (340, 'closing the lid, second part'), (364, 'locking')]   # R1 against R2 from the same camera
def box_faces(lo, hi):
    x0, y0, z0 = lo; x1, y1, z1 = hi; c = [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0), (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]
    return [[c[i] for i in f] for f in ((0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7))]
def plan():
    from cp_core import Scene; from cp_grips import HOLD; from cp_perf import NF, MID, mech_of, SEG
    sc = Scene(ART, HOLD, 'fix'); assert os.path.exists(NPZ), 'run cp_gripfix.py geometry first'; EC = jl(os.path.join(OUT, 'data', 'eye_curve.json')); assert EC['frameCount'] == NF
    def camof(cam, p): return {'eye': EC['eye'][p], 'target': EC['lookAt'], 'hfov': EC['hfovDeg']} if cam is FP else cam
    T = {s['name']: s for s in jl(os.path.join(RX, 'data', 'shots.json'))['shots']}['k1_locked_mech']; base = dict(T['xf']); hide = [h for h in T['hide'] if h.startswith('PV_RollMark')]; SH = []; order = []
    def shot(name, p, cam, note, mech=None, eye_p=None):
        cam = camof(cam, p) if eye_p is None else camof(cam, eye_p); m = mech_of(p) if mech is None else mech; xf = dict(base); xf.update({q: (sc.Mm @ sc.LOC[m][q]).tolist() for q in Scene.MOVING})
        return {'name': name, 'kind': 'look', 'eye': cam['eye'], 'target': cam['target'], 'hfov': cam['hfov'], 'tags': [TAG], 'state': T['state'], 'xf': xf, 'hide': hide, 'tint': [], 'exposure': 0.0, 'frame': p, 'mech': m, 'note': note}
    for p, what in KEYS:
        for v, cam in (('fp', FP), ('ext', EXT)): SH.append(shot('key_%s_%03d' % (v, p), p, cam, what)); order.append(SH[-1]['name'])
    for p in (0, 62, 136, 210): SH.append(shot('key_door_%03d' % p, p, DOOR, 'from the door station')); order.append(SH[-1]['name'])
    # R1 against R2: the R1 pose is skinned again from work/perf_r1.npz (the bone matrices of the first candidate) and drawn from the camera of R2
    from cp_grips import setup
    o2, rig, sc2, HS = setup(ART, 'fix'); Z1 = np.load(os.path.join(OUT, 'work', 'perf_r1.npz')); np.savez_compressed(os.path.join(OUT, 'work', 'figure_r1cmp.npz'), V=np.array([rig.skin(Z1['DM'][p]) for p, _ in CMP], np.float32), frames=np.array([p for p, _ in CMP]))
    for p, what in CMP:
        for ver in ('r1', 'r2'):
            for v, cam in (('fp', FP), ('ext', EXT)): SH.append(shot('cmp_%s_%s_%03d' % (ver, v, p), p, cam, what, mech=int(Z1['MECH'][p]) if ver == 'r1' else None)); SH[-1]['version'] = ver; order.append(SH[-1]['name'])
    done = {p for p, _ in KEYS}
    for v, cam in (('fp', FP), ('ext', EXT)):
        for p in range(0, NF, 3 if v == 'fp' else 6): SH.append(shot('seq_%s_%03d' % (v, p), p, cam, 'performance frame %d' % p)); order.append(SH[-1]['name'])
    json.dump({'placements': {}, 'details': {}, 'follow': {}, 'shots': SH}, open(os.path.join(OUT, 'data', 'shots.json'), 'w', encoding='utf-8', newline='\n'), separators=(',', ':'))
    json.dump({'cameras': {'firstPerson': FP, 'threeQuarter': EXT, 'door': DOOR}, 'keys': [{'frame': p, 'what': w} for p, w in KEYS], 'compare': [{'frame': p, 'what': w} for p, w in CMP], 'order': order, 'sequenceStep': {'firstPerson': 3, 'threeQuarter': 6}, 'playback': 'first person 10 pictures per second (every third frame of the 30 fps performance), three-quarter 5 per second (every sixth): both clips run at real speed'}, open(os.path.join(OUT, 'data', 'render-plan.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
    print('CP_PLAN', len(SH), len(order), flush=True)
def render():
    import bpy
    samples = int(AV[2]); first = int(AV[3]); count = int(AV[4]); ASB = len(AV) > 5 and AV[5] == 'asb'; SJ = os.path.join(OUT, 'data', 'shots_asbuilt.json' if ASB else 'shots.json'); SHS = {s['name']: s for s in jl(SJ)['shots']}; PL = {'order': list(SHS)} if ASB else jl(os.path.join(OUT, 'data', 'render-plan.json'))
    dest = lambda nm: os.path.join(OUT, 'blocker' if ASB else ('keys' if nm.startswith('key_') else ('compare' if nm.startswith('cmp_') else 'seq')), nm + '.png'); raw = lambda nm: os.path.join(OUT, 'views', 'raw', 'M1_%s_look_%s.png' % (nm, TAG))
    def sweep(but=None):                                                                       # finished pictures leave views/raw at once, so a stopped launch loses nothing
        for nm in PL['order'][first:first + count]:
            if nm != but and os.path.exists(raw(nm)) and not os.path.exists(dest(nm)): os.makedirs(os.path.dirname(dest(nm)), exist_ok=True); shutil.move(raw(nm), dest(nm)); print('CP_FRAME', nm, flush=True)
    sweep(); todo = [nm for nm in PL['order'][first:first + count] if not os.path.exists(dest(nm))]
    if not todo: print('CP_SKIP', first, count, flush=True); return
    F = np.load(os.path.join(OUT, 'work', 'asbuilt_hand.npz' if ASB else 'figure_fix.npz')); V = F['V']; F1 = np.load(os.path.join(OUT, 'work', 'figure_r1cmp.npz')); R1I = {int(p): i for i, p in enumerate(F1['frames'])}; D = np.load(os.path.join(OUT, 'work', 'engineer_dump.npz'), allow_pickle=False); faces = D['loopV0'].astype(int).reshape(-1, 3); uv = D['uv0'].astype(float); zone = D['zone0'].astype(int); S3 = np.array([1.0, -1.0, 1.0]); ST = {}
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
        Vp = F1['V'][R1I[p]] if nm.startswith('cmp_r1_') else V[p]
        for k, (ob, vi) in ST.items(): ob.data.vertices.foreach_set('co', (Vp[vi] * S3).astype(np.float64).ravel()); ob.data.update(); ob.hide_render = bool(SHS[nm].get('nofigure')) or (k == 'Crew_Head' and '_fp_' in nm)
    bpy.app.handlers.render_pre.append(pre); argv0 = sys.argv; sys.argv = [argv0[0], '--', P0, os.path.join(RX, 'data', 'pieces_relay.npz') if ASB else NPZ, OUT, TAG, 'render:%d:%s' % (samples, ','.join(todo)), SJ]
    try: exec(compile(open(R4, encoding='utf-8').read(), R4, 'exec'), {'__name__': '__main__', '__file__': R4})
    finally: sys.argv = argv0
    sweep()
if MODE == 'plan': plan()
else: render()
print('CP_DONE', MODE, flush=True)
