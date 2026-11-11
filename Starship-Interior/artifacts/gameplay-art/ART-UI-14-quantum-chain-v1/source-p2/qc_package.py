# ART-UI-14 quantum chain staging-p2 (Claude, MAIN442 repairs): packaging. Builds <package>.building, writes field-mapping.json, slate-params.json,
# README.md, manifest.json and SHA256SUMS.txt, verifies, renames. Refuses to overwrite. staging-p0 and staging-p1 are only read.
# Usage: python qc_package.py <游戏 root> <work dir> <package dir>
import sys, os, json, hashlib, shutil
from PIL import Image
ROOT, W, PKG = sys.argv[1:4]; HERE = os.path.dirname(os.path.abspath(__file__)); LAB = os.path.join(ROOT, 'Starship-Unreal-Lab'); sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
jl = lambda p: json.load(open(p, encoding='utf-8')); jd = lambda o, p: json.dump(o, open(p, 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
D = jl(os.path.join(W, 'quantum.json')); CK = jl(os.path.join(W, 'quantum-check.json')); UI14 = os.path.dirname(os.path.normpath(PKG))
assert os.path.basename(os.path.normpath(PKG)) == 'staging-p2' and UI14 == os.path.dirname(HERE) and not os.path.exists(PKG); BLD = PKG + '.building'; assert not os.path.exists(BLD)
req = open(os.path.join(LAB, 'Docs', 'ArtRequests.md'), encoding='utf-8').read(); top = req[req.index('## MAIN'):req.index('## MAIN', req.index('## MAIN') + 1)]; assert 'UI14' in top or 'ART-UI-14' in top or 'MAIN442' in top, 'the top MAIN section changed: read it again\n' + top[:400]
for name, v in D['previous'].items():
    d = os.path.join(UI14, name); assert sha(os.path.join(d, 'SHA256SUMS.txt')) == v['sha256'], name
    for l in open(os.path.join(d, 'SHA256SUMS.txt'), encoding='utf-8'): h, f = l.rstrip('\n').split('  ', 1); assert sha(os.path.join(d, f.replace('/', os.sep))) == h, (name, f)
assert CK['passed'] == CK['total'] and not CK['errors']
for d in ('frames/720', 'frames/1080', 'marks', 'source'): os.makedirs(os.path.join(BLD, *d.split('/')))
for r, size in ((720, (1280, 720)), (1080, (1920, 1080))):
    assert os.listdir(os.path.join(W, 'frames', str(r))) == ['k01-flight-page-route-overview.png']; p = os.path.join(W, 'frames', str(r), 'k01-flight-page-route-overview.png'); assert Image.open(p).size == size; shutil.copyfile(p, os.path.join(BLD, 'frames', str(r), 'k01-flight-page-route-overview.png'))
P1 = os.path.join(UI14, 'staging-p1')
for f in sorted(os.listdir(os.path.join(W, 'marks'))): shutil.copyfile(os.path.join(W, 'marks', f), os.path.join(BLD, 'marks', f)); assert sha(os.path.join(BLD, 'marks', f)) == sha(os.path.join(P1, 'marks', f)), ('marks must equal the accepted staging-p1 marks', f)
for f in ('quantum-sample.html', 'quantum.json', 'quantum-check.json'): shutil.copyfile(os.path.join(W, f), os.path.join(BLD, f))
SRCF = ['fixture.json', 'adapter.js', 'qc_prep.py', 'qc_build.py', 'quantum.template.html', 'qc_shots.js', 'qc_package.py', 'README-p2.md']
for f in SRCF: shutil.copyfile(os.path.join(HERE, f), os.path.join(BLD, 'source', f))
for f in ('fixture.json', 'adapter.js'): shutil.copyfile(os.path.join(HERE, f), os.path.join(BLD, f))
A = D['anchors']; at = lambda k: '%s:%d' % (A[k]['file'].split('/')[-1], A[k]['line']); SP = D['servicePanel']; MK = jl(os.path.join(W, 'marks', 'mark-geometry.json'))
jd({'schema': 'ui14-p2-field-mapping/1', 'changesAgainstP1': 'only the rows below; every other row of staging-p1/field-mapping.json still applies',
    'E442-01': [{'output': 'docked', 'from': 'ui.docked === true', 'installedField': 'WFUI225::FSnapshot.Docked', 'source': at('dockedAndModeId'), 'missing': 'treated as not docked; no command is offered'}, {'output': 'modeId, mode outside a stellar transfer', 'from': 'ui.modeId, ui.mode', 'installedField': 'ModeId, Mode', 'note': 'the transit word table is used only while HasTransit is true'},
                {'output': 'actions.c in local flight', 'from': 'ui.travelCaption, ui.travelEnabled', 'installedField': 'TravelCaption and the installed travel guard', 'source': at('compactTravel')}, {'input': 'snapshot.HasTransit', 'meaning': 'a stellar transfer exists; never a docking flag'}],
    'E442-02': [{'output': 'strip', 'rule': 'null when QuantumLegCount is 0 or there is no transfer'}, {'output': 'overview.nodes', 'rule': 'the two ports only when no leg count is known'}, {'output': 'current leg', 'rule': 'only when 0 <= QuantumLegIndex < QuantumLegCount; otherwise none'}, {'output': 'eta', 'rule': 'ceil(ui.eta) only for a finite number >= 0 while navigation runs the transfer; otherwise -1 (hidden)'}],
    'E442-03': [{'element': 'service panel', 'geometry': SP, 'source': [at('panelWidth'), at('panelScroll')]}, {'element': 'destination buttons', 'rule': 'only while docked', 'source': at('destinationsOnlyDocked')}, {'element': '· 量子 N 秒 on a destination button', 'from': 'WFRoutePreview::Query(...).quantumSeconds, rounded up; charge + cruise + exit', 'source': [at('placeButtons'), at('routeRowSeconds')], 'sample': 'fixture values are null, so nothing is drawn'}],
    'decisions': [{'answer': 5, 'done': 'preQuantumPhase removed; X shown from ui.showBrake (ShowBrake) and enabled only from ui.canStop; Interrupted only when the input carries the cue', 'source': at('compactBrake'), 'missingField': 'a single read-only canStop snapshot does not exist yet'}, {'answer': 6, 'done': 'marks unchanged, byte-equal to staging-p1/marks'}],
    'receiptAnswers': D['answers'], 'sourceStatus': D['sourceStatus'], 'anchors': A}, os.path.join(BLD, 'field-mapping.json'))
jd({'schema': 'ui14-p2-slate-params/1', 'changesAgainstP1': 'the flight page block; instrument, chase plate, marks and motion rows of staging-p1/slate-params.json still apply (without the 对准 / 就绪 suffix)', 'servicePanel': SP, 'marks': MK,
    'flightPage': {'unit': 'Slate units (SU) inside the 352 SU inner width', 'collapseButton': {'height': 34, 'gapBelow': 8, 'onlyInFlight': True}, 'tabs': {'rows': 2, 'columns': 3, 'height': 34, 'rowPitch': 38, 'text': 18}, 'destinationLine': {'height': 36, 'text': 22, 'onlyDocked': True},
                   'placeButton': {'height': 30, 'pitch': 33, 'text': 17, 'onlyDocked': True, 'suffix': ' · 量子 N 秒 when quantumSeconds is a finite number >= 0'},
                   'overview': {'frame': {'stroke': 'rule', 'strokeWidth': 2, 'paddingTop': 7, 'paddingBottom': 7}, 'row': {'height': 34, 'markSide': 16, 'markX': 14, 'labelX': 42, 'portText': 22, 'legText': 18}, 'connector': {'x': 22, 'stroke': 2, 'dash': [4, 5], 'dashedWhenNextIs': 'next'}, 'maxRows': 6, 'clickable': False},
                   'travelButton': {'height': 36, 'gapAbove': 12, 'text': 19}, 'heightCheck': 'six overview rows while in flight end above the bottom 100 SU margin of the scrolling container'},
    'compactActions': {'width': 216, 'right': 32, 'top': 32, 'rowHeight': 36, 'pitch': 42, 'text': 19, 'note': 'the installed column is auto-sized; 216 is schematic'}}, os.path.join(BLD, 'slate-params.json'))
open(os.path.join(BLD, 'README.md'), 'w', encoding='utf-8', newline='\n').write(open(os.path.join(HERE, 'README-p2.md'), encoding='utf-8').read().replace('\r\n', '\n'))
ref = lambda pkg, f: {'path': 'Starship-Interior/artifacts/gameplay-art/ART-UI-14-quantum-chain-v1/%s/%s' % (pkg, f), 'sha256': sha(os.path.join(UI14, pkg, f.replace('/', os.sep)))}
reuse = [ref('staging-p1', 'frames/%d/%s.png' % (r, n)) for r in (720, 1080) for n in ('k02-seat-quantum-braking', 'k03-chase-long-chain-folded')] + [ref('staging-p0', 'frames/%d/%s.png' % (r, n)) for r in (720, 1080) for n in ('k01-seat-departure-align', 'k02-seat-chain-auto-continue', 'k03-chase-exit-approach')] + [ref('staging-p0', 'resource-bindings.json')]
jd({'package': 'ART-UI-14-quantum-chain-v1/staging-p2', 'task': 'MAIN442 repairs E442-01 (docking from ui.docked), E442-02 (unknown chain, invalid index, null eta), E442-03 (service panel 380 SU, read-only in flight)', 'review': D['review'], 'probes': D['probes'], 'previous': D['previous'], 'gameplayEnabled': False,
    'entry': 'quantum-sample.html', 'adapter': 'adapter.js', 'newFrames': {'720': ['k01-flight-page-route-overview.png'], '1080': ['k01-flight-page-route-overview.png']}, 'supersedes': [ref('staging-p1', 'frames/%d/k01-flight-page-route-overview.png' % r) for r in (720, 1080)], 'reusedByPath': reuse,
    'checks': '%d/%d' % (CK['passed'], CK['total']), 'newModels': 0, 'newTextures': 0, 'video': False, 'sourceStatus': D['sourceStatus'], 'sourceFiles': {f: sha(os.path.join(BLD, 'source', f)) for f in SRCF}, 'attempts': {'used': 1, 'allowed': 2}, 'unrealVerified': False, 'gpuVerified': False, 'installed': False}, os.path.join(BLD, 'manifest.json'))
files = sorted(os.path.relpath(os.path.join(d, f), BLD).replace(os.sep, '/') for d, _, fs in os.walk(BLD) for f in fs)
open(os.path.join(BLD, 'SHA256SUMS.txt'), 'w', encoding='utf-8', newline='\n').write(''.join('%s  %s\n' % (sha(os.path.join(BLD, f.replace('/', os.sep))), f) for f in files))
os.rename(BLD, PKG); print('QC_PACKAGE_OK', len(files) + 1, 'files', 'SHA256SUMS', sha(os.path.join(PKG, 'SHA256SUMS.txt')))
