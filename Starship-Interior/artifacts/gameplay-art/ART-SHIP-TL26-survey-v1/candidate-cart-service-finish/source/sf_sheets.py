# -*- coding: utf-8 -*-
# TL26 检修车成品外观: 前后对照与检修关键帧拼图 (Claude, ZG-TL26-CART-SERVICE-FINISH.1)
#   blender --background --factory-startup --python sf_sheets.py -- <ART-SHIP-TL26-survey-v1 dir> <out dir>
# Only joins finished author renders side by side; no pixel is repainted, no text is added. Left = before, right = after.
import sys, os, json, bpy, numpy as np
sys.dont_write_bytecode = True
AV = sys.argv[sys.argv.index('--') + 1:]; ART, OUT = os.path.abspath(AV[0]), os.path.abspath(AV[1])
if os.path.basename(OUT) != 'candidate-cart-service-finish' or os.path.dirname(OUT) != ART: raise SystemExit('output must be <art>/candidate-cart-service-finish')
BASE = os.path.join(ART, 'candidate-machinery-cart-return-a', 'views', 'raw', 'M1_look_parked_look_cand.png')
def load(p):
    im = bpy.data.images.load(p); w, h = im.size; a = np.empty(w * h * 4, np.float32); im.pixels.foreach_get(a); bpy.data.images.remove(im); return a.reshape(h, w, 4)
def save(S, p):
    o = bpy.data.images.new('s', S.shape[1], S.shape[0], alpha=False); o.pixels.foreach_set(np.ascontiguousarray(S, np.float32).ravel()); o.filepath_raw = p; o.file_format = 'PNG'; o.save(); bpy.data.images.remove(o)
def gap(h, w=8): g = np.ones((h, w, 4), np.float32); return g
def row(ims): r = [ims[0]]; [r.extend([gap(ims[0].shape[0]), i]) for i in ims[1:]]; return np.concatenate(r, axis=1)
P = lambda *a: os.path.join(OUT, *a); IDX = []
def pair(name, before, after, note):
    A, B = load(before), load(after)
    if A.shape != B.shape: raise SystemExit('size differs: %s %s' % (before, after))
    save(row([A, B]), P('sheets', name)); IDX.append({'file': 'sheets/' + name, 'left(before)': os.path.relpath(before, ART).replace('\\', '/'), 'right(after)': os.path.relpath(after, ART).replace('\\', '/'), 'note': note}); print('SF_SHEET', name, flush=True)
os.makedirs(P('sheets'), exist_ok=True)
pair('door_before_after.png', P('now', 'now_door.png'), P('after', 'after_door.png'), 'door station, cart parked')
pair('stand_before_after.png', BASE, P('after', 'after_stand.png'), 'standing at the pedal end; the left picture is the existing render of candidate-machinery-cart-return-a, reused')
pair('kneel_before_after.png', P('now', 'now_kneel.png'), P('after', 'after_kneel.png'), 'kneeling beside the cart')
K = [load(P('service', 'svc_%s.png' % n)) for n in ('1_near', '2_release', '3_pull', '4_reset')]; top, bot = row(K[:2]), row(K[2:])
save(np.concatenate([bot, np.ones((8, top.shape[1], 4), np.float32), top], axis=0), P('sheets', 'service_keys.png'))       # image rows run bottom-up
IDX.append({'file': 'sheets/service_keys.png', 'layout': 'top row: key 1 (at the cart, closed), key 2 (knob turned); bottom row: key 3 (lid open, relay lifted), key 4 (closed again)', 'note': 'the orange block figure is a scale dummy, not a crew member'})
json.dump({'workOrder': 'ZG-TL26-CART-SERVICE-FINISH', 'sheets': IDX}, open(P('data', 'sheets.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1); print('SF_SHEETS_DONE', flush=True)
