# TL26 probe strap latch study (Claude): freeze preview-probe-latch once (<name>.building -> SHA256SUMS -> rename): views/ (two sheets) + views/raw/ (10 frames, render reports),
# data/ (check, layout, placements, pieces A / B / now, shots), source/ and README.md; writes the sibling source directory and the handoff. No FBX: a study, nothing exported.
# Usage: python -B lt_package.py <scratch dir (tl26b5)> <work dir>
import sys, os, json, hashlib, shutil, time
sys.dont_write_bytecode = True
S, WORK = sys.argv[1:3]; j = os.path.join; sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
ART = r'C:\Users\A\Documents\ChatGPT\游戏\Starship-Interior\artifacts\gameplay-art\ART-SHIP-TL26-survey-v1'; REL = 'Starship-Interior/artifacts/gameplay-art/ART-SHIP-TL26-survey-v1/'
NAME, SRC, HO, README = 'preview-probe-latch', 'source-probe-latch', 'handoff-probe-latch.json', 'README-probe-latch.md'; PKG = j(ART, NAME); BLD = PKG + '.building'; SRCD = j(ART, SRC); HOFF = j(ART, HO)
assert not os.path.exists(PKG) and not os.path.exists(SRCD) and not os.path.exists(HOFF), 'frozen preview, source or handoff exists'
if os.path.exists(BLD): shutil.rmtree(BLD)
for d in ('views', 'views/raw', 'data', 'source'): os.makedirs(j(BLD, *d.split('/')))
BASE = 'candidate-probe-service-b'; P = j(ART, BASE); S256B = sha(j(P, 'SHA256SUMS.txt')); assert S256B.startswith('c6816b79'), S256B
bad = [f for h, f in (l.rstrip('\n').split('  ', 1) for l in open(j(P, 'SHA256SUMS.txt'), encoding='utf-8')) if sha(j(P, *f.split('/'))) != h]; assert not bad, bad
CK = json.load(open(j(WORK, 'data', 'check.json'), encoding='utf-8')); assert CK['allPassed']
RAW = sorted(['M1_%s_%s_%s.png' % (n, k, t) for t in 'AB' for n, k in (('lock' + t, 'grey'), ('rel' + t, 'grey'), ('open' + t, 'grey'), ('side' + t, 'grey'), ('reach' + t, 'look'))])
assert sorted(f for f in os.listdir(j(WORK, 'views', 'raw')) if f.endswith('.png')) == RAW, sorted(os.listdir(j(WORK, 'views', 'raw')))
for f in RAW: shutil.copy2(j(WORK, 'views', 'raw', f), j(BLD, 'views', 'raw', f))
REN = []
for t in 'AB':
    rr = json.load(open(j(WORK, 'views', 'raw', 'render-report-%s.json' % t), encoding='utf-8'))['renders']; rr = [r for r in rr if r['file'] in RAW]; assert len(rr) == 5, t; REN += rr
json.dump({'renders': REN, 'note': 'r4_build_bl.py render mode, prefix M1_; A = data/pieces_A.npz, B = data/pieces_B.npz (candidate-probe-service-b data/pieces.npz without carrier_latch and the two lever parts, plus the latch pieces). grey = one clay material, '
           'the moving latch parts tinted (the person orange); look = material preview with the Xiyuan swatches. Poses from data/placements.json states lock / rel_A / open_A / rel_B / open_B. Blender Cycles CPU, 64 samples, AgX, P0 preview lights, '
           '1280 x 720, exposure 0; author renders, not client captures.'}, open(j(BLD, 'views', 'raw', 'render-report.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
FIGS = ['LT_poses.png', 'LT_service.png']
for f in FIGS: shutil.copy2(j(WORK, 'views', f), j(BLD, 'views', f))
for f in ('check.json', 'layout.json', 'placements.json', 'pieces_A.npz', 'pieces_B.npz', 'pieces_now.npz'): shutil.copy2(j(WORK, 'data', f), j(BLD, 'data', f))
shutil.copy2(j(WORK, 'lt_shots.json'), j(BLD, 'data', 'lt_shots.json'))
SCRIPTS = ['lt_layout.py', 'lt_check.py', 'lt_figs.py', 'lt_package.py', 'b2_kit.py', 'r4_build_bl.py', 'runjob_t3.py']
os.makedirs(SRCD)
for f in SCRIPTS: shutil.copy2(j(S, f), j(BLD, 'source', f)); shutil.copy2(j(S, f), j(SRCD, f))
for dst in (j(BLD, 'README.md'), j(BLD, 'source', README), j(SRCD, README)): shutil.copy2(j(S, README), dst)
assert not any('__pycache__' in dp for dp, dn, fn in os.walk(BLD))
rows = []
for dp, dn, fn in os.walk(BLD):
    for f in fn: q = j(dp, f); rows.append((os.path.relpath(q, BLD).replace('\\', '/'), sha(q)))
rows.sort(); open(j(BLD, 'SHA256SUMS.txt'), 'w', encoding='utf-8', newline='\n').write(''.join('%s  %s\n' % (h, r) for r, h in rows))
for k in range(10):
    try: os.rename(BLD, PKG); break
    except PermissionError:
        if k == 9: raise
        time.sleep(3)
S256 = sha(j(PKG, 'SHA256SUMS.txt'))
LO = json.load(open(j(WORK, 'data', 'layout.json'), encoding='utf-8')); PL = json.load(open(j(WORK, 'data', 'placements.json'), encoding='utf-8')); V = CK['versions']
H = {'schema': 'tl26-handoff/1', 'task': 'TL-26 probe service position: strap latch study, A pin through the strap end ear / B pressure hook on a yellow lever; locked, just released, straps swung down; the service position at the player camera. For the user to choose; the formal piece follows the choice', 'author': 'Claude',
     'request': {'userMessage': '2026-12-04: 接着做 TL-26 探头检修位，底本 candidate-probe-service-b (a3f03833)；只解决一个问题：玩家放倒黄柄时能看明白哪件东西松开了绑带、为什么这时才可以提走样筒；A 试销穿过绑带端耳、退销后翻带；B 试黄柄带动偏心压钩、钩口退离带端；装不进就标出卡在哪里；同比例三姿态 + 原大检修位；拍清承力面和脱开方向，核对翻带与鞍块的擦碰，区分销孔配合和实体互穿；冻结包只读；这轮交方案对照', 'contract': 'none'},
     'flags': {'installed': False, 'unrealVerified': False, 'gpuVerified': False}, 'base': {BASE: S256B, 'readOnly': True},
     'deliver': {'package': REL + NAME, 'sha256sums': S256, 'files': len(rows) + 1, 'source': REL + SRC, 'fbx': 'none (study)', 'figures': ['views/' + f for f in FIGS], 'frames': ['views/raw/' + f for f in RAW]},
     'versions': {'A': {'what': LO['A'], 'dropped': LO['dropped'], 'pieces': V['A']['pieces'], 'handleAction': 'pulled 2.1 cm outboard along Y (front -Y, rear +Y), not laid down', 'spaceFinding': LO['A']['spaceFinding']},
                  'B': {'what': LO['B'], 'dropped': LO['dropped'], 'pieces': V['B']['pieces'], 'handleAction': 'laid 60 deg towards the bow (+X) over the saddle block', 'spaceFinding': LO['B']['spaceFinding']}},
     'placements': PL, 'checks': {t: {k: V[t][k] for k in V[t] if k not in ('pieces',)} for t in V}, 'sightNow': CK['sightNow'],
     'cameras': [{k: s_[k] for k in ('name', 'kind', 'eye', 'target', 'hfov', 'state', 'xf', 'tint', 'exposure', 'tags', 'note') if k in s_} for s_ in json.load(open(j(WORK, 'lt_shots.json'), encoding='utf-8'))['shots']],
     'knownLimits': ['preview only: the latch parts are greybox boxes and 12 / 16-gon cylinders without chamfer or thread; the pin-hole fit is modelled with real through-holes (hole r 0.5 / 0.6, shank r 0.4 / 0.5) so the fit check is exact',
                     'the A handle is pulled, not laid down; the B handle lays towards the bow, not towards the player (the lift path of the sampler rod is in the way)',
                     'the hoop end at the hinge still rubs the saddle block by 0 to 0.2 cm while swinging, as in the formal B', 'the old mid-height latch pins and the two lever parts of candidate-probe-service-b are dropped in both versions; nothing is exported until the choice'],
     'engineering': ['nothing to import: a study for the choice', 'after the choice: SM_TL26_ProbeStrap and SM_TL26_Probe_Head reissued over candidate-probe-service-b with the ear and lug(s) / bracket, the chosen latch as a formal part replacing SM_TL26_ProbeLeverF / R, mechanism entries probe_latch_fore / aft before probe_strap',
                     'the cartridge take-off (16 cm -X then 10 cm up), the rest seat, the operator side and the probe sequence are unchanged']}
json.dump(H, open(HOFF, 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1, default=float); print('LT_PACKAGE_OK', S256, len(rows) + 1)
