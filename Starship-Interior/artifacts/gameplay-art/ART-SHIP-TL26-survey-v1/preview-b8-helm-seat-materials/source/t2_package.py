# TL26 helm seat B8 material previews (Claude): freeze the preview directory once (<name>.building -> SHA256SUMS -> rename) with views/ (the two A | B figures),
# views/raw/ (the four unannotated frames), data/ (material sets and render reports), source/ and README.md; writes the sibling source directory and the handoff file.
# No FBX: the geometry is the frozen B8 grey model, unchanged.
# Usage: python -B t2_package.py <scratch dir> <work dir>
import sys, os, json, hashlib, shutil
sys.dont_write_bytecode = True
S, WORK = sys.argv[1:3]; j = os.path.join; sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
ART = r'C:\Users\A\Documents\ChatGPT\游戏\Starship-Interior\artifacts\gameplay-art\ART-SHIP-TL26-survey-v1'; REL = 'Starship-Interior/artifacts/gameplay-art/ART-SHIP-TL26-survey-v1/'
NAME, SRC, HO = 'preview-b8-helm-seat-materials', 'source-b8-helm-seat-materials', 'handoff-b8-helm-seat-materials.json'; PKG = j(ART, NAME); BLD = PKG + '.building'; SRCD = j(ART, SRC); HOFF = j(ART, HO)
assert not os.path.exists(PKG) and not os.path.exists(SRCD) and not os.path.exists(HOFF), 'frozen preview, source or handoff exists'
if os.path.exists(BLD): shutil.rmtree(BLD)
for d in ('views', 'views/raw', 'data', 'source'): os.makedirs(j(BLD, *d.split('/')))
B8 = j(ART, 'candidate-b8-helm-seat-grey'); b8sum = sha(j(B8, 'SHA256SUMS.txt')); assert b8sum.startswith('46e24361'), b8sum
bad = [f for h, f in (l.rstrip('\n').split('  ', 1) for l in open(j(B8, 'SHA256SUMS.txt'), encoding='utf-8')) if sha(j(B8, *f.split('/'))) != h]; assert not bad, bad
SH = json.load(open(j(S, 't2_shots.json'), encoding='utf-8')); RAW = j(WORK, 'views', 'raw'); REN = []
for f in sorted(os.listdir(RAW)):
    if f.startswith('render-report'): REN += json.load(open(j(RAW, f), encoding='utf-8'))['renders']
    else: shutil.copy2(j(RAW, f), j(BLD, 'views', 'raw', f))
assert len(REN) == 4 and len([f for f in os.listdir(RAW) if f.endswith('.png')]) == 4
for f in ('T2_pair_walkin_AB.png', 'T2_pair_close_AB.png'): shutil.copy2(j(WORK, 'views', f), j(BLD, 'views', f))
MS = {v: {'materials': SH['matsets'][v]['materials'], 'facesPerGroup': {g: len(fs) for g, fs in SH['matsets'][v]['groups'].items()}} for v in SH['matsets']}
json.dump({'schema': 'tl26-material-preview/1', 'geometry': {'package': REL + 'candidate-b8-helm-seat-grey', 'sha256sums': b8sum, 'commit': '2da02afb', 'fbx': 'fbx/SM_TL26_HelmSeat.fbx b2b24eb2... (unchanged, not reissued)'},
           'palette': 'staging-p0/data/swatches.json zones (sRGB): liner, seat, console, rail, alloy, gasket; one extra deeper rubber for B (sRGB 0.065 / 0.07 / 0.075)', 'sets': MS,
           'groups': 'shell = shell_soft + headrest_shell_soft; pad = cushion_soft + back_pad_soft + headrest_pad_soft; arm = armrest_pad_soft (zone seat); grip_band = armrest_pad_soft (zone rail, between the two grooves); arm_palm (B only) = armrest_pad_soft faces with centre a >= 7 cm (seat frame), the band excluded; metal = neck plate, spine, drum, root plates, uprights; dark = seal ring and bolt heads',
           'flags': {'installed': False, 'unrealVerified': False, 'gpuVerified': False}}, open(j(BLD, 'data', 'material-sets.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
json.dump({'renders': REN, 'note': 'Blender Cycles CPU, 4 threads, 64 samples, AgX; author previews, not client captures. A and B frames of one shot share camera, pose, light, exposure and size; only the seat materials differ.'}, open(j(BLD, 'data', 'render-report.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
shutil.copy2(j(S, 't2_shots.json'), j(BLD, 'data', 't2_shots.json'))
SCRIPTS = ['t2_shots.py', 't2_build_bl.py', 'runjob_t2.py', 't2_figs.py', 't2_package.py', 't1_build_bl.py', 'b5_build_bl.py']
os.makedirs(SRCD)
for f in SCRIPTS: shutil.copy2(j(S, f), j(BLD, 'source', f)); shutil.copy2(j(S, f), j(SRCD, f))
for dst in (j(BLD, 'README.md'), j(BLD, 'source', 'README-b8-materials.md'), j(SRCD, 'README-b8-materials.md')): shutil.copy2(j(S, 'README-b8-materials.md'), dst)
assert not any('__pycache__' in dp for dp, dn, fn in os.walk(BLD))
rows = []
for dp, dn, fn in os.walk(BLD):
    for f in fn: p = j(dp, f); rows.append((os.path.relpath(p, BLD).replace('\\', '/'), sha(p)))
rows.sort(); open(j(BLD, 'SHA256SUMS.txt'), 'w', encoding='utf-8', newline='\n').write(''.join('%s  %s\n' % (h, r) for r, h in rows)); os.rename(BLD, PKG); S256 = sha(j(PKG, 'SHA256SUMS.txt'))
H = {'schema': 'tl26-handoff/1', 'task': 'TL-26 helm seat B8: two material previews (A / B) for the players to choose; no formal material yet', 'author': 'Claude',
     'request': {'userMessage': '2026-11-30: two material previews on the frozen B8 grey model (2da02afb), own directory; A fine woven fabric cushion, matte composite shell, rubber-wrapped armrests; B wipe-clean fine-grain soft pads, the same thin shell, a deeper rubber where the palm actually holds; TL-26 cabin colours, yellow only on the original grip cue; per set the same r2-helm-walk-in and the same front-oblique close view, same exposure, pose and size; two A/B side-by-side images marked as author previews; keep B8 geometry, reuse swivel and sight', 'contract': 'none'},
     'flags': {'installed': False, 'unrealVerified': False, 'gpuVerified': False}, 'geometry': {'package': REL + 'candidate-b8-helm-seat-grey', 'sha256sums': b8sum, 'unchanged': True},
     'deliver': {'package': REL + NAME, 'sha256sums': S256, 'files': len(rows) + 1, 'source': REL + SRC, 'figures': ['views/T2_pair_walkin_AB.png', 'views/T2_pair_close_AB.png']},
     'checks': 'geometry unchanged, so the B8 results stand: 81 swivel poses without contact (nearest console 33.1 cm), station 35.6 cm, sampling-zone sight 78 / 81 (candidate-b8-helm-seat-grey/data/check.json)',
     'engineering': ['nothing to import: previews only; after the players choose A or B the formal material (swatch zones or a seat material instance) follows on the B8 geometry']}
json.dump(H, open(HOFF, 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1); print('T2_PACKAGE_OK', S256, len(rows) + 1)
