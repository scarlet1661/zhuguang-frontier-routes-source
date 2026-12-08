# ART-GP-009-P1 checks (CPU). Exit code 1 if any check fails; writes <kit>/reports/check.json and prints one line per check.
# Usage: python gp009_check.py <kit or package dir> <ART-GP-009 contract json> <游戏 root> [--package]
import sys, os, json, hashlib, itertools, math, re
import numpy as np
from PIL import Image, ImageFont
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gp009_svg as V
import gp009_place as PL

RESULTS = []


def check(name, ok, **detail):
    RESULTS.append({'check': name, 'pass': bool(ok), **detail})
    print('CHECK %s %s' % ('PASS' if ok else 'FAIL', name) + ('' if ok else '  ' + json.dumps(detail, ensure_ascii=False)[:600]))


def sha(p):
    return hashlib.sha256(open(p, 'rb').read()).hexdigest()


def rgb(h):
    h = h.lstrip('#'); return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], float)


def rel_lum(c):
    c = np.asarray(c, float) / 255.0
    c = np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
    return 0.2126 * c[..., 0] + 0.7152 * c[..., 1] + 0.0722 * c[..., 2]


def contrast(a, b):
    la, lb = rel_lum(a), rel_lum(b)
    return (max(la, lb) + 0.05) / (min(la, lb) + 0.05)


def over(fg, a, bg):
    return np.asarray(fg, float) * a + np.asarray(bg, float) * (1 - a)


def mask(img, size=None, th=0.5):
    """Light core of a sprite / icon (opaque and bright), i.e. the part a tint colours; dark outlines are excluded."""
    if size:
        img = img.convert('RGBa').resize(size, Image.LANCZOS).convert('RGBA')
    a = np.asarray(img).astype(float) / 255.0
    return (a[..., 3] > th) & (a[..., :3].mean(2) > 0.5)


def iou(a, b):
    u = (a | b).sum()
    return float((a & b).sum() / u) if u else 1.0


def main(kit, contract_path, root, package=False):
    L = json.load(open(os.path.join(kit, 'layout.json'), encoding='utf-8'))
    R = json.load(open(os.path.join(kit, 'reused-assets.json'), encoding='utf-8'))
    C = json.load(open(contract_path, encoding='utf-8'))
    B = L['brushes']
    tex = {n: Image.open(os.path.join(kit, b['file'])) for n, b in B.items()}

    # 1 sizes and format
    bad = []
    for n, b in B.items():
        im = tex[n]
        if im.format != 'PNG' or im.mode != 'RGBA' or list(im.size) != b['sizePx'] or im.size[0] % 2 or im.size[1] % 2 \
                or b['imageSize'] != [im.size[0] / 2, im.size[1] / 2]:
            bad.append(n)
    check('sizesAndFormat', not bad and len(B) == 12, textures=len(B), bad=bad)

    # 2 transparent edges (tiling fill: top / bottom only, plus a seamless horizontal wrap)
    bad, seams = [], {}
    for n, b in B.items():
        a = np.asarray(tex[n])[..., 3]
        if b.get('tiling') == 'Horizontal':
            if a[:2].max() or a[-2:].max():
                bad.append(n)
            px = np.asarray(tex[n]).astype(float)
            pm = px[..., :3] * px[..., 3:] / 255.0
            steps = [np.abs(pm[:, i + 1] - pm[:, i]).max() for i in range(px.shape[1] - 1)]
            wrap = np.abs(pm[:, 0] - pm[:, -1]).max()
            seams[n] = {'wrapStep': round(float(wrap), 2), 'maxStep': round(float(max(steps)), 2)}
            if wrap > max(steps) * 1.01:
                bad.append(n + ':seam')
        elif a[:2].max() or a[-2:].max() or a[:, :2].max() or a[:, -2:].max():
            bad.append(n)
    check('transparentEdges2px', not bad, bad=bad, tilingSeams=seams)

    # 3 straight alpha with bled RGB: transparent texels next to visible ones stay inside their neighbours' colour range
    worst = 0.0; bad = []
    for n in B:
        px = np.asarray(tex[n]).astype(int)
        a = px[..., 3] > 0
        h, w = a.shape
        for y, x in zip(*np.nonzero(~a)):
            ys, xs = slice(max(0, y - 1), y + 2), slice(max(0, x - 1), x + 2)
            nb = a[ys, xs]
            if not nb.any():
                continue
            vis = px[ys, xs][nb][:, :3]
            lo, hi = vis.min(0), vis.max(0)
            d = np.maximum(lo - px[y, x, :3], 0).max() + np.maximum(px[y, x, :3] - hi, 0).max()
            worst = max(worst, float(d))
        if worst > 2:
            bad.append(n)
    check('straightAlphaBleedNoFringe', not bad, worstOutsideNeighbourRange=worst, bad=bad)

    # 4 textures are exactly the rasterised SVG source; SVG holds straight paths only (no text, image or font)
    bad = []; maxd = 0
    for n, b in B.items():
        sv = open(os.path.join(kit, b['source']), encoding='utf-8').read()
        if re.search(r'<\s*(text|image|font|tspan|use|foreignObject)\b', sv):
            bad.append(n + ':element')
        w, h, layers = V.parse_svg(sv)
        img = V.rasterize(w, h, layers)
        if b.get('tiling'):
            img = V.bleed(img, tile_x=True)
        ref = np.asarray(tex[n]).astype(int)
        d = np.abs(img.astype(int) - ref)
        da = int(d[..., 3].max()); dc = int((d[..., :3] * (ref[..., 3:] > 0)).max())
        maxd = max(maxd, da, dc)
        if da > 1 or dc > 1:
            bad.append(n)
    check('texturesMatchSvgSourceNoText', not bad, maxDiff=maxd, bad=bad)

    # 5 nine-slice: stretch bands are invariant, margins sane, Box min size = 2 x border
    bad = []
    for n, b in B.items():
        if b['drawAs'] != 'Box':
            continue
        px = np.asarray(tex[n]).astype(int); h, w = px.shape[:2]
        m = b['margin']
        x0, x1 = int(round(m['left'] * w)), w - int(round(m['right'] * w))
        y0, y1 = int(round(m['top'] * h)), h - int(round(m['bottom'] * h))
        okm = all(0 < v <= 0.5 for v in m.values())
        inv_x = np.abs(px[:, x0:x1] - px[:, x0:x0 + 1]).max() if x1 > x0 else 0
        inv_y = np.abs(px[y0:y1, :] - px[y0:y0 + 1, :]).max() if y1 > y0 else 0
        if not okm or inv_x > 0 or inv_y > 0 or b['minSize'] != [2 * m['left'] * b['imageSize'][0], 2 * m['top'] * b['imageSize'][1]]:
            bad.append({'brush': n, 'stretchVariationX': int(inv_x), 'stretchVariationY': int(inv_y)})
    check('nineSliceStretchSafe', not bad, bad=bad)

    # 6 minimum sizes and text fit (longest suggested phrase + 8-character name, HarmonyOS Medium / Regular)
    E = L['elements']
    fdir = os.path.join(root, 'Starship-Interior/artifacts/freight-art-v132/staging/fonts/HarmonyOS_Sans_SC')
    F = {k: ImageFont.truetype(os.path.join(fdir, v), 80) for k, v in L['fonts'].items() if k in ('regular', 'medium')}
    tw = lambda s, wt, pt: F[wt].getlength(s) / 80.0 * pt * 4 / 3
    name8 = '截' * 8
    rows = []
    def need(eid, w, h=None):
        el = E[eid]; mx = el['maxSize']
        rows.append({'element': eid, 'need': round(w, 1), 'max': mx[0], 'ok': bool(w <= mx[0] + 1e-6)})
    for st, v in L['states']['threat'].items():
        if 'phrase' in v:
            need('encounter.threat_strip', 70 + tw(v['phrase'], 'medium', 17) + 12 + tw(name8, 'regular', 17) + 20)
    need('encounter.target_tag', 36 + tw(name8, 'medium', 15) + 10 + tw('9999.9 km', 'medium', 13) + 10)
    need('encounter.distance_pill', 32 + tw('9999.9 km', 'medium', 13) + 10)
    lab = max(tw(v['label'], 'medium', 17) for v in L['states']['escape'].values())
    rows.append({'element': 'escape label', 'need': round(lab, 1), 'max': 100, 'ok': lab <= 100})
    mins = []
    for eid, el in E.items():
        for part in el.get('parts', []):
            br = part.get('brush') or part.get('slotBrush')
            if br in B and 'minSize' in B[br]:
                ms = el['minSize'] if part.get('id') == 'plate' else [part.get('slotSize', 0)] * 2 if part.get('slotSize') else el['minSize']
                mins.append({'element': eid, 'brush': br, 'elementMin': ms, 'brushMin': B[br]['minSize'], 'ok': ms[0] >= B[br]['minSize'][0] and ms[1] >= B[br]['minSize'][1]})
    fr = E['encounter.target_frame']['minSize']
    mins.append({'element': 'encounter.target_frame', 'brush': 'T_GP009_TargetFrame_*', 'elementMin': fr, 'brushMin': B['T_GP009_TargetFrame_Clear']['minSize'],
                 'ok': fr[0] >= B['T_GP009_TargetFrame_Clear']['minSize'][0]})
    check('minSizeAndTextFit', all(r['ok'] for r in rows + mins), failing=[r for r in rows + mins if not r['ok']], textFit=rows, minSizes=mins)

    # 7 layout: protected areas vs encounter elements, three resolutions x three views, plus dynamic placement sweep
    probs, samples = [], 0
    meas = L['measured']['panels']
    mapping = {'status_card': 'hud.status_card', 'op_page': 'hud.op_page', 'key_bar': 'hud.key_bar', 'toast': 'hud.toast'}
    for p in meas:
        pid = mapping[p['panel'].split('.')[0]]
        tol = 1080.0 / L['measured']['shots'][p['shot']]['size'][1]
        if not PL.inside(p['rectSlate'], L['protected'][pid]['perResolution']['1920x1080']['slate'], tol):
            probs.append({'measuredOutsideProtected': p['panel'], 'shot': p['shot'], 'rect': p['rectSlate']})
    fixed_ids = ['encounter.threat_strip', 'encounter.component_status', 'encounter.escape_status']
    for r in L['resolutions']:
        rid = r['id']; W, H = r['slate']
        view_rect = [0, 0, W, H]
        F_ = PL.field_rect(L, rid)
        fixed = {e: E[e]['maxRectPerResolution'][rid] for e in fixed_ids}
        for a, b in itertools.combinations(fixed, 2):
            if PL.overlaps(fixed[a], fixed[b]):
                probs.append({'res': rid, 'fixedOverlap': [a, b]})
        for view in ('pilot', 'walking', 'terminal'):
            prot = PL.protected_rects(L, rid, view)
            for e, fr_ in fixed.items():
                if view not in E[e]['views']:
                    continue
                if not PL.inside(fr_, [16, 16, W - 16, H - 16]):
                    probs.append({'res': rid, 'view': view, 'outsideSafe': e})
                for pid, pr in prot.items():
                    if PL.overlaps(fr_, pr):
                        probs.append({'res': rid, 'view': view, 'overlap': [e, pid]})
            if view == 'pilot':
                for pid, pr in prot.items():
                    if PL.overlaps(F_, pr):
                        probs.append({'res': rid, 'fieldOverlap': pid})
                for e, fr_ in fixed.items():
                    if PL.overlaps(F_, fr_):
                        probs.append({'res': rid, 'fieldOverlapFixed': e})
        # sweep targets: on / off screen, behind the camera, tiny to huge, short and long labels
        for gx in np.linspace(-0.5 * W, 1.5 * W, 41):
            for gy in np.linspace(-0.5 * H, 1.5 * H, 25):
                for size in (0, 60, 240, 800):
                    for behind in (False, True):
                        for lw in (60, 400):
                            pl = PL.place_target(L, rid, (gx, gy), size, lw, behind) if not behind else PL.place_arrow(L, rid, (gx, gy), lw, True)
                            samples += 1
                            rects = [pl['frameClipped'], pl['tag']] if pl['mode'] == 'frame' else [pl['arrow'], pl['pill']]
                            for rr in rects:
                                if not PL.inside(rr, F_):
                                    probs.append({'res': rid, 'placementOutsideField': pl['mode'], 'target': [round(gx), round(gy)], 'rect': [round(v, 1) for v in rr]})
                            if pl['mode'] == 'arrow' and PL.overlaps(pl['arrow'], pl['pill']):
                                probs.append({'res': rid, 'arrowPillOverlap': [round(gx), round(gy)]})
                            if pl['mode'] == 'frame' and pl['tagWhere'] != 'inside' and PL.overlaps(pl['tag'], pl['frameClipped']):
                                probs.append({'res': rid, 'tagFrameOverlap': [round(gx), round(gy)]})
    check('layoutNoOverlapThreeResolutions', not probs, problems=probs[:20], problemCount=len(probs), placementSamples=samples,
          measuredPanels=len(meas), resolutions=[r['id'] for r in L['resolutions']])

    # 8 readability: text on plates over white / black, and the core-vs-outline contrast of every frame / arrow tint
    T = {k: (rgb(v[0]), v[1]) for k, v in L['tokens'].items() if isinstance(v, list)}
    panel, pa = T['bg.panel']
    rowsr = []
    for bg in ([255, 255, 255], [0, 0, 0], [128, 128, 128]):
        plate = over(panel, pa, bg)
        for k, minc in (('text.primary', 4.5), ('text.secondary', 4.5), ('accent.teal', 3.0), ('state.warn', 3.0), ('state.error', 3.0), ('state.ok', 3.0)):
            c = contrast(T[k][0], plate)
            rowsr.append({'fg': k, 'on': 'plate over %s' % bg, 'ratio': round(float(c), 2), 'min': minc, 'ok': bool(c >= minc)})
    outline, oa = T['outline']
    tints = sorted({v['tint'] for v in L['states']['threat'].values() if 'tint' in v} | {'text.secondary'})
    for bg in ([255, 255, 255], [0, 0, 0], [128, 128, 128]):
        ring = over(outline, oa, bg)
        for k in tints:
            c = contrast(T[k][0], ring)
            rowsr.append({'fg': k + ' frame core', 'on': 'outline over %s' % bg, 'ratio': round(float(c), 2), 'min': 3.0, 'ok': bool(c >= 3.0)})
    check('readableOnGreyBrightDark', all(r['ok'] for r in rowsr), minRatio=min(r['ratio'] for r in rowsr), rows=rowsr)

    # 9 states differ by shape, not only by colour
    root_assets = {a['key']: a for a in R['assets']}
    def amask(key, size=(48, 48)):
        if key in B:
            return mask(tex[key].convert('RGBA'), size)
        return mask(Image.open(os.path.join(root, root_assets[key]['path'])).convert('RGBA'), size)
    groups = {
        'frame': ['T_GP009_TargetFrame_Clear', 'T_GP009_TargetFrame_Weak', 'T_GP009_TargetFrame_Lost'],
        'arrow': ['T_GP009_OffscreenArrow_Clear', 'T_GP009_OffscreenArrow_Weak', 'T_GP009_OffscreenArrow_Lost'],
        'escapeIcon': ['route', 'progress', 'error', 'ok'],
        'threatIcon': ['tgt_unknown', 'tgt_neutral', 'tgt_hostile', 'tgt_hostile_armed', 'tgt_retreating', 'tgt_disabled'],
    }
    for comp in ('propulsion', 'sensor', 'power', 'cooling', 'weapon'):
        groups['component.' + comp] = ['dmg_%s_%s' % (comp, s) for s in ('normal', 'degraded', 'failed', 'isolated')]
    gres, ok9 = {}, True
    for g, keys in groups.items():
        lim = 0.8 if g in ('frame', 'arrow', 'escapeIcon') else 0.9
        worst = max(iou(amask(a), amask(b)) for a, b in itertools.combinations(keys, 2))
        gres[g] = {'maxIoU': round(worst, 3), 'limit': lim}
        ok9 = ok9 and bool(worst <= lim)
    # stripe patterns compared at the same 12x32 slot (accent bar drawn 4 wide in the middle)
    slot = (12, 32)
    acc = np.zeros((32, 12), bool); acc[:, 4:8] = True
    hat = mask(tex['T_GP009_ThreatHatch'].convert('RGBA'), slot); dsh = mask(tex['T_GP009_LostDash'].convert('RGBA'), slot)
    st = max(iou(acc, hat), iou(acc, dsh), iou(hat, dsh))
    gres['stripe'] = {'maxIoU': round(st, 3), 'limit': 0.8}; ok9 = ok9 and bool(st <= 0.8)
    check('statesDistinctWithoutColour', ok9, groups=gres)

    # 10 reused icons / brushes resolve uniquely and keep their hashes; new sprites do not redraw them
    idx = json.load(open(os.path.join(root, R['gp007Index']['path']), encoding='utf-8'))
    bad, multi = [], []
    if sha(os.path.join(root, R['gp007Index']['path'])) != R['gp007Index']['sha256']:
        bad.append('gp007 index hash')
    layer_dirs = R['gp007Layers']
    keys = [a['key'] for a in R['assets']]
    if len(keys) != len(set(keys)):
        bad.append('duplicate keys')
    for a in R['assets']:
        p = os.path.join(root, a['path'])
        if not os.path.isfile(p) or sha(p) != a['sha256']:
            bad.append(a['key']); continue
        if a['kind'] == 'gp007-icon':
            ent = idx['files'].get(a['indexEntry'])
            if not ent or ent['sha256'] != a['sha256'] or ent['layer'] != a['layer']:
                bad.append(a['key'] + ':index')
            same = [l for l, d in layer_dirs.items() if os.path.isfile(os.path.join(root, 'Starship-Interior/artifacts/gameplay-art', d, a['indexEntry']))]
            if len(same) > 1:
                multi.append({'icon': a['key'], 'layersWithFile': same, 'indexPicks': a['layer']})
    used = set()
    for v in L['states']['threat'].values():
        if v.get('icon', '').startswith('tgt_'):
            used.add(v['icon'])
    for v in L['states']['escape'].values():
        used.add(v['icon'])
    used |= {'dmg_%s_%s' % (c, s) for c in ('propulsion', 'sensor', 'power', 'cooling', 'weapon') for s in ('normal', 'degraded', 'failed', 'isolated')}
    used |= {'accent_bar', 'bar_bg', 'bar_fill'}
    missing = sorted(used - set(keys))
    dup = []
    for n in B:
        m1 = mask(tex[n].convert('RGBA'), (48, 48))
        for a in R['assets']:
            if a['kind'] == 'hud-brush':
                continue
            v = iou(m1, amask(a['key']))
            if v >= 0.5:
                dup.append({'sprite': n, 'reused': a['key'], 'iou': round(v, 3)})
    check('reusedAssetsResolveUniquely', not bad and not missing and not dup, assets=len(R['assets']), bad=bad, missing=missing,
          redrawnSynonyms=dup, multiLayerNamesResolvedByIndex=len(multi))

    # 11 no gameplay numbers / rules / invented features in the layout data
    txt = json.dumps({k: v for k, v in L.items() if k not in ('measured',)}, ensure_ascii=False)
    forbidden = ['射程', '伤害', '血量', '生命值', '倒计时', '计时', '阵营', '锁定', '导弹', 'damage', 'health', 'faction', 'missile', 'lock-on', 'lockon', 'countdown', 'timer', 'ammo', '弹药']
    hits = [w for w in forbidden if w.lower() in txt.lower()]
    phrases = [v['phrase'] for v in L['states']['threat'].values() if 'phrase' in v] + [v['label'] for v in L['states']['escape'].values()] + list(L['copy']['componentNames'].values())
    digits = [p for p in phrases if re.search(r'\d', p)]
    long_ = [p for p in phrases if len(p) > 6]
    check('noGameplayNumbersOrInventedFeatures', not hits and not digits and not long_, forbiddenHits=hits, phrasesWithDigits=digits, longPhrases=long_, phrases=phrases)

    # 12 contract fields
    probs = []
    if sorted(L['dynamicFields']) != sorted(C['constraints']['dynamicFields']):
        probs.append('dynamicFields')
    for f in ('unrealVerified', 'gpuVerified', 'installed'):
        if L.get(f) is not False:
            probs.append(f)
    if [r['px'] for r in L['resolutions']] != C['formats']['resolutions']:
        probs.append('resolutions')
    for eid in ('encounter.target_frame', 'encounter.offscreen_arrow', 'encounter.threat_strip', 'encounter.escape_status', 'encounter.component_status'):
        el = E[eid]
        for k in ('anchor', 'minSize', 'layer', 'clip', 'shownWhen'):
            if k not in el:
                probs.append('%s.%s' % (eid, k))
    for pid, p in L['protected'].items():
        for rid in ('1920x1080', '2560x1440', '3440x1440'):
            if set(p['perResolution'][rid]) != {'slate', 'px', 'norm'}:
                probs.append(pid)
    if package:
        for rf in C['requiredFiles']:
            if rf in ('FILELIST.txt', 'SHA256SUMS.txt'):     # written after this check; package_gp009.py verifies them
                continue
            if not os.path.exists(os.path.join(kit, rf.rstrip('/'))):
                probs.append('missing ' + rf)
        man = json.load(open(os.path.join(kit, 'manifest.json'), encoding='utf-8'))
        for f in ('unrealVerified', 'gpuVerified', 'installed'):
            if man.get(f) is not False:
                probs.append('manifest.' + f)
    check('contractFields', not probs, problems=probs)

    # 13 no screen flash: no element may cover a large part of the screen
    big = []
    for r in L['resolutions']:
        W, H = r['slate']
        mx = max([L['placement']['frameMax'] ** 2] + [PL.area(E[e]['maxRectPerResolution'][r['id']]) for e in fixed_ids]) / (W * H)
        if mx > 0.08:
            big.append({'res': r['id'], 'maxAreaFraction': round(mx, 4)})
    trans = json.dumps(L['states']['transitions'], ensure_ascii=False)
    check('noScreenFlash', not big and 'never flash' in trans and 'no full-screen' in trans, tooLarge=big)

    # 14 design sheets present and labelled
    sh = json.load(open(os.path.join(kit, 'reports', 'sheets.json'), encoding='utf-8'))
    names = [s['sheet'] for s in sh['sheets']]
    need_s = ['GP009-sample-%s.png' % s for s in ('1-onscreen', '2-offscreen', '3-threat', '4-escaping', '5-escaped', '6-lost', '7-oppage', '8-walking')] + \
             ['GP009-layout-%s.png' % r for r in ('1920x1080', '2560x1440', '3440x1440')] + ['GP009-readability.png', 'GP009-sprites.png']
    miss = [n for n in need_s if n not in names or not os.path.isfile(os.path.join(kit, 'previews', n))]
    sizes = {}
    for n in names:
        if n.startswith('GP009-layout-') and os.path.isfile(os.path.join(kit, 'previews', n)):
            w, h = Image.open(os.path.join(kit, 'previews', n)).size
            rid = n[len('GP009-layout-'):-4]
            if w != int(rid.split('x')[0]) or h <= int(rid.split('x')[1]):
                miss.append(n + ':size')
            sizes[n] = [w, h]
    check('designSheetsPresent', not miss, missing=miss, sheets=len(names), layoutSheetSizes=sizes)

    os.makedirs(os.path.join(kit, 'reports'), exist_ok=True)
    allok = all(r['pass'] for r in RESULTS)
    json.dump({'pass': allok, 'passed': sum(r['pass'] for r in RESULTS), 'total': len(RESULTS), 'mode': 'package' if package else 'work',
               'checks': RESULTS}, open(os.path.join(kit, 'reports', 'check.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('%d/%d checks passed' % (sum(r['pass'] for r in RESULTS), len(RESULTS)))
    return 0 if allok else 1


if __name__ == '__main__':
    sys.exit(main(sys.argv[1], sys.argv[2], sys.argv[3], '--package' in sys.argv[4:]))
