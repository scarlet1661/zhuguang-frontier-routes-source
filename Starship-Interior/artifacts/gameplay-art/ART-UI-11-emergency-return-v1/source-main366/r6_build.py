# ART-UI-11 MAIN366 (Claude): frames of the session whose 派人档 is one whole transport on its own MAIN364 run: 受损 → 去向框 → 启明港 → 船坞
# (检测 / 报价预览) → 补给 → 雇佣 → 派人 / 接手 → 临修 → 续运 → 石脊交付 → 账本 → 历史.
#   main line (自修档 → 结算档): the staging-main363 frames by path (../staging-main363/player/…, SHA = its SHA256SUMS);
#   派人档 from 柜内 1 件 on: the staging-main364 frames by path (../staging-main364/player/…, SHA = its SHA256SUMS; natives = MAIN364 index);
#   派人档 受损 → 船坞: new byte copies of the same MAIN364 runs (Drive364/main364-originals-for-claude.json b2031d8e…, SHA = index);
#   补给 and 雇佣 of that run were not captured: text cards (示意) in the session, no frame.
# Hot areas: the MAIN343 boxes of the same Slate layout, checked on the new frames; earlier frames keep their packages' hot areas.
# Usage: python r6_build.py <游戏 root> <work dir> <ART-UI-11 dir>
import sys, os, json, hashlib, shutil
import numpy as np
from PIL import Image
ROOT, W, K = sys.argv[1:4]
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
rel = lambda p: os.path.relpath(p, ROOT).replace('\\', '/')
UL = os.path.join(ROOT, 'Starship-Unreal-Lab'); D4 = os.path.join(UL, 'Automation', 'Evidence', 'Drive364')
run = {}
def ck(k, v): run[k] = bool(v)
OUT = {'generator': 'r6_build.py', 'images': {}, 'hot': {'720': {}, '1080': {}}}
os.makedirs(os.path.join(W, 'player'), exist_ok=True); os.makedirs(os.path.join(W, 'data'), exist_ok=True)
L_ = lambda p: np.asarray(Image.open(p).convert('RGB')).astype(float)
I = {'1080': {}, '720': {}}
PK = {'staging-main363': '7ccbf2bf5c457e792c101ba7a1a21dafc640469fc0bf35340c6d78c8d202abd0', 'staging-main364': '31fb21772b678c10e772bc2e096ae26e1c3861f5f503dfcbe43151367a1b440a'}
for pkg, data, keep in (('staging-main363', 'rr.json', ('p-', 'l-')), ('staging-main364', 'r4.json', ('c-',))):
    P = os.path.join(K, pkg); ck('%s frozen (SHA256SUMS %s…)' % (pkg, PK[pkg][:8]), sha(os.path.join(P, 'SHA256SUMS.txt')) == PK[pkg])
    SUMS = {l[66:]: l[:64] for l in open(os.path.join(P, 'SHA256SUMS.txt'), encoding='utf-8').read().splitlines()}; X = json.load(open(os.path.join(P, 'data', data), encoding='utf-8'))
    for f, m in X['images'].items():
        key, t = f[:-4].rsplit('-', 1)
        if not key.startswith(keep) or 'ref' in m: continue
        h = sha(os.path.join(P, 'player', f)); ck('%s %s: %s frame by path, SHA = its SHA256SUMS' % (t, key, pkg), h == SUMS['player/' + f])
        OUT['images'][f] = dict(m, ref='../%s/player/%s' % (pkg, f), sha256=h, package=pkg); OUT['hot'][t][key] = X['hot'][t].get(key, {}); I[t][key] = L_(os.path.join(P, 'player', f))
    OUT[pkg] = {'sha256sums': PK[pkg]}
OUT['staging-main364']['crewSaves'] = json.load(open(os.path.join(K, 'staging-main364', 'data', 'r4.json'), encoding='utf-8'))['crewSaves']
ck('main line 15 frames × 2 from 363, 派人档 9 frames × 2 from 364', sum(1 for f in OUT['images'] if f.startswith(('p-', 'l-'))) == 30 and sum(1 for f in OUT['images'] if f.startswith('c-')) == 18)
IDXP = os.path.join(D4, 'main364-originals-for-claude.json'); IDX = json.load(open(IDXP, encoding='utf-8'))
ck('MAIN364 originals index b2031d8e…', sha(IDXP) == 'b2031d8eb9e9f5be8f1f7ae7118217db176e312da772dda1e3fd5841935f25a3'); OUT['index'] = {'path': rel(IDXP), 'sha256': sha(IDXP)}
BYMODE = {(i['mode'], i['file']): i for i in IDX['images']}
NEW = {'c-damaged': 'return-drive-damaged.png', 'c-choice': 'return-choice.png', 'c-haven': 'return-haven.png', 'c-resumed': 'return-resumed.png',
       'c-inspect': 'return-yard-inspect.png', 'c-quote': 'return-yard-quote.png', 'c-own': 'return-yard-own.png'}
for key, name in NEW.items():
    for t in ('1080', '720'):
        i = BYMODE[('crewdrive' + t, name)]; p = i['path']; h = sha(p)
        ck('%s %s: %s = MAIN364 original %s (SHA in the index; %s)' % (t, key, name, h[:8], i['scenario']), h == i['sha256'] and Image.open(p).size == ((1920, 1080) if t == '1080' else (1280, 720)))
        shutil.copyfile(p, os.path.join(W, 'player', '%s-%s.png' % (key, t))); I[t][key] = L_(p)
        OUT['images']['%s-%s.png' % (key, t)] = {'native': rel(p), 'sha256': h, 'run': 'C4', 'scenario': i['scenario']}
ck('派人档 run snapshots: 去向框 opens on 交付地 石脊 (choice), 选启明港 (haven), 续航去向启明港 / 交付地石脊 (resumed)',
   BYMODE[('crewdrive1080', 'return-choice.png')]['snapshot']['selected'] == 'mine_surface' and BYMODE[('crewdrive1080', 'return-haven.png')]['snapshot']['selected'] == 'haven'
   and BYMODE[('crewdrive1080', 'return-resumed.png')]['snapshot']['destination'] == 'haven' and all(BYMODE[(m_, 'return-resumed.png')]['snapshot']['signed'] == 'mine_surface' for m_ in ('crewdrive720', 'crewdrive1080')))
OUT['notCaptured'] = ['派人档 启明港补给（购买 1 件 / 拒写 / 买后）', '派人档 雇佣轮机员（船员 4）', '派人档 靠港缺件 F3']
# ---- hot areas of the new frames: the MAIN343 boxes of the same layout, checked here
H3 = json.load(open(os.path.join(K, 'staging-main343', 'data', 'return-supply-states.json'), encoding='utf-8'))['hot']
def amber(A): return (np.abs(A[..., 0] - 255) < 40) & (A[..., 1] > 120) & (A[..., 1] < 200) & (A[..., 2] < 110)
for t in ('1080', '720'):
    h = H3[t]; s1, s2, s3 = h['drive-damaged']['helm'], h['yard-quote']['yardConfirm'], h['yard-quote']['own']; ch = h['rt-choice']
    HOT = {'c-damaged': {'act:helm': s1}, 'c-choice': {'dest:shiji': ch['shiji'], 'dest:haven': ch['haven'], 'act:depart': ch['confirm']},
           'c-haven': {'dest:shiji': ch['shiji'], 'dest:haven': ch['haven'], 'act:depart': ch['confirm']}, 'c-resumed': {},
           'c-inspect': {'act:quote': s1, 'nav:补给': h['yard-inspect']['supplyNav']}, 'c-quote': {'act:own': s3, 'act:yard': s2, 'act:cancel': s1},
           'c-own': {'act:port': s3, 'act:yard': s2, 'act:cancel': s1}}
    def amb(n, b): return float(amber(I[t][n][b[1] + 3:b[3] - 3, b[0] + 3:b[2] - 3]).mean())
    for n, k_ in (('c-damaged', 'act:helm'), ('c-inspect', 'act:quote')): ck('%s %s: %s sits on the amber primary (%.2f)' % (t, n, k_, amb(n, HOT[n][k_])), amb(n, HOT[n][k_]) > 0.5)
    for n, k_, lo in (('c-quote', 'act:yard', 20), ('c-quote', 'act:cancel', 40), ('c-quote', 'act:own', 40), ('c-own', 'act:yard', 20), ('c-own', 'act:cancel', 40), ('c-own', 'act:port', 40)):
        b = HOT[n][k_]; reg = I[t][n][b[1]:b[3], b[0]:b[2]].mean(axis=2)
        ck('%s %s: %s is a grey bench button (amber %.2f, edge contrast %.0f)' % (t, n, k_, amb(n, b), reg.max() - np.median(reg)), amb(n, b) < 0.02 and reg.max() - np.median(reg) > lo)
    for n in ('c-choice', 'c-haven'):
        b = HOT[n]['act:depart']; reg = I[t][n][b[1] + 2:b[3] - 2, b[0] + 2:b[2] - 2]; ck('%s %s: 确认航向 C on its teal bar (G %.0f)' % (t, n, reg[..., 1].mean()), reg[..., 1].mean() > 150)
    b = HOT['c-inspect']['nav:补给']; reg = I[t]['c-inspect'][b[1]:b[3], b[0]:b[2]].mean(axis=2); ck('%s c-inspect: 补给 6 nav row has its label (bright %.3f)' % (t, (reg > 120).mean()), (reg > 120).mean() > 0.01)
    for n, hb in HOT.items(): ck('%s %s: hot areas inside the frame' % (t, n), all(0 <= x[0] < x[2] <= 1920 * int(t) // 1080 and 0 <= x[1] < x[3] <= int(t) for x in hb.values()))
    OUT['hot'][t].update(HOT)
res = {'checks': len(run), 'passed': all(run.values()), 'run': run}
json.dump(OUT, open(os.path.join(W, 'data', 'r6.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
json.dump(res, open(os.path.join(W, 'r6-check.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('R6 checks', len(run), 'passed', res['passed']); [print('  FAIL', k_) for k_, v_ in run.items() if not v_]
