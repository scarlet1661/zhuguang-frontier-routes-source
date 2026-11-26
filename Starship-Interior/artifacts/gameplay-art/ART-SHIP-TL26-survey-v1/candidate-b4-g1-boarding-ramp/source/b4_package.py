# ART-SHIP-TL26 TL26-BATCH-04 (Claude): package one group increment in <pkg>.building, SHA256SUMS, rename (freeze once); writes the sibling source
# directory and the handoff file. Adds data/replacement.json (reissued parts: what replaces what, base files and SHA, rollback; new parts: node, slot,
# authored pose, mechanism), captioned copies of the renders (before or candidate, grey model or material preview, "CPU preview" on every image),
# side-by-side before | candidate pairs at original size and sheets of grey views. Derived from b3_package.py of batch 03 (same rules).
# Usage: python -B b4_package.py <scratch dir> <work dir> <package config json>
import sys, os, json, hashlib, shutil
sys.dont_write_bytecode = True
from PIL import Image, ImageDraw, ImageFont
S, WORK, CFGP = sys.argv[1:4]; j = os.path.join; jl = lambda p: json.load(open(p, encoding='utf-8')); CFG = jl(CFGP); sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
ART = r'C:\Users\A\Documents\ChatGPT\游戏\Starship-Interior\artifacts\gameplay-art\ART-SHIP-TL26-survey-v1'; REL = 'Starship-Interior/artifacts/gameplay-art/ART-SHIP-TL26-survey-v1/'; PKG = j(ART, CFG['name']); BLD = PKG + '.building'; SRCD = j(ART, CFG['source']); HOFF = j(ART, CFG['handoff'])
assert not os.path.exists(PKG) and not os.path.exists(SRCD) and not os.path.exists(HOFF), 'frozen package, source or handoff exists'
if os.path.exists(BLD): shutil.rmtree(BLD)
for d in ('fbx', 'blend', 'data', 'views', 'views/raw', 'source'): os.makedirs(j(BLD, *d.split('/')))
CK = jl(j(WORK, 'data', 'check.json')); GJ = jl(j(WORK, 'data', 'group.json')); BR = jl(j(WORK, 'data', 'build-report.json')); assert CK['passed'] == CK['total'], 'checks'; FB = CK['info']['fbx']; assert set(FB) == set(GJ['reissue']), 'check.json does not cover every FBX'
for part in GJ['reissue']: assert sha(j(WORK, 'fbx', part + '.fbx')) == FB[part]['candidate']['sha256'], ('check.json is not from this FBX', part); shutil.copy2(j(WORK, 'fbx', part + '.fbx'), j(BLD, 'fbx', part + '.fbx'))
assert sorted(os.listdir(j(WORK, 'fbx'))) == sorted(p + '.fbx' for p in GJ['reissue'])
shutil.copy2(j(WORK, 'blend', CFG['blend'] + '.blend'), j(BLD, 'blend', CFG['blend'] + '.blend'))
for f in ['group.json', 'check.json', 'build-report.json', 'pieces.npz'] + CFG.get('dataFiles', []): shutil.copy2(j(WORK, 'data', f), j(BLD, 'data', f))
BASES = {k: {'package': REL + k, 'sha256sums': sha(j(ART, k, 'SHA256SUMS.txt')), 'commit': v} for k, v in CFG['bases'].items()}
for k in CFG['bases']:                                            # the base packages are untouched
    bad = [f for h, f in (l.rstrip('\n').split('  ', 1) for l in open(j(ART, k, 'SHA256SUMS.txt'), encoding='utf-8')) if f.startswith('fbx/') and sha(j(ART, k, *f.split('/'))) != h]; assert not bad, (k, bad)
t0 = sum(v['trianglesBase'] for v in GJ['reissue'].values()); t1 = sum(v['triangles'] for v in GJ['reissue'].values()); OLD = [p for p, v in GJ['reissue'].items() if v['base'] != 'new part']; NEW = [p for p, v in GJ['reissue'].items() if v['base'] == 'new part']; PN = CFG['partNotes']; assert set(NEW) <= set(PN), set(NEW) - set(PN)
REP = {'schema': 'tl26-replacement/3', 'batch': 'TL26-BATCH-04', 'group': GJ['group'], 'items': GJ['items'], 'bases': BASES,
       'replace': [{'part': p, 'node': p, 'candidate': {'file': 'fbx/%s.fbx' % p, 'sha256': FB[p]['candidate']['sha256'], 'triangles': FB[p]['candidate']['triangles']}, 'base': FB[p]['base'], 'inheritsFrom': GJ['reissue'][p]['base'], 'rollback': 'import the base file again under the same asset name',
                    'dropped': GJ['reissue'][p]['droppedPieces'], 'newPieces': GJ['reissue'][p]['newPieces'], 'polygonsEqualToBase': FB[p]['polygonsEqualToBase'], 'rebuiltIdentical': FB[p].get('rebuiltIdentical', 0), 'cumulative': CFG.get('cumulative', {}).get(p, 'first reissue of this part')} for p in OLD],
       'add': [{'part': p, 'node': p, 'candidate': {'file': 'fbx/%s.fbx' % p, 'sha256': FB[p]['candidate']['sha256'], 'triangles': FB[p]['candidate']['triangles']}, 'slot': FB[p]['slot'], 'uvLayers': FB[p]['uvLayers'], 'parent': 'ship root, identity (Lcl Rotation 0, 0, 180 as every part)',
                'rollback': 'remove the asset; it replaces nothing' + (' (' + PN[p]['rollbackNote'] + ')' if PN[p].get('rollbackNote') else ''), **{k: v for k, v in PN[p].items() if k != 'rollbackNote'}} for p in NEW],
       'bindings': {'reissued': 'no difference: node at the ship origin (Lcl Rotation 0, 0, 180), single slot, UV layers UVMap + UV1', 'new': 'same node convention, same single slot MI_TL26_Surface, same two UV layers; poses in data/placements.json (4x4 ship-frame transforms on the part as authored)',
                    'slots': {p: FB[p]['slot'] for p in GJ['reissue']}, 'textures': 'no new texture or swatch', 'materials': 'no new material'},
       'mechanisms': CFG['mechanisms'], 'collision': CFG['collision'], 'triangles': {'reissuedPartsBase': t0, 'reissuedAndNewParts': t1, 'delta': t1 - t0, 'perPart': {p: {'base': v['trianglesBase'], 'candidate': v['triangles']} for p, v in GJ['reissue'].items()}, 'shipBefore': CFG['shipTrianglesBefore'], 'ship': CFG['shipTrianglesBefore'] + t1 - t0},
       'flags': {'installed': False, 'unrealVerified': False, 'gpuVerified': False}}
json.dump(REP, open(j(BLD, 'data', 'replacement.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
FONT = ImageFont.truetype(r'C:\Windows\Fonts\msyh.ttc', 21); RAW = j(WORK, 'views', 'raw'); REN = []; BAR = 40; TITLE = CFG['titles']; WHO = {'base': '改前', 'cand': '候选'}
for f in sorted(os.listdir(RAW)):
    if f.startswith('render-report'): REN += jl(j(RAW, f))['renders']
CAP = {}
for r in REN:
    f = r['file']; name, kind, tag = f[len('B4_'):-4].rsplit('_', 2); assert name in TITLE, name; shutil.copy2(j(RAW, f), j(BLD, 'views', 'raw', f)); im = Image.open(j(RAW, f)).convert('RGB'); k = '灰模' if kind == 'grey' else '材质预览'
    o = Image.new('RGB', (im.width, im.height + BAR), (24, 26, 30)); o.paste(im, (0, BAR)); ImageDraw.Draw(o).text((10, 7), '听澜 TL-26 · %s · %s · %s · CPU 预览（非客户端实拍）' % (TITLE[name], WHO[tag], k), fill=(255, 214, 120) if kind == 'mat' else (230, 230, 230), font=FONT)
    o.save(j(BLD, 'views', f)); CAP[(name, kind, tag)] = o; r['title'] = TITLE[name]
assert len(CAP) == len(REN) and all(n in {k[0] for k in CAP} for n in TITLE), [n for n in TITLE if n not in {k[0] for k in CAP}]
assert len([f for f in os.listdir(RAW) if f.endswith('.png')]) == len(REN), 'a render without a report entry'
for name in CFG['pairs']:                                         # before | candidate at original size
    a, b = CAP[(name, 'mat', 'base')], CAP[(name, 'mat', 'cand')]; o = Image.new('RGB', (a.width + b.width + 8, a.height), (24, 26, 30)); o.paste(a, (0, 0)); o.paste(b, (a.width + 8, 0)); o.save(j(BLD, 'views', 'B4_pair_%s.png' % name))
for fn, names in CFG['sheets'].items():
    g = [CAP[(n, 'grey', 'cand')] for n in names]; w, h = g[0].size; o = Image.new('RGB', (2 * w + 8, ((len(g) + 1) // 2) * (h + 8) - 8), (24, 26, 30))
    for k, im in enumerate(g): o.paste(im, ((k % 2) * (w + 8), (k // 2) * (h + 8)))
    o.save(j(BLD, 'views', fn))
json.dump({'renders': REN, 'note': 'Blender Cycles CPU previews, 4 threads, 64 samples, AgX exposure 0; before and candidate frames share one script, camera, light set (the P0 preview lights) and exposure. Captions state before / candidate and grey model / material preview; '
           'views/raw holds the unannotated 1280 x 720 frames. ' + CFG['beforeNote'] + ' Grey views show only the named parts and pieces. "placement" names a state of data/placements.json.'}, open(j(BLD, 'data', 'render-report.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
os.makedirs(SRCD)
for f in CFG['scripts']: shutil.copy2(j(S, f), j(BLD, 'source', f)); shutil.copy2(j(S, f), j(SRCD, f))
for dst in (j(BLD, 'README.md'), j(BLD, 'source', CFG['readme']), j(SRCD, CFG['readme'])): shutil.copy2(j(S, CFG['readme']), dst)
assert not any('__pycache__' in dp for dp, dn, fn in os.walk(BLD))
rows = []
for dp, dn, fn in os.walk(BLD):
    for f in fn:
        p = j(dp, f); rel = os.path.relpath(p, BLD).replace('\\', '/')
        if rel != 'SHA256SUMS.txt': rows.append((rel, sha(p)))
rows.sort(); open(j(BLD, 'SHA256SUMS.txt'), 'w', encoding='utf-8', newline='\n').write(''.join('%s  %s\n' % (h, r) for r, h in rows)); os.rename(BLD, PKG); S256 = sha(j(PKG, 'SHA256SUMS.txt'))
H = {'schema': 'tl26-handoff/1', 'task': CFG['task'], 'author': 'Claude', 'request': {'userMessage': CFG['date'], 'brief': 'the user message itself (no ArtRequests section for this batch at the time of delivery)', 'baseline': 'Starship-Unreal-Lab/Automation/Evidence/TL26Batch03/selection.json (after)', 'referenceCaptures': 'Starship-Unreal-Lab/Automation/Evidence/TL26Batch04Scope/shipping/before/720 and before/inspection-plan.json', 'contract': 'none'},
     'flags': {'installed': False, 'unrealVerified': False, 'gpuVerified': False}, 'bases': BASES, 'deliver': {'package': REL + CFG['name'], 'sha256sums': S256, 'files': len(rows) + 1, 'source': REL + CFG['source']}, 'replace': REP['replace'], 'add': REP['add'], 'bindings': REP['bindings'],
     'mechanisms': REP['mechanisms'], 'collision': REP['collision'], 'triangles': REP['triangles'], 'checks': {'passed': CK['passed'], 'total': CK['total'], 'file': 'data/check.json', 'list': CK['checks']}, 'findings': CFG.get('findings', []), 'caveats': CFG['caveats'], 'engineering': CFG['engineering']}
json.dump(H, open(HOFF, 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1); print('B4_PACKAGE_OK', S256, len(rows) + 1, 'tris', t0, '->', t1, 'ship', REP['triangles']['ship'])
