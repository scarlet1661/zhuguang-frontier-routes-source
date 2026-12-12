"""Assemble a release-source selection, optionally adding a hands-off lab-only observation twin."""
from isolate import HERE, LAB, BASE_CLIENT, OUT, ZONES, load, digest, store
from pathlib import Path
import sys,os,re,hashlib
PERF=LAB/'Tools/K01HelmIntegration/perf'
sys.path.insert(0,str(PERF))
from build_perf_client import build_perf_exe
TEMP=Path(os.environ['LOCALAPPDATA'])/'Temp'
ENGINE=Path('C:/Program Files/Epic Games/UE_5.8/Engine')
BASE=OUT.with_name('IntegratedDeparture')/'production-r9'
def select():
    effective=load(BASE/'effective-host-inputs.json')
    changed=load(BASE_CLIENT/'build.json')['diffProof']['changedSHA256']
    src={k:LAB/v for k,v in effective['sourcePaths'].items()}
    for name,sha in changed.items():
        leaf=Path(name).name
        hits=[f for f in [BASE_CLIENT/'runtime'/leaf,BASE_CLIENT/leaf,PERF/'WayfarerCargoPresentation.nofloat.cpp'] if f.is_file() and digest(f)==sha]
        if len(hits)!=1:raise ValueError(name)
        src[name]=hits[0]
    assert len(changed)==11
    return src,changed
def patch(text,find,repl):
    if text.count(find)!=1:raise ValueError(f'unexpected source multiplicity {text.count(find)}: {find[:50]}')
    return text.replace(find,repl)
def assemble(version,twin,check):
    if not re.fullmatch('[a-z0-9-]+',version):raise ValueError(version)
    target=OUT/(version+('-fixture' if twin else '-play'))
    archive=target/'selection'
    archive.mkdir(exist_ok=True,parents=True)
    src,initial=select()
    extra={k:src[k] for k in initial}
    def path(leaf):
        k,=[k for k in src if k.endswith('/'+leaf)]
        return k
    def read(leaf):
        return src[path(leaf)].read_text('utf-8-sig')
    def write(leaf,text):
        p=archive/leaf
        p.write_bytes(text.encode('utf-8'))
        k=path(leaf)
        src[k]=extra[k]=p
    def unit(n):return (HERE/n).read_text('utf-8-sig')
    if version!='original':
        import player_changes
        player_changes.apply(read,write,unit,patch,version)
    import district
    packed={k:h for k,(p,h) in district.containers().items()} if version!='original' else {}
    playing={k:digest(p) for k,p in src.items()}
    if twin:
        runtime=read('WayfarerRuntime.cpp')
        runtime=patch(runtime,'namespace WFEntry\n{','namespace FirstHaulObserver {void Early();}\nnamespace WFEntry\n{')
        runtime=patch(runtime,'Viewport=GEngine->GameViewport;','FirstHaulObserver::Early();Viewport=GEngine->GameViewport;')
        write('WayfarerRuntime.cpp',runtime)
        if version!='original':
            sound=read('WayfarerGameRuntime.cpp')
            sound=patch(sound,'namespace WFInteriorSound {','namespace FirstHaulObserver {int32 Events[13]={};}\nnamespace WFInteriorSound {')
            sound=patch(sound,'Mixer->push(X,One);','Mixer->push(X,One);if(X.Power>0)for(int32 b=0;b<13;b++)if(One&(1u<<b))FirstHaulObserver::Events[b]++;')
            write('WayfarerGameRuntime.cpp',sound)
        hud=read('WayfarerClientHUD.cpp')
        hud=patch(hud,'using namespace WFData;\nnamespace\n{',unit('stage_recorder.inl')+'\nusing namespace WFData;\nnamespace\n{')
        hud=patch(hud,'    virtual void Tick(const FGeometry& Geometry,double Time,float Delta) override{'.strip(),
                  unit('stage_input.inl')+'\n    virtual void Tick(const FGeometry& Geometry,double Time,float Delta) override{')
        hud=patch(hud,'SCompoundWidget::Tick(Geometry,Time,Delta);AdvanceDeparture();','SCompoundWidget::Tick(Geometry,Time,Delta);AdvanceDeparture();ObserveHaul(Delta);')
        hud=patch(hud,'void AWayfarerClientHUD::EndPlay(const EEndPlayReason::Type Reason){','void AWayfarerClientHUD::EndPlay(const EEndPlayReason::Type Reason){FirstHaulObserver::Close();')
        write('WayfarerClientHUD.cpp',hud)
    selected={k:digest(p) for k,p in src.items()}
    assert {k.rsplit('/',1)[1] for k in selected if selected[k]!=playing[k]}==({'WayfarerClientHUD.cpp','WayfarerRuntime.cpp'}|({'WayfarerGameRuntime.cpp'} if version!='original' else set()) if twin else set())
    if not twin:
        assert not any(b'FirstHaulObserver' in f.read_bytes() for f in extra.values())
    fingerprint=hashlib.sha256(repr(sorted(playing.items())).encode()).hexdigest()
    control=target/'inputs.json'
    if not check and (target/'build.json').is_file() and control.is_file():
        old=load(control);result=load(target/'build.json')
        if old['inputs']==selected and (target/result['binary']).exists() and digest(target/result['binary'])==result['sha256']:
            print('verified cached',target.name,result['sha256']);return
    result=build_perf_exe(LAB,extra.pop('WayfarerRuntime/Private/HelmInstallAudit.inl'),ENGINE,
        TEMP/'WayfarerPackaging/20261031-182805-0c5b8b53',TEMP/'ZGHelmPerfProbe',target,dry_run=check,extra=extra)
    if not check:store(control,dict(version=version,observer=twin,zones=ZONES,district=packed,gameSourceHash=fingerprint,inputs=selected,playerInputs=playing,exe=result['sha256']))
    print(version,'lab' if twin else 'player',len(selected),fingerprint,result.get('sha256','dry-run'))
if __name__=='__main__':
    assert __debug__
    assemble(sys.argv[1],'--observer' in sys.argv,'--check' in sys.argv)
