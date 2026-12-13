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
def frame_measurements(hud):
    hud=patch(hud,'    Map Packet=Make({','''    Map Packet=Make({
        {"gameMs",double(FPlatformTime::ToMilliseconds(GGameThreadTime))},
        {"waitMs",double(FPlatformTime::ToMilliseconds(GGameThreadWaitTime))},
        {"renderMs",double(FPlatformTime::ToMilliseconds(GRenderThreadTime))},
        {"renderWait",double(FPlatformTime::ToMilliseconds(GRenderThreadWaitTime))},
        {"rhiMs",double(FPlatformTime::ToMilliseconds(GRHIThreadTime))},
        {"presentMs",double(FPlatformTime::ToMilliseconds(GSwapBufferTime))},''')
    hud=patch(hud,'#include "RHIGPUReadback.h"', '#include "RHIGPUReadback.h"\n#include "RenderTimer.h"')
    return hud

STRESSTEST=('weight56','weight61')
TIMINGS=('pulse50','silent58','gate59','scope60')
def assemble(version,twin,check):
    if not re.fullmatch('[a-z0-9-]+',version):raise ValueError(version)
    study={'meter119':'crossing119','meter121':'crossing121','meter122':'crossing122','meter123':'crossing123'}
    if (version in ('orbit66','orbit67','survey68') or version in study) and not twin:raise ValueError('study build only')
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
        player_changes.apply(read,write,unit,patch,study.get(version,version))
        if version in study:
            # Capture-only comparison. Restore the former fixed 76-degree field
            # through the same eye. The person in the chair can still look around.
            k='WayfarerCharacter.cpp'
            s=patch(read(k),'Seated&&!HasVesselSeat()?96.f:76.f','76.f')
            write(k,patch(s,'float(76.+20.*Sit)','float(76.+0.*Sit)'))
        if version=='survey68':
            h=read('WayfarerHangarSigns.cpp')
            at='        if(!Room)return false;'
            h=patch(h,at,at+"""
        if(Port.Id==TEXT("relay")){
            FString Audit;
            for(int32 K=0;K<2800;K++){
                if(auto* Part=CastPart(K)){
                    auto Local=Part->GetComponentTransform().GetRelativeTransform(Room->GetComponentTransform());
                    auto Box=Part->CalcBounds(Local).GetBox();
                    const auto lo=Box.Min,hi=Box.Max;
                    if(lo.X>28000||hi.X< -28000||lo.Y>33000||hi.Y< -33000||lo.Z>30000||hi.Z< -30000)continue;
                    Audit+=FString::Printf(TEXT("%d %.3f %.3f %.3f %.3f %.3f %.3f %s\\n"),K,lo.X,lo.Y,lo.Z,hi.X,hi.Y,hi.Z,
                                             *Part->GetAttachParent()->GetName());
                }
            }
            FFileHelper::SaveStringToFile(Audit,*(FPaths::ProjectSavedDir()/TEXT("contact-original.txt")),FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);
        }""")
            write('WayfarerHangarSigns.cpp',h)
        if version in STRESSTEST and not twin:raise ValueError('visual stress case only')
        if version=='survey62' and not twin:raise ValueError('geometry readout only')
        if version in TIMINGS and not twin:raise ValueError('diagnostic only')
        if version=='sample43':
            if not twin:raise ValueError("diagnostic only")
            import measure_commit
            measure_commit.instrument(read,write,patch)
    import district
    from crossing import iteration
    packed={k:h for k,(p,h) in district.containers(version=version,veil=iteration(version)>=75,readout=player_changes.uses_lcd(version),slip=player_changes.ink_stage(version),gate=player_changes.gate_stage(version),sill=player_changes.enameled(version),plating=player_changes.plated(version)).items()} if version!='original' else {}
    playing={k:digest(p) for k,p in src.items()}
    if version in study:
        base=load(OUT/(study[version]+'-fixture/inputs.json'))
        assert base['district']==packed and set(base['playerInputs'])==set(playing)
        assert [Path(k).name for k in playing if playing[k]!=base['playerInputs'][k]]==['WayfarerCharacter.cpp']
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
        recorder=unit('stage_recorder.inl')
        video_slots=48 if iteration(version)>=122 else 9
        if video_slots!=9:recorder=patch(recorder,'int32 VFrames=9,',f'int32 VFrames={video_slots},')
        hud=patch(hud,'using namespace WFData;\nnamespace\n{',recorder+'\nusing namespace WFData;\nnamespace\n{')
        hud=patch(hud,'    virtual void Tick(const FGeometry& Geometry,double Time,float Delta) override{'.strip(),
                  unit('stage_input.inl')+'\n    virtual void Tick(const FGeometry& Geometry,double Time,float Delta) override{')
        hud=patch(hud,'SCompoundWidget::Tick(Geometry,Time,Delta);AdvanceDeparture();','SCompoundWidget::Tick(Geometry,Time,Delta);AdvanceDeparture();ObserveHaul(Delta);')
        hud=patch(hud,'void AWayfarerClientHUD::EndPlay(const EEndPlayReason::Type Reason){','void AWayfarerClientHUD::EndPlay(const EEndPlayReason::Type Reason){FirstHaulObserver::Close();')
        if version=='skymap41' or player_changes.uses_lcd(version):
            hud=patch(hud,'{"monitor",ImageReady}', '{"opening",WFEntry::Arrival()},{"monitor",ImageReady}')
        if version=='sample43':hud=measure_commit.packet(hud,patch)
        if version=='orbit66' or player_changes.plated(version):
            import option_study
            hud=option_study.camera(hud,unit,patch)
        if version=='survey62':
            hud=patch(hud,'#include "WayfarerCharacter.h"','#include "WayfarerCharacter.h"\n#include "EngineUtils.h"')
            hook='    if(Op==TEXT("state"))Packet->SetObjectField(TEXT("data"),St);'
            hud=patch(hud,hook,unit('overhead_pick.inl')+'\n'+hook)
        if version in STRESSTEST:
            hud=patch(hud,'        else if(Op==TEXT("exit")){',unit('sightline_fixture.inl')+'\n        else if(Op==TEXT("exit")){')
        if player_changes.staged_route(version):
            hud=patch(hud,'{"monitor",ImageReady}', '{"pilotBuffer",G.Session.StagedSeconds()},{"monitor",ImageReady}')
        if version in ('witness48','tray49') or (version!='original' and player_changes.yard_stage(version)):
            hud=patch(hud,'    if(Op==TEXT("state"))Packet->SetObjectField(TEXT("data"),St);','''    if(Op==TEXT("state")){
        Packet->SetObjectField(TEXT("data"),St);
        // Read, never author, the carrier layout. Include the bay index,
        // dimensions and product identity so a rotation is not a substitution.
        if(Cargo.HasCarrier() && Cargo.CarrierVisible){
            WFData::List Cases;
            for(const auto& Case:Cargo.Carrier.Cases){
                auto Item=Make({{"type",Case.Code},{"u",Case.Units},{"good",Case.ContentGood},
                                {"name",Case.ContentName},{"position",Vector3(Case.Position)},{"size",Vector3(Case.Size)}});
                Cases.Add(MakeShared<FJsonValueObject>(Item));
            }
            Packet->SetArrayField(TEXT("onForks"),Cases);
        }
    }''')
        if version=='tray49' or (version!='original' and player_changes.yard_stage(version)):
            import single_tray
            hud=single_tray.observe(hud,patch)
        if version in TIMINGS:
            import first_cost
            hud=first_cost.tick(read,write,hud,patch)
        if version in ('crossing116','crossing117','meter122','meter123'):
            import switch_cost
            hud=switch_cost.monitor(read,write,hud,patch)
            if version in ('meter122','meter123'):hud=switch_cost.admission(read,write,hud,patch)
        if version in ('thread38','sample43','crossing116','crossing117','meter122','meter123')+TIMINGS:
            hud=frame_measurements(hud)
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
    if not check:store(control,dict(version=version,observer=twin,videoSlots=video_slots if twin else 0,returnLight=('vent' if version!='original' else ''),zones=ZONES,district=packed,gameSourceHash=fingerprint,inputs=selected,playerInputs=playing,exe=result['sha256']))
    print(version,'lab' if twin else 'player',len(selected),fingerprint,result.get('sha256','dry-run'))
if __name__=='__main__':
    assert __debug__
    assemble(sys.argv[1],'--observer' in sys.argv,'--check' in sys.argv)
