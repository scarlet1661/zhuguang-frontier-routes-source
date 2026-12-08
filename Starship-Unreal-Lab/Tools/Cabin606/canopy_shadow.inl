// Compare paired native screenshots while only the candidate meshes' shadow flags change.
Map Console603(AWayfarerGameRuntime& R,AWayfarerCharacter& Pilot,bool=false)
{
    static const TCHAR* Id[]={TEXT("part_01838"),TEXT("part_02460"),TEXT("part_02462")};
    static UStaticMeshComponent* Casters[3]={};
    static bool Original[3]={};
    static int Step=0,Warm=0;
    static bool Pending=false;
    static List Samples;
    static Map Loaded;
    static FTransform PreviousCamera;
    static float PreviousFov;
    static bool PreviousTick,PreviousControl;
    auto& Game=*R.Game;
    auto PC=Cast<APlayerController>(Pilot.Controller);
    auto HUD=PC?Cast<AWayfarerClientHUD>(PC->GetHUD()):nullptr;
    if(!HUD)return {};
    auto Finish=[&](bool CaptureSucceeded){
        bool Restored=true;
        for(int I=0;I<3;++I)if(Casters[I]){
            Casters[I]->SetCastShadow(Original[I]);
            Restored&=bool(Casters[I]->CastShadow)==Original[I];
        }
        if(ActionsDone){
            Pilot.Camera->SetWorldTransform(PreviousCamera);Pilot.Camera->SetFieldOfView(PreviousFov);
            Pilot.Camera->bUsePawnControlRotation=PreviousControl;Pilot.SetActorTickEnabled(PreviousTick);
        }
        return Make({{"passed",CaptureSucceeded&&Restored},{"restored",Restored},{"normalEntry",ActionsDone},{"samples",Samples},
            {"test",FString(TEXT("K01-caster-pair"))}});
    };
    if(!ActionsDone){
        if(!Check(TEXT("isolated caster pair entry"),Phase==108&&!R.FixtureDirectory.IsEmpty()&&HUD->ClickAuditButton(TEXT("title:resume"))))return Finish(false);
        Game.ClosePanel();Pilot.SetExternal(false);
        Pilot.SetActorLocation(AWayfarerMechanisms::Unity(0,0,5.9)+FVector(0,0,92),false,nullptr,ETeleportType::TeleportPhysics);
        Pilot.ToggleSeat();if(!Pilot.Seated)return Finish(false);
        Game.SetPresentationView(false,true);R.RefreshInput();R.Stations->UpdateFlightSpace(Game);R.UpdateFlightVisuals(0);
        if(R.Cabin)R.Cabin->Apply(Game,0,R.VesselBoardingExtension());
        for(TActorIterator<AActor> It(R.GetWorld());It;++It)for(int I=0;I<3;++I)if(It->ActorHasTag(FName(Id[I]))){
            auto* Part=Cast<UStaticMeshComponent>(It->GetRootComponent());
            if(Casters[I]||!Part||!Part->GetStaticMesh())return Finish(false);
            Casters[I]=Part;Original[I]=Part->CastShadow;
        }
        if(!Casters[0]||!Casters[1]||!Casters[2])return Finish(false);
        Loaded=Clone(Game.Session.Data());PreviousCamera=Pilot.Camera->GetComponentTransform();PreviousFov=Pilot.Camera->FieldOfView;
        PreviousControl=Pilot.Camera->bUsePawnControlRotation;PreviousTick=Pilot.IsActorTickEnabled();
        Pilot.SetActorTickEnabled(false);Pilot.Camera->bUsePawnControlRotation=false;
        Pilot.Camera->SetWorldLocationAndRotation(FVector(725,0,187),FVector(85,-128,-75).Rotation());Pilot.Camera->SetFieldOfView(76);
        ActionsDone=true;
    }
    // Restore only the original flags. Some meshes may already be authored as non-casters.
    if(!Warm)for(int I=0;I<3;++I)Casters[I]->SetCastShadow(Step==0&&Original[I]);
    if(!Equal(V(Loaded).Data,V(Game.Session.Data()).Data))return Finish(false);
    if(++Warm<120)return {};
    if(!Pending){
        PC->PlayerCameraManager->UpdateCamera(0);auto* LP=PC->GetLocalPlayer();auto* VC=LP?LP->ViewportClient.Get():nullptr;
        if(!VC||!VC->Viewport)return Finish(false);
        FSceneViewFamilyContext Family(FSceneViewFamily::ConstructionValues(VC->Viewport,R.GetWorld()->Scene,VC->EngineShowFlags).SetRealtimeUpdate(true));
        FVector Eye;FRotator Rotation;auto View=LP->CalcSceneView(&Family,Eye,Rotation,VC->Viewport);
        if(!View||!Eye.Equals(FVector(725,0,187),.01))return Finish(false);
        const FString Name=Step==0?TEXT("left-current.png"):TEXT("left-casters-off.png");List Parts;
        for(int I=0;I<3;++I){
            auto P=Casters[I];if(bool(P->CastShadow)!=(Step==0&&Original[I]))return Finish(false);
            Parts.Add(V(Make({{"id",FString(Id[I])},{"asset",P->GetStaticMesh()->GetPathName()},{"casts",bool(P->CastShadow)},
                {"visible",P->IsVisible()},{"transform",P->GetComponentTransform().ToHumanReadableString()}})).Data);
        }
        auto& PP=View->FinalPostProcessSettings;
        Samples.Add(V(Make({{"file",Name},{"camera",Eye.ToString()},{"rotation",Rotation.ToString()},{"fov",Pilot.Camera->FieldOfView},
            {"exposure",Make({{"method",int(PP.AutoExposureMethod)},{"min",PP.AutoExposureMinBrightness},{"max",PP.AutoExposureMaxBrightness},{"bias",PP.AutoExposureBias}})},
            {"parts",Parts},{"state",Clone(Game.Session.Data())}})).Data);
        ShotPath=Directory/Name;FScreenshotRequest::RequestScreenshot(ShotPath,true,false);Pending=true;return {};
    }
    if(IFileManager::Get().FileSize(*ShotPath)<=1024){if(Warm<360)return {};return Finish(false);}
    if(++Step==2)return Finish(true);Warm=0;Pending=false;return {};
}
