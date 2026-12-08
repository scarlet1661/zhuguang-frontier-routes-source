"""Build the ordinary desktop-save game once; both test cameras use these cooked assets."""
import os, shutil, sys, tempfile
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'Flight291'))
from probe import ship
from asset import REL,BEFORE

OUT=ship.E/'Flight292-20261101'
DEST=ship.LAB/'Builds/Wayfarer-Desktop-292'

def changes():
    base=ship.read(ship.E/'World279-20261101/plan.json')
    prior=ship.read(ship.E/'Flight291-20261101/shipping/ready.json')['sourceChanges']
    expected=dict(base['code'],**prior)
    frozen=ship.read(OUT/'reviewed-source/sources.json')
    assert frozen['task']=='MAIN292' and frozen['priorNative']==ship.sha(OUT/'native.json')
    assert all(ship.sha(OUT/'reviewed-source'/k)==v for k,v in frozen['changes'].items())
    current=dict(base['code'],**frozen['changes'])
    delta={'WayfarerRuntime/Private/'+x for x in ('WayfarerClientHUD.cpp','WayfarerFlight.cpp','WayfarerFlightVisualState.cpp','WayfarerFlightVisuals.cpp')}
    assert set(expected)==set(current) and {k for k,v in current.items() if v!=expected[k]}==delta
    return {k:current[k] for k in set(prior)|delta},base

def build():
    sys.path.insert(0,str(HERE.parent))
    from Workflow.resource_budget import reserve
    # Wait before changing any host source. The cook uses the same recursive
    # Windows mutex from this thread, and releases its own acquisition.
    with reserve('cook',timeout=1):
        _build()

def _build():
    n=ship.package.native;h=ship.HOST;n.idle(h)
    source,base=changes()
    cfg=h/'Config/DefaultGame.ini';assert ship.sha(cfg)==base['config'] and ship.flight.hashes(h)==base['hostCode']
    assert ship.read(OUT/'native.json')['passed'] and not DEST.exists()
    newmat=ship.read(OUT/'material/installed.json')['installed']
    assert ship.sha(h/REL)==BEFORE and ship.sha(ship.LAB/REL)==newmat
    dest=OUT/'normal';dest.mkdir(exist_ok=True)
    private=h/ship.SOURCE/'WayfarerRuntime/Private'
    stock=set(k for k,v in base['code'].items() if v!=base['hostCode'][k])
    assert stock=={'WayfarerRuntime/Private/WayfarerPackageAudit.cpp','WayfarerRuntime/Private/WayfarerRuntimeAuditCommandlet.cpp'}
    assert all(ship.sha(ship.LAB/ship.SOURCE/k)==base['code'][k] for k in stock)
    updated={h/ship.SOURCE/k:(OUT/'reviewed-source'/k).read_bytes() for k in source}
    updated.update({h/ship.SOURCE/k:(ship.LAB/ship.SOURCE/k).read_bytes() for k in stock})
    updated[h/REL]=(ship.LAB/REL).read_bytes()
    originals={p:p.read_bytes() for p in updated}
    store=private/'WayfarerSaveStore.cpp'
    assert ship.sha(store)==ship.sha(ship.LAB/store.relative_to(h)) and b'FPaths::ProjectSavedDir()/TEXT("WayfarerRuntime/campaign-unreal.json")' in store.read_bytes()
    files=list((h/'Binaries/Win64').glob('WayfarerCandidate-Win64-Shipping.*'))
    assert len(files)>=2 and ship.guard.normal_token(ship.guard.kernel.GetCurrentProcess())
    with tempfile.TemporaryDirectory(prefix='release292-') as backup:
        for p in files:shutil.copy2(p,Path(backup)/p.name)
        try:
            for p,data in updated.items():p.write_bytes(data)
            ship.base.OUT=dest;ship.base.paths=lambda:(h,DEST);ship.base.build()
            assert all(ship.sha(h/ship.SOURCE/k)==v for k,v in dict(base['code'],**source).items())
            cooked=h/'Saved/Cooked/Windows/WayfarerCandidate'/REL
            assert cooked.exists() and ship.sha(h/REL)==newmat
            static=ship.read(dest/'static.json')
            sys.path.insert(0,str(HERE.parent/'World278'))
            import container_check as cc
            cc.OUT=dest
            _,_,rows=cc.list_container(DEST/'Windows','292')
            streak=[r for r in rows if r['Filename'].replace('\\','/').endswith('/'+REL.as_posix()) and r['ChunkType']=='ExportBundleData']
            assert len(streak)==1 and int(streak[0]['Size'])>0
            static.update(testOnly=False,version=292,purpose='desktop-release-candidate',desktopEligibleAfterGameplayAcceptance=True,
                          cookedStreakBytes=streak[0]['Size'],sourceMaterial=newmat,cookedStreakSHA=ship.sha(cooked),
                          savePolicy='desktop ProjectSavedDir via original -UserDir',sourceChanges=source)
            ship.write(dest/'static.json',static)
        finally:
            for p,data in originals.items():p.write_bytes(data)
            for p in files:shutil.copy2(Path(backup)/p.name,p)
            assert all(p.read_bytes()==b for p,b in originals.items()) and all(ship.sha(p)==ship.sha(Path(backup)/p.name) for p in files)
            assert ship.flight.hashes(h)==base['hostCode']
def main():
    if sys.argv[1:]==['build']:build();return
    raise SystemExit('build')
if __name__=='__main__':main()
