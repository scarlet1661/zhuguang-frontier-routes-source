#include "DynamicRHI.h"
#include "RHIStats.h"
#include "RenderTimer.h"
namespace
{
Map RunK01HabLoadedMeshProbe(UWorld* World, AWayfarerCabinPresentation* Cabin, const FString& ProbeDir)
{
    FString QueryPath;
    const bool bHasValue=FParse::Value(FCommandLine::Get(),TEXT("K01HabMeshProbe="),QueryPath);
    const bool bHasFlag=FParse::Param(FCommandLine::Get(),TEXT("K01HabMeshProbe"));
    if(!bHasValue && !bHasFlag && !IFileManager::Get().FileExists(*(ProbeDir/TEXT("hab-mesh-probe-query.json"))))return Make({{"enabled",false}});
    if(QueryPath.IsEmpty())QueryPath=ProbeDir/TEXT("hab-mesh-probe-query.json");
    FString QueryText;
    if(!FFileHelper::LoadFileToString(QueryText,*QueryPath))
        return Make({{"enabled",true},{"passed",false},{"error",TEXT("query_unreadable:")+QueryPath}});
    const Map Query=Parse(QueryText);
    if(!Query || S(Query,"schema")!=TEXT("k01-hab-mesh-probe-query/1"))
        return Make({{"enabled",true},{"passed",false},{"error",FString(TEXT("invalid_query_schema"))}});

    // Compute exact ship-origin world transform from part_01693 + flightdeck.json anchorOrigin.
    FTransform ShipOriginWorld=FTransform::Identity;
    bool bAnchorFound=false;
    FVector AnchorOriginCm=FVector::ZeroVector;
    {
        FString FlightText;
        if(FFileHelper::LoadFileToString(FlightText,*(FPaths::ProjectContentDir()/TEXT("Vessels/K01/flightdeck.json")))){
            const Map FP=Parse(FlightText);
            const auto Orig=A(FP,"anchorOrigin");
            if(Orig.Num()==3)AnchorOriginCm=FVector(Orig[0]->AsNumber(),Orig[1]->AsNumber(),Orig[2]->AsNumber());
        else return Make({{"enabled",true},{"passed",false}});
        }else return Make({{"enabled",true},{"passed",false}});
        for(TActorIterator<AActor> It(World);It;++It){
            if(It->ActorHasTag(TEXT("part_01693")) && It->GetRootComponent()){
                ShipOriginWorld=FTransform(FRotator::ZeroRotator,-AnchorOriginCm)*It->GetRootComponent()->GetComponentTransform();
                bAnchorFound=true;
                break;
            }
        }
    }

    if(!bAnchorFound)return Make({{"enabled",true},{"passed",false}});
    TMap<FString,AActor*> ActorsByTag;
    for(TActorIterator<AActor> It(World);It;++It){
        for(const FName& Tag:It->Tags){
            const FString Ts=Tag.ToString();
            if(Ts.StartsWith(TEXT("part_")))ActorsByTag.Add(Ts,*It);
        }
    }

    const int32 MaxVerts=Query->HasField(TEXT("maxVerticesPerMesh"))?I(Query,"maxVerticesPerMesh"):65536;
    auto Vec3Json=[](const FVector& P){return Array({double(P.X),double(P.Y),double(P.Z)});};
    auto RotJson=[](const FRotator& R){return Array({double(R.Pitch),double(R.Yaw),double(R.Roll)});};
    auto BoxJson=[&](const FBox& B){return Array({Vec3Json(B.Min),Vec3Json(B.Max)});};

    int32 FoundCount=0, MissingCount=0, CpuReadableCount=0, CpuStrippedCount=0, HiddenCount=0, InstancedCount=0, OverriddenCount=0;
    List ItemsOut;

    auto InspectMeshComp=[&](const FString& QueryId, const FString& ExpectedBasePrefix, UStaticMeshComponent* Comp){
        UStaticMesh* Mesh=Comp?Comp->GetStaticMesh():nullptr;
        AActor* Owner=Comp?Comp->GetOwner():nullptr;
        const bool bOwnerHidden=Owner?Owner->IsHidden():true;
        const bool bCompVisible=Comp?(Comp->IsVisible() && !Comp->bHiddenInGame && !bOwnerHidden):false;
        if(!bCompVisible)++HiddenCount;
        const FTransform RelShip=Comp?Comp->GetComponentTransform().GetRelativeTransform(ShipOriginWorld):FTransform::Identity;
        const FString MeshPath=Mesh?Mesh->GetPathName():FString();
        const bool bOverridden=!ExpectedBasePrefix.IsEmpty() && !MeshPath.IsEmpty() && !MeshPath.StartsWith(ExpectedBasePrefix);
        if(bOverridden)++OverriddenCount;

        auto* ISMC=Cast<UInstancedStaticMeshComponent>(Comp);
        const bool bInstanced=(ISMC!=nullptr);
        if(bInstanced)++InstancedCount;
        List InstList;
        if(ISMC){
            const int32 NumInst=ISMC->GetInstanceCount();
            for(int32 K=0;K<NumInst;++K){
                FTransform InstWorld;
                if(ISMC->GetInstanceTransform(K,InstWorld,true)){
                    const FTransform InstRel=InstWorld.GetRelativeTransform(ShipOriginWorld);
                    InstList.Add(V(Make({{"locationCm",Vec3Json(InstRel.GetLocation())},{"rotationDeg",RotJson(InstRel.Rotator())},{"scale3D",Vec3Json(InstRel.GetScale3D())}})).Data);
                }
            }
        }

        List SlotNames;
        if(Mesh)for(const FStaticMaterial& SM:Mesh->GetStaticMaterials())SlotNames.Add(V(SM.MaterialSlotName.ToString()).Data);
        const FBox LocalBox=Mesh?Mesh->GetBoundingBox():FBox(ForceInit);
        const FBox ShipBox=LocalBox.IsValid?LocalBox.TransformBy(RelShip):FBox(ForceInit);

        FString CpuState=TEXT("no_render_data");
        int32 Lod0Verts=0, Lod0Tris=0;
        bool bMeshCpu=false, bPosCpu=false, bIdxCpu=false, bPosPtr=false;
        List VertsOut, IndicesOut;
        if(Mesh && Mesh->GetRenderData() && Mesh->GetRenderData()->LODResources.Num()>0){
            const FStaticMeshLODResources& LOD0=Mesh->GetRenderData()->LODResources[0];
            const FPositionVertexBuffer& PosBuf=LOD0.VertexBuffers.PositionVertexBuffer;
            const FRawStaticIndexBuffer& IdxBuf=LOD0.IndexBuffer;
            Lod0Verts=int32(PosBuf.GetNumVertices());
            Lod0Tris=IdxBuf.GetNumIndices()/3;
            bMeshCpu=Mesh->bAllowCPUAccess;
            bPosCpu=PosBuf.GetAllowCPUAccess();
            bIdxCpu=IdxBuf.GetAllowCPUAccess();
            bPosPtr=(PosBuf.GetVertexData()!=nullptr && PosBuf.GetAllocatedSize()>0);
            const bool bPosSafe=bMeshCpu && bPosCpu && bPosPtr && Lod0Verts>0;
            const FIndexArrayView IdxView=(bMeshCpu && bIdxCpu && IdxBuf.GetNumIndices()>0)?IdxBuf.GetArrayView():FIndexArrayView();
            const bool bIdxSafe=IdxView.Num()>0 && (IdxView.Num()%3==0);
            if(bPosSafe && bIdxSafe){
                if(Lod0Verts<=MaxVerts){
                    CpuState=TEXT("cpu_readable");
                    ++CpuReadableCount;
                    for(int32 VIdx=0;VIdx<Lod0Verts;++VIdx){
                        const FVector3f P=PosBuf.VertexPosition(uint32(VIdx));
                        VertsOut.Add(V(double(P.X)).Data);VertsOut.Add(V(double(P.Y)).Data);VertsOut.Add(V(double(P.Z)).Data);
                    }
                    for(int32 IIdx=0;IIdx<IdxView.Num();++IIdx)IndicesOut.Add(V(int32(IdxView[IIdx])).Data);
                }else{
                    CpuState=TEXT("cpu_readable_over_limit");
                    ++CpuReadableCount;
                }
            }else{
                CpuState=TEXT("cpu_stripped_bbox_only");
                ++CpuStrippedCount;
                // Inspection only, after the last capture. No readback during timing.
                if(B(Query,"readback") && Lod0Verts>0 && Lod0Verts<=MaxVerts && Lod0Tris>0 && Lod0Tris<300000 &&
                   PosBuf.GetStride()==sizeof(FVector3f) && PosBuf.VertexBufferRHI && IdxBuf.IndexBufferRHI){
                    const uint32 VBSize=Lod0Verts*sizeof(FVector3f);
                    const bool Wide=IdxBuf.Is32Bit();
                    const uint32 IBSize=3*Lod0Tris*(Wide?4:2);
                    TArray<FVector3f> Vertices;
                    TArray<uint32> Indices;
                    ENQUEUE_RENDER_COMMAND(K01ReadMesh)([&,VB=PosBuf.VertexBufferRHI,IB=IdxBuf.IndexBufferRHI](FRHICommandListImmediate& Cmd){
                        if(VB->GetSize()<VBSize || IB->GetSize()<IBSize)return;
                        FRHIGPUBufferReadback Positions(TEXT("K01Positions")),Triangles(TEXT("K01Indices"));
                        Positions.EnqueueCopy(Cmd,VB.GetReference(),VBSize);
                        Triangles.EnqueueCopy(Cmd,IB.GetReference(),IBSize);
                        Cmd.SubmitAndBlockUntilGPUIdle();
                        if(!Positions.IsReady() || !Triangles.IsReady())return;
                        if(void* Ptr=Positions.Lock(VBSize)){
                            Vertices.SetNumUninitialized(Lod0Verts);
                            FMemory::Memcpy(Vertices.GetData(),Ptr,VBSize);
                            Positions.Unlock();
                        }
                        if(void* Ptr=Triangles.Lock(IBSize)){
                            for(int32 K=0;K<Lod0Tris*3;++K)Indices.Add(Wide?static_cast<uint32*>(Ptr)[K]:static_cast<uint16*>(Ptr)[K]);
                            Triangles.Unlock();
                        }
                    });
                    FlushRenderingCommands();
                    if(Vertices.Num()==Lod0Verts && Indices.Num()==Lod0Tris*3 &&
                       !Indices.ContainsByPredicate([&](uint32 K){return K>=uint32(Lod0Verts);}) &&
                       !Vertices.ContainsByPredicate([](const FVector3f& P){return P.ContainsNaN();})){
                        CpuState=TEXT("gpu_readback");
                        for(const auto& P:Vertices){VertsOut.Add(V(double(P.X)).Data);VertsOut.Add(V(double(P.Y)).Data);VertsOut.Add(V(double(P.Z)).Data);}
                        for(uint32 K:Indices)IndicesOut.Add(V(int32(K)).Data);
                    }
                }
            }
        }
        return Make({
            {"queryId",QueryId},{"status",FString(TEXT("found"))},{"owner",GetNameSafe(Owner)},{"component",GetNameSafe(Comp)},
            {"meshPath",MeshPath},{"materialSlots",SlotNames},{"visible",bCompVisible},{"hiddenInGame",Comp?Comp->bHiddenInGame:true},
            {"ownerHidden",bOwnerHidden},{"isInstanced",bInstanced},{"instanceCount",InstList.Num()},{"instances",InstList},
            {"runtimeOverridden",bOverridden},{"appliedShipTransformCount",1},
            {"shipRelativeTransform",Make({{"locationCm",Vec3Json(RelShip.GetLocation())},{"rotationDeg",RotJson(RelShip.Rotator())},{"scale3D",Vec3Json(RelShip.GetScale3D())}})},
            {"localBoundsCm",LocalBox.IsValid?BoxJson(LocalBox):List()},{"shipBoundsCm",ShipBox.IsValid?BoxJson(ShipBox):List()},
            {"cpuDataState",CpuState},{"lod0NumVertices",Lod0Verts},{"lod0NumTriangles",Lod0Tris},
            {"cpuAccessFlags",Make({{"meshAllowCPUAccess",bMeshCpu},{"posAllowCPUAccess",bPosCpu},{"idxAllowCPUAccess",bIdxCpu},{"posVertexDataNonNull",bPosPtr}})},
            {"lod0VerticesLocalCm",VertsOut},{"lod0Indices",IndicesOut}
        });
    };

    const FString BasePrefix=Query->HasField(TEXT("expectedBasePrefix"))?S(Query,"expectedBasePrefix"):TEXT("/Game/Wayfarer/Meshes/");
    for(const auto& Val:A(Query,"partIds")){
        const FString Pid=Val->AsString();
        AActor* Actor=ActorsByTag.FindRef(Pid);
        auto* SMC=Actor?Cast<UStaticMeshComponent>(Actor->GetRootComponent()):nullptr;
        if(!SMC && Actor)SMC=Actor->FindComponentByClass<UStaticMeshComponent>();
        if(!SMC){
            ++MissingCount;
            ItemsOut.Add(V(Make({{"queryId",Pid},{"status",FString(TEXT("missing"))},{"cpuDataState",FString(TEXT("missing"))}})).Data);
        }else{
            ++FoundCount;
            ItemsOut.Add(V(InspectMeshComp(Pid,BasePrefix,SMC)).Data);
        }
    }
    if(Cabin){
        TArray<UStaticMeshComponent*> CabinSMCs;
        Cabin->GetComponents(CabinSMCs);
        for(const auto& Val:A(Query,"cabinComponents")){
            const FString CName=Val->AsString();
            UStaticMeshComponent* Match=nullptr;
            for(auto* C:CabinSMCs)if(C && C->GetName()==CName){Match=C;break;}
            if(!Match){
                ++MissingCount;
                ItemsOut.Add(V(Make({{"queryId",TEXT("cabin:")+CName},{"status",FString(TEXT("missing"))},{"cpuDataState",FString(TEXT("missing"))}})).Data);
            }else{
                ++FoundCount;
                ItemsOut.Add(V(InspectMeshComp(TEXT("cabin:")+CName,TEXT(""),Match)).Data);
            }
        }
    }

    const FString OutName=TEXT("hab-mesh-probe-output.json");
    const Map Dump=Make({
        {"schema",FString(TEXT("k01-hab-mesh-probe-output/1"))},
        {"units",FString(TEXT("ship_cm"))},
        {"shipOriginAnchorFound",bAnchorFound},
        {"anchorOriginCm",Vec3Json(AnchorOriginCm)},
        {"counts",Make({{"found",FoundCount},{"missing",MissingCount},{"cpuReadable",CpuReadableCount},{"cpuStripped",CpuStrippedCount},{"hidden",HiddenCount},{"instanced",InstancedCount},{"runtimeOverridden",OverriddenCount}})},
        {"items",ItemsOut}
    });
    const bool Written=FFileHelper::SaveStringToFile(Json(Dump),*(ProbeDir/OutName),FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);
    return Make({{"enabled",true},{"passed",Written},{"outputFile",OutName},{"found",FoundCount},{"missing",MissingCount},{"cpuReadable",CpuReadableCount},{"cpuStripped",CpuStrippedCount},{"hidden",HiddenCount},{"instanced",InstancedCount},{"runtimeOverridden",OverriddenCount}});
}
}

Map KestrelHelmInstallation(AWayfarerGameRuntime& R,AWayfarerCharacter& Pilot)
{
    static List Views, Samples, Contacts;
    static int32 Index=0, WarmFrames=0, PerfSampleTarget=-1, WarmupTarget=-1;
    static double LastTickSec=0.0;
    static TArray<double> WallMsSamples, SimMsSamples, GameThreadMsSamples, RenderThreadMsSamples, RhiThreadMsSamples, GpuMsSamples;
    static TArray<int32> DrawCallSamples, PrimitiveSamples;
    if(PerfSampleTarget<0){
        PerfSampleTarget=0;
        FParse::Value(FCommandLine::Get(),TEXT("K01HelmPerfSamples="),PerfSampleTarget);
        PerfSampleTarget=FMath::Clamp(PerfSampleTarget,0,600);
    }
    if(WarmupTarget<0){
        // Held frames per camera before sampling or the screenshot. 110 passes the virtual shadow map static
        // threshold (100) and gives Lumen's surface cache longer to settle; -K01HelmWarmFrames=60 restores the old hold.
        WarmupTarget=110;
        FParse::Value(FCommandLine::Get(),TEXT("K01HelmWarmFrames="),WarmupTarget);
        WarmupTarget=FMath::Clamp(WarmupTarget,60,300);
    }
    static bool Pending=false, Continued=false;
    auto* PC=Cast<APlayerController>(Pilot.Controller);
    auto* HUD=PC?Cast<AWayfarerClientHUD>(PC->GetHUD()):nullptr;
    if(!HUD)return {};
    auto& G=*R.Game;
    auto Finish=[&](bool Success){
        List CabinLightReadings;
        const FVector Headrest(652,0,168);
        for(TActorIterator<AActor> It(Pilot.GetWorld());It;++It){
            TInlineComponentArray<UPointLightComponent*> LocalLights(*It);
            for(auto* L:LocalLights){
                const double Dist=FVector::Distance(Headrest,L->GetComponentLocation());
                if(!L->IsVisible() || L->AttenuationRadius<Dist)continue;
                FString Names;
                for(const FName& Tag:It->Tags)if(Tag.ToString().Contains(TEXT("part_")))Names+=Tag.ToString();
                CabinLightReadings.Add(V(Make({{"actor",It->GetName()},{"id",Names},{"xyz",L->GetComponentLocation().ToString()},
                    {"distance",Dist},{"intensity",double(L->Intensity)},{"radius",double(L->AttenuationRadius)},
                    {"specular",double(L->SpecularScale)},{"lightFunction",GetNameSafe(L->LightFunctionMaterial.Get())}})).Data);
            }
        }
        List Missing;
        if(R.Cabin&&R.Cabin->InstalledHelmModules()==0){
            FString PlanText;
            if(!FFileHelper::LoadFileToString(PlanText,*(FPaths::ProjectContentDir()/TEXT("Vessels/K01/flightdeck.json"))))
                Missing.Add(V("Vessels/K01/flightdeck.json").Data);
            else{
                const Map Plan=Parse(PlanText);
                for(const auto& Row:A(Plan,"modules"))if(!LoadObject<UStaticMesh>(nullptr,*S(Row->AsObject(),"asset")))
                    Missing.Add(V(S(Row->AsObject(),"asset")).Data);
                TSet<FName> Valid;
                for(TActorIterator<AActor> It(Pilot.GetWorld());It;++It)
                    if(Cast<UPrimitiveComponent>(It->GetRootComponent()))for(const FName& Tag:It->Tags)Valid.Add(Tag);
                for(const auto& Id:A(Plan,"retire"))if(!Valid.Contains(FName(*Id->AsString())))Missing.Add(Id);
            }
        }
        List InteriorPackList;
        if(R.Cabin){
            for(const auto& Pack:R.Cabin->InteriorPackStatuses()){
                List PackMissing;
                for(const FString& Miss:Pack.MissingAssets){
                    PackMissing.Add(V(Miss).Data);
                    Missing.Add(V(FString::Printf(TEXT("interior:%s:%s"),*Pack.Id,*Miss)).Data);
                }
                InteriorPackList.Add(V(Make({
                    {"id",Pack.Id},
                    {"manifest",Pack.ManifestPath},
                    {"mounted",Pack.Mounted},
                    {"expectedModules",Pack.ExpectedModules},
                    {"mountedModules",Pack.MountedModules},
                    {"mountedInstances",Pack.MountedInstances},
                    {"collisionBoxes",Pack.CollisionBoxes},
                    {"missingAssets",PackMissing}
                })).Data);
            }
        }
        const Map HabProbe=(!R.FixtureDirectory.IsEmpty() && R.Cabin)?RunK01HabLoadedMeshProbe(Pilot.GetWorld(),R.Cabin,Directory):Make({{"enabled",false}});
        return Make({{"passed",Success && Missing.IsEmpty()},{"modules",R.Cabin?R.Cabin->InstalledHelmModules():0},
                     {"interiorModules",R.Cabin?R.Cabin->InstalledInteriorModules():0},
                     {"interiorPacks",InteriorPackList},{"habMeshProbe",HabProbe},
                     {"samples",Samples},{"contacts",Contacts},{"localLights",CabinLightReadings},{"missing",Missing},{"personalSaveAccessed",false}});
    };
    // Let the ordinary Slate loading screen yield before sending the real resume
    // input. The old cockpit observer assumed there was no first loading screen.
    if(!Continued){
        if(WFEntry::IsCovering())return {};
        FString CameraText;
        if(!Check(TEXT("isolated fixture and camera plan"),!R.FixtureDirectory.IsEmpty()&&FFileHelper::LoadFileToString(CameraText,*(Directory/TEXT("helm-views.json")))))return Finish(false);
        Views=A(Parse(CameraText),"views");
        if(!Check(TEXT("ordinary title continue"),Views.Num()>0&&HUD->ClickAuditButton(TEXT("title:resume"))&&G.Started&&!G.Paused))return Finish(false);
        Continued=true;
        return {};
    }
    if(!ActionsDone){
        // The regular title keeps its visor for .80 s. Let the real UI finish it.
        if(Pilot.VisorFocusReleaseAt>=0. && R.GetWorld()->GetRealTimeSeconds()-Pilot.VisorFocusReleaseAt<.80)return {};
        G.ClosePanel();R.RefreshInput();Pilot.SetExternal(false);
        if(Pilot.Seated){
            Pilot.ToggleSeat();
            if(!Check(TEXT("restored pilot leaves original seat"),!Pilot.Seated))return Finish(false);
        }
        // Use the real seat interaction and return location. Only the independent test avatar is placed here.
        const FVector Entry(380,0,92),SeatAccess(590,0,92);
        Pilot.SetActorLocation(Entry,false,nullptr,ETeleportType::TeleportPhysics);
        const FVector Feet=Entry-FVector(0,0,89);
        for(int32 J=0;J<45;++J)R.Ship->Advance(1.f/60.f,&Feet);
        FHitResult EntryHit;
        Pilot.SetActorLocation(SeatAccess,true,&EntryHit);
        Contacts.Add(V(Make({{"name","entry"},{"hit",GetNameSafe(EntryHit.GetComponent())},{"end",Pilot.GetActorLocation().ToString()}})).Data);
        if(!Check(TEXT("capsule sweeps the open original cabin doorway"),
            !EntryHit.bBlockingHit && Pilot.GetActorLocation().Equals(SeatAccess,1.0)))return Finish(false);
        FCollisionQueryParams Trace(FName(TEXT("KestrelPlayerClearance")),false,&Pilot);
        const auto* Capsule=Pilot.GetCapsuleComponent();
        for(double Side:{-110.,110.,34.}){
            FHitResult Hit;
            const bool Blocked=Pilot.GetWorld()->SweepSingleByChannel(Hit,FVector(600,Side,92),FVector(750,Side,92),
                FQuat::Identity,ECC_Pawn,FCollisionShape::MakeCapsule(Capsule->GetScaledCapsuleRadius(),Capsule->GetScaledCapsuleHalfHeight()),Trace);
            auto* C=Hit.GetComponent();
            Contacts.Add(V(Make({{"lane",Side},{"name",C&&C->ComponentTags.Num()?C->ComponentTags[0].ToString():GetNameSafe(C)},{"stopX",Hit.Location.X},{"blocked",Blocked}})).Data);
            if(!Check(TEXT("player capsule stops at fitted equipment"),Blocked && C && C->GetOwner()==R.Cabin && !Hit.bStartPenetrating))return Finish(false);
        }
        Pilot.ToggleSeat();
        if(!Check(TEXT("original seat and automatic K01 installation"),Pilot.Seated&&R.Cabin&&R.Cabin->InstalledHelmModules()>0))return Finish(false);
        G.SetPresentationView(false,true);R.RefreshInput();
        Pilot.SetActorTickEnabled(false);
        ActionsDone=true;
    }
    const auto D=Views[Index]->AsObject();
    if(WarmFrames==0 && B(D,"indoorLightProbe")){
        for(TActorIterator<AActor> It(Pilot.GetWorld());It;++It){
            bool HighBay=false;
            for(auto Tag:It->Tags)HighBay|=Tag.ToString().StartsWith(TEXT("light_wpart_"));
            if(!HighBay)continue;
            if(auto* Light=It->FindComponentByClass<UPointLightComponent>())
                if(Light->GetComponentLocation().Z>1800 && Light->AttenuationRadius>4000)Light->SetVisibility(false);
        }
    }
    if(WarmFrames==0 && B(D,"standing") && Pilot.Seated)Pilot.ToggleSeat();
    if(WarmFrames==0 && !B(D,"standing") && !Pilot.Seated)Pilot.ToggleSeat();
    if(WarmFrames==0 && B(D,"depart")){
        G.Resume();G.ClosePanel();G.SetPresentationView(false,Pilot.Seated);
        R.Execute(G.Flight.State.Dock==TEXT("haven")?TEXT("port:outer_hub"):TEXT("port:haven"));R.Execute(TEXT("travel"));
    }
    // The package observer replaces GameRuntime::Tick. Advance the same gameplay
    // and presentation paths it ordinarily runs so the captured screens are live.
    const double SimStartSec=FPlatformTime::Seconds();
    R.Simulate(1.f/60.f);
    Map SyntheticHold;
    FString OriginalStage;
    if(D->HasField(TEXT("testLoad")) && !R.FixtureDirectory.IsEmpty() && R.Cargo){
        // The presentation reads both physical racks and the economy ledger. Show one
        // internally consistent unreserved test load during this frame, then restore it.
        auto State=G.Session.Data();
        auto Economy=M(State,"economy");
        OriginalStage=S(State,"stage");
        SyntheticHold=M(Economy,"hold");
        if(!SyntheticHold || !M(SyntheticHold,"ore"))return Finish(false);
        auto Ledger=Clone(SyntheticHold);
        for(const auto& Pair:Ledger->Values)if(Pair.Value->Type==EJson::Object)
            Pair.Value->AsObject()->SetNumberField(TEXT("units"),Pair.Key==TEXT("ore") && B(D,"testLoad")?18:0);
        Economy->SetObjectField(TEXT("hold"),Ledger);
        State->SetStringField(TEXT("stage"),TEXT("port"));
        auto& Model=R.Cargo->Model;
        const bool Full=B(D,"testLoad");
        const int32 Fill[5]={8,6,0,4,0};
        if(WarmFrames==0){
            for(int32 J=0;J<5;++J){
                TArray<Map> Cells;
                for(int32 K=0;K<(Full?Fill[J]:0);++K)Cells.Add(Make({{"kind",FString(TEXT("trade"))},{"role",FString(TEXT("trade"))},{"good",FString(TEXT("ore"))}}));
                Model.Visible[J]=FWayfarerCargo::Profile(Cells,J);
                Model.BayVisible[J]=!Cells.IsEmpty();
            }
            ++Model.Revision;
        }
        R.Cargo->Apply();
    }
    R.Cabin->Apply(G,1.f/60.f,R.VesselBoardingExtension());
    const double SimMs=(FPlatformTime::Seconds()-SimStartSec)*1000.0;
    if(SyntheticHold){
        M(G.Session.Data(),"economy")->SetObjectField(TEXT("hold"),SyntheticHold);
        G.Session.Data()->SetStringField(TEXT("stage"),OriginalStage);
    }
    if(D->HasField(TEXT("leafOpen")) && !R.FixtureDirectory.IsEmpty()){
        // Move the real mechanism. The camera inspector normally seats the pilot away from the door.
        const float Fraction=FMath::Clamp(float(N(D,"leafOpen")),0.f,1.f);
        const auto* Leaf=R.Ship->Resolve(TEXT("n01127"));
        if(!Leaf)return Finish(false);
        const float Position=float((Leaf->GetRelativeLocation().Y-45.)/95.);
        R.Ship->SetDoor(1,Fraction>Position);
        R.Ship->Advance(FMath::Min(1.f/30.f,FMath::Abs(Fraction-Position)/1.9f));
    }
    const auto Eye=A(D,"eye"),Target=A(D,"target");
    auto Vec=[](const List& V){return FVector(V[0]->AsNumber(),V[1]->AsNumber(),V[2]->AsNumber());};
    const FVector E=Vec(Eye),T=Vec(Target);
    Pilot.Camera->bUsePawnControlRotation=false;
    Pilot.Camera->SetWorldLocationAndRotation(E,(T-E).Rotation());
    Pilot.Camera->SetFieldOfView(N(D,"fov"));
    // A teleported camera is a cut: without the flag screen-space lighting and upscaling histories carry over.
    if(WarmFrames==0 && !B(D,"continuous") && !FParse::Param(FCommandLine::Get(),TEXT("K01HelmNoCameraCut")))PC->PlayerCameraManager->SetGameCameraCutThisFrame();
    PC->PlayerCameraManager->UpdateCamera(0);
    const double NowSec=FPlatformTime::Seconds();
    const double WallFrameMs=(LastTickSec>0.0)?(NowSec-LastTickSec)*1000.0:0.0;
    LastTickSec=NowSec;
    if(++WarmFrames<(B(D,"continuous")?2:WarmupTarget)+PerfSampleTarget){
        if(PerfSampleTarget>0 && WarmFrames>=WarmupTarget){
            if(WallFrameMs>0.0)WallMsSamples.Add(WallFrameMs);
            SimMsSamples.Add(SimMs);
            if(GGameThreadTime>0)GameThreadMsSamples.Add(FPlatformTime::ToMilliseconds(GGameThreadTime));
            if(GRenderThreadTime>0)RenderThreadMsSamples.Add(FPlatformTime::ToMilliseconds(GRenderThreadTime));
            if(GRHIThreadTime>0)RhiThreadMsSamples.Add(FPlatformTime::ToMilliseconds(GRHIThreadTime));
            const uint32 GpuCycles=RHIGetGPUFrameCycles(0);
            if(GpuCycles>0)GpuMsSamples.Add(FPlatformTime::ToMilliseconds(GpuCycles));
            if(GNumDrawCallsRHI[0]>0)DrawCallSamples.Add(GNumDrawCallsRHI[0]);
            if(GNumPrimitivesDrawnRHI[0]>0)PrimitiveSamples.Add(GNumPrimitivesDrawnRHI[0]);
        }
        return {};
    }
    if(!Pending){
        ShotPath=Directory/(S(D,"name")+TEXT(".png"));
        auto Percentile=[](TArray<double> Values,double P)->double{
            if(Values.Num()==0)return -1.0;
            Values.Sort();
            return Values[FMath::Clamp(FMath::CeilToInt(P*Values.Num())-1,0,Values.Num()-1)];
        };
        auto IntMedian=[](TArray<int32> Values)->int32{
            if(Values.Num()==0)return -1;
            Values.Sort();
            return Values[Values.Num()/2];
        };
        if(B(D,"sweep") && Index>0){
            const auto Prev=A(Views[Index-1]->AsObject(),"eye");
            auto* Cap=Pilot.GetCapsuleComponent();
            FCollisionQueryParams WalkTrace(SCENE_QUERY_STAT(K01Walk),false,&Pilot);
            FHitResult Touch;
            FVector P=Vec(Prev),Q=E;
            P.Z=Q.Z=92;
            const bool Stopped=Pilot.GetWorld()->SweepSingleByChannel(Touch,P,Q,FQuat::Identity,ECC_Pawn,
                FCollisionShape::MakeCapsule(Cap->GetScaledCapsuleRadius(),Cap->GetScaledCapsuleHalfHeight()),WalkTrace);
            Contacts.Add(V(Make({{"view",S(D,"name")},{"blocked",Stopped},{"item",GetNameSafe(Touch.GetComponent())},{"point",Touch.Location.ToString()}})).Data);
        }
        List Motion;
        if(D->HasField(TEXT("leafOpen"))){
            for(const TCHAR* Node:{TEXT("n01115"),TEXT("n01127")}){
                auto* Leaf=R.Ship->Resolve(Node);
                if(!Leaf)return Finish(false);
                for(USceneComponent* Child:Leaf->GetAttachChildren())if(Child && Child->GetOwner()==R.Cabin){
                    auto P=Child->GetComponentLocation();
                    Motion.Add(V(Make({{"node",FString(Node)},{"leafY",double(Leaf->GetRelativeLocation().Y)},
                        {"origin",Array({P.X,P.Y,P.Z})},{"relative",Child->GetRelativeTransform().ToString()}})).Data);
                }
            }
        }
        auto SampleObj=Make({{"cargoVisibleGroups",R.Cabin->VisibleCargoDetails()},{"leafBindings",Motion},{"view",S(D,"name")},{"eye",E.ToString()},{"rotation",(T-E).Rotation().ToString()},
            {"fov",N(D,"fov")},{"seated",Pilot.Seated},{"flight",R.Cabin->Text(TEXT("instrument0"))},
            {"berth",R.Cabin->Text(TEXT("instrument1"))},{"cargo",R.Cabin->Text(TEXT("instrument2"))},
            {"navigation",R.Cabin->Text(TEXT("instrument3"))},
            {"cruise",G.Flight.Cruise},{"dock",G.Flight.State.Dock},{"flightMessage",G.Message}});
        if(PerfSampleTarget>0){
            SampleObj->SetObjectField(TEXT("perf"),Make({
                {"sampleFrames",WallMsSamples.Num()},
                {"wallFrameMsMedian",Percentile(WallMsSamples,0.50)},
                {"wallFrameMsP95",Percentile(WallMsSamples,0.95)},
                {"auditSimMsMedian",Percentile(SimMsSamples,0.50)},
                {"gameThreadMsMedian",Percentile(GameThreadMsSamples,0.50)},
                {"renderThreadMsMedian",Percentile(RenderThreadMsSamples,0.50)},
                {"rhiThreadMsMedian",Percentile(RhiThreadMsSamples,0.50)},
                {"gpuMsMedian",Percentile(GpuMsSamples,0.50)},
                {"gpuMsP95",Percentile(GpuMsSamples,0.95)},
                {"gpuSamples",GpuMsSamples.Num()},
                {"drawCallsMedian",IntMedian(DrawCallSamples)},
                {"drawCallsMax",DrawCallSamples.Num()>0?FMath::Max(DrawCallSamples):-1},
                {"primitivesMedian",IntMedian(PrimitiveSamples)},
                {"fixedTimeStep",FApp::UseFixedTimeStep()}
            }));
        }
        Samples.Add(V(SampleObj).Data);
        FScreenshotRequest::RequestScreenshot(ShotPath,!B(D,"clean"),false);
        Pending=true;return {};
    }
    if(IFileManager::Get().FileSize(*ShotPath)<1024)return WarmFrames<(WarmupTarget+PerfSampleTarget+240)?Map():Finish(false);
    if(++Index==Views.Num()){
        if(B(D,"depart") && !Check(TEXT("real flight instrumentation reacts to departure"),
            G.Flight.State.Dock.IsEmpty() && R.Cabin->Text(TEXT("instrument0"))!=S(Samples[0]->AsObject(),"flight")))return Finish(false);
        if(Pilot.Seated)Pilot.ToggleSeat();
        const bool Stood=!Pilot.Seated;
        Pilot.ToggleSeat();
        return Finish(Check(TEXT("leave and retake original seat"),Stood&&Pilot.Seated));
    }
    WarmFrames=0;Pending=false;LastTickSec=0.0;WallMsSamples.Reset();SimMsSamples.Reset();GameThreadMsSamples.Reset();RenderThreadMsSamples.Reset();RhiThreadMsSamples.Reset();GpuMsSamples.Reset();DrawCallSamples.Reset();PrimitiveSamples.Reset();return {};
}
