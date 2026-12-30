"""Assemble a release-source selection, optionally adding a hands-off lab-only observation twin."""
from isolate import HERE, LAB, BASE_CLIENT, OUT, ZONES, load, digest, store
from pathlib import Path
import sys,os,re,hashlib
PERF=LAB/'Tools/K01HelmIntegration/perf'
sys.path.insert(0,str(PERF))
from build_perf_client import build_perf_exe
TEMP=Path(os.environ['LOCALAPPDATA'])/'Temp'
LEGACY_ENGINE=Path('C:/Program Files/Epic Games/UE_5.8/Engine')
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
def module_headers(read,write):
    """Apply IWYU to the final selection, after legacy overrides have added their includes."""
    for leaf in ('ClientHUD','GameRuntime','PackageAudit','Session'):
        name='Wayfarer'+leaf
        src=read(name+'.cpp')
        first='#include "'+name+'.h"\n'
        if first not in src:
            raise ValueError('missing own header in '+name)
        if not src.startswith(first):
            if src.index(first)>1024:raise ValueError('conditional header '+name)
            # Leave includes inside embedded, separately guarded source intact.
            write(name+'.cpp',first+src.replace(first,'',1))
    # This module contains standalone audit translation units with private
    # free functions of the same name. Do not combine them in a Unity TU.
    module='WayfarerRuntime.Build.cs'
    write(module,patch(read(module),'PCHUsage = PCHUsageMode.UseExplicitOrSharedPCHs;',
              'PCHUsage = PCHUsageMode.UseExplicitOrSharedPCHs;\n        bUseUnity = false;'))
    # 5.9 rounds doubles to int64. Keep the original rounding and range.
    # Match only the actual checked format and expression, never unrelated UI.
    for leaf,n in [('Gameplay.cpp',1),('Instrument225.h',6),('KestrelDisplayFace.inl',3),
                   ('Navigation580.inl',2),('RoutePreview.cpp',1),('TradeRoutes.cpp',1),('ViewTrade.cpp',2),('Workbench298.inl',3)]:
        name='Wayfarer'+leaf
        s=read(name)
        fmt=r'(\bPrintf\(TEXT\("[^"\n]*?%[+03]*)(d)([^"\n]*"\),(?:Side\.Patched\?TEXT\("临修后可用推力"\):TEXT\("可用推力"\),|UI\.Interstellar\?TEXT\("剩余"\):TEXT\("距进近"\),)?FMath::(?:Round|Floor|Ceil)ToInt\()'
        s,count=re.subn(fmt,r'\1lld\3',s)
        if count!=n:raise ValueError(('check integer width',name,count,n))
        write(name,s)
    name='WayfarerViewTrade.cpp'
    write(name,patch(read(name),'4→8°C约%d秒；应急保冷余量%d秒。','4→8°C约%lld秒；应急保冷余量%lld秒。'))
    name='WayfarerHangarSigns.cpp'
    s=patch(read(name),'auto band=[&](int mat,Turn outside,Turn inside){','auto band=[&](int mat,Turn outside,Turn innerEdge){')
    write(name,patch(s,'for(Turn ring:{outside,inside}){','for(Turn ring:{outside,innerEdge}){'))

def assemble(version,twin,check,*,selection_only=False):
    if not re.fullmatch('[a-z0-9-]+',version):raise ValueError(version)
    study={'meter119':'crossing119','meter121':'crossing121','meter122':'crossing122','meter123':'crossing123'}
    if (version in ('orbit66','orbit67','survey68') or version in study) and not twin:raise ValueError('study build only')
    from crossing import iteration
    active=iteration(version)>=170
    if active and not selection_only:
        from project59 import build
        return build(version,twin,check)
    if selection_only and not active:
        raise ValueError('Use the original pinned builder for old receipts')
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
    packed={k:h for k,(p,h) in district.containers(version=version,veil=iteration(version)>=75,readout=player_changes.uses_lcd(version),slip=player_changes.ink_stage(version),gate=player_changes.gate_stage(version),sill=player_changes.enameled(version),plating=player_changes.plated(version)).items()} if version!='original' and not selection_only else {}
    if active:module_headers(read,write)
    if iteration(version)>=171:
        # Even when world initialization fails, Slate paints until the user
        # leaves. Its font needs the HUD's reflected reference across GC.
        name='WayfarerClientHUD.cpp'
        h=patch(read(name),'auto FatalFont=LoadObject<UFont>','InterfaceFont=LoadObject<UFont>')
        for size in (20,22):
            h=patch(h,f'FSlateFontInfo(FatalFont,{size})',f'FSlateFontInfo(InterfaceFont.Get(),{size})')
        if 'FatalFont' in h or 'UPROPERTY() TObjectPtr<UFont> InterfaceFont;' not in read('WayfarerClientHUD.h'):
            raise ValueError('Startup error font lifetime changed')
        write(name,h)
    if iteration(version)>=172:
        # Both the HUD and runtime can be the first BeginPlay caller. Keep
        # the first rejection, don't re-register components into that world.
        name='WayfarerGameRuntime.cpp'
        write(name,patch(read(name),'    if(IsReady())return true;\n    WFEntry::Show();',
            '    if(IsReady())return true;\n    if(!StartupError.IsEmpty())return false;\n    WFEntry::Show();'))
    if iteration(version)>=183:
        from frontier.install import apply as frontier_changes
        frontier_changes(read,write,patch,iteration(version))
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
            if iteration(version)>=233:
                # Snapshot each recorded market quote on the synchronous fixture
                # thread only. The live pilot and their board stay untouched.
                sound=patch(sound,'Map QuayBoard(){','Map QuayReplayQuote;\nMap QuayBoard(){\n    if(QuayReplayQuote)return QuayReplayQuote;')
            if iteration(version)>=290:
                witness=unit('frontier/traffic_witness.inl')
                if iteration(version)>=301:
                    witness=patch(witness,'    int32 shown=0,','    int32 tiers301[3]={};\n    int32 shown=0,')
                    witness=patch(witness,'        ++shown;','        ++shown; if(K.Level>=0&&K.Level<3)++tiers301[K.Level];')
                    witness=patch(witness,'    return R;', '''    Set(R,"nearCount",tiers301[0]);
    Set(R,"middleCount",tiers301[1]);
    Set(R,"farCount",tiers301[2]);
    return R;''')
                if iteration(version)>=291:
                    witness=patch(witness,'    return R;', '    Set(R,"lampStatus",LampState291());\n    return R;')
                if iteration(version)>=297:
                    anchor='#include "WayfarerWorld.h"'
                    sound=patch(sound,anchor,anchor+'\nextern bool WFSisterBerth66(AWayfarerWorld&,const TCHAR*,int32,FTransform&,float*);')
                    witness=patch(witness,'    return R;',unit('frontier/pier_witness.inl')+'\n    return R;')
                    if iteration(version)>=300:
                        witness=patch(witness,'    return R;', '''    if(Link&&Owner.IsValid()&&Owner->Stations){
        auto& Dock300=*Owner->Stations;
        Set(R,"heads",WFPierSignals67(Dock300));
        Set(R,"lens1",WFReadPier300(Dock300,0));
        Set(R,"lens2",WFReadPier300(Dock300,1));
        Set(R,"lens3",WFReadPier300(Dock300,2));
    }
    return R;''')
                    if 311<=iteration(version)<=313:
                        sound=patch(sound,anchor,anchor+'\nextern int32 WFReadBerth101(AWayfarerWorld&,int32);')
                        witness=patch(witness,'        Set(R,"heads",WFPierSignals67(Dock300));',
                            '        Set(R,"heads",WFPierSignals67(Dock300));\n'
                            '        Set(R,"berthL",WFReadBerth101(Dock300,1));\n'
                            '        Set(R,"berthR",WFReadBerth101(Dock300,2));\n'
                            '        Set(R,"stayL",Link->Stay101[0+(0>=Link->Home297?1:0)]);\n'
                            '        Set(R,"stayR",Link->Stay101[1+(1>=Link->Home297?1:0)]);')
                    if iteration(version)>=298:
                        witness=patch(witness,'    return R;', '''    if(Owner.IsValid()&&Owner->Stations){
        if(const auto* Edge=Owner->Stations->Resolve(TEXT("world/haven/Edge298"))){
            Set(R,"galleryY",Edge->GetRelativeLocation().Y*.01);
            Set(R,"edgeParts",Edge->GetNumChildrenComponents());
        }
        if(const auto* Floor=Owner->Stations->Resolve(TEXT("world/haven/FreightHangar")))
            Set(R,"apronY",Floor->GetRelativeLocation().Y*.01);
    }
    return R;''')
                if version=='crossing410':
                    probe=unit('frontier/traffic_observe410.inl')
                    witness=probe+'\n'+patch(witness,'    return R;','    Pass410.readout(R);\n    return R;')
                    sound=patch(sound,'    WatchTick(G,Now);','    Pass410.sample(Delta);\n    WatchTick(G,Now);')
                if version in ('crossing427','crossing428'):
                    witness=patch(witness,'    return R;',unit('frontier/sight_witness427.inl')+'    return R;')
                sound=patch(sound,'static void ClearPeers(){',witness+'\nstatic void ClearPeers(){')
            write('WayfarerGameRuntime.cpp',sound)
        hud=read('WayfarerClientHUD.cpp')
        recorder=unit('stage_recorder.inl')
        if iteration(version)>=240:
            # The observer reports pending PSO work on its own last frame
            # and before it releases callbacks. No wait, no change to priority.
            recorder='#include "PipelineStateCache.h"\n'+recorder
            recorder=patch(recorder,'    Publish(32,3);',
                '    Publish(92,1u+PipelineStateCache::NumActivePrecacheRequests());Publish(32,3);')
            recorder=patch(recorder,'    auto Id=++FrameSeq;',
                '    auto Id=++FrameSeq;Publish(88,1u+PipelineStateCache::NumActivePrecacheRequests());')
        if iteration(version)>=289:
            # Reserved observer header. A profile's Engine.ini is only an intention,
            # so record the effective shader warm-up mode once on the game thread.
            recorder='#include "HAL/IConsoleManager.h"\n'+recorder
            recorder=patch(recorder,'    Publish(32,1);',
                '    if(const auto* V=IConsoleManager::Get().FindConsoleVariable(TEXT("r.PSOPrecache.Mode")))'
                '{Publish(96,1u+V->GetInt());}\n    Publish(32,1);')
        if iteration(version)>=183:
            if iteration(version)>=233:
                recorder=unit('frontier/yard_witness.inl')+'\n'+recorder
            recorder='#include "WayfarerSaveStore.h"\n'+unit('frontier/observation.inl')+'\n'+recorder
            if iteration(version)>=204:
                end='    Set(r,"made",record().Made);Set(r,"ok",bool(FWayfarerSaveStore::Decode(encode())));'
                recorder=patch(recorder,end,unit('frontier/relay_evidence.inl')+'\n'+end)
        if iteration(version)>=179:
            recorder='#include "RenderTimer.h"\n'+recorder
            key='    LastTick=Now; Publish(At+24,Id);Publish(64,Id);'
            recorder=patch(recorder,key,'''    // Observation twin only. Use the spare last word of each clock slot.
    // Prior completed counters, 2 ms bins through 508 ms, 255 = saturated.
    auto bin=[](uint32 Cycles)->uint32{
        return uint32(FMath::Clamp(int(FPlatformTime::ToMilliseconds(Cycles)*.5f+.5f),0,255));
    };
    Publish(At+28,bin(GGameThreadTime)|(bin(GGameThreadWaitTime)<<8)
         |(bin(GRenderThreadTime)<<16)|(bin(GRHIThreadTime)<<24));
'''+key)
        if iteration(version)>=399:
            # Wide UI reviews alone need 2560-pixel swapchain frames. The usual
            # capture keeps its 1920-wide mapping; no change to a player build.
            recorder=patch(recorder,'BaseVideo=Start+AFrames*PCM, Size=BaseVideo+VFrames*(Pix+64);',
                'BaseVideo=Start+AFrames*PCM;\nstatic uint32 FrameBytes=Pix;')
            recorder=patch(recorder,'    Area=FPlatformMemory::MapNamedSharedMemoryRegion',
                '    FrameBytes=FParse::Param(FCommandLine::Get(),TEXT("FirstHaulWide"))?2560u*1080u*4u:Pix;\n'
                '    const uint32 Size=BaseVideo+VFrames*(FrameBytes+64);\n'
                '    Area=FPlatformMemory::MapNamedSharedMemoryRegion')
            recorder=patch(recorder,'||W>1920||H>1080','||W>int32(FrameBytes/(1080u*4u))||H>1080')
            recorder=patch(recorder,'(Seq%VFrames)*(Pix+64)','(Seq%VFrames)*(FrameBytes+64)')
        video_slots=48 if iteration(version)>=122 else 9
        if video_slots!=9:recorder=patch(recorder,'int32 VFrames=9,',f'int32 VFrames={video_slots},')
        hud=patch(hud,'using namespace WFData;\nnamespace\n{',recorder+'\nusing namespace WFData;\nnamespace\n{')
        hud=patch(hud,'    virtual void Tick(const FGeometry& Geometry,double Time,float Delta) override{'.strip(),
                  unit('stage_input.inl')+'\n    virtual void Tick(const FGeometry& Geometry,double Time,float Delta) override{')
        hud=patch(hud,'SCompoundWidget::Tick(Geometry,Time,Delta);AdvanceDeparture();','SCompoundWidget::Tick(Geometry,Time,Delta);AdvanceDeparture();ObserveHaul(Delta);')
        if iteration(version)>=183:
            key='    if(Op==TEXT("state"))Packet->SetObjectField(TEXT("data"),St);'
            hud=patch(hud,key,key+'\n    if(Op==TEXT("state")&&Arg==TEXT("frontier"))Packet->SetObjectField(TEXT("frontier"),FrontierCases::ProveDistrict());')
        if iteration(version)>=190:
            hud=patch(hud,'#include "WayfarerSaveStore.h"','#include "WayfarerSaveStore.h"\n#include "WayfarerEngineerPawn.h"')
            hud=patch(hud,key,key+'\n'+unit('frontier/watch_witness.inl'))
        if iteration(version)>=254:
            proof=unit('frontier/ship_witness.inl')
            if iteration(version)>=473:
                from frontier.berth_view128 import witness as berth_clock
                hud,proof=berth_clock(patch,hud,proof)
            if iteration(version)>=255:
                line='        Section->SetArrayField(TEXT("bounds"),Rows);'
                proof=patch(proof,line,unit('frontier/section_witness.inl')+'\n'+line)
                if iteration(version)>=258:
                    proof=patch(proof,line,unit('frontier/exposure_witness.inl')+'\n'+line)
                if iteration(version)>=260:
                    proof=patch(proof,'||sm->GetComponentLocation().Z<3000.','')
                    proof=patch(proof,'sm->IsRenderStateCreated(),sm->GetName()', 'sm->IsRenderStateCreated(),sm->GetSceneProxy()!=nullptr,sm->GetName()')
                    proof=patch(proof,'            Inspect(TEXT("rackCapture")','''            Section->SetNumberField(TEXT("samplesPending"),Mdl.StockQueued);
            Section->SetNumberField(TEXT("pads"),Mdl.Touched.Num());
            Inspect(TEXT("rackCapture")''')
                if iteration(version)>=261:
                    proof=patch(proof,'sm->GetSceneProxy()!=nullptr,sm->GetName()', '''sm->GetSceneProxy()!=nullptr,sm->GetName(),
                        sm->GetStaticMesh()->GetRenderData()!=nullptr,
                        sm->GetStaticMesh()->GetRenderData()&&sm->GetStaticMesh()->GetRenderData()->IsInitialized()''')
                    proof=patch(proof,'            Section->SetNumberField(TEXT("pads")','''            Section->SetArrayField(TEXT("eyeCm"),Vector3(Mdl.Plan.Eye->GetComponentLocation()-Mdl.Aim));
            Section->SetNumberField(TEXT("pads")''')
            if iteration(version)>=262:
                hud=patch(hud,'#include "Framework/Application/SlateApplication.h"', '#include "Framework/Application/SlateApplication.h"\n#include "Framework/Application/SlateUser.h"\n#include "Widgets/SWindow.h"\n#include "Input/HittestGrid.h"')
                hud=patch(hud,'FString FirstHaulAck;', 'TSharedPtr<FSlateVirtualUserHandle> MiniUser;\nFVector2D MiniLast=FVector2D::ZeroVector;\nFString FirstHaulAck;')
                hud=patch(hud,'TSharedPtr<FSlateVirtualUserHandle> MiniUser;', 'FDelegateHandle DeferredPointer; TFunction<void()> DeferredPadPress;\nTSharedPtr<FSlateVirtualUserHandle> MiniUser;')
                hud=patch(hud,'    O::State(Packet);',unit('frontier/pointer_witness.inl')+'\n    O::State(Packet);')
            if iteration(version)>=306:
                anchor='        Section->SetArrayField(TEXT("bounds"),Rows);'
                proof=patch(proof,anchor,unit('frontier/bay_witness306.inl')+'\n'+anchor)
                if iteration(version)>=307:
                    proof=patch(proof,anchor,unit('frontier/bay_gate307.inl')+'\n'+anchor)
            hud=patch(hud,key,key+'\n'+proof)
        if iteration(version)>=233:
            hud=patch(hud,key,key+'\n    if(Op==TEXT("state")&&Arg==TEXT("commission"))Packet->SetObjectField(TEXT("earned"),FrontierCases::EarnShip(In,G.Session));')
        if iteration(version)>=227:
            hud=patch(hud,'#include "WayfarerEngineerPawn.h"',
                      '#include "WayfarerEngineerPawn.h"\n#include "Components/StaticMeshComponent.h"\n#include "Engine/StaticMesh.h"\nnamespace WFLane { AActor* VisiblePeer(); }')
            sample=unit('frontier/hull_witness.inl')
            if iteration(version)>=230:
                decl='                auto box=part->Bounds.GetBox();'
                sample=patch(sample,decl,decl+'''
                const auto id=part->GetName();
                if(id.StartsWith(TEXT("BayGear"))&&id.EndsWith(TEXT("Shoe"))){
                    sample->SetNumberField(id,box.Min.Z);
                }''')
            if iteration(version)>=231:
                sample=patch(sample,'            int count=0,blocking=0;', '''            int count=0,blocking=0;
            int stairs=0,links=0;
            TInlineComponentArray<UPrimitiveComponent*> draw(other);
            int obstruct=0;
            for(auto* primitive:draw)if(primitive&&primitive->GetCollisionEnabled()!=ECollisionEnabled::NoCollision)++obstruct;
            Set(sample,"contact",obstruct);''')
                sample=patch(sample,'                ++count;', '''                ++count;
                const auto meshName=part->GetStaticMesh()->GetPathName();
                if(meshName.Contains(TEXT("/FirstHaulAccess/")))++stairs;
                if(meshName.Contains(TEXT("/K01ForeGear915/"))||meshName.Contains(TEXT("/K01ForeFoot908/")))++links;''')
                sample=patch(sample,'            Set(sample,"foot",base);','''            Set(sample,"foot",base);
            Set(sample,"stairs",stairs);
            Set(sample,"legParts",links);''')
            if iteration(version)>=232:
                item='                if(meshName.Contains(TEXT("/FirstHaulAccess/")))++stairs;'
                sample=patch(sample,item,item+'''
                const auto asset=part->GetStaticMesh()->GetName();
                if(meshName.Contains(TEXT("/FirstHaulDoorway/"))||asset.StartsWith(TEXT("SM_Kestrel"))||
                   asset.StartsWith(TEXT("SM_NativeFold8"))||asset.StartsWith(TEXT("SM_Airlock_"))){
                    sample->SetNumberField(asset,sample->HasField(asset)?sample->GetNumberField(asset)+1.:1.);
                }''')
            if iteration(version)>=235:
                sample+='\n'+unit('frontier/cart_witness.inl')
            if iteration(version)>=238:
                sample=patch(sample,'Set(observed,"truck",model.RoverVisible);',
                    '''Set(observed,"truck",model.RoverVisible);
                Set(observed,"busy",model.Busy());
                Set(observed,"onPad",model.OnReturnPad());
                Set(observed,"open",double(model.EntryOpening));
                Set(observed,"carrier",model.CarrierVisible);''')
            hud=patch(hud,key,key+'\n'+sample)
        if iteration(version)>=205:
            hud=patch(hud,key,key+'\n    if(Op==TEXT("state")&&Arg==TEXT("quay")){if(auto desk=WFLane::QuayBoard()) Packet->SetObjectField(TEXT("quay"),desk);}')
        if iteration(version)>=290:
            hud=patch(hud,'    WFData::Map QuayBoard();','    WFData::Map QuayBoard();\n    WFData::Map VisibleTraffic290();')
            hud=patch(hud,key,key+'\n    if(Op==TEXT("state")&&Arg==TEXT("quay")) Packet->SetObjectField(TEXT("visiting"),WFLane::VisibleTraffic290());'
                     '\n    if(const auto* V=IConsoleManager::Get().FindConsoleVariable(TEXT("r.PSOPrecache.GlobalShaders"))) Packet->SetNumberField(TEXT("preloadCompute"),V->GetInt());')
        if iteration(version)>=279:
            hud=patch(hud,'    WFData::Map QuayBoard();','    WFData::Map QuayBoard();\n    WFData::Map ReadYard279();')
            hud=patch(hud,key,key+'\n    if(Op==TEXT("state")&&Arg==TEXT("site")) Packet->SetObjectField(TEXT("site"),WFLane::ReadYard279());')
        if iteration(version)>=285:
            hud=patch(hud,'    WFData::Map ReadYard279();','    WFData::Map ReadYard279();\n    WFData::Map ReadMill285();')
            hud=patch(hud,key,key+'\n    if(Op==TEXT("state")&&Arg==TEXT("mill")) Packet->SetObjectField(TEXT("mill"),WFLane::ReadMill285());')
        hud=patch(hud,'void AWayfarerClientHUD::EndPlay(const EEndPlayReason::Type Reason){','void AWayfarerClientHUD::EndPlay(const EEndPlayReason::Type Reason){FirstHaulObserver::Close();')
        if iteration(version)>=172:
            failure='auto Message=Runtime?Runtime->StartupError:TEXT("运行关卡缺少游戏管理器。");'
            hud=patch(hud,failure,failure+'if(FirstHaulObserver::Buffer)FirstHaulObserver::State(WFData::Make({{"id",0},{"startupFailure",Message}}));')
        if iteration(version)>=180:
            key='{"cartVisible",Cargo.RoverVisible}'
            hud=patch(hud,key,key+''',{"storeSeat",Cargo.OnReturnPad()},{"stopView",Cargo.ShowingStop()},
        {"truckInShip",Vector3(Runtime->Cargo?Runtime->Cargo->RoverPoseInShip().GetLocation():FVector::ZeroVector)}''')
        if version=='skymap41' or player_changes.uses_lcd(version):
            hud=patch(hud,'{"monitor",ImageReady}', '{"opening",WFEntry::Arrival()},{"monitor",ImageReady}')
        if iteration(version)>=143:
            hud=patch(hud,'{"qMotion",LegNow.Animate}', '''{"qMotion",LegNow.Animate},
        {"passage",Array({double(LegNow.Passage.Coupling),double(LegNow.Passage.Distance),
         double(LegNow.Passage.Rate),double(LegNow.Passage.Hum),double(LegNow.Passage.Field)})}''')
        if iteration(version)>=125:
            hud=patch(hud,'{"pending",Cargo.PendingUnits()}', '''{"pending",Cargo.PendingUnits()},{"clamped",Cargo.ClampedMask()},
        {"takeUp",Cargo.TakingUp()},{"pawl0",double(Cargo.Pawl(0))},{"pawl1",double(Cargo.Pawl(1))},{"pawl3",double(Cargo.Pawl(3))}''')
        if version=='sample43':hud=measure_commit.packet(hud,patch)
        if version=='orbit66' or player_changes.plated(version):
            import option_study
            hud=option_study.camera(hud,unit,patch)
            if iteration(version)>=166:hud=option_study.vessel_photos(hud,unit,patch)
            if iteration(version)>=230:
                hook='        else if(Op==TEXT("exit")){'
                camera=unit('frontier/apron_camera.inl')
                if iteration(version)>=235:
                    camera=patch(camera,'FVector(0.,0.,-36.)','Arg==TEXT("cart")?FVector(0.,785.,-58.):FVector(0.,0.,-36.)')
                    camera=patch(camera,'Arg==TEXT("side")?FVector(', 'Arg==TEXT("cart")?FVector(-1100.,1970.,145.):Arg==TEXT("side")?FVector(')
                    camera=patch(camera,'Arg==TEXT("side")?70.f:62.f','Arg==TEXT("cart")?71.f:Arg==TEXT("side")?70.f:62.f')
                    if iteration(version)>=237:
                        # C03's ramp is on the port side, opposite K01's platform.
                        camera=patch(camera,'Arg==TEXT("cart")?FVector(0.,785.,-58.)',
                            'Arg==TEXT("ramp")?FVector(-785.,-830.,-112.):Arg==TEXT("cart")?FVector(0.,785.,-58.)')
                        camera=patch(camera,'Arg==TEXT("cart")?FVector(-1100.,1970.,145.)',
                            'Arg==TEXT("ramp")?FVector(-232.,-2210.,155.):Arg==TEXT("cart")?FVector(-1100.,1970.,145.)')
                hud=patch(hud,hook,camera+'\n'+hook)
        if version=='survey62':
            hud=patch(hud,'#include "WayfarerCharacter.h"','#include "WayfarerCharacter.h"\n#include "EngineUtils.h"')
            hook='    if(Op==TEXT("state"))Packet->SetObjectField(TEXT("data"),St);'
            hud=patch(hud,hook,unit('overhead_pick.inl')+'\n'+hook)
        if version in STRESSTEST:
            hud=patch(hud,'        else if(Op==TEXT("exit")){',unit('sightline_fixture.inl')+'\n        else if(Op==TEXT("exit")){')
        if player_changes.staged_route(version):
            hud=patch(hud,'{"monitor",ImageReady}', '{"pilotBuffer",G.Session.StagedSeconds()},{"monitor",ImageReady}')
        if iteration(version)>=177:
            hud=patch(hud,'{"monitor",ImageReady}', '{"cropCpu",WFEntry::CultivationCpuMs},{"cropWait",WFEntry::CultivationWaitMs},{"cropMount",WFEntry::CultivationMountMs},{"cropTris",WFEntry::CultivationTriangles},{"monitor",ImageReady}')
        if iteration(version)>=178:
            hud=patch(hud,'{"monitor",ImageReady}', '{"cropRequests",WFEntry::CropRequests},{"cropPages",WFEntry::CropPages},{"cropUploaded",WFEntry::CropUploaded},{"cropFault",WFEntry::CropFault},{"cropPeak",WFEntry::CropPeakMs},{"monitor",ImageReady}')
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
        if version in ("crossing132","crossing133","crossing134","crossing135"):
            import passage_cost
            hud=passage_cost.watch(read,write,hud,patch)
        if version in TIMINGS:
            import first_cost
            hud=first_cost.tick(read,write,hud,patch)
        if version in ('crossing116','crossing117','meter122','meter123'):
            import switch_cost
            hud=switch_cost.monitor(read,write,hud,patch)
            if version in ('meter122','meter123'):hud=switch_cost.admission(read,write,hud,patch)
        if version in ('thread38','sample43','crossing116','crossing117','meter122','meter123','crossing132','crossing133','crossing134','crossing135')+TIMINGS:
            hud=frame_measurements(hud)
        if iteration(version)>=291:
            hud=patch(hud,'EKeys::V,EKeys::Home,EKeys::Escape,','EKeys::V,EKeys::H,EKeys::Home,EKeys::Escape,')
        if iteration(version)>=292:
            from frontier import lamp_life
            sound,hud=lamp_life.observer(sound,hud,patch)
            if iteration(version)>=294:
                from frontier import approach_probe
                sound,hud=approach_probe.observer(sound,hud,patch)
            write('WayfarerGameRuntime.cpp',sound)
        if iteration(version)>=302:
            from frontier import look302
            hud=look302.observer(hud,patch)
        if iteration(version)>=330:
            from frontier import keys329
            hud=keys329.observer(hud,patch)
        if iteration(version)>=333:
            from frontier import slots333
            hud=slots333.observer(hud,patch)
        if iteration(version)>=334:
            from frontier import deal334
            hud=deal334.observer(hud,patch)
        if version=='crossing304':
            from frontier import bench304
            hud=bench304.observer(hud,patch,unit)
        if version=='crossing431':
            from frontier import fittings431
            hud=fittings431.observer(hud,patch,unit)
        if iteration(version)>=323:
            from frontier import fit323
            hud=fit323.observer(hud,patch)
        if version=='crossing342':
            anchor='if(Op==TEXT("state")&&Arg==TEXT("look302")){'
            hud=patch(hud,anchor,unit('frontier/yield_witness342.inl')+'\n'+anchor)
        if version=='crossing439':
            anchor='if(Op==TEXT("state")&&Arg==TEXT("look302")){'
            hud=patch(hud,anchor,unit('frontier/relay_witness439.inl')+'\n'+anchor)
        if version=='crossing350':
            anchor='if(Op==TEXT("state")&&Arg==TEXT("look302")){'
            hud=patch(hud,anchor,unit('frontier/origin_witness350.inl')+'\n'+anchor)
        if version=='crossing354':
            anchor='if(Op==TEXT("state")&&Arg==TEXT("look302")){'
            hud=patch(hud,anchor,unit('frontier/rail_witness351.inl')+'\n'+anchor)
        if version=='crossing355':
            anchor='if(Op==TEXT("state")&&Arg==TEXT("look302")){'
            hud=patch(hud,anchor,unit('frontier/cold_witness355.inl')+'\n'+anchor)
        if version=='crossing356':
            anchor='if(Op==TEXT("state")&&Arg==TEXT("look302")){'
            hud=patch(hud,'#include "WayfarerEngineerPawn.h"', '#include "WayfarerEngineerPawn.h"\n#include "WayfarerPackageAudit.h"\n#include "WayfarerColdChain.h"\nnamespace Watch356 { WFData::List Drain(); int Missing(); }')
            hud=patch(hud,anchor,unit('frontier/crew_witness356.inl')+'\n'+anchor)
            sound=patch(sound,'namespace WFInteriorSound {',unit('frontier/crew_trace356.inl')+'\nnamespace WFInteriorSound {')
            sound=patch(sound,'Engineer->Advance(Delta);','Engineer->Advance(Delta);Watch356::Step(*this,Delta);')
            write('WayfarerGameRuntime.cpp',sound)
        if version in ('crossing357','crossing358','crossing359'):
            anchor='if(Op==TEXT("state")&&Arg==TEXT("look302")){'
            hud=patch(hud,'#include "WayfarerEngineerPawn.h"', '#include "WayfarerEngineerPawn.h"\n#include "WayfarerPackageAudit.h"\n#include "WayfarerColdChain.h"\nnamespace Watch356 { WFData::List Drain(); int Missing(); }')
            hud=patch(hud,anchor,unit('frontier/crew_witness356.inl')+'\n'+anchor)
            sound=patch(sound,'namespace WFInteriorSound {',unit('frontier/crew_trace357.inl')+'\nnamespace WFInteriorSound {')
            sound=patch(sound,'Engineer->Advance(Delta);','Engineer->Advance(Delta);Watch356::Step(*this,Delta);')
            write('WayfarerGameRuntime.cpp',sound)
        if version=='crossing360':
            anchor='if(Op==TEXT("state")&&Arg==TEXT("look302")){'
            hud=patch(hud,'#include "WayfarerEngineerPawn.h"', '#include "WayfarerEngineerPawn.h"\n#include "WayfarerPackageAudit.h"\n#include "WayfarerColdChain.h"')
            hud=patch(hud,anchor,unit('frontier/pay_witness360.inl')+'\n'+anchor)
        if version=='crossing363':
            anchor='if(Op==TEXT("state")&&Arg==TEXT("look302")){'
            hud=patch(hud,anchor,unit('frontier/history_witness363.inl')+'\n'+anchor)
        if version=='crossing364':
            anchor='if(Op==TEXT("state")&&Arg==TEXT("look302")){'
            hud=patch(hud,anchor,unit('frontier/lease_witness364.inl')+'\n'+anchor)
        if version=='crossing365':
            anchor='if(Op==TEXT("state")&&Arg==TEXT("look302")){'
            lease=unit('frontier/lease_witness364.inl')
            lease=patch(lease,'Arg==TEXT("lease364")','(Arg==TEXT("lease364")||Arg==TEXT("quote365"))')
            key='const auto pre364=quote364(Ch364::Rent);'
            lease=patch(lease,key,key+'\n'+unit('frontier/lease_witness365.inl'))
            hud=patch(hud,anchor,lease+'\n'+anchor)
        if version=='crossing367':
            anchor='if(Op==TEXT("state")&&Arg==TEXT("look302")){'
            hud=patch(hud,anchor,unit('frontier/capacity_witness367.inl')+'\n'+anchor)
        if version=='crossing368':
            anchor='if(Op==TEXT("state")&&Arg==TEXT("look302")){'
            hud=patch(hud,anchor,unit('frontier/capacity_witness367.inl')+'\n'+unit('frontier/capital_witness368.inl')+'\n'+anchor)
        if version in ('crossing369','crossing370'):
            from frontier import handover104
            hud=handover104.observer(hud,patch)
            sound=handover104.observe_runtime(sound,patch,lambda n:unit('frontier/'+n))
            if version=='crossing370':
                marker='if(Op==TEXT("state")&&Arg==TEXT("handover104"))Packet->SetObjectField'
                hud=patch(hud,marker,'if(Op==TEXT("state")&&Arg==TEXT("handover104"))Packet->SetStringField(TEXT("pilotToast"),FPlatformTime::Seconds()<ToastUntil?ToastText():FString());\n    '+marker)
            write('WayfarerGameRuntime.cpp',sound)
        if version=='crossing401':
            # Pose-only checks in the local observation twin; no hook on the player.
            key='void ObserveHaul(float FrameDelta) {'
            hud=patch(hud,key,'bool SternDrift401=false;\n'+key)
            key='    O::Frame(Now,FrameDelta);'
            hud=patch(hud,key,key+'''
    if(SternDrift401 && Runtime->Game->Seated && !Runtime->Game->Blocked()){
        auto& Nav401=Runtime->Game->Flight;
        Nav401.State.Position.Z=FMath::Min(Nav401.State.Position.Z+1.5f*FrameDelta,
            FWayfarerFlight::Port(TEXT("haven")).Z-.75f);
    }''')
            key='if(Op==TEXT("state"))FirstHaulAck=Op;'
            hud=patch(hud,key,key+'\n'+unit('frontier/stern_pose401.inl'))
            key='if(Op==TEXT("state")&&Arg==TEXT("look302")){'
            hud=patch(hud,key,unit('frontier/stern_read401.inl')+'\n'+key)
        if version=='crossing402':
            # Only the observer: feed a quarter of a lateral stick. Dynamics,
            # collision, approach clock, steering and camera remain production.
            key='namespace FirstHaulObserver {'
            hud=patch(hud,key,key+' extern float Strafe402;')
            sound=patch(sound,key,key+' float Strafe402=0.f;')
            key='Simulate(Delta,Manual,Input.Y,Input.X,RollKey);'
            sound=patch(sound,key,'''if(FirstHaulObserver::Strafe402!=0.f && Game->Seated && !Game->Blocked())
        Input.X=FirstHaulObserver::Strafe402;
    '''+key)
            write('WayfarerGameRuntime.cpp',sound)
            key='if(Op==TEXT("state"))FirstHaulAck=Op;'
            hud=patch(hud,key,key+'\n'+unit('frontier/stern_pose402.inl'))
            key='if(Op==TEXT("state")&&Arg==TEXT("look302")){'
            hud=patch(hud,key,unit('frontier/stern_read401.inl')+'\n'+key)
        if version in ('crossing403','crossing404','crossing405'):
            key='Eye->SetNumberField(TEXT("backGate"),Runtime->Stations->BackGate(GateId));'
            hud=patch(hud,key,key+'\n'+unit('frontier/walk_watch403.inl'))
        write('WayfarerClientHUD.cpp',hud)
    selected={k:digest(p) for k,p in src.items()}
    assert {k.rsplit('/',1)[1] for k in selected if selected[k]!=playing[k]}==({'WayfarerClientHUD.cpp','WayfarerRuntime.cpp'}|({'WayfarerGameRuntime.cpp'} if version!='original' else set()) if twin else set())
    if not twin:
        assert not any(b'FirstHaulObserver' in f.read_bytes() for f in extra.values())
    fingerprint=hashlib.sha256(repr(sorted(playing.items())).encode()).hexdigest()
    if selection_only:
        # Preserve the complete production hash checks even when only preparing
        # the new engine workspace. No legacy compiler or package is invoked.
        proof=build_perf_exe(LAB,extra['WayfarerRuntime/Private/HelmInstallAudit.inl'],LEGACY_ENGINE,
            TEMP/'WayfarerPackaging/20261031-182805-0c5b8b53',TEMP/'ZGHaul59',target,dry_run=True,
            extra={k:p for k,p in extra.items() if k!='WayfarerRuntime/Private/HelmInstallAudit.inl'})
        return src,dict(version=version,observer=twin,videoSlots=video_slots if twin else 0,
            returnLight='vent',zones=ZONES,gameSourceHash=fingerprint,inputs=selected,
            playerInputs=playing,diffProof=proof['diffProof'])
    control=target/'inputs.json'
    if not check and (target/'build.json').is_file() and control.is_file():
        old=load(control);result=load(target/'build.json')
        if old['inputs']==selected and (target/result['binary']).exists() and digest(target/result['binary'])==result['sha256']:
            print('verified cached',target.name,result['sha256']);return
    result=build_perf_exe(LAB,extra.pop('WayfarerRuntime/Private/HelmInstallAudit.inl'),LEGACY_ENGINE,
        TEMP/'WayfarerPackaging/20261031-182805-0c5b8b53',TEMP/'ZGHelmPerfProbe',target,dry_run=check,extra=extra)
    if not check:store(control,dict(version=version,observer=twin,videoSlots=video_slots if twin else 0,returnLight=('vent' if version!='original' else ''),zones=ZONES,district=packed,gameSourceHash=fingerprint,inputs=selected,playerInputs=playing,exe=result['sha256']))
    print(version,'lab' if twin else 'player',len(selected),fingerprint,result.get('sha256','dry-run'))
if __name__=='__main__':
    assert __debug__
    assemble(sys.argv[1],'--observer' in sys.argv,'--check' in sys.argv)
