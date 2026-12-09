# -*- coding: utf-8 -*-
# TL26 机务舱检修车: 轮机员检修表演 —— 关键帧拼图与整段小样 (Claude, ZG-TL26-CART-SERVICE-CREW-PERFORMANCE.1)
#   blender --background --factory-startup --python cp_sheets.py -- <ART-SHIP-TL26-survey-v1 dir>
# Only joins finished author renders (keys/, seq/, blocker/) and the placeholder keys of candidate-cart-relay-exchange; no pixel is repainted, no text is added.
import sys, os, json, bpy, numpy as np
sys.dont_write_bytecode = True
AV = sys.argv[sys.argv.index('--') + 1:]; ART = os.path.abspath(AV[0]); OUT = os.path.join(ART, 'candidate-cart-service-crew-performance-r2'); RX = os.path.join(ART, 'candidate-cart-relay-exchange')
P = lambda *a: os.path.join(OUT, *a); os.makedirs(P('sheets'), exist_ok=True)
def load(p):
    im = bpy.data.images.load(p); w, h = im.size; a = np.empty(w * h * 4, np.float32); im.pixels.foreach_get(a); bpy.data.images.remove(im); a = a.reshape(h, w, 4); return (a[0::2, 0::2] + a[1::2, 0::2] + a[0::2, 1::2] + a[1::2, 1::2]) / 4.0
def save(S, p):
    o = bpy.data.images.new('s', S.shape[1], S.shape[0], alpha=False); o.pixels.foreach_set(np.ascontiguousarray(S, np.float32).ravel()); o.filepath_raw = p; o.file_format = 'PNG'; o.save(); bpy.data.images.remove(o)
def row(ims, g=6):
    r = [ims[0]]
    for i in ims[1:]: r += [np.ones((ims[0].shape[0], g, 4), np.float32), i]
    return np.concatenate(r, axis=1)
def stack(rows, g=6):                                                                          # rows given top first; image rows run bottom-up
    r = [rows[-1]]
    for i in rows[-2::-1]: r += [np.ones((g, rows[0].shape[1], 4), np.float32), i]
    return np.concatenate(r, axis=0)
def grid(files, cols):
    ims = [load(f) for f in files]; blank = np.ones_like(ims[0])
    while len(ims) % cols: ims.append(blank)
    return stack([row(ims[i:i + cols]) for i in range(0, len(ims), cols)])
def movie(files, path, fps, w, h):
    sc = bpy.context.scene; se = sc.sequence_editor_create(); col = se.strips if hasattr(se, 'strips') else se.sequences
    for st in list(col): col.remove(st)
    for i, f in enumerate(files): st = col.new_image('f%04d' % i, f, 1, i + 1); st.frame_final_duration = 1
    sc.frame_start, sc.frame_end = 1, len(files); sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = w, h, 100; sc.render.fps = fps; sc.render.fps_base = 1.0
    try: sc.render.image_settings.media_type = 'VIDEO'
    except Exception: pass
    sc.render.image_settings.file_format = 'FFMPEG'; sc.render.ffmpeg.format = 'MPEG4'; sc.render.ffmpeg.codec = 'H264'; sc.render.ffmpeg.constant_rate_factor = 'HIGH'; sc.view_settings.view_transform = 'Standard'; sc.render.filepath = path; sc.render.use_file_extension = False; bpy.ops.render.render(animation=True)
PL = json.load(open(P('data', 'render-plan.json'), encoding='utf-8')); KF = [k['frame'] for k in PL['keys']]; made = {}; missing = []
def have(fs):
    ok = [f for f in fs if os.path.exists(f)]; missing.extend(os.path.relpath(f, OUT).replace('\\', '/') for f in fs if not os.path.exists(f)); return ok if len(ok) == len(fs) else None
for v, nm in (('fp', 'keys_first_person'), ('ext', 'keys_three_quarter')):
    fs = have([P('keys', 'key_%s_%03d.png' % (v, p)) for p in KF])
    if fs: save(grid(fs, 6), P('sheets', nm + '.png')); made[nm] = {'frames': KF, 'layout': '6 per row, left to right, top to bottom', 'scale': 0.5}
fs = have([P('keys', 'key_door_%03d.png' % p) for p in (0, 62, 136, 210)])
if fs: save(grid(fs, 4), P('sheets', 'door_station.png')); made['door_station'] = {'frames': [0, 62, 136, 210], 'scale': 0.5}
PAIR = [('k1_locked', 62), ('k2_released', 80), ('k3_lid_open', 125), ('k4_grip_up', 156), ('k5_plug_out', 188), ('k6_presented', 210)]
a = have([os.path.join(RX, 'keys', k + '_hand.png') for k, _ in PAIR]); b = have([P('keys', 'key_fp_%03d.png' % p) for _, p in PAIR])
if a and b: save(stack([row([load(f) for f in a]), row([load(f) for f in b])]), P('sheets', 'placeholder_vs_finished.png')); made['placeholder_vs_finished'] = {'top': ['candidate-cart-relay-exchange/keys/%s_hand.png' % k for k, _ in PAIR], 'bottom(performance frames)': [p for _, p in PAIR], 'sameEye': True, 'scale': 0.5}
fs = have([P('blocker', n + '.png') for n in ('asb_fp_empty', 'asb_fp', 'asb_right')])
if fs: save(grid(fs, 3), P('sheets', 'asbuilt_blocker.png')); made['asbuilt_blocker'] = {'views': ['service eye, long lens, no hand: the as-built plate standing in the box', 'same eye with the mitten in the best pose found (it still crosses the lid)', 'the same from the right'], 'scale': 0.5}
for v, nm in (('fp', 'service_first_person_10fps.mp4'), ('ext', 'service_three_quarter_5fps.mp4')):
    fs = sorted(f for f in os.listdir(P('seq')) if f.startswith('seq_%s_' % v)) if os.path.isdir(P('seq')) else []; want = [n for n in PL['order'] if n.startswith('seq_%s_' % v)]
    if len(fs) == len(want) and fs: fps = 10 if v == 'fp' else 5; movie([P('seq', f) for f in fs], P(nm), fps, 1280, 720); made[nm] = {'frames': len(fs), 'fps': fps, 'step': 30 // fps, 'seconds': len(fs) / float(fps)}
    else: missing.append('%s: %d of %d frames' % (nm, len(fs), len(want)))
json.dump({'made': made, 'missing': missing}, open(P('data', 'media-index.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1); print('CP_SHEETS', list(made), 'missing', missing[:8], flush=True)
