# ART-UI-04-FIRST-INTERCEPTION p0r2 (Claude, MAIN317 小修): the first interception redrawn on the newest Shipping runs of the installed
# client (MAIN317 r5: encounter720 6e85b0e6, encounter1080 2978f7fc). r5 already draws what MAIN317 asks of the next candidate - the
# ship stops (手动待命 0 m/s), the only action is 脱离, the helm hides C 接管 while the encounter owns it - so these frames keep the
# installed surfaces and only take out what makes a second prompt:
#   e1-contact   unchanged
#   e2-escaping  the ghost of the range label left where the interceptor was (it has left the view: targetX 1700 / 2550)
#   e2b-reopened the notices raised by the reload (舷梯收拢中 · 推进锁定, 已载入 …), 限速 beside the tabs, and in the 720p run the box
#                drawn 260 px higher (unseated padding) put back where it is before the save and in the 1080p run
#   e4-clear     the 已载入 … notice over the chase view
#   e5-resumed   p0r1's e5 (720p, byte for byte); 1080p built the same way from the same flight program's 1080p frames
# Every patch is a rectangle found from the pixels (asserted near its expected place); nothing outside the rectangles changes.
# Usage: python pr2_prep.py <游戏 root> <work dir>
import sys, os, json, hashlib
import numpy as np
from PIL import Image
ROOT, W = sys.argv[1:3]
LAB = os.path.join(ROOT, 'Starship-Unreal-Lab'); ART = os.path.join(ROOT, 'Starship-Interior', 'artifacts', 'gameplay-art', 'ART-UI-04-first-interception-v1')
SRC = 'Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private/'
lab = lambda rel: os.path.join(LAB, *rel.split('/'))
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
lineno = lambda text, s: text[:text.index(s)].count('\n') + 1
SOURCE = {}
def need(key, rel, s):
    t = open(lab(rel), encoding='utf-8').read(); assert s in t, (key, s); SOURCE[key] = [rel, lineno(t, s)]
# ---------- the installed rules these frames show (asserted) ----------
need('boxPhases', SRC + 'WayfarerWorkbench298.inl', 'if(Bench==EBench::Helm&&In(Phase,{"decision","escape","await"})){')
need('boxContact', SRC + 'WayfarerWorkbench298.inl', 'Line(Body,TEXT("敌对目标　截击艇"),21);')
need('boxEscape', SRC + 'WayfarerWorkbench298.inl', 'auto Action=Button(TEXT("脱离"),[this](){Command(TEXT("encounter:escape"));},true,FString(),false,true);')
need('boxProgress', SRC + 'WayfarerWorkbench298.inl', 'return FString::Printf(TEXT("脱离中　%d%%"),FMath::FloorToInt(Runtime->Game->EscapeSeconds()*100./6.));},21)];')
need('boxClear', SRC + 'WayfarerWorkbench298.inl', 'Line(Body,TEXT("已脱离截击艇"),21);Cmd(Body,TEXT("导航接管   C"),TEXT("travel"),true,FString(),false,true);')
need('boxPadding', SRC + 'WayfarerWorkbench298.inl', 'Padding(0,G.Seated?570:180,0,0)')
need('helmOwned', SRC + 'WayfarerInterface225.cpp', 'R.EncounterOwnsHelm=In(WFSecurity::Phase(G.Session.Data()),{"decision","escape"});')
need('helmChip', SRC + 'WayfarerInstrument225.h', 'else if(!S.EncounterOwnsHelm&&S.ModeId!=TEXT("save_failed"))Chip(540,92,220,44,S.Auto?TEXT("导航接管"):TEXT("C 接管"),28,S.Auto,false);')
need('manualIdle', SRC + 'WayfarerGameplayStellar.cpp', 'FString(TEXT("手动待命"));')
need('markerPhases', SRC + 'WayfarerInterceptor317.inl', 'const bool Visible=Phase==TEXT("decision")||Phase==TEXT("escape");')
need('markerRange', SRC + 'WayfarerInterceptor317.inl', 'ContactRange=FString::Printf(TEXT("%.1f km"),Distance/100000.);')
need('markerWorld', SRC + 'WayfarerInterceptor317.inl', 'Marker->SetWidgetSpace(EWidgetSpace::World);')
need('escapedJournal', SRC + 'WayfarerSessionStellar.cpp', 'Set(E,"phase","await");Journal(D,TEXT("已脱离截击艇。"));')
need('noOverride', SRC + 'WayfarerInterception317Audit.inl', 'Check(TEXT("cannot override threat with navigation"),!G.Travel())')
need('escapeClick', SRC + 'WayfarerInterception317Audit.inl', 'Click(TEXT("encounter:escape"))&&PhaseId()==TEXT("escape")&&!G.Travel()')
need('reopenSame', SRC + 'WayfarerInterception317Audit.inl', 'Epoch==S(Enc(),"epoch")')
need('resumeC', SRC + 'WayfarerInterception317Audit.inl', 'Press(Pilot,EKeys::C)&&PhaseId()==TEXT("resolved")')
need('targetRecorded', SRC + 'WayfarerInterception317Audit.inl', 'Rows.Add(V(Make({{"targetX",Target.X},{"targetY",Target.Y}')
need('contract', 'Docs/ArtContracts/货运分级与航区-main317.md', '量子退出后发现目标，由玩家在航行台下令脱离。脱离结束由玩家按 C 恢复航路。')
need('selfDefenceLater', 'Docs/ArtContracts/货运分级与航区-main317.md', '自卫武器和组件损伤另设里程碑。')
# ---------- the runs ----------
SA = 'Automation/Evidence/ShippingAcceptance/'
RUNS = {720: ('Automation/Evidence/Interception317-r5/normal/encounter720.json', SA + '20261102-201745-playable273-encounter720-6e85b0e6'),
        1080: ('Automation/Evidence/Interception317-r5/normal/encounter1080.json', SA + '20261102-201920-playable273-encounter1080-2978f7fc')}
R3 = {720: SA + '20261102-195428-playable273-encounter720-24d70514', 1080: SA + '20261102-195528-playable273-encounter1080-772716ce'}
FLIGHT = {720: SA + '20261102-175855-flight274-720-745a49b9', 1080: SA + '20261102-190525-flight274-1080-33a9d6cc'}
P0R1 = os.path.join(ART, 'staging-p0r1'); P0R1_SUMS = 'feb5079bdab9f07560b5b2f9651e235816e36e71f3efec885215a583790eb021'
assert sha(os.path.join(P0R1, 'SHA256SUMS.txt')) == P0R1_SUMS
p0r1 = dict((n, h) for h, n in (l.split('  ', 1) for l in open(os.path.join(P0R1, 'SHA256SUMS.txt'), encoding='utf-8').read().splitlines()))
assert sha(os.path.join(P0R1, 'frames', 'e5-resumed.png')) == p0r1['frames/e5-resumed.png'] == '20899dce168b303f3b7dd291ee6720b60f0030b4746f776177f7b200e44a5698'
px = lambda p: np.asarray(Image.open(p).convert('RGB')).astype(np.int16)
def bbox(mask, ox=0, oy=0):
    ys, xs = np.nonzero(mask); assert len(xs), 'nothing found'
    return [int(xs.min()) + ox, int(ys.min()) + oy, int(xs.max()) + ox + 1, int(ys.max()) + oy + 1]
def panels(a, y0, y1, x0, x1, thr=10, minrun=40):
    r = a[y0:y1, x0:x1].max(axis=2) > thr
    rows = [y0 + i for i, v in enumerate(r.sum(axis=1)) if v >= minrun]; cols = [x0 + i for i, v in enumerate(r.sum(axis=0)) if v >= 8]
    return [min(cols), min(rows), max(cols) + 1, max(rows) + 1] if rows and cols else None
near = lambda got, want, tol: all(abs(g - w) <= tol for g, w in zip(got, want))
pad = lambda r, p: [r[0] - p, r[1] - p, r[2] + p, r[3] + p]
cut = lambda a, r: a[r[1]:r[3], r[0]:r[2]]
def clean(block, frac=.03):                     # space with a few stars, no interface
    return float((block.max(axis=2) > 40).mean()) <= frac
out = {'source': SOURCE, 'tiers': {}, 'p0r1': {'dir': 'staging-p0r1', 'sums': P0R1_SUMS, 'e5': p0r1['frames/e5-resumed.png']}}
for tier, (summary, run) in RUNS.items():
    k = tier / 720; S = lambda v: int(round(v * k))
    sm = json.load(open(lab(summary), encoding='utf-8'))
    assert sm['passed'] and not sm['personalSaveAccessed'] and sm['phases'] == [73, 74] and sm['output'].replace('\\', '/').endswith(run.split('/')[-1]) and sm['resolution'] == [1280 * tier // 720, tier]
    rows = []
    for ph in ('phase-73.json', 'phase-74.json'):
        j = json.load(open(lab(run + '/' + ph), encoding='utf-8')); assert j['passed']; rows += j['presentationMetrics']['frames']
    R = {f['event']: f for f in rows}
    assert [*R] == ['offer', 'contact', 'escaping', 'reopened', 'clear', 'delivered'] and len({R[e]['epoch'] for e in [*R][1:]}) == 1
    assert (R['contact']['state'], R['escaping']['state'], R['reopened']['state'], R['clear']['state'], R['delivered']['state']) == ('decision', 'escape', 'escape', 'await', 'resolved')
    assert R['reopened']['seconds'] == R['escaping']['seconds'] and [R[e]['balance'] for e in R] == [6060] * 5 + [8150]
    tx, ty = R['contact']['targetX'], R['contact']['targetY']; assert 0 < tx < 1280 * k and 0 < ty < 720 * k and R['escaping']['targetX'] > 1280 * k, 'on screen at contact, gone while escaping'
    base = {n: px(lab(run + '/intercept-' + n + '.png')) for n in ('contact', 'escaping', 'reopened', 'clear')}
    shas = {n: sha(lab(run + '/intercept-' + n + '.png')) for n in base}
    for a in base.values(): assert a.shape == (tier, 1280 * tier // 720, 3)
    # what r5 already draws: no C 接管 on the helm in decision / escape, the teal 脱离, the target frame with its range
    for n in ('contact', 'escaping', 'reopened'): assert not (cut(base[n], [S(645), S(590), S(840), S(645)]).min(axis=2) > 170).any(), 'no C 接管 chip: ' + n
    c = base['contact']; t = cut(c, [S(500), S(400), S(780), S(470)]); hot = bbox((t[..., 1] > 170) & (t[..., 2] > 160) & (t[..., 0] < 130), S(500), S(400))
    assert near(hot, [S(545), S(425), S(734), S(454)], S(3)), hot
    lw = cut(c, [int(tx) - S(40), int(ty) + S(8), int(tx) + S(40), int(ty) + S(34)]); label = bbox(lw.min(axis=2) > 150, int(tx) - S(40), int(ty) + S(8))
    frames, patches = {}, []
    def patch(name, a, rect, method, src=None):
        before = a.copy(); r = rect
        if method == 'shift':                     # copy a clean block of the same frame
            dx, dy = src; s = [r[0] + dx, r[1] + dy, r[2] + dx, r[3] + dy]; assert s[0] >= 0 and s[1] >= 0 and s[2] <= a.shape[1] and s[3] <= a.shape[0], (name, s)
            block = cut(before, s).copy(); assert clean(block), (name, s)
            # the source sits at the same brightness as the sky around the rectangle (no lighter or darker box)
            ring = np.concatenate([before[r[1] - 2, r[0]:r[2]], before[r[3] + 1, r[0]:r[2]]]).astype(float).mean(); assert abs(np.median(block.astype(float)) - ring) < 4, (name, ring, np.median(block))
            a[r[1]:r[3], r[0]:r[2]] = block
        elif method == 'vertical':                # the dark sky gradient between the rows above and below
            top, bot = before[r[1] - 1, r[0]:r[2]].astype(float), before[r[3], r[0]:r[2]].astype(float); h = r[3] - r[1]
            for i in range(h): a[r[1] + i, r[0]:r[2]] = np.round(top + (bot - top) * (i + 1) / (h + 1)).astype(np.int16)
        elif method == 'paste':                   # the same pixels from another frame of the same run
            a[r[1]:r[3], r[0]:r[2]] = cut(src, r)
        n = int((np.abs(a.astype(int) - before.astype(int)).max(axis=2) > 0).sum()); patches.append({'frame': name, 'rect': r, 'method': method, 'changed': n}); return n
    frames['e1-contact'] = c.copy()
    # e2: the range label lingers at the contact position after the interceptor has left the view
    e = base['escaping'].copy(); lr = pad(label, S(3)); assert int((cut(e, label).max(axis=2) > 40).sum()) >= S(20), 'ghost label present'
    dark = [dx for dx in (-S(60), S(60), -S(110), S(110), -S(160), S(160)) if not (cut(e, [lr[0] + dx, lr[1], lr[2] + dx, lr[3]]).max(axis=2) > 40).any()]
    assert dark, 'a starless patch of sky beside the label'
    patch('e2-escaping', e, lr, 'shift', (dark[0], 0)); frames['e2-escaping'] = e
    # e2b: the reload's notices, 限速, and (720p run) the box drawn at the unseated height
    r = base['reopened'].copy()
    top = panels(r, S(10), S(110), S(430), S(860)); assert top and top[1] >= S(18) and top[3] <= S(96), top
    tr = pad(top, S(3)); patch('e2b-reopened', r, tr, 'shift', (tr[2] - tr[0] + S(16), 0))     # same rows to the right: the same sky gradient
    m = cut(r, [S(338), S(15), S(400), S(50)]); amber = bbox((m[..., 0] > 200) & (m[..., 1] > 120) & (m[..., 2] < 90), S(338), S(15))
    ar = [amber[0] - S(2), amber[1] - S(3), amber[2] + S(2), amber[3] + S(3)]; assert cut(r, [ar[0], ar[1], ar[0] + 1, ar[3]]).max() < 30, 'the tab border stays'
    patch('e2b-reopened', r, ar, 'shift', (S(44), 0))
    txt = lambda a: bbox(cut(a, [S(530), S(100), S(760), S(480)]).min(axis=2) > 200, S(530), S(100))
    te, tb = txt(e), txt(r); moved = tb[1] - te[1]
    if abs(moved) > S(50):                        # the box at Padding 180 (unseated) instead of 570: back to the seated place
        isp = lambda c: abs(int(c[0]) - 13) <= 3 and abs(int(c[2]) - 32) <= 4      # the panel fill (13, 26, 32)
        def span(get, start, lo, hi):             # the contiguous panel run through start
            a0 = b0 = start
            while a0 - 1 >= lo and isp(get(a0 - 1)): a0 -= 1
            while b0 + 1 < hi and isp(get(b0 + 1)): b0 += 1
            return range(a0, b0 + 1)
        rowc = e[te[1] - S(4)]; xs = span(lambda x: rowc[x], te[0] - S(5), S(480), S(800)); assert isp(rowc[te[0] - S(5)])
        colc = e[:, S(600)]; ys = span(lambda y: colc[y], te[1] - S(4), te[1] - S(60), te[3] + S(60))
        box = [min(xs) - 1, min(ys) - 1, max(xs) + 2, max(ys) + 2]; assert near(box, [S(529), S(379), S(751), S(432)], S(3)), box
        high = [box[0], box[1] + moved, box[2], box[3] + moved]
        patch('e2b-reopened', r, high, 'vertical'); patch('e2b-reopened', r, box, 'paste', e)
        assert txt(r) == te
    frames['e2b-reopened'] = r
    # e4: the reload's notice over the chase view
    q = base['clear'].copy(); top = panels(q, S(10), S(110), S(430), S(860)); assert top and top[3] <= S(60), top
    qr = pad(top, S(3)); patch('e4-clear', q, qr, 'shift', (qr[2] - qr[0] + S(16), 0)); frames['e4-clear'] = q
    assert bbox((cut(q, [S(500), S(400), S(780), S(470)])[..., 1] > 170) & (cut(q, [S(500), S(400), S(780), S(470)])[..., 2] > 160) & (cut(q, [S(500), S(400), S(780), S(470)])[..., 0] < 130), S(500), S(400)) == hot
    # nothing outside the rectangles changed
    for name, src in (('e1-contact', 'contact'), ('e2-escaping', 'escaping'), ('e2b-reopened', 'reopened'), ('e4-clear', 'clear')):
        mask = np.ones(frames[name].shape[:2], bool)
        for p in patches:
            if p['frame'] == name: mask[p['rect'][1]:p['rect'][3], p['rect'][0]:p['rect'][2]] = False
        assert np.array_equal(frames[name][mask], base[src][mask]), name
    # e5: the 导航接管 notice from frame 29-02 on frame 29-03 of the flight program (p0r1's way)
    f3, f2 = px(lab(FLIGHT[tier] + '/flight-29-03-off.png')), px(lab(FLIGHT[tier] + '/flight-29-02-off.png'))
    nb = [S(564), S(20), S(716), S(56)]; n2 = panels(f2, S(10), S(80), S(500), S(780)); assert n2 and n2[0] >= nb[0] and n2[1] >= nb[1] and n2[2] <= nb[2] and n2[3] <= nb[3], n2
    assert panels(f3, S(10), S(80), S(500), S(780)) is None, 'no notice on 29-03'
    f5 = f3.copy(); f5[nb[1]:nb[3], nb[0]:nb[2]] = cut(f2, nb); frames['e5-resumed'] = f5
    os.makedirs(os.path.join(W, 'frames', str(tier)), exist_ok=True)
    for name, a in frames.items(): Image.fromarray(a.astype(np.uint8)).save(os.path.join(W, 'frames', str(tier), name + '.png'))
    if tier == 720:
        assert np.array_equal(px(os.path.join(W, 'frames', '720', 'e5-resumed.png')), px(os.path.join(P0R1, 'frames', 'e5-resumed.png'))), 'the same e5 as p0r1'
        __import__('shutil').copyfile(os.path.join(P0R1, 'frames', 'e5-resumed.png'), os.path.join(W, 'frames', '720', 'e5-resumed.png'))   # byte for byte
    out['tiers'][str(tier)] = {'run': run, 'summary': summary, 'exe': sm['exe'].replace('\\', '/').split('/Starship-Unreal-Lab/')[1], 'exeSha256': sm['sha256'],
        'bases': {n: {'file': run + '/intercept-' + n + '.png', 'sha256': shas[n]} for n in base},
        'flight': {'program': FLIGHT[tier], '29-03': sha(lab(FLIGHT[tier] + '/flight-29-03-off.png')), '29-02': sha(lab(FLIGHT[tier] + '/flight-29-02-off.png')), 'notice': nb},
        'r3': R3[tier], 'records': {e: {k2: R[e][k2] for k2 in ('state', 'seconds', 'balance', 'epoch', 'targetX', 'targetY', 'target')} for e in R},
        'hot': hot, 'label': label, 'moved': moved, 'patches': patches,
        'frames': {n: {'file': 'frames/%d/%s.png' % (tier, n), 'sha256': sha(os.path.join(W, 'frames', str(tier), n + '.png'))} for n in frames}}
    print(tier, 'hot', hot, 'label', label, 'moved', moved, [(p['frame'], p['method'], p['rect'], p['changed']) for p in patches])
assert out['tiers']['720']['frames']['e5-resumed']['sha256'] == out['p0r1']['e5']
out['sourceSha256'] = {rel: sha(lab(rel)) for rel in sorted({v[0] for v in SOURCE.values()})}
json.dump(out, open(os.path.join(W, 'p0r2.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('PR2_PREP sources', len(SOURCE))
