// One capture from outside the windshield. The ordinary material and world lights stay in place.
Map Console603(AWayfarerGameRuntime& R, AWayfarerCharacter& Pilot, bool = false)
{
 auto& Game=*R.Game;
 auto* PC=Cast<APlayerController>(Pilot.Controller);
 auto* HUD=PC?Cast<AWayfarerClientHUD>(PC->GetHUD()):nullptr;
 if(!HUD)return {};
 static UStaticMeshComponent* Pane=nullptr;
 static USceneCaptureComponentCube* Probe=nullptr;
 static TStrongObjectPtr<UMaterialInstanceDynamic> Local;
 static UMaterialInterface* Original=nullptr;
 static int Step=0,Warm=0,Captures=0;
 static bool Started=false,Pending=false,WasExternal=false,WasTicking=false,WasControl=false;
 static FTransform PreviousCamera;
 static float PreviousFov=76;
 static Map Loaded;
 static List Photos;
 auto Finish=[&](bool ok,FString Why){
    if(Started){
       Pane->SetOverlayMaterial(nullptr);
       if(Probe)Probe->DestroyComponent();
       Local.Reset();
       Pilot.SetExternal(WasExternal);Game.SetPresentationView(WasExternal,Pilot.Seated);
       Pilot.SetActorTickEnabled(WasTicking);Pilot.Camera->bUsePawnControlRotation=WasControl;
       Pilot.Camera->SetWorldTransform(PreviousCamera);Pilot.Camera->SetFieldOfView(PreviousFov);
    }
    return Make({{"passed",ok},{"reason",Why},{"restored",Started&&!Pane->GetOverlayMaterial()&&Pane->GetMaterial(0)==Original},
                 {"captures",Captures},{"samples",Photos}});
 };
 if(!Started){
    if(!Check(TEXT("canopy657 one-shot reflection"),Phase==108&&!R.FixtureDirectory.IsEmpty()&&HUD->ClickAuditButton(TEXT("title:resume"))&&Game.Session.Dock()==TEXT("haven")))return Finish(false,TEXT("fixture"));
    for(TActorIterator<AActor> It(R.GetWorld());It;++It){
       auto* SM=Cast<UStaticMeshComponent>(It->GetRootComponent());
       if(SM&&SM->GetStaticMesh()&&SM->GetStaticMesh()->GetName()==TEXT("batch_010_part_01822"))Pane=SM;
    }
    if(!Pane||Pane->GetNumMaterials()!=1||Pane->GetOverlayMaterial())return Finish(false,TEXT("pane"));
    Original=Pane->GetMaterial(0);
    auto* Mat=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/Wayfarer/Canopy657/M_HavenLocalReflection.M_HavenLocalReflection"));
    if(!Original||Original->GetName()!=TEXT("MI_mat_0193")||!Mat)return Finish(false,TEXT("material"));
    PreviousCamera=Pilot.Camera->GetComponentTransform();PreviousFov=Pilot.Camera->FieldOfView;
    WasTicking=Pilot.IsActorTickEnabled();WasControl=Pilot.Camera->bUsePawnControlRotation;WasExternal=Pilot.External;
    Started=true;Loaded=Clone(Game.Session.Data());Game.ClosePanel();
    Pilot.SetExternal(true);Game.SetPresentationView(true,Pilot.Seated);Pilot.SetActorTickEnabled(false);
    Local.Reset(UMaterialInstanceDynamic::Create(Mat,Pane));
    AActor* Owner=Pane->GetOwner();
    Probe=NewObject<USceneCaptureComponentCube>(Owner);Owner->AddInstanceComponent(Probe);
    Probe->bCaptureEveryFrame=false;Probe->bCaptureOnMovement=false;
    Probe->CaptureSource=ESceneCaptureSource::SCS_SceneColorHDR;
    Probe->TextureTarget=NewObject<UTextureRenderTargetCube>(Probe);
    Probe->TextureTarget->bForceLinearGamma=true;Probe->TextureTarget->Init(512,PF_FloatRGBA);
    Probe->TextureTarget->UpdateResourceImmediate(true);
    for(TActorIterator<AActor> It(R.GetWorld());It;++It)
        if(It->ActorHasTag(TEXT("WayfarerLab"))||*It==&Pilot||*It==R.Ship)Probe->HiddenActors.Add(*It);
    const FVector Origin(856.4342,-13.7479,200.6564);
    Probe->SetWorldLocation(Origin);Probe->RegisterComponent();Probe->SetComponentTickEnabled(false);
    Local->SetVectorParameterValue(TEXT("CaptureOrigin"),FLinearColor(Origin.X,Origin.Y,Origin.Z,1));
    Local->SetTextureParameterValue(TEXT("LocalCube"),Probe->TextureTarget);
 }
 const bool Seat=Step>=4,Enabled=(Step%2)!=0;
 if(!Warm){
    if(Step==1){
       Probe->CaptureScene();++Captures;
    }
    if(Step==4){
       Pilot.SetExternal(false);Pilot.SetActorLocation(FVector(590,0,92),false,nullptr,ETeleportType::TeleportPhysics);
       if(!Pilot.Seated)Pilot.ToggleSeat();
       if(!Pilot.Seated||Pilot.External)return Finish(false,TEXT("seat"));
       Game.SetPresentationView(false,true);
    }
    Pane->SetOverlayMaterial(Enabled?Local.Get():nullptr);
 }
 const FVector Eye=Seat?FVector(725,0,187):(Step<2?FVector(1266.192681,2310.751,515.187958):FVector(1338.408126,2170.132335,879.064));
 const FRotator Rot=Seat?FRotator::ZeroRotator:(Step<2?FRotator(-8.435337,-120.825222,0):FRotator(-16.435337,-123.825222,0));
 Pilot.Camera->bUsePawnControlRotation=false;Pilot.Camera->SetWorldLocationAndRotation(Eye,Rot);Pilot.Camera->SetFieldOfView(76);
 if(R.Cabin)R.Cabin->Apply(Game,0,R.VesselBoardingExtension());
 PC->PlayerCameraManager->UpdateCamera(0);
 if(!Equal(V(Loaded).Data,V(Game.Session.Data()).Data))return Finish(false,TEXT("session"));
 if(++Warm<120)return {};
 const TCHAR* Names[]={TEXT("sign-before"),TEXT("sign-local"),TEXT("wall-before"),TEXT("wall-local"),TEXT("seat-before"),TEXT("seat-local")};
 if(!Pending){
    if(Step==1){
       auto* Resource=Probe->TextureTarget->GameThread_GetRenderTargetResource();
       FReadSurfaceDataFlags Flags(RCM_UNorm,CubeFace_NegY);
       TArray<FColor> Pixels;TArray64<uint8> Png;
       if(!Resource->ReadPixels(Pixels,Flags)||Pixels.Num()!=512*512)return Finish(false,TEXT("cube read"));
       for(auto& Color:Pixels)Color.A=255;
       FImageUtils::PNGCompressImageArray(512,512,Pixels,Png);
       if(!FFileHelper::SaveArrayToFile(Png,*(Directory/TEXT("probe-neg-y.png"))))return Finish(false,TEXT("cube PNG"));
    }
    auto* LP=PC->GetLocalPlayer();auto* VC=LP?LP->ViewportClient.Get():nullptr;
    if(!VC||!VC->Viewport)return Finish(false,TEXT("viewport"));
    FSceneViewFamilyContext Family(FSceneViewFamily::ConstructionValues(VC->Viewport,R.GetWorld()->Scene,VC->EngineShowFlags).SetRealtimeUpdate(true));
    FVector ActualEye;FRotator ActualRot;auto* View=LP->CalcSceneView(&Family,ActualEye,ActualRot,VC->Viewport);
    if(!View||!ActualEye.Equals(Eye,.03)||!ActualRot.Equals(Rot,.01))return Finish(false,TEXT("camera"));
    const auto& PP=View->FinalPostProcessSettings;
    Photos.Add(V(Make({{"file",FString(Names[Step])+TEXT(".png")},{"stockGlass",Pane->GetMaterial(0)==Original},
       {"overlay",Pane->GetOverlayMaterial()==Local.Get()},{"external",Pilot.External},{"eye",ActualEye.ToString()},{"rotation",ActualRot.ToString()},
       {"fov",Pilot.Camera->FieldOfView},{"exposure",Make({{"min",PP.AutoExposureMinBrightness},{"max",PP.AutoExposureMaxBrightness},{"bias",PP.AutoExposureBias}})}})).Data);
    ShotPath=Directory/(FString(Names[Step])+TEXT(".png"));FScreenshotRequest::RequestScreenshot(ShotPath,true,false);Pending=true;return {};
 }
 if(IFileManager::Get().FileSize(*ShotPath)<=1024)return Warm<360?Map():Finish(false,TEXT("image timeout"));
 if(++Step==6)return Finish(true,TEXT(""));
 Warm=0;Pending=false;return {};
}
