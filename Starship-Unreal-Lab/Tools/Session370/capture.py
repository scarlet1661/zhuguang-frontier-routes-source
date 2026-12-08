"""Capture completion failure and takeover in a test host; ordinary game/saves stay untouched."""
import argparse
import ctypes
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time
import uuid

sys.dont_write_bytecode = True
LAB = Path(__file__).resolve().parents[2]
OUT = LAB / 'Automation/Evidence/Session370'
SOURCE = Path('Plugins/WayfarerRuntime/Source/WayfarerRuntime')
EXE = Path('WayfarerCandidate/Binaries/Win64/WayfarerCandidate-Win64-Shipping.exe')
SHOTS = {
    104: ['worker-completion-failed', 'worker-completion-retried'],
    105: ['worker-completed-reopen-first'],
    106: ['takeover-console-after', 'takeover-completed-console'],
    107: ['takeover-completed-reopen-first'],
}


def read(p):
    return json.loads(p.read_bytes())


def sha(p):
    with p.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def write(p, obj):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(obj, ensure_ascii=False, indent=2), 'utf-8')


def sources():
    return {p.relative_to(LAB/SOURCE).as_posix(): sha(p) for p in (LAB/SOURCE).rglob('*')
            if p.is_file() and p.suffix in ('.cpp', '.inl', '.h', '.cs')}


def native_identity():
    sys.path.insert(0,str(LAB/'Tools/Crew368'))
    import capture as prior
    prior.native_identity()
    assert prior.accepted(prior.OUT/'shipping/720',read(prior.OUT/'shipping/build.json')['sha'],720)
    seed=prior.OUT/'shipping/720/crew368-state-107.json'
    data=read(seed)
    assert data['ship_drive']['field_job']['actor']=='engineer'
    assert data['ship_drive']['field_job']['phase']=='isolate'
    return seed

def edit_source(name, raw):
    if name=='WayfarerCrew368Audit.inl':
        return (LAB/'Tools/Session370/finish.inl').read_bytes()
    text=raw.decode('utf-8-sig').replace('\r\n','\n')
    old='||Phase==103||Phase==104){'
    assert text.count(old)==1
    text=text.replace(old,'||Phase==103||Phase==104||Phase==106){')
    old='if(Phase==104){FString Fixture;'
    assert text.count(old)==1
    text=text.replace(old,'if(Phase==104||Phase==106){FString Fixture;')
    return text.encode('utf8')


def build():
    native_identity()
    sys.path.insert(0, str(LAB/'Tools/Patrol334'))
    import flight_audit as builder
    builder.OUT = OUT/'shipping'
    builder.OUT.mkdir(parents=True, exist_ok=True)
    assert not (builder.OUT/'build.json').exists(), 'Keep prior candidate immutable'
    builder.build(prepare=native_identity, audit=LAB/SOURCE/'Private/WayfarerPatch323Audit.inl',
                  edit_names={'WayfarerCrew368Audit.inl','WayfarerPackageAudit.cpp'}, edit_source=edit_source, marker='session370 isolated continuation at haven')


def accepted(result, digest, height):
    if not (result/'status.json').is_file():
        return False
    r = read(result/'status.json')
    if not (r['passed'] and r['sha256']==digest and r['height']==height and r['phases']==list(SHOTS)
            and r['pid'] is None and r['nativeWindows']==0 and not r['osInput'] and not r['personalSaveAccessed']):
        return False
    images = read(result/'originals.json')
    assert set(images)=={n+'.png' for names in SHOTS.values() for n in names}
    previous = None
    for phase, names in SHOTS.items():
        report = read(result/f'phase-{phase}.json')
        assert report['passed'] and report['phase']==phase and report['actualPackagedClient']
        assert not report['nativeWindow'] and not report['personalSaveAccessed']
        p = report['presentationMetrics']
        assert [s['file'] for s in p['samples']]==[n+'.png' for n in names]
        fixed_view = r.get('baseVersion') in (501,502,504) and phase in (108,126)
        if (phase in (120,123,126) and not fixed_view) or (phase==127 and r.get("baseVersion") in (435,437,441,448,464,492)):
            assert p["loadedState"]==previous
        if phase in (105,107,109,117):
            assert p['samples'][0]['firstScreen'] and p['samples'][0]['state']==previous
        # MAIN390 is a non-campaign input probe; its following phase starts a
        # fresh synthetic profile, so no state is handed across this boundary.
        if phase==108 and r.get("baseVersion")==668:
            assert p['arrived'] and p['normalEntry'] and p['manualAndResume'] and p['reason']=='returned to hub'
            for image,stock in zip(p['samples'][::2],p['samples'][1::2],strict=True):
                assert stock['file']==image['file'].replace('.png','-stock.png')
                assert all(image[k]==stock[k] for k in ('camera','rotation','fov','exposure','siteRoot','lampDistancesM'))
                close=image['file']=='mouth.png'
                assert image['seated'] and image['external']!=close
                assert len(image['lampDistancesM'])==2 and all((m<300)==close for m in image['lampDistancesM'])
        elif phase==108 and r.get("baseVersion")==661:
            from StarMap581.release661 import validate_chart
            validate_chart(p)
        elif phase==108 and r.get("baseVersion") in (657,692,695):
            assert p['normalEntry'] and p['otherPortAndTransitClear']
            if r['baseVersion'] in (692,695):assert p['lampScoped']
        elif phase==108 and r.get("baseVersion") in (649,650):
            if r["baseVersion"]==650:assert p["hubAutoIndustrialFixed"]
            assert p["normalEntry"] and p["supportOnlyAtHub"] and p["noCollision"]
            assert len(p["samples"])==1 and p["samples"][0]["visible"] and p["samples"][0]["port"]=="outer_hub"
            previous=None
        elif phase==108 and r.get("baseVersion") in (615,618,619,624,637,665,669):
            from RockStation613.desktop_capture import metrics
            metrics(p)
            if r["baseVersion"]>=624:assert p['rimAtBerth'] and p['wallAtBerth']
            if r["baseVersion"] in (637,665,669):assert p['bridgeAtBerth']
        elif phase==108 and r.get("baseVersion")==611:
            from OreBin611.check_frames import metrics
            metrics(p)
        elif phase==108 and r.get("baseVersion")==608:
            from Cabin608.check_frames import metrics
            metrics(p, r["height"])
        elif phase==108 and r.get("baseVersion")==603:
            from Console603.check_frames import metrics
            metrics(p)
        elif phase==108 and r.get("baseVersion")==602:
            from Controls602.check_frames import metrics
            metrics(p)
        elif phase==108 and r.get("baseVersion")==600:
            from Cockpit600.check_frames import metrics
            metrics(p)
        elif phase==108 and r.get("baseVersion")==598:
            from ServiceTools598.check_frames import metrics
            metrics(p)
        elif phase==108 and r.get("baseVersion")==594:
            from Workbay594.check_frames import metrics
            metrics(p)
        elif phase==108 and r.get("baseVersion")==592:
            from Pump592.check_frames import metrics
            metrics(p)
        elif phase==108 and r.get("baseVersion")==591:
            from Workbay591.check_frames import metrics
            metrics(p)
        elif phase==108 and r.get("baseVersion")==589:
            from Workbay589.check_frames import metrics
            metrics(p)
        elif phase==108 and r.get("baseVersion")==588:
            from Hood588.check_frames import metrics
            metrics(p)
        elif phase==108 and r.get("baseVersion")==586:
            from RockEnvironment585.check_frames import metrics
            metrics(p)
        elif phase==108 and r.get("baseVersion")==584:
            from RockMain583.check_frames import metrics
            metrics(p)
        elif phase==108 and r.get("baseVersion")==582:
            from RockC579.check_frames import metrics
            metrics(p)
        elif phase==108 and r.get("baseVersion")==581:
            from StarMap581.check_frames import metrics
            metrics(p)
        elif phase==108 and r.get("baseVersion")==580:
            from Navigation580.check_frames import metrics
            metrics(p)
        elif fixed_view:
            # MAIN501 has independent, read-only observers, not campaign stages.
            assert list(SHOTS)==[phase] and len(p['samples'])==(1 if phase==108 else 4 if r.get('baseVersion')==504 else 3 if r.get('baseVersion')==502 else 2)
            assert p['normalEntry'] and p['passed']
            if phase==108:
                assert p['installedAssets'] and p['meshSwaps']==0
                assert all(s['state']==p['samples'][0]['state'] for s in p['samples'])
            else:
                assert p['noTransactions'] and p['fixedObservers']
                if r.get('baseVersion')==504: assert p['comparisonOnly'] and p['lodsRestored']
            previous = None
        elif phase==108 and r.get('baseVersion') in (535,536):
            assert p['normalEntry'] and p['diagnosticOnly'] and p['naturalNavigationUntilFreeze']
            assert p['fixedObserver'] and p['simulationHeld'] and not p['arrived']
            control,probe=p['samples']
            if r.get('baseVersion')==536: assert control['presentationAligned'] and probe['presentationAligned']
            assert not control['probeEnabled'] and probe['probeEnabled']
            assert control['phase']==probe['phase']=='cruise'
            for key in ('elapsed','camera','rotation','fov','state','fx'):
                assert control[key]==probe[key],key
            depth=p['depthProbe']
            assert depth['depthReady'] and depth['depthPixelGridMatches'] and depth['ignoreScreenPercentage']
            assert depth['viewport']==[height*16//9,height] and depth['depthBufferSize']==depth['viewport']
            assert len(depth['depthSamples'])==6 and all(x['read'] and x['depthCm']>0 for x in depth['depthSamples'])
            previous=None
        elif phase==108 and r.get('baseVersion')==532:
            assert p['normalEntry'] and p['naturalTime'] and p['diagnosticOnly']
            assert len(p['samples'])==1 and p['samples'][0]['phase']=='cruise' and p['samples'][0]['external']
            depth=p['depthProbe']
            assert depth['depthReady'] and depth['depthPixelGridMatches']
            assert depth['viewport']==[height*16//9,height] and depth['depthBufferSize']==depth['viewport']
            assert len(depth['depthSamples'])==6 and all(x['read'] and x['depthCm']>0 for x in depth['depthSamples'])
            previous=None
        elif phase==108 and r.get('baseVersion')==529:
            assert p['normalEntry'] and p['installedAssets'] and len(p['meshes'])==2
            assert {x['id'] for x in p['meshes']}=={'SM_C03_ForwardLiner','SM_C03_StarboardLiner'}
            assert all(x['noCollision'] and x['material'].endswith('MI_C03_Cockpit517_mat_0028.MI_C03_Cockpit517_mat_0028') for x in p['meshes'])
            assert len(p['samples'])==3 and all(x['state']==p['samples'][0]['state'] for x in p['samples'])
            previous=None
        elif phase==108 and r.get('baseVersion')==578:
            from RockMaterial578.check_frames import metrics
            metrics(p)
            previous=None
        elif phase==108 and r.get('baseVersion')==577:
            if p.get('sternSurface'):
                from Surface577.check_stern_frames import metrics
            elif p.get('driveMaterials'):
                from Surface577.check_drive_frames import metrics
            elif p.get('largePanels'):
                from Surface577.check_panels import metrics
            elif p.get('padSupports'):
                from Surface577.check_supports import metrics
            elif p.get('padSurface'):
                from Surface577.check_pad import metrics
            elif p.get('equipment') and len(p.get('samples',[]))==2:
                from Surface577.check_equipment import metrics
            elif p.get('equipment'):
                from Surface577.check_r1 import metrics
            else:
                from Surface577.check import metrics
            metrics(p)
            previous=None
        elif phase==108 and r.get('baseVersion')==576:
            from Foundation574.check import metrics
            metrics(p)
            previous=None
        elif phase==108 and r.get('baseVersion')==571:
            from Environment571.check import metrics
            metrics(p)
            previous=None
        elif phase==108 and r.get('baseVersion')==570:
            assert p['normalEntry'] and p['comparisonOnly'] and p['meshesRestored'] and p['changedParts']==12
            assert len(p['parts'])==12 and all(x['noCollision'] for x in p['parts']) and len(p['samples'])==4
            for i in (0,2):
                before,after=p['samples'][i:i+2];assert not before['after'] and after['after']
                for k in ('camera','rotation','fov','exposure','state','station','outer','lighting'):assert before[k]==after[k],k
            previous=None
        elif phase==108 and r.get('baseVersion')==566:
            assert p['normalEntry'] and p['comparisonOnly'] and p['meshesRestored'] and p['changedParts']==8
            assert len(p['parts'])==8 and all(x['noCollision'] for x in p['parts']) and len(p['samples'])==6
            for i in (0,2,4):
                before,after=p['samples'][i:i+2];assert not before['after'] and after['after']
                for k in ('camera','rotation','fov','exposure','state','station','outer','lighting'):assert before[k]==after[k],k
            previous=None
        elif phase==108 and r.get('baseVersion')==567 and p.get('naturalTime'):
            assert p['normalEntry'] and p['arrived'] and p['route']==['outer_hub','belt_mine','silent_relay','outer_hub']
            assert len(p['samples'])==6 and p['elapsedSimulationSeconds']<=310
            assert all(x['relay']['passed'] for x in p['samples'])
            if OUT.name=='terminal-route-r2':assert all(x['shipInFrame'] for x in p['samples'])
            previous=None
        elif phase==108 and r.get('baseVersion')==567:
            assert p['onlineReached']
            assert p['normalEntry'] and p['comparisonOnly'] and p['meshesRestored'] and p['changedParts']==8
            assert len(p['parts'])==8 and all(x['noCollision'] for x in p['parts']) and len(p['samples'])==6
            for i in (0,2,4):
                before,after=p['samples'][i:i+2];assert not before['after'] and after['after']
                for k in ('camera','rotation','fov','exposure','state','station','outer','lighting','relay'):assert before[k]==after[k],k
            previous=None
        elif phase==108 and r.get('baseVersion')==564:
            assert p['normalEntry'] and p['comparisonOnly'] and p['meshesRestored'] and p['changedParts']==10
            assert len(p['parts'])==10 and all(x['noCollision'] for x in p['parts']) and len(p['samples'])==6
            for i in (0,2,4):
                before,after=p['samples'][i:i+2];assert not before['after'] and after['after']
                for k in ('camera','rotation','fov','exposure','state','station','outer','lighting'):assert before[k]==after[k],k
            previous=None
        elif phase==108 and r.get('baseVersion') in (560,562):
            assert p['normalEntry'] and p['comparisonOnly'] and p['meshesRestored'] and p['changedParts']==15
            assert len(p['parts'])==15 and all(x['noCollision'] for x in p['parts']) and len(p['samples'])==6
            for i in (0,2,4):
                before,after=p['samples'][i:i+2];assert not before['after'] and after['after']
                for k in ('camera','rotation','fov','exposure','state','station','lighting'):assert before[k]==after[k],k
            previous=None
        elif phase==108 and r.get('baseVersion')==558:
            assert p['normalEntry'] and p['comparisonOnly'] and p['meshesRestored']
            assert len(p['parts'])==20 and all(x['noCollision'] for x in p['parts'])
            assert len(p['samples'])==6
            for i in (0,2,4):
                before,after=p['samples'][i:i+2];assert not before['after'] and after['after']
                for k in ('camera','rotation','fov','exposure','state'):assert before[k]==after[k],k
            previous=None
        elif phase==108 and r.get('baseVersion')==550:
            assert p['normalEntry'] and p['comparisonOnly'] and p['privateBCOnly'] and p['materialRestored'] and p['sessionUnchanged']
            assert len(p['samples'])==4
            for i in (0,2):
                before,after=p['samples'][i:i+2];assert not before['candidate'] and after['candidate']
                for k in ('camera','rotation','fov','state'):assert before[k]==after[k],k
            previous=None
        elif phase==108 and r.get('baseVersion') in (546,548,549):
            assert p['normalEntry'] and p['arrived'] and p['readOnlyDisplay'] and p['liveSessionUnchangedDuringViews']
            assert p['stateSnapshotsFromProductionEconomy'] and p['observerStandingViews']
            assert len(p['stateChecks'])==3 and all(x['passed'] for x in p['stateChecks'])
            assert [x['phase'] for x in p['samples']]==['shortage','restoring','recovered']
            assert all(x['state']==p['samples'][0]['state'] for x in p['samples'])
            previous=None
        elif phase==108 and r.get('baseVersion') in (544,545):
            assert p['normalEntry'] and p['comparisonOnly'] and p['meshesRestored'] and p['arrived']
            assert len(p['parts'])==5 and all(x['noCollision'] for x in p['parts'])
            before,after=p['samples'];assert not before['candidate'] and after['candidate']
            for k in ('camera','rotation','fov','state','exposure','distanceMetres'):assert before[k]==after[k],k
            assert 80<=before['distanceMetres']<=100
            previous=None
        elif phase==108 and r.get('baseVersion')==542:
            assert p['normalEntry'] and p['naturalTime'] and p['arrived']
            assert p['routeOrigin']=='haven' and p['routeDestination']=='meadow'
            assert len(p['samples'])==2 and all(x['phase']=='cruise' and x['quantumPhase']=='cruise' for x in p['samples'])
            assert [x['external'] for x in p['samples']]==[False,True]
            assert all(x['fx']['fxVisible']>0 for x in p['samples'])
            previous=None
        elif phase==108 and r.get('baseVersion')==569:
            from Framing569.check import metrics
            metrics(p)
            previous=None
        elif phase==108 and r.get('baseVersion')==539:
            assert p['normalEntry'] and p['naturalTime'] and p['arrived'] and p['cameraInputsPassed']
            assert p['routeOrigin']=='haven' and p['routeDestination']=='meadow'
            assert len(p['inputChecks'])==12 and all(p['inputChecks'].values())
            assert len(p['samples'])==3 and [x['phase'] for x in p['samples']]==['orbital_depart','cruise','orbital_arrive']
            assert all(x['external'] and abs(x['requestedOrbitDistance']-4210)<.01 for x in p['samples'])
            assert p['samples'][1]['fx']['fxVisible']>0
            previous=None
        elif phase==108 and r.get('baseVersion') in (527,537,551,552,553,554,555):
            assert p['normalEntry'] and p['naturalTime'] and p['arrived']
            assert p['routeOrigin']=='haven' and p['routeDestination']=='meadow'
            assert len(p['samples'])==6
            assert [x['phase'] for x in p['samples']]==['orbital_depart']*2+['cruise']*2+['orbital_arrive']*2
            assert [x['external'] for x in p['samples']]==[False,True]*3
            assert all(x['fx']['fxVisible']>0 for x in p['samples'][2:4])
            if r.get('baseVersion') in (551,552,553,554,555):
                assert len(p['nativeProjectionFrames'])==6 and len(p['frameTimes'])>3
                assert all(x['postActorTick'] and x['references'] for x in p['nativeProjectionFrames'])
                if r.get('baseVersion') in (552,553,554,555):
                    assert all(ref['centerErrorCm']<0.01 for x in p['nativeProjectionFrames'] for ref in x['references'])
                if r.get('baseVersion') in (553,554,555):
                    widget=next(x['instrument'] for x in p['nativeProjectionFrames'] if x['file']=='quantum-cockpit.png')
                    assert widget['rawSaved'] and widget['hasPixelAnimation'] and widget['masked']
                    assert widget['material'].startswith('/Game/Wayfarer/Route552/MI_InstrumentMasked')
                    if r.get('baseVersion') in (554,555):assert widget['temporalSupport']==1
            previous=None
        elif phase==108 and r.get('baseVersion')==526:
            assert p['normalEntry'] and p['installedAssets'] and p['nativeLightsVerified']
            assert len(p['samples'])==3 and len(p['lights'])==3
            assert {x['id']:round(x['candela'],3) for x in p['lights']}=={'cockpit_ambient':28,'helm_stair':6,'cockpit_task':18}
            assert all(x['state']==p['samples'][0]['state'] for x in p['samples'])
            previous=None
        elif phase==108 and r.get('baseVersion')==524:
            assert p['normalEntry'] and p['actualJob'] and p['pausePassed'] and p['captureTimeHeld']
            assert 0<=p['tipErrorCm']<=.5 and len(p['samples'])==3
            waiting,contact,done=p['samples']
            assert waiting['work']==0 and contact['work']==1 and done['work']==0 and not done['active']
            assert done['state']['voyage']['step']==3
            assert sum(x['kind']=='pump_install' for x in done['state']['economy']['ledger'])==1
            previous=None
        elif phase==108 and r.get('baseVersion') in (519,522):
            assert list(SHOTS)==[108] and len(p['samples'])==(4 if r.get('baseVersion')==522 else 6)
            assert p['normalEntry'] and p['installedAssets'] and p['comparisonOnly'] and p['visibilityRestored']
            assert all(s['state']==p['samples'][0]['state'] for s in p['samples'])
            previous = None
        elif phase==108 and r.get('baseVersion') in (510,511,512,513,514,515,517):
            assert list(SHOTS)==[108] and len(p['samples'])==(6 if r.get('baseVersion')==513 else 2 if r.get('baseVersion')==515 else 4)
            assert p['normalEntry'] and p['installedAssets'] and p['comparisonOnly'] and p['meshesRestored']
            assert all(s['state']==p['samples'][0]['state'] for s in p['samples'])
            previous = None
        elif phase==108 and r.get('baseVersion') in (480,483):
            # MAIN480 is a single, read-only material view, with no following
            # campaign phase. Both captured states must remain identical.
            assert list(SHOTS)==[108] and len(p['samples'])==(3 if r.get('baseVersion')==483 else 2)
            assert p['normalEntry'] and p['installedAssets'] and p['meshSwaps']==0
            assert all(s['state']==p['samples'][0]['state'] for s in p['samples'])
            previous = None
        else:
            previous = None if phase==114 else p['finalState']
    assert all(sha(result/n)==h for n,h in images.items())
    return True


def gate():
    sys.path.insert(0, str(LAB/'Tools/Playable273'))
    import verify as runner
    g = runner.guard
    players = g.player_activity(g.processes())
    reader = g.GpuLoad()
    try:
        time.sleep(1)
        gpu = reader.sample()
    finally:
        reader.close()
    state = dict(players=players, gpu=gpu, stop=(LAB/'Automation/stop-shipping-acceptance').exists())
    # User instruction, 2026-11-14: other games/GPU load are observations,
    # not blockers. Retain explicit stop, normal-token and no-window/input guards.
    state['eligibleForSustainedGate'] = not state['stop']
    state['gpuPolicy'] = 'user-authorized-concurrent-20261114'
    write(OUT/'gpu-gate.json', state)
    return runner, state


def campaign_flags(version):
    if version==657:return ["-WayfarerCanopy657"]
    if version in (692,695):return ["-WayfarerCanopy657","-WayfarerServiceLamp692"]
    if version in (649,650):return ["-WayfarerTank649"]
    if version==668:return ["-WayfarerCavern615","-WayfarerBeacon666"]
    if version in (615,618,619,624,637,665,669):return ["-WayfarerCavern615"]
    if version==611:return ["-WayfarerOreBin611"]
    if version==608:return ["-WayfarerLiner608"]
    if version==603:return ["-WayfarerConsole603"]
    if version==602:return ["-WayfarerControls602"]
    if version==600:return ["-WayfarerCockpit600"]
    if version==598:return ["-WayfarerServiceTools598"]
    if version==594:return ["-WayfarerWorkbay594"]
    if version==592:return ["-WayfarerPump592"]
    if version==591:return ["-WayfarerWorkbay591"]
    if version==589:return ["-WayfarerWorkbay589"]
    if version==588:return ["-WayfarerHood588"]
    if version==586:return ["-WayfarerEnvironment585"]
    if version==584:return ["-WayfarerRockMain583"]
    if version==582:return ["-WayfarerRockC579"]
    if version in (581,661):return ["-WayfarerStarMap581"]
    if version==580:return ["-WayfarerNavigation580"]
    if version==578:return ['-WayfarerRockMaterial578']
    if version==577:return ['-WayfarerSurface577']
    if version==576:return ['-WayfarerFoundation576']
    if version==571:return ['-WayfarerEnvironment571']
    if version==570:return ['-WayfarerRock570']
    if version==569:return ['-WayfarerFraming569']
    if version==567:return ['-WayfarerRelay567']
    if version==566:return ['-WayfarerMine566']
    if version==564:return ['-WayfarerOuter564']
    if version in (560,562):return ['-WayfarerStation560']
    if version==558:return ['-WayfarerHangar558']
    if version in (553,554,555):return ['-WayfarerRoute527','-WayfarerRoute551','-WayfarerDigits553']
    if version==552:return ['-WayfarerRoute527','-WayfarerRoute551']
    if version==551:return ['-WayfarerRoute527','-WayfarerRoute551']
    if version==550:return ['-WayfarerIdentity550']
    if version in (546,548,549):return ['-WayfarerGreenhouse546']
    if version in (544,545):return ['-WayfarerMeadow544']
    if version==542:return ['-WayfarerRoute527','-WayfarerQuantumOnly542']
    if version==539:return ['-WayfarerFraming539']
    if version==537:return ['-WayfarerRoute527']
    if version==536:return ['-WayfarerQuantum536']
    if version==535:return ['-WayfarerQuantum535']
    if version==532:return ['-WayfarerQuantum532']
    if version==529:return ['-WayfarerLiner529']
    if version==527:return ['-WayfarerRoute527']
    if version==526:return ['-WayfarerCabin526']
    if version==524:return ['-WayfarerPump524']
    if version==522:return ['-WayfarerJoints522']
    if version==519:return ['-WayfarerClosure519']
    if version==517:return ['-WayfarerCockpit517']
    if version==515:return ['-WayfarerSurface515']
    if version==514:return ['-WayfarerSurface514']
    if version==513:return ['-WayfarerDetail513']
    if version==512:return ['-WayfarerDetail512']
    if version==511:return ['-WayfarerDetail511']
    if version==510:return ['-WayfarerDetail510']
    if version==507:return ['-WayfarerHaul507']
    if version==505:return ['-WayfarerSupply505']
    if version==504:return ['-WayfarerDisplay494','-WayfarerHall501','-WayfarerEquipment504']
    if version in (501,502):return ['-WayfarerDisplay494','-WayfarerHall501']
    if version in (497,498,499):
        return ['-WayfarerInterstellar492','-WayfarerDisplay494','-WayfarerIndustrial497']
    if version == 494:
        return ['-WayfarerInterstellar492','-WayfarerDisplay494']
    if version == 492:
        return ['-WayfarerInterstellar492']
    if version == 483:
        return ['-WayfarerCabin483']
    if version == 480:
        return ['-WayfarerMaterials480']
    if version == 479:
        return ['-WayfarerPlume479']
    if version == 474:
        return ['-WayfarerCold474']
    if version == 464:
        return ['-WayfarerVessel464']
    if version == 448:
        return ['-WayfarerManufacturing448']
    if version == 441:
        return ['-WayfarerRapid441']
    if version == 437:
        return ['-WayfarerSpecialization437']
    if version == 435:
        return ['-WayfarerRelay435']
    if version == 434:
        return ['-WayfarerStation434']
    if version == 424:
        return ['-WayfarerProgression424']
    if version in (425, 429, 431):
        return ['-WayfarerOuter425']
    return []


def capture(height, *, normal=None):
    assert height in (720, 1080)
    seed = native_identity()
    if normal is None:
        identity = read(OUT/'audit-inputs.json')
        assert identity['sourceSha256'] == sha(LAB/'Tools/Session370/finish.inl')
        assert identity['seedSha256'] == sha(seed)
        compiled = read(OUT/'shipping/build.json')
        binary = OUT/'shipping'/EXE.name
        assert compiled['testOnly'] and compiled['hostRestored'] and not compiled['installed']
        # Normalize the builder's Source/ root, never the content.
        assert all(k.startswith('WayfarerRuntime/') for k in compiled['productionSources'])
        compiled_sources = {k.removeprefix('WayfarerRuntime/'):v for k,v in compiled['productionSources'].items()}
        assert compiled_sources == sources() and compiled['sha'] == sha(binary)
        static = read(LAB/'Automation/Evidence/Drive364/normal/static.json')
    else:
        # A single fixed ordinary release is permitted; never accept arbitrary
        # executables or a test-host binary relabelled as a published client.
        normal_roots = {
            (LAB/"Automation/Evidence/OreBin611/normal").resolve(): (611,"OreBin611"),
            (LAB/"Automation/Evidence/Cavern615/normal").resolve(): (615,"Cavern615"),
            (LAB/"Automation/Evidence/ServiceLOD618/normal").resolve(): (618,"ServiceLOD618"),
            (LAB/"Automation/Evidence/Gantry618/normal").resolve(): (619,"Gantry618"),
            (LAB/"Automation/Evidence/BinBridge637/normal").resolve(): (637,"BinBridge637"),
            (LAB/"Automation/Evidence/BridgeFreight639/normal").resolve(): (637,"BridgeFreight639"),
            (LAB/"Automation/Evidence/BerthEnvelope641/normal").resolve(): (637,"BerthEnvelope641"),
            (LAB/"Automation/Evidence/Canopy657/normal").resolve(): (657,"Canopy657"),
            (LAB/"Automation/Evidence/Tank650/normal").resolve(): (650,"Tank650"),
            (LAB/"Automation/Evidence/Tank649/normal").resolve(): (649,"Tank649"),
            (LAB/"Automation/Evidence/BerthContact641/normal").resolve(): (637,"BerthContact641"),
            (LAB/"Automation/Evidence/Mouth624/normal").resolve(): (624,"Mouth624"),
            (LAB/"Automation/Evidence/Cabin608/normal").resolve(): (608,"Cabin608"),
            (LAB/"Automation/Evidence/Cabin608/normal-r1").resolve(): (608,"Cabin608"),
            (LAB/"Automation/Evidence/Console603/normal").resolve(): (603,"Console603"),
            (LAB/"Automation/Evidence/Controls602/normal").resolve(): (602,"Controls602"),
            (LAB/"Automation/Evidence/Cockpit600/normal").resolve(): (600,"Cockpit600"),
            (LAB/"Automation/Evidence/Cockpit600/normal-r2").resolve(): (600,"Cockpit600"),
            (LAB/"Automation/Evidence/ServiceTools598/normal").resolve(): (598,"ServiceTools598"),
            (LAB/"Automation/Evidence/Workbay594/normal").resolve(): (594,"Workbay594"),
            (LAB/"Automation/Evidence/Pump592/normal").resolve(): (592,"Pump592"),
            (LAB/"Automation/Evidence/Workbay591/normal-r4").resolve(): (591,"Workbay591"),
            (LAB/"Automation/Evidence/Workbay591/normal-r3").resolve(): (591,"Workbay591"),
            (LAB/"Automation/Evidence/Workbay591/normal-r2").resolve(): (591,"Workbay591"),
            (LAB/"Automation/Evidence/Workbay591/normal-r1").resolve(): (591,"Workbay591"),
            (LAB/"Automation/Evidence/Workbay591/normal").resolve(): (591,"Workbay591"),
            (LAB/"Automation/Evidence/Workbay589/normal-r2-capture").resolve(): (589,"Workbay589"),
            (LAB/"Automation/Evidence/Workbay589/normal-r2").resolve(): (589,"Workbay589"),
            (LAB/"Automation/Evidence/Workbay589/normal-r1").resolve(): (589,"Workbay589"),
            (LAB/"Automation/Evidence/Workbay589/normal").resolve(): (589,"Workbay589"),
            (LAB/"Automation/Evidence/Hood588/normal-r2").resolve(): (588,"Hood588"),
            (LAB/"Automation/Evidence/Hood588/normal-r1").resolve(): (588,"Hood588"),
            (LAB/"Automation/Evidence/Hood588/normal").resolve(): (588,"Hood588"),
            (LAB/"Automation/Evidence/RockEnvironment585/normal").resolve(): (586,"RockEnvironment585"),
            (LAB/"Automation/Evidence/RockMain583/normal").resolve(): (584,"RockMain583"),
            (LAB/"Automation/Evidence/RockC579/normal").resolve(): (582,"RockC579"),
            (LAB/"Automation/Evidence/StarMap661/normal").resolve(): (661,"StarMap661"),
            (LAB/"Automation/Evidence/Foreground665/normal").resolve(): (665,"Foreground665"),
            (LAB/"Automation/Evidence/Spot695/normal").resolve(): (695,"Spot695"),
            (LAB/"Automation/Evidence/ServiceLamp691/normal").resolve(): (692,"ServiceLamp691"),
            (LAB/"Automation/Evidence/Beacon666/normal").resolve(): (668,"Beacon666"),
            (LAB/"Automation/Evidence/Environment669/normal").resolve(): (669,"Environment669"),
            (LAB/"Automation/Evidence/StarMap581/normal").resolve(): (581,"StarMap581"),
            (LAB/"Automation/Evidence/Navigation580/normal").resolve(): (580,"Navigation580"),
            (LAB/'Automation/Evidence/RockMaterial578/normal').resolve(): (578, 'RockMaterial578'),
            (LAB/'Automation/Evidence/Surface577/normal-r10').resolve(): (577, 'Surface577'),
            (LAB/'Automation/Evidence/Surface577/normal-r9').resolve(): (577, 'Surface577'),
            (LAB/'Automation/Evidence/Surface577/normal-r8').resolve(): (577, 'Surface577'),
            (LAB/'Automation/Evidence/Surface577/normal-r7').resolve(): (577, 'Surface577'),
            (LAB/'Automation/Evidence/Surface577/normal-r6').resolve(): (577, 'Surface577'),
            (LAB/'Automation/Evidence/Surface577/normal-r5').resolve(): (577, 'Surface577'),
            (LAB/'Automation/Evidence/Surface577/normal-r4').resolve(): (577, 'Surface577'),
            (LAB/'Automation/Evidence/Surface577/normal-r3').resolve(): (577, 'Surface577'),
            (LAB/'Automation/Evidence/Surface577/normal-r2').resolve(): (577, 'Surface577'),
            (LAB/'Automation/Evidence/Surface577/normal-r1').resolve(): (577, 'Surface577'),
            (LAB/'Automation/Evidence/Surface577/normal').resolve(): (577, 'Surface577'),
            (LAB/'Automation/Evidence/Foundation574/normal').resolve(): (576, 'Foundation574'),
            (LAB/'Automation/Evidence/Foundation574/normal-r1').resolve(): (576, 'Foundation574'),
            (LAB/'Automation/Evidence/Foundation574/normal-r2').resolve(): (576, 'Foundation574'),
            (LAB/'Automation/Evidence/Foundation574/normal-r3').resolve(): (576, 'Foundation574'),
            (LAB/'Automation/Evidence/Environment571/normal').resolve(): (571, 'Environment571'),
            (LAB/'Automation/Evidence/Environment571/normal-r1').resolve(): (571, 'Environment571'),
            (LAB/'Automation/Evidence/Environment571/normal-r2').resolve(): (571, 'Environment571'),
            (LAB/'Automation/Evidence/Environment571/normal-r2-capture').resolve(): (571, 'Environment571'),
            (LAB/'Automation/Evidence/Environment571/normal-r2-capture2').resolve(): (571, 'Environment571'),
            (LAB/'Automation/Evidence/Rock570/normal').resolve(): (570, 'Rock570'),
            (LAB/'Automation/Evidence/Framing569/normal').resolve(): (569, 'Framing569'),
            (LAB/'Automation/Evidence/Framing569/normal-r1').resolve(): (569, 'Framing569'),
            (LAB/'Automation/Evidence/Relay567/normal-r2').resolve(): (567, 'Relay567'),
            (LAB/'Automation/Evidence/Relay567/normal').resolve(): (567, 'Relay567'),
            (LAB/'Automation/Evidence/Relay567/normal-r1').resolve(): (567, 'Relay567'),
            (LAB/'Automation/Evidence/Mine566/normal').resolve(): (566, 'Mine566'),
            (LAB/'Automation/Evidence/Outer564/normal').resolve(): (564, 'Outer564'),
            (LAB/'Automation/Evidence/Station560/normal').resolve(): (560, 'Station560'),
            (LAB/'Automation/Evidence/Station562/normal').resolve(): (562, 'Station562'),
            (LAB/'Automation/Evidence/Hangar558/normal').resolve(): (558, 'Hangar558'),
            (LAB/'Automation/Evidence/Route555/normal').resolve(): (555, 'Route555'),
            (LAB/'Automation/Evidence/Route554/normal').resolve(): (554, 'Route554'),
            (LAB/'Automation/Evidence/Route553/normal').resolve(): (553, 'Route553'),
            (LAB/'Automation/Evidence/Route553/normal-r1').resolve(): (553, 'Route553'),
            (LAB/'Automation/Evidence/Route552/normal').resolve(): (552, 'Route552'),
            (LAB/'Automation/Evidence/Route551/normal').resolve(): (551, 'Route551'),
            (LAB/'Automation/Evidence/Identity550/normal').resolve(): (550, 'Identity550'),
            (LAB/'Automation/Evidence/Greenhouse549/normal').resolve(): (549, 'Greenhouse549'),
            (LAB/'Automation/Evidence/Greenhouse548/normal').resolve(): (548, 'Greenhouse548'),
            (LAB/'Automation/Evidence/Greenhouse546/normal').resolve(): (546, 'Greenhouse546'),
            (LAB/'Automation/Evidence/Meadow545/normal').resolve(): (545, 'Meadow545'),
            (LAB/'Automation/Evidence/Meadow544/normal').resolve(): (544, 'Meadow544'),
            (LAB/'Automation/Evidence/Quantum542/normal').resolve(): (542, 'Quantum542'),
            (LAB/'Automation/Evidence/Framing539/normal').resolve(): (539, 'Framing539'),
            (LAB/'Automation/Evidence/Quantum537/normal').resolve(): (537, 'Quantum537'),
            (LAB/'Automation/Evidence/Quantum536/normal').resolve(): (536, 'Quantum536'),
            (LAB/'Automation/Evidence/Quantum535/normal').resolve(): (535, 'Quantum535'),
            (LAB/'Automation/Evidence/Quantum532/normal').resolve(): (532, 'Quantum532'),
            (LAB/'Automation/Evidence/Liner529/normal').resolve(): (529, 'Liner529'),
            (LAB/'Automation/Evidence/Route527/normal-r1').resolve(): (527, 'Route527'),
            (LAB/'Automation/Evidence/Route527/normal').resolve(): (527, 'Route527'),
            (LAB/'Automation/Evidence/Cabin526/normal-r3').resolve(): (526, 'Cabin526'),
            (LAB/'Automation/Evidence/Cabin526/normal-r2').resolve(): (526, 'Cabin526'),
            (LAB/'Automation/Evidence/Cabin526/normal').resolve(): (526, 'Cabin526'),
            (LAB/'Automation/Evidence/Cabin526/normal-r1').resolve(): (526, 'Cabin526'),
            (LAB/'Automation/Evidence/Pump524/normal').resolve(): (524, 'Pump524'),
            (LAB/'Automation/Evidence/Pump524/normal-r1').resolve(): (524, 'Pump524'),
            (LAB/'Automation/Evidence/Pump524/normal-r2').resolve(): (524, 'Pump524'),
            (LAB/'Automation/Evidence/Joints522/normal').resolve(): (522, 'Joints522'),
            (LAB/'Automation/Evidence/Closure519/normal-r1').resolve(): (519, 'Closure519'),
            (LAB/'Automation/Evidence/Closure519/normal').resolve(): (519, 'Closure519'),
            (LAB/'Automation/Evidence/Cockpit517/normal').resolve(): (517, 'Cockpit517'),
            (LAB/'Automation/Evidence/Surface515/normal').resolve(): (515, 'Surface515'),
            (LAB/'Automation/Evidence/Surface514/normal').resolve(): (514, 'Surface514'),
            (LAB/'Automation/Evidence/Surface514/normal-r1').resolve(): (514, 'Surface514'),
            (LAB/'Automation/Evidence/Detail513/normal').resolve(): (513, 'Detail513'),
            (LAB/'Automation/Evidence/Detail513/normal-concurrent').resolve(): (513, 'Detail513'),
            (LAB/'Automation/Evidence/Detail512/normal').resolve(): (512, 'Detail512'),
            (LAB/'Automation/Evidence/Detail511/normal').resolve(): (511, 'Detail511'),
            (LAB/'Automation/Evidence/Detail509/normal').resolve(): (510, 'Detail509'),
            (LAB/'Automation/Evidence/Detail509/normal-r1').resolve(): (510, 'Detail509'),
            (LAB/'Automation/Evidence/Detail509/normal-r2').resolve(): (510, 'Detail509'),
            (LAB/'Automation/Evidence/Review504/normal').resolve(): (504, 'Review504'),
            (LAB/'Automation/Evidence/Review502/normal').resolve(): (502, 'Review502'),
            (LAB/'Automation/Evidence/Review500/normal').resolve(): (501, 'Review500'),
            (LAB/'Automation/Evidence/Review500/normal-r1').resolve(): (501, 'Review500'),
            (LAB/'Automation/Evidence/Review496/normal').resolve(): (497, 'Review496'),
            (LAB/'Automation/Evidence/Review497/normal').resolve(): (498, 'Review497'),
            (LAB/'Automation/Evidence/Review499/normal').resolve(): (499, 'Review499'),
            (LAB/'Automation/Evidence/Interstellar494/normal').resolve(): (494, 'Interstellar494'),
            (LAB/'Automation/Evidence/Interstellar492/normal').resolve(): (492, 'Interstellar492'),
            (LAB/'Automation/Evidence/Cabin483/normal').resolve(): (483, 'Cabin483'),
            (LAB/'Automation/Evidence/Materials480/normal').resolve(): (480, 'Materials480'),
            (LAB/'Automation/Evidence/Materials480/normal-r1').resolve(): (480, 'Materials480'),
            (LAB/'Automation/Evidence/Plume479/normal').resolve(): (479, 'Plume479'),
            (LAB/'Automation/Evidence/Plume479/normal-r1').resolve(): (479, 'Plume479'),
            (LAB/'Automation/Evidence/Cold474/normal').resolve(): (474, 'Cold474'),
            (LAB/'Automation/Evidence/Vessel464/normal').resolve(): (464, 'Vessel464'),
            (LAB/'Automation/Evidence/Vessel464/normal-r2').resolve(): (464, 'Vessel464'),
            (LAB/'Automation/Evidence/Vessel464/normal-r3').resolve(): (464, 'Vessel464'),
            (LAB/'Automation/Evidence/Manufacturing448/normal').resolve(): (448, 'Manufacturing448'),
            (LAB/'Automation/Evidence/Manufacturing448/normal-r2').resolve(): (448, 'Manufacturing448'),
            (LAB/'Automation/Evidence/Quantum441/normal').resolve(): (441, 'Quantum441'),
            (LAB/'Automation/Evidence/Quantum441/normal-r1').resolve(): (441, 'Quantum441'),
            (LAB/'Automation/Evidence/Quantum441/normal-r2').resolve(): (441, 'Quantum441'),
            (LAB/'Automation/Evidence/Quantum441/normal-r3').resolve(): (441, 'Quantum441'),
            (LAB/'Automation/Evidence/Quantum441/normal-r4').resolve(): (441, 'Quantum441'),
            (LAB/'Automation/Evidence/Session372/normal').resolve(): (372, 'Session372'),
            (LAB/'Automation/Evidence/Review378/normal').resolve(): (378, 'Review378'),
            (LAB/'Automation/Evidence/Review382/normal').resolve(): (382, 'Review382'),
            (LAB/'Automation/Evidence/Review384/normal').resolve(): (384, 'Review384'),
            (LAB/'Automation/Evidence/Review385/normal').resolve(): (385, 'Review385'),
            (LAB/'Automation/Evidence/Review386/normal').resolve(): (386, 'Review386'),
            (LAB/'Automation/Evidence/Review387/normal').resolve(): (387, 'Review387'),
            (LAB/'Automation/Evidence/Review388/normal').resolve(): (388, 'Review388'),
            (LAB/'Automation/Evidence/Review389/normal').resolve(): (389, 'Review389'),
            (LAB/'Automation/Evidence/Review390/normal').resolve(): (390, 'Review390'),
            (LAB/'Automation/Evidence/Review393/normal').resolve(): (393, 'Review393'),
            (LAB/'Automation/Evidence/Review396/normal').resolve(): (396, 'Review396'),
            (LAB/'Automation/Evidence/Repair399/normal').resolve(): (399, 'Repair399'),
            (LAB/'Automation/Evidence/Repair400/normal').resolve(): (400, 'Repair400'),
            (LAB/'Automation/Evidence/Recovery401/normal').resolve(): (401, 'Recovery401'),
            (LAB/'Automation/Evidence/Tools402/normal').resolve(): (402, 'Tools402'),
            (LAB/'Automation/Evidence/Pursuit403/normal').resolve(): (403, 'Pursuit403'),
            (LAB/'Automation/Evidence/Pursuit404/normal').resolve(): (404, 'Pursuit404'),
            (LAB/'Automation/Evidence/Defense405/normal').resolve(): (405, 'Defense405'),
            (LAB/'Automation/Evidence/Progression424/normal').resolve(): (424, 'Progression424'),
            (LAB/'Automation/Evidence/Outer425/normal').resolve(): (425, 'Outer425'),
            (LAB/'Automation/Evidence/Outer429/normal').resolve(): (429, 'Outer429'),
            (LAB/'Automation/Evidence/Sun431/normal-r1').resolve(): (431, 'Sun431'),
            (LAB/'Automation/Evidence/Station434/normal').resolve(): (434, 'Station434'),
            (LAB/'Automation/Evidence/Relay435/normal').resolve(): (435, 'Relay435'),
            (LAB/'Automation/Evidence/Specialization437/normal').resolve(): (437, 'Specialization437'),
            (LAB/'Automation/Evidence/Specialization437/normal-r1').resolve(): (437, 'Specialization437'),
            (LAB/'Automation/Evidence/Relay435/normal-r1').resolve(): (435, 'Relay435'),
            (LAB/'Automation/Evidence/Relay435/normal-r2').resolve(): (435, 'Relay435'),
            (LAB/'Automation/Evidence/Exterior411/normal-r1').resolve(): (411, 'Exterior411'),
            (LAB/'Automation/Evidence/Exterior416/normal').resolve(): (416, 'Exterior416'),
            (LAB/'Automation/Evidence/Exterior421/normal').resolve(): (421, 'Exterior421'),
        }
        normal_roots[(LAB/'Automation/Evidence/Haul507/normal').resolve()] = (507, 'Haul507')
        normal_roots[(LAB/'Automation/Evidence/Haul507/normal-r1').resolve()] = (507, 'Haul507')
        normal_roots[(LAB/'Automation/Evidence/Supply505/normal').resolve()] = (505, 'Supply505')
        normal_roots[(LAB/'Automation/Evidence/Supply505/normal-r1').resolve()] = (505, 'Supply505')
        assert Path(normal).resolve() in normal_roots
        normal_version, normal_folder = normal_roots[Path(normal).resolve()]
        plan, static = read(normal/'plan.json'), read(normal/'static.json')
        assert plan['version']==normal_version and plan['hostRestored'] and not plan['testOnly']
        expected_terminal = 'terminal-r4' if normal_version==441 and Path(normal).name=='normal-r4' else 'terminal-r3' if normal_version==441 and Path(normal).name=='normal-r3' else 'terminal-r2' if normal_version==385 or (normal_version==441 and Path(normal).name=='normal-r2') else 'terminal-r1' if normal_version in (411,431) else 'terminal'
        if normal_version in (479,480,483) and Path(normal).name=='normal-r1': expected_terminal='terminal-r1'
        if normal_version in (448,464) and Path(normal).name=='normal-r2': expected_terminal='terminal-r2'
        if normal_version==464 and Path(normal).name=='normal-r3': expected_terminal='terminal-r3'
        if normal_version==435 and Path(normal).name=='normal-r2': expected_terminal='terminal-r1'
        if normal_version==524 and Path(normal).name=='normal-r2': expected_terminal='terminal-r2'
        if normal_version==588 and Path(normal).name=='normal-r1': expected_terminal='terminal-r1'
        if normal_version==591 and Path(normal).name=='normal-r1': expected_terminal='terminal-r1'
        if normal_version==591 and Path(normal).name=='normal-r2': expected_terminal='terminal-r2'
        if normal_version==591 and Path(normal).name=='normal-r3': expected_terminal='terminal-r3'
        if normal_version==591 and Path(normal).name=='normal-r4': expected_terminal='terminal-r4'
        if normal_version==589 and Path(normal).name in ('normal-r2','normal-r2-capture'): expected_terminal='terminal-r2'
        if normal_version==589 and Path(normal).name=='normal-r1': expected_terminal='terminal-r1'
        if normal_version==588 and Path(normal).name=='normal-r2': expected_terminal='terminal-r2'
        if normal_version==577 and Path(normal).name=='normal-r10': expected_terminal='terminal-r10'
        if normal_version==577 and Path(normal).name=='normal-r9': expected_terminal='terminal-r9'
        if normal_version==577 and Path(normal).name=='normal-r8': expected_terminal='terminal-r8'
        if normal_version==577 and Path(normal).name=='normal-r7': expected_terminal='terminal-r7'
        if normal_version==577 and Path(normal).name=='normal-r6': expected_terminal='terminal-r6'
        if normal_version==577 and Path(normal).name=='normal-r5': expected_terminal='terminal-r5'
        if normal_version==577 and Path(normal).name=='normal-r4': expected_terminal='terminal-r4'
        if normal_version==577 and Path(normal).name=='normal-r3': expected_terminal='terminal-r3'
        if normal_version==577 and Path(normal).name=='normal-r2': expected_terminal='terminal-r2'
        if normal_version==577 and Path(normal).name=='normal-r1': expected_terminal='terminal-r1'
        if normal_version==569 and Path(normal).name=='normal-r1': expected_terminal='terminal-r1'
        if normal_version==571 and Path(normal).name in ('normal-r2','normal-r2-capture','normal-r2-capture2'): expected_terminal='terminal-r2'
        if normal_version==576 and Path(normal).name=='normal-r3': expected_terminal='terminal-r3'
        if normal_version==567 and SHOTS.get(108,[None])[0]=='mine-approach': expected_terminal='terminal-route'
        if normal_version==567 and Path(normal).name=='normal-r2': expected_terminal='terminal-route-r2'
        if normal_version in (494,497,498,499,501,502,504): expected_terminal='terminal-lift' if SHOTS.keys()=={108} else 'terminal'
        if normal_version in (505,507) and Path(normal).name=='normal-r1': expected_terminal='terminal-r1'
        if normal_version==510 and Path(normal).name!='normal': expected_terminal='terminal-r1'
        if normal_version in (497,498,499,501,502,504,505,507): expected_terminal='client/'+expected_terminal
        assert SHOTS.keys()==(SHOTS.keys() if normal_version in (494,497,498,499,501,502,504) and SHOTS.keys() in ({108},{126},{126,127},{125,126,127}) else {108} if normal_version in (479,480,483,510,511,512,513,514,515,517,519,522,524,526,527,529,532,535,536,537,539,542,544,545,546,548,549,550,551,552,553,554,555,558,560,562,564,566,567,569,570,571,576,577,578,580,581,582,584,586,588,589,591,592,594,598,600,602,603,608,611,615,618,619,624,637,649,650,657,661,665,668,669,692,695) else {125,126,127} if normal_version in (435,437,441,448,464,474,492) else {127} if normal_version in (411,416,421) else {125,126} if normal_version in (405,424,425,429,431,434,505,507) else {124} if normal_version==404 else {122,123} if normal_version==403 else {121} if normal_version==402 else {119,120} if normal_version==401 else {118} if normal_version==400 else {116,117} if normal_version==399 else {115} if normal_version==396 else {112,114} if normal_version in (390,393) else {112,113} if normal_version in (388,389) else {112} if normal_version==387 else {111} if normal_version in (385,386) else {110} if normal_version in (382,384) else {108,109}) and OUT.resolve()==(LAB/f'Automation/Evidence/{normal_folder}/{expected_terminal}').resolve()
        assert all(k.startswith('WayfarerRuntime/') for k in static['sourceHashes'])
        assert {k.removeprefix('WayfarerRuntime/'):v for k,v in static['sourceHashes'].items()}==sources()
        binary = Path(static['exe'])
        assert sha(binary)==plan['normalExecutableSHA']
    root = Path(static['root']).resolve()
    version = 364 if normal is None else normal_version
    revision='-r1' if normal is not None and version==437 and Path(normal).name=='normal-r1' else ''
    if normal is not None and version==637 and normal_folder=='BridgeFreight639': revision='-r1'
    if normal is not None and version==637 and normal_folder=='BerthEnvelope641': revision='-r2'
    if normal is not None and version==637 and normal_folder=='BerthContact641': revision='-r3'
    if normal is not None and version==591 and Path(normal).name=='normal-r1': revision='-r1'
    if normal is not None and version==591 and Path(normal).name=='normal-r2': revision='-r2'
    if normal is not None and version==591 and Path(normal).name=='normal-r3': revision='-r3'
    if normal is not None and version==591 and Path(normal).name=='normal-r4': revision='-r4'
    if normal is not None and version==589 and Path(normal).name in ('normal-r2','normal-r2-capture'): revision='-r2'
    if normal is not None and version==588 and Path(normal).name=='normal-r1': revision='-r1'
    if normal is not None and version==588 and Path(normal).name=='normal-r2': revision='-r2'
    if normal is not None and version==577 and Path(normal).name=='normal-r10': revision='-r10'
    if normal is not None and version==577 and Path(normal).name=='normal-r9': revision='-r9'
    if normal is not None and version==577 and Path(normal).name=='normal-r8': revision='-r8'
    if normal is not None and version==577 and Path(normal).name=='normal-r7': revision='-r7'
    if normal is not None and version==577 and Path(normal).name=='normal-r6': revision='-r6'
    if normal is not None and version==577 and Path(normal).name=='normal-r5': revision='-r5'
    if normal is not None and version==577 and Path(normal).name=='normal-r4': revision='-r4'
    if normal is not None and version==577 and Path(normal).name=='normal-r3': revision='-r3'
    if normal is not None and version==577 and Path(normal).name=='normal-r2': revision='-r2'
    if normal is not None and version==577 and Path(normal).name=='normal-r1': revision='-r1'
    if normal is not None and version==569 and Path(normal).name=='normal-r1': revision='-r1'
    if normal is not None and version==576 and Path(normal).name=='normal-r3': revision='-r3'
    if normal is not None and version==571 and Path(normal).name in ('normal-r2','normal-r2-capture','normal-r2-capture2'): revision='-r2'
    if normal is not None and version==567 and Path(normal).name=='normal-r2': revision='-r2'
    if normal is not None and version in (479,480) and Path(normal).name=='normal-r1': revision='-r1'
    if normal is not None and version in (505,507) and Path(normal).name=='normal-r1': revision='-r1'
    if normal is not None and version==510 and Path(normal).name!='normal': revision='-r1'
    if normal is not None and version in (448,464,524) and Path(normal).name=='normal-r2': revision='-r2'
    if normal is not None and version==464 and Path(normal).name=='normal-r3': revision='-r3'
    if normal is not None and version==441 and Path(normal).name=='normal-r2': revision='-r2'
    if normal is not None and version==441 and Path(normal).name=='normal-r3': revision='-r3'
    if normal is not None and version==441 and Path(normal).name=='normal-r4': revision='-r4'
    assert root == (LAB/f'Builds/Wayfarer-Playable-{version}{revision}/Windows').resolve() and static['version'] == version and not static['testOnly']
    result = OUT/f'shipping/{height}'
    if (result/'status.json').exists():
        prior = read(result/'status.json')
        assert accepted(result,sha(binary),height), 'Prior incomplete run retained for inspection'
        return prior
    runner, first_gate = gate()
    if not first_gate['eligibleForSustainedGate']:
        return dict(passed=False, deferred=True, reason='Explicit stop requested; no client launched')
    result.mkdir(parents=True, exist_ok=True)
    guard = runner.guard
    assert guard.normal_token(guard.kernel.GetCurrentProcess())
    ident = uuid.uuid4().hex
    state = dict(task='MAIN370' if normal is None else f'MAIN{version}', testOnly=normal is None, passed=False, sha256=sha(binary), baseVersion=version,
                 seedSha256=sha(seed), height=height, phases=[], pid=None,
                 nativeWindows=0, osInput=False, personalSaveAccessed=False,
                 gpuPolicy=first_gate['gpuPolicy'], otherPlayersAtStart=first_gate['players'])
    observations = []
    with tempfile.TemporaryDirectory(prefix='Session370-test-', dir=LAB/'Builds') as tmp:
        clone = Path(tmp).resolve()
        assert clone.parent == (LAB/'Builds').resolve() and clone.name.startswith('Session370-test-') and not clone.is_symlink()
        for name, digest in static['hashes'].items():
            rel = Path(name)
            assert not rel.is_absolute() and '..' not in rel.parts and not {'saved','playerdata','userdata'} & {p.lower() for p in rel.parts}
            if len(rel.parts) == 1:
                continue
            a, b = root/rel, clone/rel
            assert sha(a) == digest
            b.parent.mkdir(parents=True, exist_ok=True)
            if rel == EXE:
                shutil.copy2(binary, b)
            else:
                os.link(a, b)
        fixture = clone/'WayfarerCandidate/Automation/Verification'/('save_package_'+ident)
        config = fixture/'UserData/Saved/Config/Windows'
        config.mkdir(parents=True)
        # Static mesh comparison only; interactive/motion audits keep their rate.
        frame_cap = 10 if not OUT.name.startswith('terminal-route') and version in (513,514,515,517,519,522,526,529,558,560,562,564,566,567,570) else 30
        (config/'Engine.ini').write_text(f'[SystemSettings]\nt.MaxFPS={frame_cap}\n', 'utf-8')
        state['frameCap'] = frame_cap
        shutil.copy2(seed, fixture/'crew-seed.json')
        state['fixture'] = str(fixture)
        proc = None
        reader = guard.GpuLoad()
        try:
            for phase, names in SHOTS.items():
                if phase==106 or (normal is not None and version in (388,389,390,393) and phase==112 and (113 in SHOTS or 114 in SHOTS)):
                    # Start the alternative from the same immutable synthetic job,
                    # never replace a user save or merge its result with phase 105.
                    # MAIN388 timing probes and the real practice route are also
                    # independent fresh-fixture phases, not a campaign handoff.
                    for suffix in ('','.bak','.tmp','.lock'):
                        item=fixture/('campaign-unreal.json'+suffix)
                        if item.is_file(): item.unlink()

                assert not (LAB/'Automation/stop-shipping-acceptance').exists(), 'Stop requested'
                args = [str(clone/EXE), '-WayfarerPackageAudit', '-WayfarerAuditId='+ident,
                        '-WayfarerAuditPhase='+str(phase), '-UserDir='+str(fixture/'UserData'),
                        '-RenderOffScreen', '-unattended', '-nosplash', '-nosound', '-NoAudio', '-NoLoadingScreen',
                        '-NoCrashDialog', '-NoEpicPortal', '-notraceserver', '-windowed', '-ForceRes',
                        f'-ResX={height*16//9}', f'-ResY={height}']
                args.extend(campaign_flags(version))
                with (result/f'phase-{phase}.log').open('wb') as log:
                    proc = subprocess.Popen(args, cwd=clone, creationflags=subprocess.CREATE_NO_WINDOW,
                                            stdin=subprocess.DEVNULL, stdout=log, stderr=subprocess.STDOUT)
                state['pid'] = proc.pid
                write(result/'status.json', state)
                start = last = time.monotonic()
                while proc.poll() is None:
                    assert not (LAB/'Automation/stop-shipping-acceptance').exists(), 'Stop requested'
                    assert guard.normal_token(guard.W.HANDLE(int(proc._handle))) and guard.windows(proc.pid) == 0
                    snap = guard.processes()
                    guard.require_no_authorization(snap, result/f'authorization-{phase}.json', proc.pid)
                    assert not guard.endpoints(proc.pid), 'Unexpected network endpoint'
                    now = time.monotonic()
                    if now-last >= 1:
                        value = reader.sample(proc.pid)
                        observations.append(value)
                        last = now
                    assert now-start < 360, 'Client timeout'
                    time.sleep(.1)
                state.setdefault('exitCodes', {})[str(phase)] = proc.returncode
                write(result/'status.json', state)
                report_path = fixture/f'phase-{phase}.json'
                assert report_path.is_file(), f'Client phase {phase} exited {proc.returncode} without its completion receipt'
                report = read(report_path)
                write(result/f'phase-{phase}.json', report)
                assert proc.returncode == 0 and report['passed'], report['checks']
                assert report['actualPackagedClient'] and not report['nativeWindow'] and not report['personalSaveAccessed']
                samples = report['presentationMetrics']['samples']
                assert [s['file'] for s in samples] == [n+'.png' for n in names]
                state['phases'].append(phase)
                state['pid'] = None
                write(result/'status.json', state)
            state['passed'] = True
        finally:
            if proc is not None and proc.poll() is None:
                proc.terminate()
                proc.wait(timeout=20)
            reader.close()
            state['pid'] = None
            # Preserve all unique screenshots and restart states before removing only this test clone.
            for item in fixture.iterdir():
                if item.is_file() and (item.suffix in ('.png', '.json') or (version in (553,554,555) and item.name=='instrument-raw.bgra')):
                    shutil.copy2(item, result/item.name)
            if not state['passed']:
                for log in (fixture/'UserData/Saved').rglob('*'):
                    if log.is_file() and log.suffix.lower() in ('.log','.xml') and log.stat().st_size<20*1024*1024:
                        target=result/'failure-logs'/log.relative_to(fixture/'UserData/Saved')
                        target.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(log,target)
            write(result/'gpu.json', observations)
            write(result/'originals.json', {p.name:sha(p) for p in result.glob('*.png')})
            write(result/'status.json', state)
    assert accepted(result,sha(binary),height)
    return state


if __name__ == '__main__':
    ctypes.windll.kernel32.SetErrorMode(0x8003)
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('action', choices=('gate', 'build', 'capture'))
    p.add_argument('--height', type=int, choices=(720, 1080), default=720)
    a = p.parse_args()
    if a.action == 'build':
        build()
    elif a.action == 'gate':
        print(json.dumps(gate()[1], ensure_ascii=False))
    else:
        print(json.dumps(capture(a.height), ensure_ascii=False))
