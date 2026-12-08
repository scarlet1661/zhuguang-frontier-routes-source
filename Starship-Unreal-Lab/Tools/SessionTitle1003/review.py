"""Build the live-camera title candidate on the installed binary selection; run only disposable profiles."""
import shutil
import sys
import tempfile
import uuid
from pathlib import Path

LAB=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(LAB/'Tools'))
from TitleDeparture1002.audit import prepare, background_scope, game, exact_link
from RockStation613.beacon_distance671 import build
from Workflow.builds import digest,load,write
from Workflow.resource_budget import reserve, acceptance_session

EV=LAB/'Automation/Evidence'
OUT=EV/'FirstPersonTitle1003'
DELTA=OUT/'runtime'
BASE=load(EV/'TitleDeparture1002/normal/static.json')
SRC=LAB/'Plugins/WayfarerRuntime/Source'
BIN=OUT/'ordinary'
def compile_client():
    pins={k:LAB/v for k,v in load(EV/'K01Release1000/production-selection.json')['sourcePaths'].items()}
    for name,expected in BASE['sourceHashes'].items():
        assert digest(pins.get(name,SRC/name))==expected,name
    edits={p.relative_to(DELTA).as_posix():p for p in DELTA.rglob('*') if p.is_file()}
    want={**BASE['sourceHashes'],**{k:digest(p) for k,p in edits.items()}}
    stamp=BIN/'build.json'
    if not stamp.exists() or load(stamp)['sourceHashes']!=want:
        with reserve('build'):
            build(BIN,809,isolated_sources={**pins,**edits})
    result=load(stamp)
    assert result['hostRestored'] and result['sourceHashes']==want and digest(BIN/result['binary'])==result['sha256']
    return BIN/result['binary']

def run(exe,case,phase,height,flags=(),seed=None):
    folder=OUT/'shipping'/case
    folder.mkdir(exist_ok=True,parents=True)
    stamp=folder/'receipt.json'
    if stamp.exists() and load(stamp)['exe']==digest(exe):
        return load(stamp)
    root=Path(BASE['root'])
    rel_exe=Path(BASE['exe']).relative_to(root)
    with tempfile.TemporaryDirectory(dir=LAB/'Builds',prefix='QA-SessionHUD-') as tmp:
        runroot=Path(tmp)
        for name in BASE['hashes']:
            rel=Path(name)
            assert not rel.is_absolute() and not {'..','saved','userdata','playerdata'}.intersection(x.lower() for x in rel.parts)
            if len(rel.parts)>1 and rel.suffix!='.pdb':
                exact_link(exe if rel==rel_exe else root/rel,runroot/rel)
        ident=uuid.uuid4().hex
        fixture=runroot/'WayfarerCandidate/Automation/Verification'/('save_package_'+ident)
        user=fixture/'UserData'
        config=user/'Saved/Config/Windows';config.mkdir(parents=True)
        (config/'Engine.ini').write_bytes(b'[SystemSettings]\nt.MaxFPS=30\n')
        if seed: shutil.copyfile(seed,fixture/'view-checkpoint.json')
        args=[str(runroot/rel_exe),'-WayfarerPackageAudit',f'-WayfarerAuditPhase={phase}','-WayfarerAuditId='+ident,
              '-UserDir='+str(user),'-RenderOffScreen','-windowed','-ForceRes',f'-ResX={height*16//9}',f'-ResY={height}',
              '-unattended','-nosplash','-nosound','-NoAudio','-NoLoadingScreen','-NoCrashDialog','-NoEpicPortal',
              '-notraceserver','-UseFixedTimeStep','-FPS=60',*flags]
        with reserve('texture'):
            try: game.run_tool(args,runroot,'client',folder)
            finally:
                for p in fixture.iterdir():
                    if p.is_file() and p.suffix in ('.json','.png'): shutil.copyfile(p,folder/p.name)
        assert (fixture/f'phase-{phase}.json').is_file(),case
        if '-WayfarerViewRead' in flags:
            assert all((fixture/name).is_file() for name in ('before-continue.png','during-continue.png','after-continue.png'))
        result=load(folder/f'phase-{phase}.json')
        assert result['passed'] and result['actualPackagedClient'],result
        safe=load(folder/'client-safety.json')
        assert safe['exitCode']==safe['windows']==safe['endpoints']==0
        receipt=dict(exe=digest(exe),metrics=result['presentationMetrics'],passed=True)
        write(stamp,receipt)
        return receipt

if __name__=='__main__':
    prepare()
    with background_scope(OUT,task='First-person title and view restore'):
        walk=OUT/'shipping/walk-read'
        proof=walk/'selection.json'
        if (walk/'receipt.json').exists() and (BIN/'build.json').exists():
            previous_build=load(BIN/'build.json')
            if load(walk/'receipt.json')['exe']==previous_build['sha256']:
                write(proof,previous_build)
        exe=compile_client()
        if 'build' not in sys.argv:
            with acceptance_session():
                for case,h,flags in [('walk',720,[]),('helm',1080,['-WayfarerViewSeat','-WayfarerViewSpace'])]:
                    if case=='walk' and proof.exists():
                        prior=load(proof);active=load(BIN/'build.json')
                        differences={k for k in prior['sourceHashes'] if prior['sourceHashes'][k]!=active['sourceHashes'].get(k)}
                        read=load(walk/'receipt.json')
                        written=load(OUT/'shipping/walk-write/receipt.json')
                        if (differences=={'WayfarerRuntime/Private/WayfarerPackageAudit.cpp'}
                            and prior['sourceHashes'].keys()==active['sourceHashes'].keys()
                            and prior['sha256']==read['exe']==written['exe'] and read['passed'] and written['passed']
                            and read['metrics']==written['metrics']):continue
                    saved=run(exe,case+'-write',69,h,['-WayfarerViewWrite',*flags])
                    loaded=run(exe,case+'-read',69,h,['-WayfarerViewRead',*flags],OUT/'shipping'/(case+'-write')/'view-checkpoint.json')
                    assert saved['metrics']==loaded['metrics'],(saved,loaded)
                for case,phase in [('legacy',69),('new',68),('protected',71)]:run(exe,case,phase,720)
            write(OUT/'verified.json',dict(exe=digest(exe),roundTrips=['walk','helm'],legacy=True,newGame=True,protected=True))
