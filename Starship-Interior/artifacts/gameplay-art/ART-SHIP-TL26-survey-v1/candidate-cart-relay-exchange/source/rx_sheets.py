# -*- coding: utf-8 -*-
# TL26 检修车 泵继电器更换: 关键帧拼图与整序列短片 (Claude, ZG-TL26-CART-RELAY-EXCHANGE.1)
#   blender --background --factory-startup --python rx_sheets.py -- <ART-SHIP-TL26-survey-v1 dir> <out dir>
# Only joins finished author renders (keys/, seq/); no pixel is repainted, no text is added.
import sys, os, json, bpy, numpy as np
sys.dont_write_bytecode = True
AV = sys.argv[sys.argv.index('--') + 1:]; ART, OUT = os.path.abspath(AV[0]), os.path.abspath(AV[1])
if os.path.basename(OUT) != 'candidate-cart-relay-exchange' or os.path.dirname(OUT) != ART: raise SystemExit('output must be <art>/candidate-cart-relay-exchange')
P = lambda *a: os.path.join(OUT, *a); os.makedirs(P('sheets'), exist_ok=True)
def load(p):
    im = bpy.data.images.load(p); w, h = im.size; a = np.empty(w * h * 4, np.float32); im.pixels.foreach_get(a); bpy.data.images.remove(im); return a.reshape(h, w, 4)
def save(S, p):
    o = bpy.data.images.new('s', S.shape[1], S.shape[0], alpha=False); o.pixels.foreach_set(np.ascontiguousarray(S, np.float32).ravel()); o.filepath_raw = p; o.file_format = 'PNG'; o.save(); bpy.data.images.remove(o)
def row(ims, g=8):
    r = [ims[0]]
    for i in ims[1:]: r += [np.ones((ims[0].shape[0], g, 4), np.float32), i]
    return np.concatenate(r, axis=1)
def stack(rows, g=8):                                                                          # rows given top first; image rows run bottom-up
    r = [rows[-1]]
    for i in rows[-2::-1]: r += [np.ones((g, rows[0].shape[1], 4), np.float32), i]
    return np.concatenate(r, axis=0)
def movie(files, path, fps, w, h):
    sc = bpy.context.scene; se = sc.sequence_editor_create(); col = se.strips if hasattr(se, 'strips') else se.sequences
    for st in list(col): col.remove(st)
    for i, f in enumerate(files): st = col.new_image('f%04d' % i, f, 1, i + 1); st.frame_final_duration = 1
    sc.frame_start, sc.frame_end = 1, len(files); sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = w, h, 100; sc.render.fps = fps; sc.render.fps_base = 1.0
    try: sc.render.image_settings.media_type = 'VIDEO'
    except Exception: pass
    sc.render.image_settings.file_format = 'FFMPEG'; sc.render.ffmpeg.format = 'MPEG4'; sc.render.ffmpeg.codec = 'H264'; sc.render.ffmpeg.constant_rate_factor = 'HIGH'; sc.view_settings.view_transform = 'Standard'; sc.render.filepath = path; sc.render.use_file_extension = False; bpy.ops.render.render(animation=True)
K = json.load(open(P('data', 'keys.json'), encoding='utf-8')); order = ['k1_locked', 'k2_released', 'k3_lid_open', 'k4_grip_up', 'k5_plug_out', 'k6_presented']; IDX = {}
H = {k: load(P('keys', k + '_hand.png')) for k in order}; M = {k: load(P('keys', k + '_mech.png')) for k in order}
# the four states the order asks for, full size, with the dummy's hands: locked, released / plug out and presented (exchange), reseated
four = ['k1_locked', 'k2_released', 'k6_presented', 'k4_grip_up']; save(stack([row([H[four[0]], H[four[1]]]), row([H[four[2]], H[four[3]]])]), P('sheets', 'four_states_service_eye.png'))
IDX['sheets/four_states_service_eye.png'] = {'layout': 'top: locked (frame 3), released (frame 18); bottom: exchange - plug out and turned over (frame 100), reset - plug back on its seat, grip still up (frame 140, the same state and picture as frame 60)', 'camera': K['camera'], 'note': 'one eye point for all four; the orange blocks are the arms of a scale dummy'}
half = lambda a: a[::2, ::2]
save(stack([row([half(H[k]) for k in order[:3]]), row([half(M[k]) for k in order[:3]]), row([half(H[k]) for k in order[3:]]), row([half(M[k]) for k in order[3:]])]), P('sheets', 'keys_hand_and_mechanism.png'))
IDX['sheets/keys_hand_and_mechanism.png'] = {'layout': 'rows 1 and 3: with the dummy arms; rows 2 and 4: the same frames, dummy hidden; row 1/2 left to right: locked 3, released 18, lid open 42; row 3/4: grip up 60, plug out 78, presented 100', 'scale': 'half size', 'camera': K['camera']}
fr = K['sequenceFramesRendered']; fwd = [P('seq', 'seq_%03d.png' % n) for n in fr]; files = [fwd[0]] * 4 + fwd + [fwd[-1]] * 4 + fwd[::-1] + [fwd[0]] * 4
movie(files, P('service_eye_full_sequence_10fps.mp4'), 10, 1280, 720)
IDX['service_eye_full_sequence_10fps.mp4'] = {'fps': 10, 'speed': 'real: every third frame of the 30 fps sub-sequence', 'framesForward': fr, 'return': 'the same pictures in reverse order (frame 200 - n is the same state as frame n)', 'holds': 'short holds at the start, at the exchange point and at the end', 'camera': K['camera']}
json.dump({'workOrder': 'ZG-TL26-CART-RELAY-EXCHANGE', 'media': IDX}, open(P('data', 'media-index.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1); print('RX_SHEETS_DONE', flush=True)
