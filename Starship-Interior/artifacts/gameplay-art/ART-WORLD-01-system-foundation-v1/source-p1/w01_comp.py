# ART-WORLD-01-P0 (Claude): composites (far / mid numpy layers in true scale + Blender near layer, one exposure / display curve), the
# same-route pair frames, the departure sequence frames (+ a small GIF) and data/motion-metrics.json - per frame: camera attitude change,
# star screen motion measured vs. the rotation-only prediction (stars must follow attitude only), near-object parallax (buoys / station),
# and the agri_world centre direction. CPU concept images only; not Unreal lighting, loading or flight-physics approval.
# Usage: python w01_comp.py <source dir> <游戏 root> <work dir> <shots | seq | metrics (seq metrics only, images kept)>
import sys, os, json, math
import numpy as np
from PIL import Image, ImageDraw, ImageFont
SRC, ROOT, WORK, MODE = sys.argv[1:5]
sys.path.insert(0, SRC); sys.dont_write_bytecode = True
import w01_common as C, w01_far as F, w01_scene as SCN
W, H = 1280, 720
SH = json.load(open(os.path.join(WORK, 'data', 'flight-shots.json'), encoding='utf-8'))
LAY = json.load(open(os.path.join(WORK, 'data', 'system-layout.json'), encoding='utf-8')); LOC = {l['id']: l for l in LAY['baseline']['snapshot']['locations']}
NAMES = {'haven': '启明港', 'relay': '远望站', 'meadow': '麦穗站', 'agri_surface': '青禾地表港', 'mine_surface': '石脊矿港'}
PH = {'DEP': '离港', 'BYP': '天体绕行', 'EXI': '量子退出', 'APP': '进近'}
FONT = 'C:/Windows/Fonts/msyh.ttc'
scene = SCN.build(ROOT, WORK)
OUT = os.path.join(WORK, 'frames'); os.makedirs(OUT, exist_ok=True)


def font(sz):
    return ImageFont.truetype(FONT, sz)


BEACON = C.load_json(ROOT, C.FLIGHT01, 'markers.json')['lod']                 # far card 3..14 px, used here for distant stations


def beacons(img, cam, near_a):
    """mid layer: stations 2 .. 200 km away (too small for the near render) as FLIGHT-01-sized halo points, hidden behind near geometry"""
    out = []
    for lid, l in LOC.items():
        o = np.array(l['frame']['origin']); dist = np.linalg.norm(o - np.array(cam['position']))
        if not 2.0e3 < dist < 2.0e5:
            continue
        (x, y), ok = project(cam, o[None])[0][0], project(cam, o[None])[1][0]
        if not ok or not (0 <= x < W and 0 <= y < H) or near_a[int(y), int(x)] > 0.5:
            continue
        px = float(np.clip(BEACON['farCardMaxScreenPx'] * 2000.0 / dist, BEACON['farCardMinScreenPx'], BEACON['farCardMaxScreenPx']))
        yy, xx = np.mgrid[0:H, 0:W]; g = np.exp(-0.5 * (((xx - x) ** 2 + (yy - y) ** 2) / (px / 2.355) ** 2))
        img += g[..., None] * np.array([1.0, 0.9, 0.75]) * 1.2; out.append({'location': lid, 'distanceKm': round(dist / 1e3, 2), 'px': round(px, 2), 'xy': [round(x, 1), round(y, 1)]})
    return out


def composite(tag, cam):
    far, lid, dep = F.render(scene, {'pos': cam['position'], 'rot': cam['rotation'], 'fov': cam['fovHDeg']}, W, H, ss=2)
    p = os.path.join(WORK, 'near', tag + '.npy')
    near = np.load(p).astype(np.float32) if os.path.isfile(p) else np.zeros((H, W, 4), np.float32)
    bc = beacons(far, cam, near[..., 3])
    lin = (near[..., :3] + far * (1 - near[..., 3:4])) / SCN.WHITE_BALANCE
    return Image.fromarray(F.lin_to_srgb8(F.tonemap(lin, SCN.EXPOSURE))), {'nearAlphaCover': round(float((near[..., 3] > 0.5).mean()), 4), 'nearFile': os.path.isfile(p),
                                                                           'bodyPixels': {str(int(k)): int((lid == k).sum()) for k in np.unique(lid) if k >= 10},
                                                                           'starDiscPixels': int((lid == 1).sum()), 'beacons': bc}


def label(im, lines, small=False):
    d = ImageDraw.Draw(im); y = 10
    for i, t in enumerate(lines):
        f = font(18 if i == 0 and not small else 14); w = d.textlength(t, font=f)
        d.rectangle((10, y, 22 + w, y + f.size + 8), fill=(8, 10, 14)); d.text((16, y + 3), t, font=f, fill=(235, 238, 242) if i == 0 else (165, 172, 182)); y += f.size + 10
    return im


def project(cam, pts):
    rot = np.array(cam['rotation']); v = (np.asarray(pts) - np.array(cam['position'])) @ rot.T; tx = math.tan(math.radians(cam['fovHDeg']) / 2); ty = tx * H / W
    z = v[..., 2]; ok = z > 1e-6; zz = np.where(ok, z, 1)
    return np.stack([(v[..., 0] / zz / tx + 1) / 2 * W, (1 - v[..., 1] / zz / ty) / 2 * H], -1), ok


def dir_project(cam, dirs):
    rot = np.array(cam['rotation']); v = np.asarray(dirs) @ rot.T; tx = math.tan(math.radians(cam['fovHDeg']) / 2); ty = tx * H / W
    z = v[..., 2]; ok = z > 1e-6; zz = np.where(ok, z, 1)
    return np.stack([(v[..., 0] / zz / tx + 1) / 2 * W, (1 - v[..., 1] / zz / ty) / 2 * H], -1), ok


REC = {}
if MODE == 'shots':
    for s in SH['shots']:
        im, info = composite(s['id'], s['camera'])
        sr = s['sourceRelative']
        label(im, ['%s %s · %s' % (s['pair'], PH[s['pair']], '座舱第一人称' if s['camera']['view'] == 'cockpit' else '外部第三人称'),
                   '合成时间线 t = %.1f s · 青禾高度 %.0f km · 量子层：%s' % (s['sampleTimeS'], sr['agriAltitudeKm'], {'off': '关'}.get(s['quantumLayer'], '另层（本图不画）')),
                   ('外部机位：玩家拖拽半圈（非默认）' if 'NOT the default' in s['camera']['source'] else '外部机位：默认轨道') if s['camera']['view'] == 'external'
                   else '座舱眼位 UE (725, 0, 187) cm，FOV 76',
                   'CPU 概念合成：远景 numpy 真实比例 + 近景 Blender Cycles CPU；非 Unreal / GPU 画面'], small=True)
        im.save(os.path.join(OUT, s['id'] + '.png'), optimize=True); REC[s['id']] = info
        print('W01_COMP', s['id'], info, flush=True)
    json.dump({'schema': 'world01-shot-composites/1', 'shots': REC}, open(os.path.join(WORK, 'data', 'shot-composites.json'), 'w', encoding='utf-8'), indent=1)
else:
    seq = SH['sequence']['frames']; cat = scene['stars']; sd = np.array([s['d'] for s in cat if s['m'] < 4.5])
    anchors = {'buoys': [C.local_ue_m_to_sys(LOC['haven']['frame'], [100.0 * i, sgn * 40.0, 0.0]) for i in (1, 2, 3) for sgn in (-1, 1)],
               'station': [C.local_ue_m_to_sys(LOC['haven']['frame'], q) for q in ([0.0, 142.0, -150.0], [0.0, 128.0, 184.0], [-30.0, 380.0, 40.0])]}
    agri = np.array(next(b for b in LAY['proposed']['bodies'] if b['id'] == 'agri_world')['centerMetres'])
    rows, gif = [], []
    old = json.load(open(os.path.join(WORK, 'data', 'motion-metrics.json'), encoding='utf-8'))['composites'] if MODE == 'metrics' else {}
    for view in ('cockpit', 'external'):
        prev = None
        for f_ in seq:
            cam = f_[view]; tag = 'SEQ_%s_%03d' % (view[:3], f_['frame'])
            if MODE == 'metrics':                                           # images already composited: recompute the metrics only
                info = old[tag]
            else:
                im, info = composite(tag, cam)
                label(im, ['离港序列 · %s · 第 %d 帧 / %.2f s' % ('座舱' if view == 'cockpit' else '外部默认机位', f_['frame'], f_['timeS']),
                           '合成运动：沿出港走廊加速并开始 22° 爬升转向；星空只随姿态转动', 'CPU 概念合成；非 Unreal / GPU'], small=True)
                im.save(os.path.join(OUT, tag + '.png'), optimize=True)
                if view == 'external':
                    gif.append(im.resize((640, 360), Image.LANCZOS))
            sp, sok = dir_project(cam, sd); bp, bok = project(cam, np.array(anchors['buoys'])); stp, stok = project(cam, np.array(anchors['station']))
            ap, aok = dir_project(cam, C.unit(agri - np.array(cam['position'])))
            row = {'view': view, 'frame': f_['frame'], 'timeS': f_['timeS'], 'pitchDeg': f_['pitchDeg']}
            if prev is not None:
                pr = np.array(prev['cam']['rotation']); cr = np.array(cam['rotation'])
                att = math.degrees(math.acos(np.clip((np.trace(pr @ cr.T) - 1) / 2, -1, 1)))
                sp_rot, _ = dir_project({'rotation': cr.tolist(), 'position': prev['cam']['position'], 'fovHDeg': cam['fovHDeg']}, sd)
                m = sok & prev['sok'] & (sp[:, 0] > 0) & (sp[:, 0] < W) & (sp[:, 1] > 0) & (sp[:, 1] < H)
                row.update(attitudeChangeDeg=round(att, 5), starMeanShiftPx=round(float(np.linalg.norm(sp[m] - prev['sp'][m], axis=1).mean()), 4) if m.any() else None,
                           starShiftMinusRotationOnlyPx=round(float(np.abs(sp[m] - sp_rot[m]).max()), 9) if m.any() else None,
                           buoyMeanShiftPx=round(float(np.linalg.norm(bp[bok & prev['bok']] - prev['bp'][bok & prev['bok']], axis=1).mean()), 3) if (bok & prev['bok']).any() else None,
                           buoyMedianShiftPx=round(float(np.median(np.linalg.norm(bp[bok & prev['bok']] - prev['bp'][bok & prev['bok']], axis=1))), 3)
                           if (bok & prev['bok']).any() else None,
                           stationMeanShiftPx=round(float(np.linalg.norm(stp[stok & prev['stok']] - prev['stp'][stok & prev['stok']], axis=1).mean()), 3) if (stok & prev['stok']).any() else None,
                           agriCentreShiftPx=round(float(np.linalg.norm(ap - prev['ap'])), 3))
            rows.append(row); prev = {'cam': cam, 'sp': sp, 'sok': sok, 'bp': bp, 'bok': bok, 'stp': stp, 'stok': stok, 'ap': ap}
            REC[tag] = info
        print('W01_SEQ', view, len(seq), flush=True)
    os.makedirs(os.path.join(WORK, 'previews'), exist_ok=True)
    if gif:
        gif[0].save(os.path.join(WORK, 'previews', 'W01-SEQ-departure-external.gif'), save_all=True, append_images=gif[1:], duration=int(1000 / SH['sequence']['fps']),
                loop=0, optimize=True)
    json.dump({'schema': 'world01-motion-metrics/1', 'fps': SH['sequence']['fps'], 'stars': 'catalogue stars brighter than V 4.5 inside the frame',
               'rule': 'starShiftMinusRotationOnlyPx = 0 proves the star layer follows camera attitude only (no translation streaks)',
               'rows': rows, 'composites': REC}, open(os.path.join(WORK, 'data', 'motion-metrics.json'), 'w', encoding='utf-8'), indent=1)
print('W01_COMP_OK', MODE, len(REC), flush=True)
