# ART-UI-14 quantum chain staging-p1 (Claude, MAIN440): data step. The installed layout facts and the texture references are taken from the frozen
# staging-p0 (verified against its SHA list). The MAIN440 source is working source, not a released ABI: each anchor is looked up in the current file
# and recorded as found (with its line) or missing; a moved file hash is recorded, never fatal.
# Usage: python qc_prep.py <游戏 root> <work dir>
import sys, os, json, hashlib
ROOT, W = sys.argv[1:3]; HERE = os.path.dirname(os.path.abspath(__file__)); LAB = os.path.join(ROOT, 'Starship-Unreal-Lab'); SRC = 'Plugins/WayfarerRuntime/Source/WayfarerRuntime/'
lab = lambda rel: os.path.join(LAB, *rel.split('/')); sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest(); jl = lambda p: json.load(open(p, encoding='utf-8'))
CONP = 'Docs/ArtContracts/ART-UI-14-quantum-chain-main440.json'; CON = jl(lab(CONP)); UI14 = os.path.dirname(HERE); P0 = os.path.join(UI14, 'staging-p0')
assert sha(os.path.join(P0, 'SHA256SUMS.txt')) == CON['baseline']['manifestSHA256']
for l in open(os.path.join(P0, 'SHA256SUMS.txt'), encoding='utf-8'): h, f = l.rstrip('\n').split('  ', 1); assert sha(os.path.join(P0, f.replace('/', os.sep))) == h, ('staging-p0 changed', f)
Q0 = jl(os.path.join(P0, 'quantum.json'))
for t in list(Q0['textures'].values()) + list(Q0['meshes'].values()): assert sha(os.path.join(ROOT, *t['path'].split('/'))) == t['sha256'], t['path']
STATUS = {rel: {'contractSha256': h, 'currentSha256': sha(lab(rel)), 'same': sha(lab(rel)) == h} for rel, h in CON['sourceHashes'].items()}
H, TP, VS, RP, HUD = SRC + 'Public/WayfarerTransitPresentation.h', SRC + 'Private/WayfarerTransitPresentation.cpp', SRC + 'Private/WayfarerFlightVisualState.cpp', SRC + 'Private/WayfarerRoutePreview.cpp', SRC + 'Private/WayfarerClientHUD.cpp'
WANT = [('quantumPhaseField', H, 'FString QuantumPhase;'), ('legIndexCount', H, 'int32 QuantumLegIndex=-1,QuantumLegCount=0;'), ('legProgress', H, 'double QuantumLegProgress=0,QuantumLegRemainingSeconds=0;'),
        ('quantumPhaseRule', TP, 'R.QuantumPhase=WFQuantumNavigation::InQuantum(P,S)?TEXT("cruise"):R.Phase;'), ('brakingControl', TP, 'R.Control=P.RapidQuantum&&R.Phase==TEXT("braking")?TEXT("braking"):S.Running?TEXT("navigation"):TEXT("manual");'),
        ('showQuantumFromEffectPhase', TP, 'R.ShowQuantum=Healthy&&Quantum(R.QuantumPhase);'), ('legFieldsSet', TP, 'R.QuantumLegIndex=Leg.Index;R.QuantumLegCount=Leg.Count;'),
        ('mixerEffectPhase', VS, 'const auto& Phase=S.QuantumPhase.IsEmpty()?S.Phase:S.QuantumPhase;'), ('mixerCharge', VS, 'if(Phase==TEXT("charge")){Ring=FMath::Pow(P,1.5);Motes=FMath::SmoothStep(.1,.9,P);Sheath=.35*P;}'), ('mixerCruise', VS, 'else if(Phase==TEXT("cruise")){Sheath=Streaks=1;}'),
        ('mixerExit', VS, 'else{Sheath=FMath::Square(1.-P);Streaks=1.-P;}'), ('mixerCursor', VS, 'const auto Cue=Cursor.Poll(S); Epoch=S.Epoch;View=S.View;'), ('mixerShots', VS, 'ShotDuration=Cue==ECue::CruiseStarted?.8:Cue==ECue::Interrupted?.5:1.;ShotGain=Cue==ECue::CruiseStarted?.6:1.;'),
        ('mixerHeld', VS, 'if(Space.Frozen||S.Suspended)return;'), ('previewLegs', RP, '{"quantumSeconds",Route.Duration()},{"quantumLegs",Route.Points.Num()-1}});'), ('previewAutoWords', RP, 'TEXT("（自动续跳）。")'),
        ('pageTabs', HUD, '{TEXT("route"),TEXT("航行")},{TEXT("orders"),TEXT("委托")},{TEXT("market"),TEXT("贸易")},{TEXT("upgrades"),TEXT("升级")},{TEXT("crew"),TEXT("船员")},{TEXT("ledger"),TEXT("账本")}'),
        ('pageDestinationLine', HUD, 'Line(Body,TEXT("目的地：")+WFEconomy::PortName(G.Flight.Destination),22);'), ('pagePlaceButtons', HUD, 'Cmd(Body,Place.Name+(Here?TEXT(" · 当前停靠"):TEXT(" · ")+WFUI225::RouteRow('),
        ('pageExplanation', HUD, 'if(B(Selected,"valid"))Disclosure(Body,TEXT("route-plan"),TEXT("ⓘ 航程说明"),WFRoutePreview::Detail(Selected));'), ('pageOuterHeader', HUD, 'if(Place.Id==TEXT("outer_hub"))Line(Body,TEXT("外缘矿带"),18);'),
        ('compactServices', HUD, 'Actions->AddSlot().AutoHeight()[Button(TEXT("船务"),[this](){FlightServicesOpen=true;Rebuild();})];'), ('compactTravel', HUD, 'if(!UI.Auto)Cmd(Actions,UI.TravelCaption+TEXT(" · C"),TEXT("travel"),'),
        ('compactBrake', HUD, 'if(ShowBrake())Cmd(Actions,TEXT("制动 · X"),TEXT("stop"));'), ('compactLeave', HUD, 'Cmd(Actions,G.External?TEXT("进入船内 · E"):TEXT("离座 · E"),TEXT("interact"));'), ('pageCollapse', HUD, 'Button(TEXT("收起船务"),')]
A = {}
for key, rel, s in WANT: t = open(lab(rel), encoding='utf-8').read(); A[key] = {'file': rel, 'text': s, 'found': s in t, 'line': t[:t.index(s)].count('\n') + 1 if s in t else None}
missing = [k for k, v in A.items() if not v['found']]
FX = jl(os.path.join(HERE, 'fixture.json')); assert all(len(r['legSeconds']) >= 1 for r in FX['routes'].values())
TE = CON['timingEvidence']; tev = lab(TE['path'])
D = {'task': 'ART-UI-14 quantum chain staging-p1 (MAIN440)', 'contract': {'path': 'Starship-Unreal-Lab/' + CONP, 'sha256': sha(lab(CONP))}, 'gameplayEnabled': False,
     'previous': {'path': 'Starship-Interior/artifacts/gameplay-art/ART-UI-14-quantum-chain-v1/staging-p0/SHA256SUMS.txt', 'sha256': sha(os.path.join(P0, 'SHA256SUMS.txt')), 'status': 'frozen; its six frames, resource-bindings.json and quantum.json are referenced, not repeated'},
     'installed': Q0['installed'], 'textures': Q0['textures'], 'meshes': Q0['meshes'], 'fixture': FX, 'candidateInterface': CON['interface'],
     'timingEvidence': {'contract': {'path': 'Starship-Unreal-Lab/' + TE['path'], 'sha256': sha(tev) if os.path.exists(tev) else None, 'startToLocalGateSeconds': TE['startToLocalGateSeconds'], 'localGateToQuantumSeconds': TE['localGateToQuantumSeconds'], 'limit': TE['limit']},
                        'laterProbe': FX['timingOrigin'], 'authorClaim': 'none: no time in this package is a measurement by the author, and none is shown to the player'},
     'sourceStatus': STATUS, 'anchors': A, 'anchorsMissing': missing}
os.makedirs(W, exist_ok=True); json.dump(D, open(os.path.join(W, 'quantum.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
print('QC_PREP anchors', len(A), 'missing', missing, '| source files moved since the contract:', [k.split('/')[-1] for k, v in STATUS.items() if not v['same']])
