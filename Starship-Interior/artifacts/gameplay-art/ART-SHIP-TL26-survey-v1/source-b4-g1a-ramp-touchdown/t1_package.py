# ART-SHIP-TL26 TL26-BATCH-04 group 1, addendum (Claude): package the travel proposal in <pkg>.building, SHA256SUMS, rename (freeze once); writes the
# sibling source directory and the handoff file. No FBX: the two files of candidate-b4-g1-boarding-ramp stay as they are.
# Usage: python -B t1_package.py <scratch dir> <work dir>
import sys, os, json, hashlib, shutil
sys.dont_write_bytecode = True
from PIL import Image, ImageDraw, ImageFont
S, WORK = sys.argv[1:3]; j = os.path.join; jl = lambda p: json.load(open(p, encoding='utf-8')); sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
ART = r'C:\Users\A\Documents\ChatGPT\游戏\Starship-Interior\artifacts\gameplay-art\ART-SHIP-TL26-survey-v1'; REL = 'Starship-Interior/artifacts/gameplay-art/ART-SHIP-TL26-survey-v1/'; NAME = 'candidate-b4-g1a-ramp-touchdown'; SRC = 'source-b4-g1a-ramp-touchdown'; HO = 'handoff-b4-g1a-ramp-touchdown.json'
PKG = j(ART, NAME); BLD = PKG + '.building'; SRCD = j(ART, SRC); HOFF = j(ART, HO); assert not os.path.exists(PKG) and not os.path.exists(SRCD) and not os.path.exists(HOFF), 'frozen package, source or handoff exists'
if os.path.exists(BLD): shutil.rmtree(BLD)
for d in ('data', 'views', 'views/raw', 'source'): os.makedirs(j(BLD, *d.split('/')))
CK = jl(j(WORK, 'data', 'check.json')); MP = jl(j(WORK, 'data', 'mechanism-proposal.json')); assert CK['passed'] == CK['total'], 'checks'
BASES = {k: {'package': REL + k, 'sha256sums': sha(j(ART, k, 'SHA256SUMS.txt')), 'commit': v} for k, v in (('staging-p0', '17b844aa'), ('candidate-b4-g1-boarding-ramp', '2efd057f'))}
for p, v in CK['info']['unchanged']['fbx'].items(): assert sha(j(ART, *v['file'].split('/'))) == v['sha256'], p
for f in ('check.json', 'mechanism-proposal.json', 'placements.json'): shutil.copy2(j(WORK, 'data', f), j(BLD, 'data', f))
FONT = ImageFont.truetype(r'C:\Windows\Fonts\msyh.ttc', 21); RAW = j(WORK, 'views', 'raw'); REN = []; BAR = 40; WHO = {'base': '行程 102.3 cm', 'cand': '行程 107.5 cm（触地）'}
TITLE = {'01_ramp_foot': '坡脚（工程机位 r2-ramp-foot）', '04_ramp_toe': '站在落地端一步之外', '04_nose': '落地端侧面（画了地面）', '04_contact': '耐磨边与地面近看'}
for f in sorted(os.listdir(RAW)):
    if f.startswith('render-report'): REN += jl(j(RAW, f))['renders']
CAP = {}
for r in REN:
    f = r['file']; name, kind, tag = f[len('B4_'):-4].rsplit('_', 2); shutil.copy2(j(RAW, f), j(BLD, 'views', 'raw', f)); im = Image.open(j(RAW, f)).convert('RGB'); k = '灰模' if kind == 'grey' else '材质预览'
    o = Image.new('RGB', (im.width, im.height + BAR), (24, 26, 30)); o.paste(im, (0, BAR)); ImageDraw.Draw(o).text((10, 7), '听澜 TL-26 · %s · %s · %s · CPU 预览（非客户端实拍）' % (TITLE[name], WHO[tag], k), fill=(255, 214, 120) if kind == 'mat' else (230, 230, 230), font=FONT)
    o.save(j(BLD, 'views', f)); CAP[(name, tag)] = o; r['title'] = TITLE[name]; r['travelCm'] = 102.3 if tag == 'base' else 107.5
assert len(CAP) == len(REN) == 2 * len(TITLE) and len([f for f in os.listdir(RAW) if f.endswith('.png')]) == len(REN)
for name in TITLE:
    a, b = CAP[(name, 'base')], CAP[(name, 'cand')]; o = Image.new('RGB', (a.width + b.width + 8, a.height), (24, 26, 30)); o.paste(a, (0, 0)); o.paste(b, (a.width + 8, 0)); o.save(j(BLD, 'views', 'B4_pair_%s.png' % name))
json.dump({'renders': REN, 'note': 'Blender Cycles CPU previews, 4 threads, 64 samples, AgX exposure 0; both travels share one script, camera, light set (the P0 preview lights) and exposure. Geometry in both = candidate-b4-g1-boarding-ramp/data/pieces.npz; '
           '"base" poses the lower flight at the staging-p0 travel (state ramp_down_lower_out), "cand" at the proposed travel (state ramp_down_lower_touch of data/placements.json). views/raw holds the unannotated 1280 x 720 frames.'},
          open(j(BLD, 'data', 'render-report.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
SCRIPTS = ['t1_make.py', 't1_shots_base.json', 't1_shots_cand.json', 't1_package.py', 'b4_common.py', 'b4_build_bl.py', 'runjob4.py', 'b2_kit.py', 'b2_shape.py', 'tl_geo.py', 'k6_fbxio.py']; os.makedirs(SRCD)
for f in SCRIPTS: shutil.copy2(j(S, f), j(BLD, 'source', f)); shutil.copy2(j(S, f), j(SRCD, f))
for dst in (j(BLD, 'README.md'), j(BLD, 'source', 'README-b4-g1a.md'), j(SRCD, 'README-b4-g1a.md')): shutil.copy2(j(S, 'README-b4-g1a.md'), dst)
assert not any('__pycache__' in dp for dp, dn, fn in os.walk(BLD)); rows = []
for dp, dn, fn in os.walk(BLD):
    for f in fn:
        p = j(dp, f); rel = os.path.relpath(p, BLD).replace('\\', '/')
        if rel != 'SHA256SUMS.txt': rows.append((rel, sha(p)))
rows.sort(); open(j(BLD, 'SHA256SUMS.txt'), 'w', encoding='utf-8', newline='\n').write(''.join('%s  %s\n' % (h, r) for r, h in rows)); os.rename(BLD, PKG); S256 = sha(j(PKG, 'SHA256SUMS.txt'))
H = {'schema': 'tl26-handoff/1', 'task': 'TL26-BATCH-04 group 1, addendum: travel of the lower flight of the port boarding ramp 102.3 -> 107.5 cm so that the wear shoe touches the ground', 'author': 'Claude',
     'request': {'userMessage': '2026-11-26', 'decision': 'the user chose to let the landing end touch the ground', 'over': REL + 'candidate-b4-g1-boarding-ramp', 'contract': 'none'}, 'flags': {'installed': False, 'unrealVerified': False, 'gpuVerified': False}, 'bases': BASES,
     'deliver': {'package': REL + NAME, 'sha256sums': S256, 'files': len(rows) + 1, 'source': REL + SRC}, 'replace': [], 'add': [], 'fbx': {'none': 'no FBX in this package', 'use': CK['info']['unchanged']['fbx']},
     'mechanisms': {'proposal': 'data/mechanism-proposal.json', 'change': [{'field': c['field'], 'from': c['from'], 'to': c['to']} for c in MP['change']], 'unchanged': MP['unchanged'], 'note': 'staging-p0/data/mechanisms.json is frozen and not edited here; engineering applies the two values'},
     'collision': 'unchanged (86 boxes)', 'landing': MP['landing'], 'checks': {'passed': CK['passed'], 'total': CK['total'], 'file': 'data/check.json', 'list': CK['checks']},
     'caveats': ['line contact: the wear shoe meets the ground along the lower edge of its tip', 'the ground is the plane Z -205', 'no drive, lock or buffer for the lower flight', 'all images are Blender CPU previews with the P0 package preview lights; not client lighting'],
     'engineering': ['set extendCm of boarding_ramp to 107.5 and the t1 transform of SM_TL26_BoardingRampLower as in data/mechanism-proposal.json; nothing to re-import',
                     'repeat the travel sweep 0..107.5 cm with the door down: expected crossings 0, 0.19 cm over the upper tread, tip 0.02 cm over the ground plane, rails 41 cm under the lips',
                     'normal-client captures at 720p / 1080p from r2-ramp-foot and from (880, -800, -43) -> (790, -700, -190), hfov 60']}
json.dump(H, open(HOFF, 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1); print('B4_PACKAGE_OK', S256, len(rows) + 1)
