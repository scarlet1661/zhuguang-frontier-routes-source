# ART-UI-01 batch 1 checks (CPU). Exit 1 if any check fails; writes <kit>/reports/check.json.
# Usage: python ui_check.py <kit or package dir> <游戏 root> [--package]
import sys, os, json, re, hashlib, itertools
import numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ui_svg as V, ui_dl as D, ui_common as U, ui_screens as S, ui_hud as Hd

RES = []


def check(name, ok, **kw):
    RES.append(dict(check=name, ok=bool(ok), **kw))
    print('CHECK %s %s' % ('PASS' if ok else 'FAIL', name) + ('' if ok else '  ' + json.dumps(kw, ensure_ascii=False)[:700]))


def sha(p):
    return hashlib.sha256(open(p, 'rb').read()).hexdigest()


def inter(a, b):
    return min(a[2], b[2]) - max(a[0], b[0]) > 0.5 and min(a[3], b[3]) - max(a[1], b[1]) > 0.5


DEV_TERMS = ['接口', '验收', '抽签', 'Unreal', 'Unity', '审计', '原子', 'Mk.', 'schema', '实例', '测试', '字段', '存档文件', 'TODO', 'debug']
FAKE = ['kPa', '供氧', '48 V', '储能', '燃料', '雷达', '水循环']
# visible characters, a {field} counts as 4
LIMITS = {'hud.situation': 14, 'hud.next': 14, 'hud.alert': 18, 'hud.toast': 16, 'hud.prompt': 12, 'hud.keys': 40, 'page.route': 24,
          'flight.approach': 20, 'flight.guide': 10, 'flight.status': 12, 'glossary.station': 6, 'screen.cockpit': 18, 'modal.pause': 40, 'hud.detail': 90}


def visible_len(t):
    return len(re.sub(r'\{[^}]*\}', '####', t))


def main(kit, root, package=False):
    src = os.path.join(kit, 'source')
    L = json.load(open(os.path.join(kit, 'layout.json'), encoding='utf-8'))
    spec = json.load(open(os.path.join(src, 'ui_spec.json'), encoding='utf-8'))
    U.load(src, root)  # fonts for text measurement

    # 1 inventory covers every surface
    inv = json.load(open(os.path.join(kit, 'reports', 'string-inventory.json'), encoding='utf-8'))
    ia = json.load(open(os.path.join(kit, 'inventory', 'surfaces.json'), encoding='utf-8'))
    other = [r for r in inv['rows'] if r['surface'] == 'other']
    check('inventoryComplete', inv['literals'] > 800 and not other and len(ia['surfaces']) >= 30,
          literals=inv['literals'], unique=inv['unique'], unclassified=len(other), surfaces=len(ia['surfaces']), batch1Literals=inv['batch1'])

    # 2 copy table: unique ids, old text traced to source, new text short, no internal terms, fields declared
    ct = json.load(open(os.path.join(kit, 'copy', 'copy-table-b1.json'), encoding='utf-8'))['rows']
    ids = [r['id'] for r in ct]
    bad = {'duplicate': [i for i in set(ids) if ids.count(i) > 1], 'unresolved': [], 'devTerm': [], 'tooLong': [], 'fields': []}
    for r in ct:
        if not r['resolved']:
            bad['unresolved'].append(r['id'])
        if any(t in r['new'] for t in DEV_TERMS):
            bad['devTerm'].append(r['id'])
        lim = LIMITS.get(r['surface'])
        if lim and r['surface'] != 'hud.detail' and r['surface'] != 'page.route' and visible_len(r['new'].split('\n')[0]) > lim:
            bad['tooLong'].append([r['id'], visible_len(r['new'])])
        if r['surface'] == 'page.route' and '\n' not in r['new'] and visible_len(r['new']) > lim:
            bad['tooLong'].append([r['id'], visible_len(r['new'])])
        used = set(re.findall(r'\{(\w+)\}', r['new']))
        if used != set(r['fields']):
            bad['fields'].append(r['id'])
    check('copyTable', not any(bad.values()), rows=len(ct), problems=bad,
          removed=sum(1 for r in ct if not r['new']), unchanged=sum(1 for r in ct if r['new'] == r['old']))

    # 3 data mapping: every live field on the new screens / HUD has a source row; missing ones have an interface
    dm = json.load(open(os.path.join(kit, 'data', 'data-mapping-b1.json'), encoding='utf-8'))
    rows = {f[0]: f for f in dm['fields']}
    iface_for = set(x for i in dm['interfaces'] for x in i['for'])
    used = set()
    for st in spec['states']:
        for i in range(3):
            sv = open(os.path.join(kit, 'source', 'screens', st, 'instrument%d.svg' % i), encoding='utf-8').read()
            used |= set(re.findall(r'data-field="([^"]+)"', sv))
    for fn in os.listdir(os.path.join(kit, 'source', 'hud')):
        used |= set(re.findall(r'data-field="([^"]+)"', open(os.path.join(kit, 'source', 'hud', fn), encoding='utf-8').read()))

    def owner(f):
        cand = [k for k in rows if f == k or f.startswith(k + '.') or (k.endswith('bay') and f.startswith(k))]
        if not cand:
            base = re.sub(r'\d+$', '', f)
            cand = [k for k in rows if base == k or base.startswith(k)]
        return max(cand, key=len) if cand else None
    unmapped = sorted(f for f in used if not owner(f))
    fake = sorted(f for f in used if owner(f) and rows[owner(f)][4] == 'not-simulated')
    noif = sorted(owner(f) for f in used if owner(f) and rows[owner(f)][4] == 'missing' and owner(f) not in iface_for)
    check('dataMapping', not unmapped and not fake and not noif, liveFields=len(used), unmapped=unmapped, notSimulatedShown=fake, missingWithoutInterface=noif,
          statuses={k: sum(1 for f in dm['fields'] if f[4] == k) for k in ('exists', 'exists-text', 'missing', 'not-simulated')}, interfaces=len(dm['interfaces']))

    # 4 no invented readings anywhere on the new screens / HUD sources
    hits = []
    for dp, _, fs in os.walk(os.path.join(kit, 'source')):
        for fn in fs:
            if fn.endswith('.svg') and ('screens' in dp or 'hud' in dp):
                t = open(os.path.join(dp, fn), encoding='utf-8').read()
                hits += ['%s:%s' % (fn, w) for w in FAKE if w in t]
    check('noInventedReadings', not hits, hits=hits)

    # 5 legibility from the seat
    lg = json.load(open(os.path.join(kit, 'reports', 'legibility.json'), encoding='utf-8'))
    th = spec['seat']['legibility1080']
    fails = []
    for scr, items in lg['screens'].items():
        for r in items:
            need = th['minimumPx'] if r['role'] == 'label' else th['secondaryPx'] if r['role'] == 'secondary' else th['primaryPx']
            if r['px1080'] < need:
                fails.append([scr, r['size'], r['role'], r['px1080'], need])
    mins = {k: min(r['px1080'] for r in v) for k, v in lg['screens'].items()}
    check('legibilityFromSeat', not fails, failures=fails, minimumPx=mins, thresholds={k: th[k] for k in ('primaryPx', 'secondaryPx', 'minimumPx')})

    # 6 forward view: what the pilot needs most sits in the visible top band of the main instrument
    vis = L['instrument0VisibleFraction'] * 512
    z = L['screens']['instrument0']['zones']
    need = ['pfd.speed', 'pfd.quantum_eta', 'nd.destination', 'nd.distance']
    out = [k for k in need if k in z and z[k]['box'][3] > vis]
    chip_ok = True
    check('forwardVisibleBand', not out and all(k in z for k in need), visibleFraction=L['instrument0VisibleFraction'], visiblePx=round(vis, 1),
          outside=out, boxes={k: z[k]['box'] for k in need if k in z})

    # 7 screen text stays inside its pane / screen
    spill = []
    for st in spec['states']:
        for i in range(3):
            sv = open(os.path.join(kit, 'source', 'screens', st, 'instrument%d.svg' % i), encoding='utf-8').read()
            for m in re.finditer(r'<text[^>]* x="([\d.\-]+)" y="([\d.\-]+)" font-family="[^"]+" font-weight="(\d+)" font-size="([\d.]+)"[^>]*text-anchor="(\w+)"[^>]*>([^<]*)</text>', sv):
                x, y, wt, sz, anc, s = float(m.group(1)), float(m.group(2)), int(m.group(3)), float(m.group(4)), m.group(5), m.group(6)
                w = D.text_w(s.replace('&amp;', '&'), {400: 'regular', 500: 'medium', 700: 'bold'}[wt], sz)
                x0 = x - {'start': 0, 'middle': w / 2, 'end': w}[anc]; x1 = x0 + w
                if x0 < 8 or x1 > 1016 or y - sz * 0.5 < 0 or y + sz * 0.5 > 512:
                    spill.append([st, i, s, round(x0), round(x1)])
                elif i == 0 and x0 < 516 and x1 > 508:
                    spill.append([st, i, s, round(x0), round(x1), 'crosses PFD / ND divider'])
    check('screenTextInsidePanes', not spill, spills=spill[:12])

    # 8 HUD: elements inside the safe area, no overlaps, seated view keeps the instrument's visible band clear
    hb = L['hudBoxes']
    probs = []
    quad = [(424, 802), (1496, 802)]
    for key, boxes in hb.items():
        W, H = (1920, 1080)
        m = re.search(r'@(\d+)x(\d+)', key)
        if m:
            W, H = int(m.group(1)) / (int(m.group(2)) / 1080.0), 1080
        for n, b in boxes.items():
            if n == 'menu':
                continue
            if b[0] < 16 or b[1] < 16 or b[2] > W - 16 or b[3] > H - 16:
                probs.append([key, n, 'outside safe area', [round(v) for v in b]])
        for (a, ba), (c, bc) in itertools.combinations([(n, b) for n, b in boxes.items() if n != 'menu'], 2):
            if inter(ba, bc):
                probs.append([key, a, c, 'overlap'])
        st = key.split('@')[0].replace('-menu', '')
        if spec['states'].get(st, {}).get('view') == 'pilot_seated' and not m:
            for n, b in boxes.items():
                if n != 'menu' and inter(b, [quad[0][0], quad[0][1], quad[1][0], 1080]):
                    probs.append([key, n, 'covers the main instrument in the seated view'])
    check('hudLayoutThreeResolutions', not probs, problems=probs[:12], layouts=len(hb),
          resolutions=sorted({k.split('@')[1] for k in hb if '@' in k}))

    # 9 scenes covered by this batch (repair is batch 2)
    scenes = {'停靠': 'docked', '装卸': 'loading', '手动驾驶': 'manual', '导航接管': 'quantum', '进近': 'approach', '冷链故障': 'cold_fault', '保存失败': 'save_failed', '重进': 'resume'}
    sheets = json.load(open(os.path.join(kit, 'reports', 'sheets.json'), encoding='utf-8'))['sheets']
    names = {s['sheet'] for s in sheets}
    miss = [k for k, st in scenes.items() if st not in spec['states'] or 'UI01-hud-%s.png' % st not in names or 'UI01-screens-%s.png' % st not in names]
    lays = [n for n in names if n.startswith('UI01-layout-')]
    check('scenesCovered', not miss and len(lays) == 6 and 'UI01-hud-resume-menu.png' in names and any(n.startswith('UI01-seat-distance') for n in names),
          covered=list(scenes), missing=miss, layoutSheets=len(lays), pendingBatch2=['维修', '舱内设备屏', '经营页（委托、贸易、升级、船员、账本）'])

    # 10 states differ by shape, not only colour (chips rendered and compared in greyscale)
    spec_t = spec['tokens']
    C = S.Ctx(spec_t, {k: os.path.join(root, a['path']) for a in json.load(open(os.path.join(kit, 'reused-assets.json'), encoding='utf-8'))['assets'] for k in [a['key']]})
    masks = {}
    for sty in ('normal', 'active', 'caution', 'fault', 'paused', 'disabled'):
        dl, w = S.chip(C, 4, 4, 60, '状态', sty, 40, icon=S.STATE_ICON.get(sty) if sty in ('caution', 'fault') else None)
        im = D.render(dl, 220, 68, 1.0, bg=(8, 20, 26, 255)).convert('L')
        masks[sty] = np.asarray(im).astype(float)
    worst = 1.0
    pairs = {}
    for a, b in itertools.combinations(masks, 2):
        A, B = masks[a] > 60, masks[b] > 60
        iou = (A & B).sum() / max(1, (A | B).sum())
        pairs['%s/%s' % (a, b)] = round(float(iou), 3)
        worst = min(worst, 1 - iou)
    check('statesDistinctWithoutColour', max(pairs.values()) < 0.85, maxIoU=max(pairs.values()), pairs=pairs)

    # 11 runtime textures: transparent edges (tiles seamless), PNG == SVG, sizes even
    tb = []
    for n, b in L['textures'].items():
        img = Image.open(os.path.join(kit, b['file'])); a = np.asarray(img)
        if img.mode != 'RGBA' or list(img.size) != b['sizePx']:
            tb.append([n, 'format'])
        if b.get('tiling'):
            pm = a[..., :3].astype(float) * a[..., 3:] / 255
            for ax in (0, 1):
                steps = np.abs(np.diff(pm, axis=ax)).max(); wrap = np.abs(np.take(pm, 0, axis=ax) - np.take(pm, -1, axis=ax)).max()
                if wrap > steps * 1.01:
                    tb.append([n, 'seam axis %d' % ax])
        elif a[:2, :, 3].max() or a[-2:, :, 3].max() or a[:, :2, 3].max() or a[:, -2:, 3].max():
            tb.append([n, 'edge not transparent'])
        sv = open(os.path.join(kit, b['source']), encoding='utf-8').read()
        if re.search(r'<\s*(text|image|font)\b', sv):
            tb.append([n, 'svg has text / image'])
        w, h, layers = V.parse_svg(sv)
        r = V.rasterize(w, h, layers)
        if b.get('tiling'):
            r = V.bleed(r, tile_x=True)
        d = np.abs(r.astype(int) - a.astype(int))
        if d[..., 3].max() > 1 or (d[..., :3] * (a[..., 3:] > 0)).max() > 1:
            tb.append([n, 'png differs from svg'])
    check('runtimeTextures', not tb and len(L['textures']) == 7, textures=len(L['textures']), problems=tb)

    # 12 reused icons keep their hashes
    ra = json.load(open(os.path.join(kit, 'reused-assets.json'), encoding='utf-8'))
    badh = [a['key'] for a in ra['assets'] if sha(os.path.join(root, a['path'])) != a['sha256']]
    check('reusedIconsUnchanged', not badh and sha(os.path.join(root, ra['gp007Index']['path'])) == ra['gp007Index']['sha256'], assets=len(ra['assets']), bad=badh)

    # 13 flags and required package files
    pr = []
    for f in ('unrealVerified', 'gpuVerified', 'installed'):
        if L.get(f) is not False:
            pr.append(f)
    if package:
        for f in ('README.md', 'manifest.json', 'layout.json', 'reused-assets.json', 'copy', 'data', 'inventory', 'source', 'textures', 'previews', 'reports'):
            if not os.path.exists(os.path.join(kit, f)):
                pr.append('missing ' + f)
        man = json.load(open(os.path.join(kit, 'manifest.json'), encoding='utf-8'))
        for f in ('unrealVerified', 'gpuVerified', 'installed'):
            if man.get(f) is not False:
                pr.append('manifest.' + f)
    check('flagsAndFiles', not pr, problems=pr)

    allok = all(r['ok'] for r in RES)
    json.dump({'pass': allok, 'passed': sum(r['ok'] for r in RES), 'total': len(RES), 'mode': 'package' if package else 'work', 'checks': RES},
              open(os.path.join(kit, 'reports', 'check.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('%d/%d checks passed' % (sum(r['ok'] for r in RES), len(RES)))
    return 0 if allok else 1


if __name__ == '__main__':
    sys.exit(main(sys.argv[1], sys.argv[2], '--package' in sys.argv[3:]))
