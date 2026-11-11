# ART-UI-14 quantum chain staging-p2 (Claude, MAIN442 repairs): data step. Installed layout facts and texture references come from the frozen
# staging-p1 (verified against its SHA list). Working-source anchors are looked up by string and recorded as found / line; nothing is fatal but a
# missing anchor, which stops the build so the affected binding is read again.
# Usage: python qc_prep.py <游戏 root> <work dir>
import sys, os, json, hashlib
ROOT, W = sys.argv[1:3]; HERE = os.path.dirname(os.path.abspath(__file__)); LAB = os.path.join(ROOT, 'Starship-Unreal-Lab'); SRC = 'Plugins/WayfarerRuntime/Source/WayfarerRuntime/'
lab = lambda rel: os.path.join(LAB, *rel.replace('\\', '/').split('/')); sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest(); jl = lambda p: json.load(open(p, encoding='utf-8'))
REVP = 'Docs/ArtContracts/ART-UI-14-quantum-chain-main442-review.json'; REV = jl(lab(REVP)); UI14 = os.path.dirname(HERE); PREV = {}
for name, want in (('staging-p0', '4ab0c17f96735bcae0fcefac56f387f5c14269636d41378ba18d90991694c0ea'), ('staging-p1', REV['packageSha256sums'])):
    d = os.path.join(UI14, name); assert sha(os.path.join(d, 'SHA256SUMS.txt')) == want, name
    for l in open(os.path.join(d, 'SHA256SUMS.txt'), encoding='utf-8'): h, f = l.rstrip('\n').split('  ', 1); assert sha(os.path.join(d, f.replace('/', os.sep))) == h, (name, f)
    PREV[name] = {'path': 'Starship-Interior/artifacts/gameplay-art/ART-UI-14-quantum-chain-v1/%s/SHA256SUMS.txt' % name, 'sha256': want, 'status': 'frozen, only read'}
Q1 = jl(os.path.join(UI14, 'staging-p1', 'quantum.json'))
for t in Q1['textures'].values(): assert sha(os.path.join(ROOT, *t['path'].split('/'))) == t['sha256'], t['path']
PRB = 'Automation/Evidence/Quantum442/adapter-probes.json'; assert sha(lab(PRB)) == REV['independentEvidenceSHA']
STATUS = {rel.replace('\\', '/'): {'receiptSha256': h, 'currentSha256': sha(lab(rel)), 'same': sha(lab(rel)) == h} for rel, h in REV['sourceHashes'].items()}
HUD, I225 = SRC + 'Private/WayfarerClientHUD.cpp', SRC + 'Private/WayfarerInterface225.cpp'
WANT = [('panelWidth', HUD, 'Root->AddSlot().HAlign(HAlign_Right).VAlign(VAlign_Top).Padding(32)[SNew(SBox).WidthOverride(380)[SNew(SBorder).BorderImage(Theme->Brush(TEXT("panel"))).Padding(14)[Body]]];'),
        ('panelScroll', HUD, 'Root->AddSlot().HAlign(HAlign_Right).VAlign(VAlign_Fill).Padding(32,32,32,100)[SNew(SBox).WidthOverride(380)'), ('destinationsOnlyDocked', HUD, 'if(!G.Flight.State.Dock.IsEmpty()){'),
        ('pageExplanation', HUD, 'if(B(Selected,"valid"))Disclosure(Body,TEXT("route-plan"),TEXT("ⓘ 航程说明"),WFRoutePreview::Detail(Selected));'), ('placeButtons', HUD, 'Cmd(Body,Place.Name+(Here?TEXT(" · 当前停靠"):TEXT(" · ")+WFUI225::RouteRow('),
        ('compactBrake', HUD, 'if(ShowBrake())Cmd(Actions,TEXT("制动 · X"),TEXT("stop"));'), ('compactTravel', HUD, 'if(!UI.Auto)Cmd(Actions,UI.TravelCaption+TEXT(" · C"),TEXT("travel"),'),
        ('dockedAndModeId', I225, 'R.Auto=F.Cruise||F.Docking;R.ModeId=R.Docked?'), ('routeRowSeconds', I225, 'TEXT(" · 量子 %.0f 秒"),FMath::CeilToDouble(N(P,"quantumSeconds"))')]
A = {}
for key, rel, s in WANT: t = open(lab(rel), encoding='utf-8').read(); A[key] = {'file': rel, 'text': s, 'found': s in t, 'line': t[:t.index(s)].count('\n') + 1 if s in t else None}
missing = [k for k, v in A.items() if not v['found']]; assert not missing, ('anchor not found in the working source: read the binding again', missing)
FX = jl(os.path.join(HERE, 'fixture.json'))
D = {'task': 'ART-UI-14 quantum chain staging-p2 (MAIN442 repairs E442-01 / 02 / 03)', 'review': {'path': 'Starship-Unreal-Lab/' + REVP, 'sha256': sha(lab(REVP))}, 'probes': {'path': 'Starship-Unreal-Lab/' + PRB, 'sha256': sha(lab(PRB))}, 'gameplayEnabled': False,
     'previous': PREV, 'installed': Q1['installed'], 'textures': Q1['textures'], 'fixture': FX, 'servicePanel': {'outerSU': 380, 'innerSU': 352, 'rightSU': 32, 'topSU': 32, 'paddingSU': 14, 'scale': 'the installed DPI scale; drawn at one SU = one pixel at 1080p', 'source': [A['panelWidth']['file'].split('/')[-1] + ':%d' % A['panelWidth']['line']]},
     'answers': REV['answers'], 'sourceStatus': STATUS, 'anchors': A}
os.makedirs(W, exist_ok=True); json.dump(D, open(os.path.join(W, 'quantum.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
print('QC_PREP anchors', len(A), '| source files moved since the receipt:', [k.split('/')[-1] for k, v in STATUS.items() if not v['same']])
