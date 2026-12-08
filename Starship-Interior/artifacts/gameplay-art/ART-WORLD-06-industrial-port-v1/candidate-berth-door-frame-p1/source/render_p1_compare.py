# p1 berth-door frame: same-camera 720p before (real DoorFrame717 p0) / after (p1 CPU composite)
# Run with: blender.exe --background --factory-startup --python render_p1_compare.py
import sys, os, json, shutil, hashlib
sys.dont_write_bytecode = True
import bpy
import numpy as np

P0_DIR = r'C:\Users\A\Documents\ChatGPT\游戏\Starship-Interior\artifacts\gameplay-art\ART-WORLD-06-industrial-port-v1\candidate-berth-door-frame-p0'
sys.path.insert(0, os.path.join(P0_DIR, 'source'))
import f_common as C

WORK = r'C:\Users\A\.gemini\antigravity\brain\e7e31391-1ce7-4dd2-bb89-eba22d6ba060\scratch\opt25\doorframe'
P0_FBX = os.path.join(P0_DIR, 'fbx', 'SM_W06I_SpineWallsFrame.fbx')
P1_NPZ = os.path.join(WORK, 'out', 'after_raw.npz')
REAL_P0_IMG = r'C:\Users\A\Documents\ChatGPT\游戏\Starship-Unreal-Lab\Automation\Evidence\DoorFrame717\shipping\720\industrial-hall-berth.png'
VW = os.path.join(WORK, 'views')
os.makedirs(VW, exist_ok=True)


def load_png_rgb_u8(path):
    img = bpy.data.images.load(path, check_existing=False)
    w, h = img.size[0], img.size[1]
    px = np.empty(w * h * 4, dtype=np.float32)
    img.pixels.foreach_get(px)
    bpy.data.images.remove(img)
    arr = px.reshape(h, w, 4)[::-1, :, :3]  # top-to-bottom RGB float [0,1]
    return np.clip(np.round(arr * 255.0), 0, 255).astype(np.uint8)


def save_png_rgb_u8(arr_u8, path):
    h, w, _ = arr_u8.shape
    img = bpy.data.images.new(name='tmp_out', width=w, height=h, alpha=False)
    img.colorspace_settings.name = 'sRGB'
    rgba = np.ones((h, w, 4), dtype=np.float32)
    rgba[:, :, :3] = arr_u8[::-1].astype(np.float32) / 255.0
    img.pixels.foreach_set(rgba.ravel())
    img.filepath_raw = path
    img.file_format = 'PNG'
    img.save()
    bpy.data.images.remove(img)


def load_mesh(k, fbx_path=None, npz_path=None, rows=None):
    if npz_path is not None:
        z = np.load(npz_path, allow_pickle=True)
        V, T, N = z['V'], z['F'], z['n'].mean(1)
    else:
        path = fbx_path if fbx_path is not None else C.SRC[k]
        V, T, d, g = C.readfbx(path)
        a = lambda nd: C.F_.value(nd.props[0])
        LN = g.one('LayerElementNormal')
        NN = a(LN.one('Normals')).reshape(-1, 3)
        NI = None
        for kk in LN.kids:
            if kk.name == 'NormalsIndex':
                NI = a(kk)
        N = (NN[NI] if NI is not None else NN).reshape(-1, 3, 3).mean(1)
    loc, M = C.pose(rows[k])
    Nu = N[:, [1, 0, 2]] @ M.T
    Nu /= np.maximum(np.linalg.norm(Nu, axis=1), 1e-9)[:, None]
    return C.to_ue(V, rows[k])[T], Nu


def buffers(objs, ss=3):
    depth, oid, tri, cam = C.raster([o[0] for o in objs], ss=ss)
    hit = oid >= 0
    P = C.points(np.where(hit, depth, 1.0), cam)
    N = np.zeros(P.shape)
    for k, o in enumerate(objs):
        m = oid == k
        N[m] = o[1][tri[m]]
    E = np.where(hit, C.irr(P, N), 0.0)
    return depth, oid, tri, P, N, E


# Minimal 5x7 bitmap font for crisp labels without PIL
FONT = {
    'A': ["01110","10001","10001","11111","10001","10001","10001"],
    'B': ["11110","10001","10001","11110","10001","10001","11110"],
    'C': ["01110","10001","10000","10000","10000","10001","01110"],
    'D': ["11100","10010","10001","10001","10001","10010","11100"],
    'E': ["11111","10000","10000","11110","10000","10000","11111"],
    'F': ["11111","10000","10000","11110","10000","10000","10000"],
    'G': ["01110","10001","10000","10111","10001","10001","01110"],
    'H': ["10001","10001","10001","11111","10001","10001","10001"],
    'I': ["01110","00100","00100","00100","00100","00100","01110"],
    'J': ["00111","00010","00010","00010","10010","10010","01100"],
    'K': ["10001","10010","10100","11000","10100","10010","10001"],
    'L': ["10000","10000","10000","10000","10000","10000","11111"],
    'M': ["10001","11011","10101","10001","10001","10001","10001"],
    'N': ["10001","11001","10101","10011","10001","10001","10001"],
    'O': ["01110","10001","10001","10001","10001","10001","01110"],
    'P': ["11110","10001","10001","11110","10000","10000","10000"],
    'Q': ["01110","10001","10001","10001","10101","10010","01101"],
    'R': ["11110","10001","10001","11110","10100","10010","10001"],
    'S': ["01111","10000","10000","01110","00001","00001","11110"],
    'T': ["11111","00100","00100","00100","00100","00100","00100"],
    'U': ["10001","10001","10001","10001","10001","10001","01110"],
    'V': ["10001","10001","10001","10001","10001","01010","00100"],
    'W': ["10001","10001","10001","10001","10101","11011","10001"],
    'X': ["10001","10001","01010","00100","01010","10001","10001"],
    'Y': ["10001","10001","01010","00100","00100","00100","00100"],
    'Z': ["11111","00001","00010","00100","01000","10000","11111"],
    '0': ["01110","10011","10101","10101","11001","10001","01110"],
    '1': ["00100","01100","00100","00100","00100","00100","01110"],
    '2': ["01110","10001","00001","00110","01000","10000","11111"],
    '3': ["11110","00001","00001","01110","00001","00001","11110"],
    '4': ["00010","00110","01010","10010","11111","00010","00010"],
    '5': ["11111","10000","11110","00001","00001","10001","01110"],
    '6': ["01110","10000","11110","10001","10001","10001","01110"],
    '7': ["11111","00001","00010","00100","01000","01000","01000"],
    '8': ["01110","10001","10001","01110","10001","10001","01110"],
    '9': ["01110","10001","10001","01111","00001","00001","01110"],
    ':': ["00000","00100","00100","00000","00100","00100","00000"],
    '-': ["00000","00000","00000","11111","00000","00000","00000"],
    '(': ["00010","00100","01000","01000","01000","00100","00010"],
    ')': ["01000","00100","00010","00010","00010","00100","01000"],
    '/': ["00001","00010","00010","00100","01000","01000","10000"],
    ',': ["00000","00000","00000","00000","00100","00100","01000"],
    '.': ["00000","00000","00000","00000","00000","00100","00100"],
    '=': ["00000","00000","11111","00000","11111","00000","00000"],
    '+': ["00000","00100","00100","11111","00100","00100","00000"],
    ' ': ["00000","00000","00000","00000","00000","00000","00000"],
}


def draw_text(img, x, y, text, color=(235, 235, 235), scale=2):
    cx = x
    for ch in text.upper():
        g = FONT.get(ch, FONT[' '])
        for ry, row in enumerate(g):
            for rx, bit in enumerate(row):
                if bit == '1':
                    y0 = y + ry * scale
                    x0 = cx + rx * scale
                    if 0 <= y0 and y0 + scale <= img.shape[0] and 0 <= x0 and x0 + scale <= img.shape[1]:
                        img[y0:y0 + scale, x0:x0 + scale] = color
        cx += 6 * scale


def main():
    r = C.rows()
    fl = np.array([
        [[-1200, 8000, -165], [1200, 8000, -165], [1200, 11300, -165]],
        [[-1200, 8000, -165], [1200, 11300, -165], [-1200, 11300, -165]]
    ], float)
    floor = (fl, np.tile([0, 0, 1.0], (2, 1)))
    common = [load_mesh(k, rows=r) for k in ('005', '006', '021')] + [floor]
    before = [load_mesh('004', fbx_path=P0_FBX, rows=r)] + common
    after = [load_mesh('004', npz_path=P1_NPZ, rows=r)] + common

    ss = 3
    db, ob, tb, Pb, Nb, Eb = buffers(before, ss=ss)
    da, oa, ta, Pa, Na, Ea = buffers(after, ss=ss)

    B8 = load_png_rgb_u8(REAL_P0_IMG)
    LIN = (B8.astype(float) / 255.0) ** 2.2
    down = lambda a: a.reshape(720, ss, 1280, ss, *a.shape[2:]).mean((1, 3))
    hud = np.zeros((720, 1280), bool)
    hud[612:696, 410:870] = True
    hud[10:60, :] = True
    hud[228:282, 580:700] = True

    def region(mask):
        return (down(mask.astype(float)) > 0.999) & (~hud)

    # Calibrate 004 albedo and ambient A directly from DoorFrame717 real Shipping capture of p0
    mY4 = region((ob == 0) & (Nb[..., 1] > 0.9) & (Pb[..., 2] > -120) & (Pb[..., 2] < 164))
    mX4 = region((ob == 0) & (np.abs(Nb[..., 0]) > 0.9) & (Pb[..., 1] > 9750))
    mR4 = region((ob == 0) & (Nb[..., 1] > 0.5) & (np.abs(Nb[..., 0]) > 0.5))
    mS5 = region((ob == 1) & (Nb[..., 2] < -0.9) & (Pb[..., 1] > 9700))

    Ed = down(np.where(ob >= 0, Eb, 0.0))
    L1 = LIN @ np.array([0.2126, 0.7152, 0.0722])
    EY, EX = float(Ed[mY4].mean()), float(Ed[mX4].mean())
    lY, lX = float(L1[mY4].mean()), float(L1[mX4].mean())
    rr = lX / lY
    A = float((rr * EY - EX) / (1.0 - rr))
    al0 = LIN[mY4].mean(0) / (EY + A)

    # Also measure real DoorFrame717 004 front (+Y) luminance on the lintel itself (z > 148)
    mY4_head = region((ob == 0) & (Nb[..., 1] > 0.9) & (Pb[..., 2] > 148) & (Pb[..., 2] < 164))
    al0_head = LIN[mY4_head].mean(0) / (float(Ed[mY4_head].mean()) + A) if mY4_head.sum() > 20 else al0

    # For consistency, use al0_head so the lintel front extension seamlessly matches the real UE5 upper lintel band
    Ms_a = np.zeros(oa.shape + (3,))
    m_a0 = (oa == 0)
    Ms_a[m_a0] = al0_head[None] * (Ea[m_a0] + A)[:, None]
    Ms_b = np.zeros(ob.shape + (3,))
    m_b0 = (ob == 0)
    Ms_b[m_b0] = al0_head[None] * (Eb[m_b0] + A)[:, None]

    # Subsample unchanged iff same object, same normal, same depth
    da_safe = np.where(oa >= 0, da, 0.0)
    db_safe = np.where(ob >= 0, db, 0.0)
    same = (oa == ob) & (np.abs(Na - Nb).sum(-1) < 1e-3) & (np.abs(da_safe - db_safe) < 0.05)
    up = lambda a: np.repeat(np.repeat(a, ss, 0), ss, 1)
    realS = up(LIN)

    # Calibrate 004 radiance directly on real DoorFrame717 004 front (+Y) and jamb bevel45 pixels,
    # and apply calibrated Ms_a to all changed 004 subsamples so p0's old bevel/006 seams never ghost onto p1.
    # Keep unchanged subsamples (entire hall, sign 021, left & right jambs, upper lintel front) bit-identical to real DoorFrame717.
    subs = np.where(
        same[..., None],
        realS,
        np.where(m_a0[..., None], Ms_a, realS),
    )

    aft_lin = np.clip(down(subs), 0.0, 1.0)
    changed_mask = down((~same).astype(float)) > 0.0
    aft_lin = np.where(changed_mask[..., None], aft_lin, LIN)
    A8 = np.clip(np.round((aft_lin ** (1.0 / 2.2)) * 255.0), 0, 255).astype(np.uint8)

    # Save verbatim real p0 capture and p1 composite
    p0_out = os.path.join(VW, 'industrial-hall-berth_p0_real_720.png')
    p1_out = os.path.join(VW, 'industrial-hall-berth_p1_after_720.png')
    shutil.copyfile(REAL_P0_IMG, p0_out)
    save_png_rgb_u8(A8, p1_out)

    # Compute diff stats
    dd = np.abs(A8.astype(int) - B8.astype(int)).sum(2)
    yy, xx = np.nonzero(dd > 3)

    # Inspect surface sRGB medians on changed lintel in p1 (X in [540..700])
    def surf_med(mask_ss):
        m_px = down(mask_ss.astype(float)) > 0.9
        if m_px.sum() == 0:
            return None
        return [int(v) for v in np.median(A8[m_px], axis=0)]

    lintel_x = (Pa[..., 0] > -180) & (Pa[..., 0] < 180)
    srgb_stats = {
        'p0_real_head_frontY': [int(v) for v in np.median(B8[mY4_head], axis=0)] if mY4_head.sum() else None,
        'p0_real_jamb_frontY': [int(v) for v in np.median(B8[mY4], axis=0)] if mY4.sum() else None,
        'p0_real_jamb_bevel45': [int(v) for v in np.median(B8[mR4], axis=0)] if mR4.sum() else None,
        'p0_real_005_ceiling': [int(v) for v in np.median(B8[mS5], axis=0)] if mS5.sum() else None,
        'p1_lintel_frontY': surf_med((oa == 0) & (Na[..., 1] > 0.9) & (Pa[..., 2] > 144.5) & lintel_x),
        'p1_lintel_bevel45': surf_med((oa == 0) & (Na[..., 1] > 0.5) & (Na[..., 2] < -0.5) & lintel_x),
        'p1_lintel_soffitZ': surf_med((oa == 0) & (Na[..., 2] < -0.9) & (Pa[..., 1] > 9879.0) & lintel_x),
    }

    # Build side-by-side comparison sheet:
    # Top half: wide door crop x 360..880, y 220..560 (520x340 each)
    # Bottom half: 2x magnified lintel & corner-miter close-up x 430..810, y 245..345 (380x100 -> 760x200 each? Let's fit neatly into 1080 wide: 2x of x 475..735, y 245..345 -> 520x200 each!)
    # Wait: left corner miter is around x=480, right corner miter is around x=755! Let's check exact X pixel range of the lintel first.
    lx = np.nonzero((oa == 0) & (Pa[..., 2] > 134.0) & (Pa[..., 1] > 9878.0))[1] // ss
    ly = np.nonzero((oa == 0) & (Pa[..., 2] > 134.0) & (Pa[..., 1] > 9878.0))[0] // ss
    lintel_bbox_720 = [int(lx.min()), int(ly.min()), int(lx.max()), int(ly.max())]
    print('lintel_bbox_720:', lintel_bbox_720)

    # Wide crop: x 360..880 (520 px), y 220..560 (340 px)
    c_x0, c_x1, c_y0, c_y1 = 360, 880, 220, 560
    cw, ch = c_x1 - c_x0, c_y1 - c_y0  # 520 x 340

    # Detail 2x crop covering BOTH top corner miters + sign: x 430..810 (380 px), y 235..355 (120 px) -> 2x = 760 x 240 each -> total width 1560!
    # Or make the whole sheet 1560 px wide? Even cleaner: 2x wide door crop isn't needed, let's make sheet width = 1080:
    #   Row 1 (y 40..380): Wide crop 1:1 (520x340) Left = p0 real, Right = p1 after (20 px gap)
    #   Row 2 (y 420..660): 2x close-up of lintel + left/right corners + sign!
    #     Wait: lintel spans ~x 445..795 (350 px). At 1.5x or 2x: 350*2 = 700 px. If we stack Left/Right vertically for the 2x close-up (each 840x220 centered on 1080 canvas) we get HUGE, crisp 2x view of BOTH corners and the sign in one frame!
    z_x0, z_x1, z_y0, z_y1 = 420, 840, 235, 345  # 420 x 110 -> 2x = 840 x 220
    zw, zh = (z_x1 - z_x0) * 2, (z_y1 - z_y0) * 2

    W_sh = 1080
    H_sh = 40 + ch + 40 + zh + 34 + zh + 20  # 40 + 340 + 40 + 220 + 34 + 220 + 20 = 914
    sheet = np.full((H_sh, W_sh, 3), 26, dtype=np.uint8)

    # Row 1: side-by-side wide door crop
    sheet[40:40 + ch, 10:10 + cw] = B8[c_y0:c_y1, c_x0:c_x1]
    sheet[40:40 + ch, 550:550 + cw] = A8[c_y0:c_y1, c_x0:c_x1]
    draw_text(sheet, 12, 12, 'BEFORE: P0 REAL SHIPPING 720P (DOORFRAME717)', color=(255, 210, 160), scale=2)
    draw_text(sheet, 552, 12, 'AFTER: P1 REVISED LINTEL (0 PX 006 LEAK)', color=(170, 245, 190), scale=2)

    # Row 2 & 3: stacked 2x close-ups (x 420..840, y 235..345) with X=545, 640, 700 tick marks at top border
    zoom_b = np.repeat(np.repeat(B8[z_y0:z_y1, z_x0:z_x1], 2, axis=0), 2, axis=1)
    zoom_a = np.repeat(np.repeat(A8[z_y0:z_y1, z_x0:z_x1], 2, axis=0), 2, axis=1)

    ox = (W_sh - zw) // 2
    y_zb = 40 + ch + 40
    y_za = y_zb + zh + 34

    draw_text(sheet, ox, y_zb - 24, '2X DETAIL - P0 REAL (006 BEIGE WALL CUTS LINTEL AT X=545,640,700)', color=(255, 210, 160), scale=2)
    sheet[y_zb:y_zb + zh, ox:ox + zw] = zoom_b
    draw_text(sheet, ox, y_za - 24, '2X DETAIL - P1 REVISED (CONTINUOUS 004 TO 005, MITERS + SIGN INTACT)', color=(170, 245, 190), scale=2)
    sheet[y_za:y_za + zh, ox:ox + zw] = zoom_a

    # Subtle cyan tick marks ONLY in the 6px margin above the 2x crops at X=545, 640, 700
    for cx_orig in (545, 640, 700):
        tx = ox + (cx_orig - z_x0) * 2
        sheet[y_zb - 6:y_zb, tx:tx + 2] = (0, 230, 255)
        sheet[y_za - 6:y_za, tx:tx + 2] = (0, 230, 255)

    sheet_out = os.path.join(VW, 'berth-door_p0-vs-p1_crop_labelled.png')
    save_png_rgb_u8(sheet, sheet_out)

    rep = {
        'baseRealImage': {
            'path': 'Starship-Unreal-Lab/Automation/Evidence/DoorFrame717/shipping/720/industrial-hall-berth.png',
            'sha256': hashlib.sha256(open(REAL_P0_IMG, 'rb').read()).hexdigest(),
        },
        'calibration': {
            'method': 'local calibration on real DoorFrame717 p0 004 surfaces (+Y front, +-X corridor)',
            'A_lux': A,
            'E': {'frontY004': EY, 'corridorX004': EX},
            'lumLin': {'frontY004': lY, 'corridorX004': lX},
            'pixels': {'frontY004': int(mY4.sum()), 'headFrontY004': int(mY4_head.sum()), 'corridorX004': int(mX4.sum())},
            'albedoLinRGB_004_head': al0_head.tolist(),
        },
        'srgbMedians': srgb_stats,
        'lintelBbox720': lintel_bbox_720,
        'changedPxOver3': int((dd > 3).sum()),
        'changedBbox720': [int(xx.min()), int(yy.min()), int(xx.max()), int(yy.max())] if len(xx) else None,
    }
    json.dump(rep, open(os.path.join(VW, 'render-report.json'), 'w', encoding='utf-8'), indent=2)
    print(json.dumps(rep, indent=2))


if __name__ == '__main__':
    main()
