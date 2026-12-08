"""Open the exact isolated executable with NullRHI; no renderer or GPU gate."""
import sys,os,json,shutil,tempfile,subprocess,uuid,ctypes
from pathlib import Path
sys.dont_write_bytecode=True
from capture import load,E,L
def run():
    c=load();identity=c.inputs();assert identity==c.read(c.OUT/c.INPUT_FILE)
    compiled=c.read(c.OUT/c.BUILD_DIR/'build.json');binary=c.OUT/c.BUILD_DIR/c.EXE.name
    assert compiled['hostRestored'] and compiled['testOnly'] and c.sha(binary)==compiled['sha']
    out=E/'native/r2';out.mkdir(parents=True,exist_ok=True)
    if (out/'receipt.json').exists():
        p=c.read(out/'receipt.json');assert p['passed'] and p['sha256']==compiled['sha'];return p
    static=c.baseline();root=Path(static['root'])
    sys.path.insert(0,str(L/'Tools/Playable273'));import verify as runner
    g=runner.guard;assert g.normal_token(g.kernel.GetCurrentProcess())
    assert not (L/'Automation/stop-shipping-acceptance').exists()
    import bundle
    containers=c.read(bundle.bundle_dir(c.DIGEST)/'manifest.json');c.container_files(containers)
    with tempfile.TemporaryDirectory(prefix='Loading493-native-',dir=L/'Builds') as temp:
        clone=Path(temp);assert clone.parent.resolve()==(L/'Builds').resolve() and not clone.is_symlink()
        for name,h in static['hashes'].items():
            rel=Path(name)
            if len(rel.parts)==1:continue
            a=root/rel;b=clone/rel;b.parent.mkdir(parents=True,exist_ok=True);assert c.sha(a)==h
            if rel==c.EXE:shutil.copy2(binary,b)
            else:os.link(a,b)
        for name in containers['files']:
            p=Path(name);shutil.copy2(p,clone/'WayfarerCandidate/Content/Paks'/c.staged_container_name(p.name))
        ident=uuid.uuid4().hex;fixture=clone/'WayfarerCandidate/Automation/Verification'/('save_package_'+ident)
        fixture.mkdir(parents=True);shutil.copy2(c.native_identity(),fixture/'crew-seed.json')
        args=[str(clone/c.EXE),'-WayfarerPackageAudit','-WayfarerAuditId='+ident,'-WayfarerAuditPhase=108','-WayfarerMaterialPreflight','-UserDir='+str(fixture/'UserData'),'-nullrhi','-RenderOffScreen','-unattended','-nosplash','-nosound','-NoAudio','-NoLoadingScreen','-NoCrashDialog','-NoEpicPortal','-notraceserver','-windowed','-ForceRes','-ResX=1280','-ResY=720']
        sys.path.insert(0,str(L/'Tools'));from Workflow.resource_budget import reserve
        guard=bundle.load_guard()
        try:
            with reserve('build',timeout=60):code=guard.hidden(args,clone,os.environ.copy(),'scene-nullrhi',out)
        finally:
            for p in fixture.glob('*.json'):shutil.copy2(p,out/p.name)
            logs=fixture/'UserData/Saved/Logs'
            if logs.is_dir():shutil.copytree(logs,out/'Logs',dirs_exist_ok=True)
        report=c.read(out/'phase-108.json');metrics=report['presentationMetrics']
        assert code==0 and report['passed'] and metrics['passed'] and metrics['restored'] and metrics['samples']==[]
        result=dict(task='MAIN493',passed=True,sha256=compiled['sha'],nullRHI=True,testOnly=True,sceneCreated=True,
                    scope='Exact P15-injected ordinary runtime scene plus P14 meshes loads, restores components/session; no GPU or observed brightness.',
                    checks=report['checks'],sourceReceipt=str(out/'phase-108.json'),sourceReceiptSHA256=c.sha(out/'phase-108.json'),
                    personalSaveAccessed=False,osInput=False,nativeWindows=0,pid=None,installed=False)
        c.write(out/'receipt.json',result);return result
if __name__=='__main__':
    raise SystemExit('Stopped: cooked Shipping NullRHI drops mesh RenderData required by outer-region admission. See native/limitation.json. Use completed guarded GPU receipts; do not repeat this route.')
