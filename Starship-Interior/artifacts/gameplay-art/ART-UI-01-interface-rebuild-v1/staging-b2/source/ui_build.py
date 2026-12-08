# ART-UI-01 batch 1 builder (CPU only). Reads the runtime source and existing screenshots read-only and writes:
#   reports/string-inventory.*, copy/copy-table-b1.*, data/data-mapping-b1.*, data/interface-requests.json, inventory/surfaces.json
#   source/textures-svg + textures/ (7 runtime textures), source/screens/<state>/instrument<i>.svg, source/hud/<state>.svg
#   layout.json, reused-assets.json, previews/ (state boards, HUD composites, 3-resolution layout, seat-distance comparison)
# Usage: python ui_build.py <source dir> <out dir> <游戏 root>
import sys, os, json, csv, math, re
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ui_dl as D, ui_common as U, ui_screens as S, ui_hud as Hd, ui_svg as V, ui_inventory as INV

EVID = 'Starship-Unreal-Lab/Automation/Evidence/ShippingAcceptance/'
SHOTS = {
    'stellar-11-00': EVID + '20261027-142454-49799b52/stellar-11-00.png', 'stellar-11-01': EVID + '20261027-142454-49799b52/stellar-11-01.png',
    'stellar-11-02': EVID + '20261027-142454-49799b52/stellar-11-02.png', 'stellar-11-04': EVID + '20261027-142454-49799b52/stellar-11-04.png',
    'stellar-11-05': EVID + '20261027-142454-49799b52/stellar-11-05.png', 'stellar-11-06': EVID + '20261027-142454-49799b52/stellar-11-06.png',
    'stellar-11-07': EVID + '20261027-142454-49799b52/stellar-11-07.png', 'player-00': EVID + '20261028-162552-65e2dae7/player-00.png',
    'crew-00': EVID + '20261028-162552-65e2dae7/crew-00.png',
}
# Old HUD in each capture, measured on the 1920x1080 image (+8 px margin): status-card bottom, operation-page bottom
# (None = no page), toast present, key-bar kind. Card x 32..392 and page x 1508..1888 come from WayfarerClientHUD.cpp.
OLD_HUD = {'stellar-11-00': (313, 385, False, 'seated'), 'stellar-11-01': (313, 441, True, 'seated'), 'stellar-11-02': (313, 441, True, 'seated'),
           'stellar-11-04': (313, 441, True, 'seated'), 'stellar-11-05': (198, 981, True, 'seated'), 'stellar-11-06': (313, 441, True, 'seated'),
           'stellar-11-07': (198, 981, True, 'seated'), 'player-00': (199, None, False, 'walking'), 'crew-00': (199, 980, False, 'seated')}
CAPTION = 'CPU 合成设计图（非实机验收）'
F1080 = 960 / math.tan(math.radians(38))  # px per radian on a 1920x1080 view with 76° horizontal FOV


def old_hud_mask(img, key):
    """Rectangles of the existing HUD in a 1920x1080 capture (measured, + margin)."""
    card, page, toast, bar = OLD_HUD[key]
    rects = [(24, 24, 400, card + 8)]
    if page:
        rects.append((1500, 24, 1896, page + 8))
    if toast:
        rects.append((620, 936, 1300, 1004))
    rects.append((480, 1000, 1440, 1056) if bar == 'seated' else (740, 1000, 1180, 1056))
    if bar == 'walking':
        rects.append((952, 532, 968, 548))
    m = Image.new('L', img.size, 0)
    d = ImageDraw.Draw(m)
    for r in rects:
        d.rectangle(r, fill=255)
    return m, rects


def background(root, key, cache={}):
    if key not in cache:
        im = Image.open(os.path.join(root, SHOTS[key])).convert('RGB')
        if im.size != (1920, 1080):
            im = im.resize((1920, 1080), Image.LANCZOS)
        m, rects = old_hud_mask(im, key)
        cache[key] = (D.inpaint(im, m), rects)
    return cache[key]


def project(spec, P):
    seat = spec['seat']
    eye = np.array(seat['eyeCm'], float); d = np.array(P, float) - eye
    return (960 + F1080 * d[1] / d[0], 540 - F1080 * d[2] / d[0])


def screen_quad(spec, key):
    sc = spec['screens'][key]
    c = np.array(sc['position']); up = np.array(sc['up']); right = np.array([0, 1.0, 0])
    w, h = sc['widthCm'], sc['heightCm']
    return [project(spec, c - right * w / 2 + up * h / 2), project(spec, c + right * w / 2 + up * h / 2),
            project(spec, c + right * w / 2 - up * h / 2), project(spec, c - right * w / 2 - up * h / 2)]


def homography(src, dst):
    A, b = [], []
    for (x, y), (u, v) in zip(src, dst):
        A.append([x, y, 1, 0, 0, 0, -u * x, -u * y]); b.append(u)
        A.append([0, 0, 0, x, y, 1, -v * x, -v * y]); b.append(v)
    return np.linalg.solve(np.array(A, float), np.array(b, float))


def warp_screen(bg, screen_img, quad):
    W, H = screen_img.size
    coeffs = homography(quad, [(0, 0), (W, 0), (W, H), (0, H)])  # output (view) -> input (screen)
    layer = screen_img.transform(bg.size, Image.PERSPECTIVE, tuple(coeffs), Image.BICUBIC, fillcolor=(0, 0, 0, 0))
    m = Image.new('L', bg.size, 0); ImageDraw.Draw(m).polygon(quad, fill=255)
    a = np.asarray(layer).copy(); a[..., 3] = np.minimum(a[..., 3], np.asarray(m))
    out = bg.convert('RGBA'); out.alpha_composite(Image.fromarray(a, 'RGBA'))
    return out


def visible_fraction(spec, key='instrument0'):
    sc = spec['screens'][key]
    c = np.array(sc['position']); up = np.array(sc['up'])
    top = c + up * sc['heightCm'] / 2
    for i in range(1001):
        v = i / 1000.0
        if project(spec, top - up * sc['heightCm'] * v)[1] > 1080:
            return v
    return 1.0


def caption(img, lines):
    f = D.font('medium', 22); f2 = D.font('regular', 18)
    h = 20 + 30 + 26 * (len(lines) - 1) + 14
    out = Image.new('RGB', (img.size[0], img.size[1] + h), (13, 20, 24))
    out.paste(img.convert('RGB'), (0, 0))
    d = ImageDraw.Draw(out)
    d.text((24, img.size[1] + 16), lines[0], font=f, fill=(232, 239, 236))
    for i, s in enumerate(lines[1:]):
        d.text((24, img.size[1] + 50 + 26 * i), s, font=f2, fill=(169, 188, 186))
    return out


# ---------------------------------------------------------------- textures
def textures(out):
    tex = {}
    def put(name, w, h, layers, brush):
        sv = V.to_svg(name, w, h, layers, comment=brush.get('tint', ''))
        p = os.path.join(out, 'source', 'textures-svg', name + '.svg')
        os.makedirs(os.path.dirname(p), exist_ok=True)
        open(p, 'w', encoding='utf-8', newline='\n').write(sv)
        W2, H2, L2 = V.parse_svg(open(p, encoding='utf-8').read())
        img = V.rasterize(W2, H2, L2)
        if brush.get('tiling'):
            img = V.bleed(img, tile_x=True)
        os.makedirs(os.path.join(out, 'textures'), exist_ok=True)
        Image.fromarray(img, 'RGBA').save(os.path.join(out, 'textures', name + '.png'), optimize=True)
        b = dict(brush); b.update({'file': 'textures/%s.png' % name, 'source': 'source/textures-svg/%s.svg' % name, 'sizePx': [w, h]})
        tex[name] = b
    white = lambda polys, kind='fill', width=0: [dict(id='core', kind=kind, paths=[([p], kind == 'fill') for p in polys], color='#FFFFFF', opacity=1.0, width=width)]
    put('T_UI01_CueDiamond', 64, 64, [dict(id='core', kind='stroke', paths=[([[(32, 8), (56, 32), (32, 56), (8, 32)]], True)], color='#FFFFFF', opacity=1.0, width=6)],
        {'drawAs': 'Image', 'imageSize': [28, 28], 'tint': 'accent.teal', 'use': 'instrument0 guide point inside +-90°'})
    put('T_UI01_CueCaret', 64, 64, white([[(58, 32), (14, 8), (22, 32), (14, 56)]]),
        {'drawAs': 'Image', 'imageSize': [28, 28], 'pivot': [0.5, 0.5], 'pointsTo': '+X; rotate to the bearing', 'tint': 'accent.teal', 'use': 'instrument0 guide point beyond +-90° (box edge)'})
    put('T_UI01_NoseCross', 64, 64, white([[(4, 30), (22, 30), (22, 34), (4, 34)], [(42, 30), (60, 30), (60, 34), (42, 34)], [(30, 4), (34, 4), (34, 22), (30, 22)], [(30, 42), (34, 42), (34, 60), (30, 60)]]),
        {'drawAs': 'Image', 'imageSize': [44, 44], 'tint': 'text.secondary', 'use': 'instrument0 ship nose in the guide box'})
    stripes = []
    for k in range(-4, 5):
        a = k * 16
        stripes.append([(a - 32, 32 + 0.0), (a - 32 + 6, 32), (a + 6, 0), (a, 0)])
    put('T_UI01_HatchTile', 32, 32, [dict(id='hatch', kind='fill', paths=[([p], True) for p in stripes], color='#FFFFFF', opacity=1.0)],
        {'drawAs': 'Image', 'tiling': 'Both', 'imageSize': [16, 16], 'tint': 'state.warn at 55%', 'use': 'paused chips, moving cargo bay, blocked fills'})
    ch = [(14, 2), (62, 2), (62, 50), (50, 62), (2, 62), (2, 14)]
    put('T_UI01_ChipFill', 64, 64, white([ch]), {'drawAs': 'Box', 'margin': 0.25, 'imageSize': [32, 32], 'tint': 'state colour', 'use': 'active / fault chips, primary buttons'})
    inner = [(14.6, 3.5), (60.5, 3.5), (60.5, 49.4), (49.4, 60.5), (3.5, 60.5), (3.5, 14.6)]
    put('T_UI01_ChipFrame', 64, 64, [dict(id='core', kind='stroke', paths=[([inner], True)], color='#FFFFFF', opacity=1.0, width=3)],
        {'drawAs': 'Box', 'margin': 0.25, 'imageSize': [32, 32], 'tint': 'state colour', 'use': 'normal / caution chips, outlines'})
    dash = []
    for x in range(16, 48, 8):
        dash += [[(x, 2), (x + 5, 2), (x + 5, 5), (x, 5)], [(x, 59), (x + 5, 59), (x + 5, 62), (x, 62)], [(2, x), (5, x), (5, x + 5), (2, x + 5)], [(59, x), (62, x), (62, x + 5), (59, x + 5)]]
    dash += [[(2, 2), (12, 2), (12, 5), (5, 5), (5, 12), (2, 12)], [(52, 2), (62, 2), (62, 12), (59, 12), (59, 5), (52, 5)],
             [(2, 52), (5, 52), (5, 59), (12, 59), (12, 62), (2, 62)], [(59, 52), (62, 52), (62, 62), (52, 62), (52, 59), (59, 59)]]
    put('T_UI01_DashFrame', 64, 64, white(dash), {'drawAs': 'Border', 'margin': 0.25, 'imageSize': [32, 32], 'tint': 'text.disabled', 'use': 'disabled buttons, absent cargo bays (edges tile)'})
    return tex


# ---------------------------------------------------------------- outputs
def copy_table(src, out, inv):
    rows = json.load(open(os.path.join(src, 'ui_copy_b1.json'), encoding='utf-8'))['rows']
    texts = inv['rows']
    res = []
    for rid, surf, scene, old, new, fields, note in rows:
        refs = []
        if old:
            for r in texts:
                if r['text'] == old:
                    refs.append('%s:%d' % (r['file'].split('/')[-1], r['line']))
            if not refs:
                for r in texts:
                    if len(r['text']) >= 2 and (old in r['text'] or (len(r['text']) >= 4 and r['text'] in old)):
                        refs.append('%s:%d' % (r['file'].split('/')[-1], r['line']))
            if not refs:  # strings assembled from several literals (key bars): every Chinese token must be a literal
                toks = [t for t in old.split() if re.search(r'[一-鿿]', t)]
                hit = [next(('%s:%d' % (r['file'].split('/')[-1], r['line']) for r in texts if r['text'] == t), None) for t in toks]
                if len(toks) >= 2 and all(hit):
                    refs = sorted(set(hit))
        res.append({'id': rid, 'surface': surf, 'scene': scene, 'old': old, 'new': new, 'fields': fields, 'note': note, 'source': refs[:4],
                    'resolved': bool(refs) or not old})
    os.makedirs(os.path.join(out, 'copy'), exist_ok=True)
    json.dump({'note': 'Batch 1 copy table; source = file:line of the old literal in the current runtime (read only).', 'rows': res},
              open(os.path.join(out, 'copy', 'copy-table-b1.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    with open(os.path.join(out, 'copy', 'copy-table-b1.csv'), 'w', encoding='utf-8-sig', newline='') as fh:
        w = csv.writer(fh); w.writerow(['稳定ID', '界面', '场景', '旧文', '新文', '动态字段', '说明', '旧文来源'])
        for r in res:
            w.writerow([r['id'], r['surface'], r['scene'], r['old'], r['new'], ' '.join(r['fields']), r['note'], ' '.join(r['source'])])
    return {r['id']: r['new'] for r in res}, res


def data_tables(src, out):
    d = json.load(open(os.path.join(src, 'ui_data_b1.json'), encoding='utf-8'))
    os.makedirs(os.path.join(out, 'data'), exist_ok=True)
    with open(os.path.join(out, 'data', 'data-mapping-b1.csv'), 'w', encoding='utf-8-sig', newline='') as fh:
        w = csv.writer(fh); w.writerow(['字段', '界面', '显示名', '现有来源', '状态', '显示条件', '刷新', '异常显示'])
        for r in d['fields']:
            w.writerow(r)
    json.dump(d, open(os.path.join(out, 'data', 'data-mapping-b1.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    json.dump({'note': 'Interfaces Codex needs to add before the new screens can show these values; until then the field stays hidden (never faked).', 'interfaces': d['interfaces']},
              open(os.path.join(out, 'data', 'interface-requests.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    return d


def legibility(spec, dls):
    """Rendered em height (px on a 1920x1080 view) of every text primitive on each screen, from the seat (or the stated distance)."""
    seat = np.array(spec['seat']['eyeCm'], float)
    rep = {}
    for key, sc in spec['screens'].items():
        if key == 'source':
            continue
        c = np.array(sc['position']); up = np.array(sc['up']); right = np.array([0, 1.0, 0]) if key != 'instrument2' else np.cross(np.array(sc['up']), np.array(sc['normal']))
        cm_per_px = sc['heightCm'] / 512.0
        sizes = {}
        for st, dl in dls[key].items():
            for p in dl:
                if p['k'] != 'text' or not p['s'].strip():
                    continue
                if sc.get('viewCm'):
                    dist = sc['viewCm']
                else:
                    pt = c + up * (sc['heightCm'] / 2 - p['y'] * cm_per_px) + right * (p['x'] * cm_per_px - sc['widthCm'] / 2)
                    dist = float(np.linalg.norm(pt - seat))
                px = p['size'] * cm_per_px / dist * F1080
                prim = spec['seat']['legibility1080']['primaryFields']
                role = 'primary' if (p.get('field') or '') in prim else 'secondary' if p['weight'] != 'regular' else 'label'
                k = (round(p['size'], 1), role)
                if k not in sizes or px < sizes[k]['px1080']:
                    sizes[k] = {'size': k[0], 'role': role, 'px1080': round(px, 1), 'distanceCm': round(dist, 1), 'example': p['s'][:12], 'state': st}
        rep[key] = sorted(sizes.values(), key=lambda r: (r['size'], r['role']))
    return rep


def main(src, out, root):
    spec, icons, reused, idx = U.load(src, root)
    C = S.Ctx(spec['tokens'], icons)
    os.makedirs(out, exist_ok=True)
    for sub in ('reports', 'previews', 'inventory'):
        os.makedirs(os.path.join(out, sub), exist_ok=True)
    rt = os.path.join(root, 'Starship-Unreal-Lab/Plugins/WayfarerRuntime/Source/WayfarerRuntime')
    INV.main(rt, os.path.join(out, 'reports', 'string-inventory.json'), os.path.join(out, 'reports', 'string-inventory.csv'))
    inv = json.load(open(os.path.join(out, 'reports', 'string-inventory.json'), encoding='utf-8'))
    ia = json.load(open(os.path.join(src, 'ui_ia.json'), encoding='utf-8'))
    json.dump(ia, open(os.path.join(out, 'inventory', 'surfaces.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    copy, copy_rows = copy_table(src, out, inv)
    data = data_tables(src, out)
    tex = textures(out)
    hrefs = {p: 'reuse://' + k for k, p in icons.items()}
    states = spec['states']
    log = []

    # cockpit screens per state: SVG source + PNG at 1024x512
    dls = {'instrument0': {}, 'instrument1': {}, 'instrument2': {}}
    shots = {}
    for st, s in states.items():
        os.makedirs(os.path.join(out, 'source', 'screens', st), exist_ok=True)
        for i, fn in enumerate((S.instrument0, S.instrument1, S.instrument2)):
            dl = fn(C, s); key = 'instrument%d' % i
            dls[key][st] = dl
            sv = D.to_svg([dict(p, path=hrefs.get(p.get('path'), p.get('path'))) if p['k'] == 'image' else p for p in dl], 1024, 512, '%s %s (%s)' % (spec['screens'][key]['name'], s['title'], st))
            open(os.path.join(out, 'source', 'screens', st, key + '.svg'), 'w', encoding='utf-8', newline='\n').write(sv)
            shots[(st, i)] = D.render(dl, 1024, 512, 1.0)
    # state boards: new screens + current screens (approximation of today's widget for the same state)
    for st, s in states.items():
        B = Image.new('RGB', (1024 + 40 + 560, 60 + 512 + 30 + 268 + 40), (13, 20, 24))
        d = ImageDraw.Draw(B)
        d.text((20, 16), '%s · 驾驶舱屏幕（新）' % s['title'], font=D.font('medium', 24), fill=(232, 239, 236))
        d.text((1084, 16), '现状（按当前代码近似复原）', font=D.font('medium', 24), fill=(169, 188, 186))
        B.paste(shots[(st, 0)].convert('RGB'), (20, 60))
        B.paste(shots[(st, 1)].convert('RGB').resize((512, 256), Image.LANCZOS), (20, 60 + 512 + 30))
        B.paste(shots[(st, 2)].convert('RGB').resize((512, 256), Image.LANCZOS), (20 + 512, 60 + 512 + 30))
        names = ['主仪表 instrument0（117×58.5 cm）', '左仪表 instrument1（60.3×30.6 cm）', '生活区屏 instrument2（64.8×32.4 cm）']
        d.text((20, 60 + 512 + 6), names[1] + '　　　　' + names[2], font=D.font('regular', 16), fill=(169, 188, 186))
        for i in range(3):
            old = D.render(S.old_screen(S.old_lines(s, i)), 1024, 512, 0.5)
            B.paste(old.convert('RGB'), (1084, 60 + i * 276))
            d.text((1084, 60 + i * 276 + 258), names[i], font=D.font('regular', 14), fill=(120, 140, 140))
        img = caption(B, [CAPTION + '　驾驶舱屏幕 · %s' % s['title'],
                          '数值：%s。左侧为新屏幕（1024×512 控件像素，即现有文字平面）；右侧为当前代码在同一状态下的输出，按现有控件规则近似复原。' % ('取自现有截图 ' + s.get('valueSource', '') if s.get('values') == 'capture' else '演示数据（只为说明版式）'),
                          '只显示项目已有数据；缺少接口的字段在接入前隐藏，见 data/interface-requests.json。'])
        fn = 'UI01-screens-%s.png' % st
        img.save(os.path.join(out, 'previews', fn), optimize=True)
        log.append({'sheet': fn, 'state': st, 'kind': 'screens'})
    print('screens done')

    # HUD composites at 1920x1080
    vis = visible_fraction(spec)
    quad = screen_quad(spec, 'instrument0')
    def hud_dl(s, W, H, include_page=True, menu=False):
        hc = Hd.content(s, copy)
        dl = []; boxes = {}
        sdl, sh = Hd.situation(C, 32, 32, hc['sit'], hc['next'])
        dl += sdl; boxes['situation'] = [32, 32, 392, 32 + sh]
        if hc['alert']:
            dl += Hd.alert(C, W / 2, 32, hc['alert']); boxes['alert'] = [W / 2 - 280, 32, W / 2 + 280, 80]
        external = s['view'] == 'pilot_external'
        seated = s['view'] == 'pilot_seated'
        # seated cockpit view: keep the instrument's visible top band clear -> keys bottom-left, toast top centre
        sdl2, r = Hd.strip(C, W / 2, H - 32, s, hc['keys'], external)
        if seated:
            sdl2 = D.shift(sdl2, 32 - r[0], 0); r = [32, r[1], 32 + r[2] - r[0], r[3]]
        dl += sdl2; boxes['strip'] = r
        if hc['toast']:
            if seated:
                ty = 92 if hc['alert'] else 32
                tdl, r = Hd.toast(C, W / 2, ty + 44, hc['toast'])
            else:
                tdl, r = Hd.toast(C, W / 2, H - 88, hc['toast'])
            dl += tdl; boxes['toast'] = r
        if s['view'] == 'walking':
            dl += Hd.crosshair(C, W / 2, H / 2)
            if hc['prompt']:
                pdl, r = Hd.prompt(C, W / 2, H / 2 + 50, hc['prompt']); dl += pdl; boxes['prompt'] = r
        if hc['page'] and include_page:
            pdl, r = Hd.page_route(C, W - 32 - 380, 32, s, copy); dl += pdl; boxes['page'] = r
        if menu:
            dl = [D.rect(0, 0, W, H, fill='#05090B', alpha=0.55)]
            mdl, r = Hd.pause_menu(C, W / 2, H / 2, s, copy, copy['hud.sit.manual_idle'].format(destination=s.get('destination', '')))
            dl += mdl; boxes = {'menu': r}
        return dl, boxes
    hud_boxes = {}
    def compose(st, s, W, H, dpi, bgimg, menu=False):
        dl, boxes = hud_dl(s, W / dpi, H / dpi, menu=menu)
        ov = D.render(dl, W / dpi, H / dpi, dpi)
        out_im = bgimg.convert('RGBA'); out_im.alpha_composite(ov)
        return out_im, boxes, dl
    for st, s in states.items():
        if not s.get('bg'):
            continue
        bg, rects = background(root, s['bg'])
        warped = False
        variants = [('', False)] + ([('-menu', True)] if st == 'resume' else [])
        for suffix, menu in variants:
            img = bg.convert('RGBA')
            if s['view'] == 'pilot_seated':
                si = dict(s, mode=s['menuMode']) if menu and s.get('menuMode') else s  # while the menu is open the instrument shows 暂停
                img = warp_screen(img, D.render(S.instrument0(C, si), 1024, 512, 2.0), quad); warped = True
            comp, boxes, dl = compose(st, s, 1920, 1080, 1.0, img, menu)
            hud_boxes[st + suffix] = boxes
            os.makedirs(os.path.join(out, 'source', 'hud'), exist_ok=True)
            open(os.path.join(out, 'source', 'hud', '%s%s.svg' % (st, suffix)), 'w', encoding='utf-8', newline='\n').write(
                D.to_svg([dict(p, path=hrefs.get(p.get('path'), p.get('path'))) if p['k'] == 'image' else p for p in dl], 1920, 1080, 'HUD %s%s (Slate units, 1920x1080)' % (st, suffix)))
            notes = ['背景只读：%s（1920×1080 实机截图）。截图中原 HUD 所在矩形（状态卡、操作页、按键条、通知）已用周边像素平滑填补，不是实拍内容。' % SHOTS[s['bg']]]
            if warped:
                notes.append('主仪表按驾驶座相机（眼点 725/0/187 cm，水平视野 76°）投影贴回原屏幕位置；正常前视只露出屏幕上部约 %d%%。' % round(vis * 100))
            elif s['view'] == 'walking':
                notes.append('此视角相机位姿未知，背景里驾驶台两块屏幕仍是旧内容，未替换；新屏幕见 UI01-screens-*.png。')
            notes.append('数值：%s；文字由运行时填充，纹理不含文字。' % ('取自现有截图' if s.get('values') == 'capture' else '演示数据'))
            title = s['title'] + ('（开始菜单）' if menu else '')
            fn = 'UI01-hud-%s%s.png' % (st, suffix)
            caption(comp, [CAPTION + '　%s' % title] + notes).save(os.path.join(out, 'previews', fn), optimize=True)
            log.append({'sheet': fn, 'state': st, 'kind': 'hud', 'background': SHOTS[s['bg']], 'inpainted': rects, 'screenWarped': warped})
            print('hud', fn)
    # three resolutions (docked page + external flight)
    for st in ('docked', 'manual'):
        s = states[st]
        bg, rects = background(root, s['bg'])
        for (W, H) in ((1920, 1080), (2560, 1440), (3440, 1440)):
            dpi = H / 1080.0
            if W == 3440:
                base = bg.resize((2560, 1440), Image.LANCZOS)
                A_, B_, w = 853, 1707, 40
                def band(c):
                    b = base.crop((c - w, 0, c + w, 1440)).resize((2 * w + 440, 1440), Image.BICUBIC).filter(ImageFilter.GaussianBlur(5))
                    b = Image.blend(b, Image.new('RGB', b.size, (8, 12, 14)), 0.35); dd = ImageDraw.Draw(b)
                    for k in range(-1440, b.size[0] + 1440, 28):
                        dd.line([(k, 0), (k + 1440, 1440)], fill=(70, 84, 88), width=1)
                    return b
                canvas = Image.new('RGB', (3440, 1440))
                canvas.paste(base.crop((0, 0, A_ - w, 1440)), (0, 0)); canvas.paste(band(A_), (A_ - w, 0))
                canvas.paste(base.crop((A_ + w, 0, B_ - w, 1440)), (A_ + w + 440, 0)); canvas.paste(band(B_), (B_ - w + 440, 0))
                canvas.paste(base.crop((B_ + w, 0, 2560, 1440)), (B_ + w + 880, 0))
                bgr = canvas; bands = [(A_ - w, A_ + w + 440), (B_ - w + 440, B_ + w + 880)]
            else:
                bgr = bg.resize((W, H), Image.LANCZOS) if W != 1920 else bg; bands = []
            comp, boxes, dl = compose(st, s, W, H, dpi, bgr)
            hud_boxes['%s@%dx%d' % (st, W, H)] = boxes
            fn = 'UI01-layout-%s-%dx%d.png' % (st, W, H)
            notes = ['DPI %.3f（UE 默认最短边规则），Slate %g×%g；锚点：情况行左上、操作页右上、警示与底部条居中。' % (dpi, W / dpi, H / dpi),
                     '背景只读：%s，原 HUD 区域已平滑填补%s。' % (SHOTS[s['bg']], '；两条 440 px 斜纹带是为超宽画幅横向延展的合成画面' if bands else '')]
            caption(comp, [CAPTION + '　布局 %dx%d · %s' % (W, H, s['title'])] + notes).save(os.path.join(out, 'previews', fn), optimize=True)
            log.append({'sheet': fn, 'state': st, 'kind': 'layout', 'resolution': [W, H], 'bands': bands})
            print('layout', fn)
    # seat-distance comparison (apparent size on a 1080p view)
    st = 'cold_fault'; s = states[st]
    cmp_items = []
    for i, key in enumerate(('instrument0', 'instrument1', 'instrument2')):
        sc = spec['screens'][key]
        dist = sc.get('viewCm') or float(np.linalg.norm(np.array(sc['position']) - np.array(spec['seat']['eyeCm'])))
        wpx = sc['widthCm'] / dist * F1080
        new = shots[(st, i)].convert('RGB').resize((int(wpx), int(wpx / 2)), Image.LANCZOS)
        old = D.render(S.old_screen(S.old_lines(s, i)), 1024, 512, 1.0).convert('RGB').resize((int(wpx), int(wpx / 2)), Image.LANCZOS)
        cmp_items.append((key, sc, dist, wpx, old, new))
    Wc = int(max(it[3] for it in cmp_items) * 2 + 120); Hc = int(sum(it[3] / 2 + 70 for it in cmp_items) + 60)
    Bc = Image.new('RGB', (Wc, Hc), (24, 30, 32)); d = ImageDraw.Draw(Bc)
    y = 30
    for key, sc, dist, wpx, old, new in cmp_items:
        d.text((40, y), '%s · %s · %.0f×%.0f cm · 视距 %.0f cm%s' % (key, sc['name'], sc['widthCm'], sc['heightCm'], dist, '（站立）' if sc.get('viewCm') else '（驾驶座）'), font=D.font('medium', 18), fill=(232, 239, 236))
        Bc.paste(old, (40, y + 34)); Bc.paste(new, (80 + int(max(it[3] for it in cmp_items)), y + 34))
        y += int(wpx / 2) + 70
    d.text((40, Hc - 26), '左：现状（近似复原）　右：新版。均按 1920×1080 画面中的实际视角大小绘制，未放大。', font=D.font('regular', 16), fill=(169, 188, 186))
    fn = 'UI01-seat-distance-%s.png' % st
    caption(Bc, [CAPTION + '　驾驶座正常视距对照（%s）' % s['title'], '主仪表与左仪表从驾驶座眼点计算视角大小；生活区屏按 150 cm 站立距离。演示数据。']).save(os.path.join(out, 'previews', fn), optimize=True)
    log.append({'sheet': fn, 'state': st, 'kind': 'seat-distance'})
    print('seat comparison done')

    leg = legibility(spec, dls)
    json.dump({'note': 'Em height in px on a 1920x1080 view; thresholds in ui_spec seat.legibility1080.', 'visibleFractionInstrument0': round(vis, 3), 'screens': leg},
              open(os.path.join(out, 'reports', 'legibility.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    # field boxes per instrument (zones for Slate layout)
    zones = {}
    for key, per in dls.items():
        z = {}
        for st, dl in per.items():
            for p in dl:
                f = p.get('field') or p.get('id')
                if not f:
                    continue
                if p['k'] == 'text':
                    w = D.text_w(p['s'], p['weight'], p['size']); x0 = p['x'] - {'l': 0, 'm': w / 2, 'r': w}[p['anchor']]
                    r = [x0, p['y'] - p['size'] * 0.6, x0 + w, p['y'] + p['size'] * 0.6]
                    entry = {'kind': 'text', 'size': round(p['size'], 1), 'weight': p['weight'], 'anchor': p['anchor']}
                else:
                    if 'r' in p:
                        r = p['r']
                    elif 'pts' in p:
                        r = [min(q[0] for q in p['pts']), min(q[1] for q in p['pts']), max(q[0] for q in p['pts']), max(q[1] for q in p['pts'])]
                    else:
                        r = p['p']
                    entry = {'kind': p['k']}
                e = z.setdefault(f, dict(entry, box=[round(v, 1) for v in r], states=[]))
                e['box'] = [round(min(e['box'][0], r[0]), 1), round(min(e['box'][1], r[1]), 1), round(max(e['box'][2], r[2]), 1), round(max(e['box'][3], r[3]), 1)]
                if st not in e['states']:
                    e['states'].append(st)
        zones[key] = z
    layout = {
        'id': spec['id'], 'title': spec['title'], 'candidateOnly': True, 'unrealVerified': False, 'gpuVerified': False, 'installed': False,
        'units': {'hud': 'Slate units, 1920x1080 reference, DPI = shortest side / 1080', 'screens': '1024x512 widget px on the existing text planes'},
        'tokens': spec['tokens'], 'fonts': spec['fonts'], 'statusStyles': spec['statusStyles'],
        'hud': spec['hud'], 'hudBoxes': hud_boxes,
        'screens': {k: dict(v, zones=zones.get(k, {})) for k, v in spec['screens'].items() if k != 'source'},
        'screensSource': spec['screens']['source'], 'seat': spec['seat'], 'instrument0VisibleFraction': round(vis, 3),
        'textures': tex, 'reusedAssets': 'reused-assets.json',
        'states': {k: {'title': v['title'], 'view': v['view'], 'values': v['values']} for k, v in states.items()},
        'copy': 'copy/copy-table-b1.json', 'data': 'data/data-mapping-b1.json', 'interfaces': 'data/interface-requests.json',
    }
    json.dump(layout, open(os.path.join(out, 'layout.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    json.dump({'note': 'Icons this batch uses but does not draw (read only).', 'gp007Index': idx['gp007Index'], 'assets': reused},
              open(os.path.join(out, 'reused-assets.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    json.dump({'note': 'CPU-composited design sheets over existing Shipping screenshots (read only). Not in-game acceptance.', 'sheets': log},
              open(os.path.join(out, 'reports', 'sheets.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    # editable sources next to the generated ones, so the work folder mirrors the package
    import shutil
    for fn in sorted(os.listdir(src)):
        if fn.endswith(('.py', '.json')):
            shutil.copy2(os.path.join(src, fn), os.path.join(out, 'source', fn))
    print('build ok:', len(log), 'sheets,', len(tex), 'textures,', len(copy_rows), 'copy rows')


if __name__ == '__main__':
    main(*sys.argv[1:4])
