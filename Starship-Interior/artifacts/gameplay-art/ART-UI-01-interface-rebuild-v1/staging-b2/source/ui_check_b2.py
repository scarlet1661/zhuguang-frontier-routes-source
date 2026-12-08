# ART-UI-01 batch 2 checks (CPU). Exit 1 if any check fails.
# Writes the report only where it is safe: --report <file>, or <kit>/reports/check-b2.json when the kit is not a frozen package
# (no SHA256SUMS.txt) or when --package is given by the packager. A frozen package is never modified.
# Usage: python ui_check_b2.py <kit or package dir> <游戏 root> [--package] [--report <file>]
import sys, os, json, re, hashlib, itertools
sys.dont_write_bytecode = True                    # no __pycache__ inside a frozen package
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ui_dl as D, ui_common as U

RES = []


def check(name, ok, **kw):
    RES.append(dict(check=name, ok=bool(ok), **kw))
    print('CHECK %s %s' % ('PASS' if ok else 'FAIL', name) + ('' if ok else '  ' + json.dumps(kw, ensure_ascii=False)[:700]))


def sha(p):
    return hashlib.sha256(open(p, 'rb').read()).hexdigest()


DEV_TERMS = ['接口', '验收', '抽签', 'Unreal', 'Unity', '审计', '原子', '包围盒', '测试', '后台验证', 'schema', 'v%d']
FAKE = ['kPa', '供氧', '48 V', '储能', '水循环', '燃料', '雷达']
# visible characters per line, a {field} counts as 4; structured rows (several fields) get the longer page limits
LIMITS = {'page.orders': 34, 'page.market': 44, 'page.upgrades': 38, 'page.crew': 28, 'page.ledger': 40, 'screen.device': 28, 'glossary.action': 8,
          'hud.toast': 16, 'sign.cargo_runtime': 18, 'sign.hangar': 12, 'sign.surface': 24, 'sign.cargo_label': 6, 'modal.map': 20, 'modal.journal': 10,
          'modal.report': 26, 'modal.startup_error': 20}


def vlen(t):
    return max(len(re.sub(r'\{[^}]*\}', '####', ln)) for ln in t.split('\n'))


def main(kit, root, package=False, report=None):
    src = os.path.join(kit, 'source')
    U.load(src, root)
    L = json.load(open(os.path.join(kit, 'layout-b2.json'), encoding='utf-8'))
    s2 = json.load(open(os.path.join(src, 'ui_spec_b2.json'), encoding='utf-8'))

    # 1 inventory: every literal classified (Codex's MAIN225 files listed separately)
    inv = json.load(open(os.path.join(kit, 'reports', 'string-inventory.json'), encoding='utf-8'))
    other = [r['file'] for r in inv['rows'] if r['surface'] == 'other']
    check('inventoryComplete', not other, literals=inv['literals'], unique=inv['unique'], unclassified=len(other),
          main225=sum(1 for r in inv['rows'] if r['surface'] == 'impl.main225'))

    # 2 copy table b2
    ct = json.load(open(os.path.join(kit, 'copy', 'copy-table-b2.json'), encoding='utf-8'))['rows']
    ids = [r['id'] for r in ct]
    b1 = {r[0] for r in json.load(open(os.path.join(src, 'ui_copy_b1.json'), encoding='utf-8'))['rows']}
    bad = {'duplicate': sorted({i for i in ids if ids.count(i) > 1}), 'clashWithB1': sorted(set(ids) & b1), 'unresolved': [], 'devTerm': [], 'tooLong': [], 'fields': []}
    for r in ct:
        if not r['resolved']:
            bad['unresolved'].append(r['id'])
        if any(t in r['new'] for t in DEV_TERMS):
            bad['devTerm'].append(r['id'])
        lim = LIMITS.get(r['surface'])
        if lim and r['new'] and vlen(r['new']) > lim and r['surface'] != 'page.ledger':
            bad['tooLong'].append([r['id'], vlen(r['new'])])
        if set(re.findall(r'\{(\w+)\}', r['new'])) != set(r['fields']):
            bad['fields'].append(r['id'])
    # renamed buttons: no player-visible string may still point at the old label (请重新预览 once survived 预览买入 → 买入)
    stale = ['预览', '我来处理', '停靠解约', '委派冷链维修', '撤销材料授权']
    norm = lambda t: re.sub(r'[\s。，：:/]', '', t)
    olds = [norm(r['old']) for r in ct if r['old']] + [norm(r[3]) for r in json.load(open(os.path.join(src, 'ui_copy_b1.json'), encoding='utf-8'))['rows'] if r[3]]
    bad['staleLabel'] = sorted({r['text'] for r in inv['rows'] if not r['surface'].startswith('impl.') and any(t in r['text'] for t in stale)
                                and not any(norm(r['text']) in o for o in olds)})
    bad['staleLabel'] += [r['id'] for r in ct if any(t in r['new'] for t in stale)]
    check('copyTable', not any(bad.values()), rows=len(ct), removed=sum(1 for r in ct if not r['new']), unchanged=sum(1 for r in ct if r['new'] == r['old']),
          added=sum(1 for r in ct if not r['old']), problems=bad)

    # 3 signs: Chinese name or number only; English kept only for codes and exterior livery; no key hints
    sg = json.load(open(os.path.join(kit, 'copy', 'sign-copy-b2.json'), encoding='utf-8'))['rows']
    allow = {'KESTREL', 'FREIGHT', 'POWER', 'THERMAL', 'PWR', 'DC', 'K01', 'C', 'K'}
    sbad = []
    for r in sg:
        n = r['new']
        if n.startswith('（'):
            continue
        words = re.findall(r'[A-Za-z]{2,}', n)
        if [w for w in words if w.upper() not in allow]:
            sbad.append([r['part'], n])
        if re.search(r'(^|\s)[EV]\s|\[\s*E\s*\]', n):
            sbad.append([r['part'], n, 'key hint'])
        # dropping English must not lose numbers or reflow Chinese lines (货位 0 / 24 U once became 货位 0 24 U)
        if re.findall(r'\d+', n) != re.findall(r'\d+', r['v132']):
            sbad.append([r['part'], n, 'numbers changed'])
        sbad += [[r['part'], n, 'line changed: ' + ln] for ln in r['v132'].split('\n') if not re.search(r'[A-Za-z]{2,}', ln) and ln not in n]
    extra = [r for r in ct if r['surface'].startswith('sign.')]
    for r in extra:
        t = re.sub(r'\{\w+\}', '', r['new'])
        if re.search(r'[A-Za-z]{3,}', t) or re.search(r'(^|\n)[EV] ', t):
            sbad.append([r['id'], r['new']])
    check('signsRule', not sbad, staticSigns=len(sg), changed=sum(1 for r in sg if r['new'] != r['v132']), problems=sbad[:10])

    # 4 data mapping: every live field on pages / devices / modals has a source row; missing ones have an interface; nothing unsimulated
    dm = json.load(open(os.path.join(kit, 'data', 'data-mapping-b2.json'), encoding='utf-8'))
    rows = {f[0]: f for f in dm['fields']}
    iface = set(x for i in dm['interfaces'] for x in i['for'])
    used = set()
    for dp, _, fs in os.walk(os.path.join(src)):
        for fn in fs:
            if fn.endswith('.svg') and any(k in dp for k in ('pages', 'devices', 'modals')):
                used |= set(re.findall(r'data-field="([^"]+)"', open(os.path.join(dp, fn), encoding='utf-8').read()))

    def owner(f):
        c = [k for k in rows if f == k or f.startswith(k + '.')]
        return max(c, key=len) if c else None
    unm = sorted(f for f in used if not owner(f))
    ns = sorted(f for f in used if owner(f) and rows[owner(f)][4] == 'not-simulated')
    noif = sorted({owner(f) for f in used if owner(f) and rows[owner(f)][4] == 'missing' and owner(f) not in iface})
    check('dataMapping', not unm and not ns and not noif, liveFields=len(used), unmapped=unm, notSimulatedShown=ns, missingWithoutInterface=noif,
          interfaces=[i['id'] for i in dm['interfaces']])

    # 5 no invented readings on device screens
    hits = []
    for dp, _, fs in os.walk(os.path.join(src, 'devices')):
        for fn in fs:
            t = open(os.path.join(dp, fn), encoding='utf-8').read()
            hits += ['%s/%s:%s' % (os.path.basename(dp), fn, w) for w in FAKE if w in t]
    check('noInventedReadings', not hits, hits=hits)

    # 6 legibility of terminals at the terminal viewing distance
    lg = json.load(open(os.path.join(kit, 'reports', 'legibility-b2.json'), encoding='utf-8'))
    th = lg['thresholds']
    fails = [r for r in lg['rows'] if r['px1080'] < {'label': th['minimumPx'], 'secondary': th['secondaryPx'], 'primary': th['primaryPx']}[r['role']]]
    check('terminalLegibility', not fails, minimumPx=min(r['px1080'] for r in lg['rows']), viewCm=s2['terminal']['viewCm'], failures=fails[:8])

    # 7 text stays inside device screens and inside the 380-wide page column
    spill = []
    pat = re.compile(r'<text[^>]* x="([\d.\-]+)" y="([\d.\-]+)" font-family="[^"]+" font-weight="(\d+)" font-size="([\d.]+)"[^>]*text-anchor="(\w+)"[^>]*>([^<]*)</text>')
    for dp, _, fs in os.walk(src):
        for fn in fs:
            if not fn.endswith('.svg'):
                continue
            kind = 'devices' if 'devices' in dp else 'pages' if 'pages' in dp else None
            if not kind:
                continue
            for m in pat.finditer(open(os.path.join(dp, fn), encoding='utf-8').read()):
                x, y, wt, sz, anc, s = float(m.group(1)), float(m.group(2)), int(m.group(3)), float(m.group(4)), m.group(5), m.group(6).replace('&amp;', '&')
                w = D.text_w(s, {400: 'regular', 500: 'medium', 700: 'bold'}[wt], sz)
                x0 = x - {'start': 0, 'middle': w / 2, 'end': w}[anc]
                if kind == 'devices' and (x0 < 8 or x0 + w > 1016 or y + sz * 0.5 > 512):
                    spill.append([os.path.basename(dp), fn, s, round(x0), round(x0 + w), round(y)])
                if kind == 'pages' and (x0 < 1508 + 6 or x0 + w > 1888 - 6):
                    spill.append([fn, s, round(x0), round(x0 + w)])
    # no text may sit under a filled shape drawn after it (the upgrade price once ran under 确认安装)
    hidden = []
    el = re.compile(r'<(text|path)\b([^>]*?)/?>(?:([^<]*)</text>)?')
    for dp, _, fs in os.walk(src):
        for fn in fs:
            if not fn.endswith('.svg') or not any(k in dp for k in ('pages', 'devices', 'modals')):
                continue
            texts = []
            for m in el.finditer(open(os.path.join(dp, fn), encoding='utf-8').read()):
                a = dict(re.findall(r'([\w-]+)="([^"]*)"', m.group(2)))
                if m.group(1) == 'text':
                    sz = float(a['font-size']); s = (m.group(3) or '').replace('&amp;', '&')
                    w = D.text_w(s, {'400': 'regular', '500': 'medium', '700': 'bold'}[a['font-weight']], sz)
                    x0 = float(a['x']) - {'start': 0, 'middle': w / 2, 'end': w}[a['text-anchor']]
                    texts.append((s, x0 + 1, float(a['y']) - sz * 0.4, x0 + w - 1, float(a['y']) + sz * 0.4))
                elif a.get('fill', 'none') != 'none' and float(a.get('fill-opacity', 1)) > 0.3:
                    v = [float(t) for t in re.findall(r'-?[\d.]+', a.get('d', ''))]
                    if not v:
                        continue
                    bx = [min(v[0::2]), min(v[1::2]), max(v[0::2]), max(v[1::2])]
                    for s, tx0, ty0, tx1, ty1 in texts:
                        if min(tx1, bx[2]) > max(tx0, bx[0]) and min(ty1, bx[3]) > max(ty0, bx[1]):
                            hidden.append([os.path.basename(dp), fn, s])
    check('textInsideScreensAndPages', not spill and not hidden, spills=spill[:10], hiddenUnderShapes=hidden[:10])

    # 8 page layout: inside the right column, clear of the situation line and the strip, three resolutions for the tallest
    pb = L['pageBoxes']
    prob = []
    for key, bx in pb.items():
        if 'page' not in bx:
            continue
        Wd = 1920 if '@' not in key else int(key.split('@')[1].split('x')[0]) / (int(key.split('x')[-1]) / 1080.0)
        pr = bx['page']
        if pr[0] < Wd - 412 - 0.5 or pr[2] > Wd - 32 + 0.5 or pr[1] < 32 or pr[3] > 1080 - 100:
            prob.append([key, 'outside the operation column', [round(v) for v in pr]])
        for n in ('situation', 'strip'):
            b = bx.get(n)
            if b and min(pr[2], b[2]) > max(pr[0], b[0]) and min(pr[3], b[3]) > max(pr[1], b[1]):
                prob.append([key, 'overlaps ' + n])
    check('pageLayout', not prob and 'orders@3440x1440' in pb, layouts=len([k for k in pb if 'page' in pb[k]]), problems=prob)

    # 9 repair flow and other device states covered; every state shows something actionable or a clear normal state
    need = ['normal', 'checks', 'r0_fault', 'r1_choice', 'r1_bypass', 'r2_isolated', 'r2_spare', 'r3_retest', 'r4_done', 'fan', 'deferred']
    miss = [k for k in need if k not in s2['devices'] or not os.path.isdir(os.path.join(src, 'devices', k))]
    check('deviceStatesCovered', not miss, states=need, missing=miss, pages=list(s2['pages']), modals=['journal', 'report', 'startup'])

    # 10 costs and consequences stay visible where they apply
    def svg(*p):
        return open(os.path.join(src, *p), encoding='utf-8').read()
    costs = {'replace 120 CR on pump': '120 CR' in svg('devices', 'r2_spare', 'pump.svg'), 'bypass speed limit': '限速 100' in svg('devices', 'r1_choice', 'engineering.svg'),
             'defer consequence': '继续升温' in svg('devices', 'r1_choice', 'engineering.svg'), 'loss countdown': '货损' in svg('devices', 'r0_fault', 'cargo.svg'),
             'orders cost note': '换泵另计' in svg('pages', 'orders.svg'), 'crew wage': '80 CR' in svg('pages', 'crew.svg'),
             'upgrade price': '价格' in svg('pages', 'upgrades.svg'), 'market totals': '应付' in svg('pages', 'market.svg') and '交易后余额' in svg('pages', 'market.svg'),
             'blocked reason shown': '需先领泵芯' in svg('devices', 'r2_isolated', 'pump.svg')}
    check('costsVisible', all(costs.values()), items=costs)

    # 11 sheets and flags
    sh = json.load(open(os.path.join(kit, 'reports', 'sheets-b2.json'), encoding='utf-8'))['sheets']
    names = [s['sheet'] for s in sh]
    want = ['UI01B2-page-%s.png' % p for p in s2['pages']] + ['UI01B2-modal-%s.png' % m for m in ('journal', 'report', 'startup')] + \
           ['UI01B2-devices-normal.png', 'UI01B2-repair-pump.png', 'UI01B2-repair-options.png', 'UI01B2-devices-before-after.png', 'UI01B2-device-distance.png', 'UI01B2-signs.png',
            'UI01B2-layout-orders-2560x1440.png', 'UI01B2-layout-orders-3440x1440.png']
    mis = [n for n in want if n not in names or not os.path.isfile(os.path.join(kit, 'previews', n))]
    need = ['README.md', 'layout-b2.json', 'reused-assets.json', 'copy/copy-table-b2.json', 'copy/copy-table-b2.csv', 'copy/sign-copy-b2.json', 'copy/sign-copy-b2.csv',
            'data/data-mapping-b2.json', 'data/data-mapping-b2.csv', 'data/interface-requests-b2.json', 'reports/string-inventory.json', 'reports/legibility-b2.json']
    mis += [n for n in need + (['manifest.json'] if package else []) if not os.path.isfile(os.path.join(kit, n))]
    fl = [f for f in ('unrealVerified', 'gpuVerified', 'installed') if L.get(f) is not False]
    if package:
        man = json.load(open(os.path.join(kit, 'manifest.json'), encoding='utf-8'))
        fl += ['manifest.' + f for f in ('unrealVerified', 'gpuVerified', 'installed') if man.get(f) is not False]
    check('sheetsAndFlags', not mis and not fl, sheets=len(names), missing=mis, flags=fl)

    # 12 reused icons unchanged
    ra = json.load(open(os.path.join(kit, 'reused-assets.json'), encoding='utf-8'))
    badh = [a['key'] for a in ra['assets'] if sha(os.path.join(root, a['path'])) != a['sha256']]
    check('reusedIconsUnchanged', not badh, assets=len(ra['assets']), bad=badh)

    allok = all(r['ok'] for r in RES)
    out = {'pass': allok, 'passed': sum(r['ok'] for r in RES), 'total': len(RES), 'mode': 'package' if package else 'work', 'checks': RES}
    target = report or (os.path.join(kit, 'reports', 'check-b2.json') if (package or not os.path.exists(os.path.join(kit, 'SHA256SUMS.txt'))) else None)
    if target:
        json.dump(out, open(target, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    else:
        print('frozen package: report not written (use --report <file>)')
    print('%d/%d checks passed' % (out['passed'], out['total']))
    return 0 if allok else 1


if __name__ == '__main__':
    a = sys.argv[1:]
    rep = a[a.index('--report') + 1] if '--report' in a else None
    sys.exit(main(a[0], a[1], '--package' in a, rep))
