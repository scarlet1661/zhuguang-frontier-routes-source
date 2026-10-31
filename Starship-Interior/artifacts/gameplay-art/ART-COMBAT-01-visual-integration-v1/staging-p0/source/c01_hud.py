# ART-COMBAT-01-P0 (Claude): HUD over the CPU keyframes and the integration metrics. For every shot the frozen UI-04 fix2 model decides the
# HUD (threat strip, target frame / tag or off-screen arrow / pill, component and response docks, alert, toast, journal, world cues) and the
# frozen UI-04 drawing code (enc_build.frame_hud, ui_dl) draws it with the frozen GP009 / v132 textures, plus redrawn installed elements the
# encounter needs on screen (status card; route page from S2 on: response group and the takeover button). 1080p keyframe = render + HUD at
# 1.0; 720p = the same render resampled + HUD at 2/3 (Slate DPI); a 720p zones image adds the installed protected areas, the target field and
# the measured masks. Metrics from the ID frames: target pixels, cue pixels, HUD over target, cues over HUD / protected areas / target / hull.
# Usage: python c01_hud.py <source dir> <游戏 root> <work dir>
import sys, os, json, hashlib, math
import numpy as np
from PIL import Image, ImageDraw
SRC, ROOT, WORK = sys.argv[1:4]
sys.path.insert(0, SRC); sys.dont_write_bytecode = True
import c01_common as C, c01_ui as CU
M, UI4 = CU.load_model(ROOT, C.PKG)
import enc_build as EB, ui_dl as Dl, ui_common as U, ui_screens as S
spec_ui, icons, reused_ui, idx = U.load(UI4, ROOT)
icons['enc_intent_defend'] = os.path.join(ROOT, C.PKG['UI04-P1'], 'textures', 'icons', '48', 'enc_intent_defend.png')
CX = S.Ctx(spec_ui['tokens'], icons)
A = {n: os.path.join(ROOT, EB.GP009, 'textures', n + '.png') for n in EB.GP009_TEX}
for n in ('accent_bar', 'bar_bg', 'bar_fill'):
    A[n] = os.path.join(ROOT, EB.V132, 'assets', 'brushes', n + '.png')
SCN = json.load(open(os.path.join(WORK, 'data', 'scenario.json'), encoding='utf-8')); BEATS = {b['id']: b for b in SCN['beats']}
SHOTS = json.load(open(os.path.join(WORK, 'data', 'cameras.json'), encoding='utf-8'))['shots']
KF = os.path.join(WORK, 'keyframes'); os.makedirs(KF, exist_ok=True)
IDC = {0: 'bg', 4: 'ship', 2: 'turret', 1: 'gp007', 5: 'enemy', 6: 'own', 3: 'hit', 7: 'thrust'}
PAGE_FROM = ('S2', 'S3', 'S4', 'S5')


def sha(p):
    return hashlib.sha256(open(p, 'rb').read()).hexdigest()


def rect_mask(r, shape):
    m = np.zeros(shape, bool); x0, y0, x1, y1 = [int(round(v)) for v in r]
    m[max(0, y0):max(0, min(shape[0], y1)), max(0, x0):max(0, min(shape[1], x1))] = True
    return m


def bbox(m):
    ys, xs = np.where(m)
    return [int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1] if len(xs) else None


def silhouette(m):
    """row-span fill of a mask (hull silhouette incl. what cue cards cover)"""
    out = np.zeros_like(m)
    for y in np.where(m.any(1))[0]:
        xs = np.where(m[y])[0]; out[y, xs.min():xs.max() + 1] = True
    return out


def dashed(d, r, col, k, w=2, dash=10):
    x0, y0, x1, y1 = [v * k for v in r]
    for (a, b, c, e) in ((x0, y0, x1, y0), (x1, y0, x1, y1), (x1, y1, x0, y1), (x0, y1, x0, y0)):
        L = math.hypot(c - a, e - b); n = max(1, int(L // (2 * dash)))
        for i in range(n):
            t0, t1 = 2 * i * dash / L, min(1.0, (2 * i + 1) * dash / L)
            d.line([(a + (c - a) * t0, b + (e - b) * t0), (a + (c - a) * t1, b + (e - b) * t1)], fill=col, width=w)


MET, HUDOUT = {}, {}
for sh in SHOTS:
    b = BEATS[sh['beat']]; beat = C.beat(sh['beat'])
    s = CU.build_state(M, b, sh['view'], sh['target'], beat['escape']); o = M.surfaces(s); R = M.layout(s)
    sit = ('手动待命' if s['flight']['mode'] == 'manual_idle' else '航行中') + ' · ' + s['flight']['destination']
    n = o['cardNext']; nt = M.fmt(n[0], **n[1]) if n and n[0] != 'installed' else None
    redraw = {'card': (sit, nt)}
    if sh['beat'] in PAGE_FROM:
        redraw['page'] = True; redraw['pageStatus'] = '手动待命' if s['flight']['mode'] == 'manual_idle' else '航行中'
    dl, boxes = EB.frame_hud(CX, A, s, o, R, None, ROOT, redraw)
    beauty = Image.open(os.path.join(WORK, 'renders', sh['id'] + '.png')).convert('RGBA')
    f1080 = beauty.copy(); f1080.alpha_composite(Dl.render(dl, 1920, 1080, 1.0)); f1080.convert('RGB').save(os.path.join(KF, sh['id'] + '_1080.png'), optimize=True)
    base720 = beauty.resize((1280, 720), Image.LANCZOS)
    f720 = base720.copy(); f720.alpha_composite(Dl.render(dl, 1920, 1080, 2.0 / 3.0)); f720.convert('RGB').save(os.path.join(KF, sh['id'] + '_720.png'), optimize=True)
    # ---------------------------------------------------------------- metrics from the ID frame (1920 x 1080)
    idm = np.asarray(Image.open(os.path.join(WORK, 'renders', sh['id'] + '_id.png')).convert('RGB')) > 127
    code = idm[..., 0] * 4 + idm[..., 1] * 2 + idm[..., 2] * 1; H_, W_ = code.shape
    mk = {k: code == c for c, k in IDC.items()}
    cue = mk['enemy'] | mk['own'] | mk['hit']; thrust = mk['thrust']; tgt = mk['gp007']
    hudbox = np.zeros(code.shape, bool)
    for k, r in boxes.items():
        if k != 'target_frame':                                          # the frame is meant to surround the target (open corners)
            hudbox |= rect_mask(r, code.shape)
    P = M.protected(s); prot = np.zeros(code.shape, bool)
    for r in P.values():
        prot |= rect_mask(r, code.shape)
    hull = silhouette(mk['ship'] | (cue & silhouette(mk['ship'])))
    tb = bbox(tgt); tbm = rect_mask([tb[0] - 0.05 * (tb[2] - tb[0]), tb[1] - 0.05 * (tb[3] - tb[1]), tb[2] + 0.05 * (tb[2] - tb[0]), tb[3] + 0.05 * (tb[3] - tb[1])], code.shape) if tb else None
    dash_top = None
    if sh['view'] == 'seated':                                           # rendered dash top in the central columns vs the UI-04 seat reference
        col = (mk['ship'] | mk['turret'])[:, 860:1060]; rows = np.where(col.all(1))[0]
        lower = rows[rows > 540]
        if len(lower):
            run = lower[::-1]; top = run[0]
            for y in run[1:]:
                if y == top - 1:
                    top = y
                else:
                    break
            dash_top = int(top)
    def frac(a, b_):
        return round(float((a & b_).sum()) / max(1, int(a.sum())), 4)
    MET[sh['id']] = {'beat': sh['beat'], 'view': sh['view'], 'camera': sh['camera'],
                     'targetPixels': int(tgt.sum()), 'targetBBoxPx': tb, 'targetBBoxSizePx': ([tb[2] - tb[0], tb[3] - tb[1]] if tb else None),
                     'targetHullOcclusionRays': sh['targetHullOcclusion'], 'turretInViewUnoccluded': sh['turretInViewUnoccluded'],
                     'turretPixels': int(mk['turret'].sum()), 'cuePixels': {k: int(mk[k].sum()) for k in ('enemy', 'own', 'hit', 'thrust')},
                     'cueFrameFraction': round(float((cue | thrust).sum()) / (H_ * W_), 5),
                     'hudOverTarget': frac(tgt, hudbox), 'protectedOverTarget': frac(tgt, prot),
                     'cuesUnderHud': frac(cue | thrust, hudbox), 'cuesInProtected': frac(cue | thrust, prot),
                     'cuesOverTargetBox': (round(float((cue & tbm).sum()) / max(1, int(tbm.sum())), 4) if tbm is not None else None),
                     'cuesOverHullSilhouette': round(float((cue & hull).sum()) / max(1, int(hull.sum())), 5),
                     'hudBoxes1080': {k: [round(v, 1) for v in r] for k, r in boxes.items()},
                     'protected1080': {k: [round(v, 1) for v in r] for k, r in P.items()},
                     'targetField1080': [round(v, 1) for v in R['field']] if 'field' in R else None,
                     'targetElement': ('frame' if 'target_frame' in R else 'arrow' if 'offscreen_arrow' in R else 'unknownDirection' if R.get('directionUnknown') else None),
                     'dashTopRenderedPx': dash_top, 'dashTopUi04Slate': M.L['seat']['dashTopSlate'] if sh['view'] == 'seated' else None,
                     'instrumentTopUi04Slate': M.L['seat']['instrumentTopSlate'] if sh['view'] == 'seated' else None}
    HUDOUT[sh['id']] = {'state': s['id'], 'view': s['view'], 'strip': sh['hud']['strip'], 'world': o['world'], 'hold': o['hold'], 'journal': o['journal'],
                        'toast': o['toast']['text'] if o['toast'] else None, 'alert': o['alert']['text'] if o['alert'] else None,
                        'intent': M.COPY[o['intentDock']['label']] if o['intentDock'] else None, 'components': o['compDock'],
                        'target': R.get('target_frame') and 'frame' or ('arrow' if 'offscreen_arrow' in R else None), 'redrawnInstalled': sorted(redraw)}
    # ---------------------------------------------------------------- 720p zones image
    z = f720.convert('RGB').copy(); d = ImageDraw.Draw(z, 'RGBA'); k = 2.0 / 3.0; fnt = Dl.font('regular', 13)
    for name, r in P.items():
        dashed(d, r, (255, 79, 216, 255), k); d.text((r[0] * k + 4, r[1] * k + 3), '保护 ' + name, font=fnt, fill=(255, 79, 216, 255))
    if 'field' in R:
        dashed(d, R['field'], (96, 220, 230, 255), k, w=1, dash=6); d.text((R['field'][0] * k + 4, R['field'][3] * k - 17), '目标框可用区', font=fnt, fill=(96, 220, 230, 255))
    small = lambda m: np.asarray(Image.fromarray((m * 255).astype(np.uint8)).resize((1280, 720), Image.BOX)) > 60
    for m, colr in ((tgt, (90, 140, 255, 110)), (cue | thrust, (255, 220, 60, 140))):
        ov = np.zeros((720, 1280, 4), np.uint8); sm = small(m); ov[sm] = colr; z.paste(Image.fromarray(ov, 'RGBA'), (0, 0), Image.fromarray(ov, 'RGBA'))
    if dash_top is not None:
        y = dash_top * k; d.line([(0, y), (1280, y)], fill=(255, 160, 60, 255), width=2); d.text((8, y - 18), '渲染所见仪表台上沿 y %d（1080）' % dash_top, font=fnt, fill=(255, 160, 60, 255))
        y2 = M.L['seat']['dashTopSlate'] * k; dashed(d, [0, M.L['seat']['dashTopSlate'], 1920, M.L['seat']['dashTopSlate'] + 0.01], (255, 79, 216, 255), k)
        d.text((8, y2 + 3), 'UI-04 座舱参考 y %d' % M.L['seat']['dashTopSlate'], font=fnt, fill=(255, 79, 216, 255))
    z.save(os.path.join(KF, sh['id'] + '_720_zones.png'), optimize=True)
    print('C01_HUD', sh['id'], MET[sh['id']]['targetElement'], 'hudOverTarget', MET[sh['id']]['hudOverTarget'], flush=True)
assets = [{'key': r['key'], 'kind': r['kind'], 'path': r['path'], 'sha256': r['sha256']} for r in reused_ui]
assets += [{'key': n, 'kind': 'gp009-texture' if n.startswith('T_GP009') else 'v132-brush', 'path': os.path.relpath(p, ROOT).replace('\\', '/'), 'sha256': sha(p)} for n, p in sorted(A.items())]
assets.append({'key': 'enc_intent_defend', 'kind': 'ui04-icon', 'path': os.path.relpath(icons['enc_intent_defend'], ROOT).replace('\\', '/'), 'sha256': sha(icons['enc_intent_defend'])})
fd = os.path.join(ROOT, spec_ui['fonts']['dir'])
assets += [{'key': k, 'kind': 'font', 'path': os.path.relpath(os.path.join(fd, spec_ui['fonts'][k]), ROOT).replace('\\', '/'), 'sha256': sha(os.path.join(fd, spec_ui['fonts'][k]))}
           for k in ('regular', 'medium', 'bold')]
json.dump({'schema': 'combat01-hud-assets/1', 'note': 'HUD inputs loaded through the frozen UI-04 fix2 code (ui_common.load + enc_build.GP009 / V132), read only',
           'gp007IconIndex': idx, 'assets': assets}, open(os.path.join(WORK, 'data', 'hud-assets.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
json.dump({'schema': 'combat01-metrics/1', 'what': 'CPU measurements on the 1920x1080 ID frames (1 sample, box filter; cue cards alpha-tested at 0.5) and the UI-04 layout '
           'rectangles; protected = installed HUD areas from UI-04 enc_model.protected', 'shots': MET, 'hud': HUDOUT},
          open(os.path.join(WORK, 'data', 'metrics.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('C01_HUD_OK', len(MET), flush=True)
