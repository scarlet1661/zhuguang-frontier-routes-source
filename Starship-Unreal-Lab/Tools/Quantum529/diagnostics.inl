// Opt-in capture helper only. Include its required headers outside the audit namespace.
// Begin immediately before RequestScreenshot; finish on the next tick before simulating.
// No game commands, production material edits, collision changes or save access.
struct FQuantumProbe529
{
    TStrongObjectPtr<USceneCaptureComponent2D> Capture;
    TStrongObjectPtr<UTextureRenderTarget2D> Target;
    WFData::Map Record;
    TArray<FIntPoint> Pixels;
    uint64 BegunFrame=0;

    WFData::Map Begin(AWayfarerGameRuntime& R, AWayfarerCharacter& Pilot, AWayfarerClientHUD& HUD)
    {
        using namespace WFData;
        check(!Capture.IsValid()&&!Target.IsValid());
        auto* PC=Cast<APlayerController>(Pilot.Controller);
        int32 Width=0,Height=0;PC->GetViewportSize(Width,Height);
        const FVector Eye=Pilot.Camera->GetComponentLocation();
        const FQuat Rotation=Pilot.Camera->GetComponentQuat();
        auto Vec=[](FVector V){return Array({V.X,V.Y,V.Z});};
        auto Transform=[&](const FTransform& X){const FQuat Q=X.GetRotation();return Make({
            {"locationCm",Vec(X.GetLocation())},{"scale",Vec(X.GetScale3D())},
            {"quaternionXYZW",Array({Q.X,Q.Y,Q.Z,Q.W})}});};
        auto Actor=[&](AActor* A){
            List Components;TInlineComponentArray<UStaticMeshComponent*> Meshes(A);
            for(auto* C:Meshes){
                List Materials;
                for(int32 I=0;I<C->GetNumMaterials();++I){auto* M=C->GetMaterial(I);
                    Materials.Add(V(Make({{"slot",I},{"path",M?M->GetPathName():TEXT("")},
                        {"blendMode",M?int32(M->GetBlendMode()):-1}})).Data);}
                Components.Add(V(Make({{"name",C->GetName()},
                    {"mesh",C->GetStaticMesh()?C->GetStaticMesh()->GetPathName():TEXT("")},
                    {"transform",Transform(C->GetComponentTransform())},
                    {"visible",C->IsVisible()},{"hidden",C->bHiddenInGame},
                    {"sortPriority",C->TranslucencySortPriority},{"materials",Materials}})).Data);
            }
            return Make({{"actor",A->GetPathName()},{"transform",Transform(A->GetActorTransform())},
                         {"components",Components}});
        };
        List References;
        for(TActorIterator<AWayfarerWorldReference> It(R.GetWorld());It;++It)
            References.Add(V(Make({{"state",It->Inspect()},{"scene",Actor(*It)}})).Data);
        List Masks;
        for(const auto& Rect:HUD.FlightEffectMasks())Masks.Add(V(Array({Rect.X,Rect.Y,Rect.Z,Rect.W})).Data);
        auto* Terrain=R.Stations->PlanetSurfaceCandidate();
        Record=Make({{"viewport",Array({Width,Height})},{"cameraCm",Vec(Eye)},
            {"rotation",Pilot.Camera->GetComponentRotation().ToString()},
            {"fov",Pilot.Camera->FieldOfView},{"masksNormalized",Masks},
            {"fxScene",Actor(R.FlightVisuals)},{"worldReference",References},
            {"terrainPresent",Terrain!=nullptr},
            {"terrain",Terrain?Terrain->Inspect():Make({})},
            {"terrainBackgroundCm",Terrain?Terrain->BackgroundDepthCm():0.},
            {"depthThresholdCm",10000000.},{"depthReady",false},
            {"depthMethod","SCS_SceneColorSceneDepth alpha, extra base pass with main view/camera/resolution; not a read of the main view depth attachment"},
            {"personalSaveAccessed",false}});
        const FIntPoint BasePixels[]={FIntPoint(960,200),FIntPoint(983,200),FIntPoint(1440,260),
                                    FIntPoint(1475,260),FIntPoint(1200,230),FIntPoint(600,300)};
        Pixels.Reset();
        for(const auto& P:BasePixels)Pixels.Add(FIntPoint(FMath::FloorToInt((P.X+.5)*Width/1920.),
                                                        FMath::FloorToInt((P.Y+.5)*Height/1080.)));
        Target.Reset(NewObject<UTextureRenderTarget2D>(&R));
        Target->ClearColor=FLinearColor(-1,-1,-1,-1);
        Target->InitCustomFormat(Width,Height,PF_A32B32G32R32F,true);
        Target->UpdateResourceImmediate(true);
        Capture.Reset(NewObject<USceneCaptureComponent2D>(&R));
        Capture->bCaptureEveryFrame=false;Capture->bCaptureOnMovement=false;
        // Use the base pass as well: the celestial card has bUseAsOccluder=false,
        // so a depth-prepass-only probe could miss the actual opaque background.
        Capture->CaptureSource=SCS_SceneColorSceneDepth;Capture->TextureTarget=Target.Get();
        Capture->bRenderInMainRenderer=true;Capture->bMainViewFamily=true;
        Capture->bMainViewCamera=true;Capture->bMainViewResolution=true;
        Capture->bIgnoreScreenPercentage=false;
        Capture->FOVAngle=Pilot.Camera->FieldOfView;
        Capture->SetWorldLocationAndRotation(Eye,Rotation);
        Capture->RegisterComponentWithWorld(R.GetWorld());
        Capture->CaptureSceneDeferred();BegunFrame=GFrameCounter;
        Record->SetNumberField(TEXT("requestedFrame"),double(BegunFrame));
        return Record;
    }

    // Call at the top of the next audit tick, before game/camera progression.
    bool Finish()
    {
        using namespace WFData;
        check(Capture.IsValid()&&Target.IsValid()&&Record.IsValid());
        if(GFrameCounter<=BegunFrame)return false;
        auto* Resource=Target->GameThread_GetRenderTargetResource();
        FReadSurfaceDataFlags Flags(RCM_MinMax);Flags.SetLinearToGamma(false);
        List Samples;bool Valid=true;
        const FIntPoint Actual=Resource->GetSizeXY();
        const auto Requested=WFData::A(Record,"viewport");
        Record->SetField(TEXT("depthBufferSize"),V(Array({Actual.X,Actual.Y})).Data);
        const bool SameSize=Actual.X==int32(Requested[0]->AsNumber())&&Actual.Y==int32(Requested[1]->AsNumber());
        Record->SetBoolField(TEXT("depthPixelGridMatches"),SameSize);
        Valid&=SameSize;
        FIntPoint Min=Pixels[0],Max=Pixels[0];
        for(const auto& P:Pixels){Min.X=FMath::Min(Min.X,P.X);Min.Y=FMath::Min(Min.Y,P.Y);
                                Max.X=FMath::Max(Max.X,P.X);Max.Y=FMath::Max(Max.Y,P.Y);}
        const FIntRect Rect(Min,Max+FIntPoint(1,1));
        TArray<FLinearColor> Value;
        const bool Read=SameSize&&Resource->ReadLinearColorPixels(Value,Flags,Rect)&&Value.Num()==Rect.Area();
        for(const auto& P:Pixels){
            const double Depth=Read?double(Value[(P.Y-Min.Y)*Rect.Width()+P.X-Min.X].A):-1.;
            Valid&=FMath::IsFinite(Depth)&&Depth>0;
            Samples.Add(V(Make({{"pixel",Array({P.X,P.Y})},{"read",Read},{"depthCm",Depth},
                {"thresholdDeltaCm",Depth-10000000.},{"passesDepthStep",Depth>=10000000.}})).Data);
        }
        Record->SetArrayField(TEXT("depthSamples"),Samples);
        Record->SetBoolField(TEXT("depthReady"),Valid);
        Record->SetNumberField(TEXT("readFrame"),double(GFrameCounter));
        Capture->DestroyComponent();Capture.Reset();Target.Reset();
        return true;
    }
};
