# ART-WORLD-07 candidate-visible-sign-weight-p0, backup (Claude, MAIN543): read-only map of the EXISTING greenhouse state and update path in the
# Unreal runtime - the exact field, where each phase is written, which callers run on first load / leaving meadow / returning, and the existing
# change-keyed world-sign hook the sign could follow. Every reference is located by an anchor string (file, line, SHA of the file now), so it can be
# re-checked after engineering edits. No rule model, no animation, no image, nothing changed. Usage: python g543_runtime_map.py <out json>
import sys, os, json, hashlib
HERE = os.path.dirname(os.path.abspath(__file__)); GA = os.path.abspath(os.path.join(HERE, '..', '..')); GAME = os.path.abspath(os.path.join(GA, '..', '..', '..'))
PRIV = os.path.join(GAME, 'Starship-Unreal-Lab', 'Plugins', 'WayfarerRuntime', 'Source', 'WayfarerRuntime', 'Private'); OUT = sys.argv[1]
def ref(fname, anchor, nth=1):
    p = os.path.join(PRIV, fname); lines = open(p, encoding='utf-8', errors='replace').read().split('\n'); hits = [i + 1 for i, l in enumerate(lines) if anchor in l]
    assert len(hits) >= nth, (fname, anchor); return {'file': 'Starship-Unreal-Lab/Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private/' + fname, 'line': hits[nth - 1], 'anchor': anchor, 'fileSha256': hashlib.sha256(open(p, 'rb').read()).hexdigest()}
M = {'schema': 'g543-runtime-state-map/1', 'readOnly': True,
     'field': {'path': 'Session.Data().economy.frontier.phase', 'values': ['shortage', 'restoring', 'recovered'], 'missing': 'no economy.frontier object (legacy / non-dynamic economy, or before it is enabled) -> unknown',
               'related': ['economy.frontier.delivered', 'economy.frontier.repair_cycle', 'economy.frontier.opened', 'economy.frontier.booked', 'economy.market.cycle', 'economy.market.last_port']},
     'writes': {
         'shortage': {'what': 'EnableFrontier creates the object with phase shortage, delivered 0, opened = market cycle, repair_cycle -1', 'at': ref('WayfarerEconomy.cpp', 'Set(E,"frontier",Make({{"phase","shortage"}'),
                      'callers': [ref('WayfarerEconomy.cpp', 'EnableMarket(E,TEXT("haven"));EnableFrontier(E);'), ref('WayfarerEconomy.cpp', 'EnableMarket(E,Origin);EnableFrontier(E);'), ref('WayfarerEconomy.cpp', 'Kind==TEXT("frontier_open")')]},
         'restoring': {'what': 'Supply(E, n) adds parts; when the 8 parts are complete (Remaining == 0) phase -> restoring and repair_cycle = market cycle', 'at': ref('WayfarerEconomy.cpp', 'Set(F,"phase","restoring")'),
                       'callers': [ref('WayfarerEconomy.cpp', 'Port==TEXT("meadow")&&Good==TEXT("parts")){int32 Used'), ref('WayfarerEconomy.cpp', 'if(Order==TEXT("greenhouse")){'), ref('WayfarerEconomy.cpp', 'Cycle>=I(F,"opened")+6')]},
         'recovered': {'what': 'AdvanceMarket on an arrival that ticks the market: restoring and cycle > repair_cycle -> recovered (so at the first port arrival after the repair cycle, at meadow or elsewhere)', 'at': ref('WayfarerEconomy.cpp', 'Set(F,"phase","recovered")'),
                       'callers': [ref('WayfarerSession.cpp', 'if(Tick&&!WFEconomy::AdvanceMarket(E,NewDock))return false;')]}},
     'moments': {
         'firstLoad': {'what': 'the save (economy incl. frontier) is decoded, flight refreshed, then the world signs are updated once from the loaded state', 'calls': [ref('WayfarerGameRuntime.cpp', 'Game->Session.ReadOnly=Save->ReadOnly;Game->RefreshFlight();'), ref('WayfarerGameRuntime.cpp', 'Stations->UpdateSurfaceSigns(Game->Session.Data());', 1)],
                       'replayGuard': ref('WayfarerEconomy.cpp', 'Has(Replay,"frontier")&&!Equal(Get(E,"frontier"),Get(Replay,"frontier"))'), 'expected': 'the sign shows the saved phase immediately; missing frontier -> hidden'},
         'leaveMeadow': {'what': 'undocking commits the flight with an empty dock; no market tick and no frontier write happen on departure', 'calls': [ref('WayfarerSession.cpp', 'if(!Dock().IsEmpty()&&NewDock.IsEmpty()){FString Note;if(!WFEngineer::Depart(D,Dock(),Note))return false;}')],
                         'expected': 'phase unchanged; the meadow world parts stay loaded (persistent world frame), so the sign keeps its state while away'},
         'return': {'what': 'arriving at a port ticks the market when last_port differs; that tick is the only place restoring -> recovered happens', 'calls': [ref('WayfarerSession.cpp', 'const bool Tick=Has(E,"market")&&S(M(E,"market"),"last_port")!=NewDock;'), ref('WayfarerSession.cpp', 'if(Tick&&!WFEconomy::AdvanceMarket(E,NewDock))return false;')],
                    'expected': 'on return the sign already shows the current phase (it may have turned recovered at an earlier arrival elsewhere, or turns recovered on this arrival)'}},
     'existingHook': {'what': 'every frame the runtime sets Stations->DockedPort, advances the world and calls UpdateSurfaceSigns(Session.Data()); UpdateSurfaceSigns builds a small change key and returns early when nothing changed - the same pattern fits the greenhouse sign (key = missing / shortage / restoring / recovered)',
                      'tick': ref('WayfarerGameRuntime.cpp', 'Stations->DockedPort=Game->Flight.State.Dock;Stations->Advance('), 'pattern': ref('WayfarerSurfaceArt.cpp', 'void AWayfarerWorld::UpdateSurfaceSigns(const Map& State)'),
                      'changeKey': ref('WayfarerSurfaceArt.cpp', 'if(SurfaceSignState==Key||SurfaceSigns.Num()!=UE_ARRAY_COUNT(Signs))return;SurfaceSignState=Key;'), 'declaration': {'file': 'Starship-Unreal-Lab/Plugins/WayfarerRuntime/Source/WayfarerRuntime/Public/WayfarerWorld.h', 'anchor': 'void UpdateSurfaceSigns(const WFData::Map& State);'}},
     'displayTable': {'missingOrUnknown': {'sign': 'all four meshes hidden', 'roofs': 'exported baseline MI_wmat_0017 (dim)'}, 'shortage': {'sign': 'Title + Shortage', 'roofs': 'MI_wmat_0017 (dim)'},
                      'restoring': {'sign': 'Title + Restoring', 'roofs': 'MI_wmat_0017 (dim)'}, 'recovered': {'sign': 'Title + Recovered', 'roofs': 'MI_wmat_0016 (lit)'}},
     'currentGap': 'no runtime code reads economy.frontier.phase for any world visual today (MAIN533 map); the hook above is where engineering would add it. This file proposes no code.',
     'flags': {'installed': False, 'unrealVerified': False, 'gpuVerified': False}}
json.dump(M, open(OUT, 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
for k, v in M['writes'].items(): print(k, v['at']['file'].rsplit('/', 1)[1], v['at']['line'], [(c['file'].rsplit('/', 1)[1], c['line']) for c in v['callers']])
for k, v in M['moments'].items(): print(k, [(c['file'].rsplit('/', 1)[1], c['line']) for c in v['calls']])
print('hook', M['existingHook']['tick']['line'], M['existingHook']['pattern']['line'], M['existingHook']['changeKey']['line'])
