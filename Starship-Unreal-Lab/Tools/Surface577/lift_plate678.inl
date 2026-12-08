// Isolated fixture only. Hold the original transformed contact, guards and guides.
Map Console603(AWayfarerGameRuntime& R,AWayfarerCharacter& Pilot,bool=false)
{
 auto* PC=Cast<APlayerController>(Pilot.Controller);
 auto* HUD=PC?Cast<AWayfarerClientHUD>(PC->GetHUD()):nullptr;
 if(!HUD||!R.Ship)return {};
 static UStaticMeshComponent *Deck=nullptr,*Floor=nullptr;
 static UProceduralMeshComponent* Piece=nullptr;
 static int Step=0,Warm=0; static bool Pending=false;
 static List Samples;
 auto Fail=[](const TCHAR* Why){return Make({{"passed",false},{"reason",FString(Why)}});};
 const FVector Eye(1266.192681,2310.751,515.187958);
 const FRotator Rot(-8.435337,-120.825222,0);
 if(!Piece){
    if(!Check(TEXT("K01 lift678 load plate"),!R.FixtureDirectory.IsEmpty()&&HUD->ClickAuditButton(TEXT("title:resume"))&&R.Game->Flight.State.Dock==TEXT("haven")))return Fail(TEXT("Haven seed"));
    for(TActorIterator<AActor> It(R.GetWorld());It;++It){
      auto* C=Cast<UStaticMeshComponent>(It->GetRootComponent());if(!C||!C->GetStaticMesh())continue;
      if(It->ActorHasTag(TEXT("part_00494")))Deck=C;
      if(It->ActorHasTag(TEXT("wpart_00426")))Floor=C;
    }
    if(!Deck||!Floor||!Deck->IsVisible()||Deck->GetOwner()->IsHidden()||!Deck->GetMaterial(0))return Fail(TEXT("deck or floor absent/hidden"));
    Piece=NewObject<UProceduralMeshComponent>(Deck->GetOwner());Deck->GetOwner()->AddInstanceComponent(Piece);
    Piece->SetMobility(EComponentMobility::Movable);Piece->SetupAttachment(Deck);
    Piece->SetCollisionEnabled(ECollisionEnabled::NoCollision);Piece->SetGenerateOverlapEvents(false);Piece->SetCanEverAffectNavigation(false);Piece->RegisterComponent();
    const FBoxSphereBounds Local=Deck->GetStaticMesh()->GetBounds();
    const auto& Xf=Deck->GetComponentTransform();
    // Source assets can have import axes baked into the geometry. Orient the
    // proposed ship-local box at the actual deck centre, with the ship's axes.
    Piece->SetWorldTransform(FTransform(R.Ship->GetActorQuat(),Xf.TransformPosition(Local.Origin)));
    const FBox Bounds=Deck->Bounds.GetBox();
    if(!Bounds.GetExtent().Equals(FVector(95,82,1),.2))return Fail(TEXT("deck pose or extent mismatch"));
    UMaterialInterface* Mats[]={Deck->GetMaterial(0),LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/Wayfarer/Materials/Instances/MI_mat_0032.MI_mat_0032")),LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/Wayfarer/Materials/Instances/MI_mat_0033.MI_mat_0033"))};
    if(!Mats[1]||!Mats[2])return Fail(TEXT("missing tread material"));
    TArray<FVector> V,N;TArray<FVector2D> UV;TArray<int32> Ind;int Slot=0;
    auto Tri=[&](FVector A,FVector B,FVector C){
      auto Normal=FVector::CrossProduct(B-A,C-A).GetSafeNormal();
      for(auto P:{A,C,B}){Ind.Add(V.Num());V.Add(P);N.Add(Normal);UV.Add(FVector2D(P.X,P.Y)*.01);}
    };
    auto Flush=[&](){Piece->CreateMeshSection_LinearColor(Slot,V,Ind,N,UV,TArray<FLinearColor>(),TArray<FProcMeshTangent>(),false);Piece->SetMaterial(Slot,Mats[Slot]);V.Reset();Ind.Reset();N.Reset();UV.Reset();};
    /* SHAPE */
    Flush();
    R.Game->ClosePanel();Pilot.SetExternal(true);R.Game->SetPresentationView(true,Pilot.Seated);
    Pilot.SetActorTickEnabled(false);Pilot.Camera->bUsePawnControlRotation=false;Pilot.Camera->SetWorldLocationAndRotation(Eye,Rot);Pilot.Camera->SetFieldOfView(76);
 }
 if(!Warm){Deck->SetVisibility(Step==0,false);Piece->SetVisibility(Step==2,false);}
 PC->PlayerCameraManager->UpdateCamera(0);
 if(++Warm<90)return {};
 if(!Pending){
    auto* LP=PC->GetLocalPlayer();auto* VC=LP?LP->ViewportClient.Get():nullptr;if(!VC||!VC->Viewport)return Fail(TEXT("viewport"));
    FSceneViewFamilyContext Family(FSceneViewFamily::ConstructionValues(VC->Viewport,R.GetWorld()->Scene,VC->EngineShowFlags).SetRealtimeUpdate(true));
    FVector Actual;FRotator ActualRot;auto* View=LP->CalcSceneView(&Family,Actual,ActualRot,VC->Viewport);if(!View||!Actual.Equals(Eye,.1)||!ActualRot.Equals(Rot,.01))return Fail(TEXT("rendered pose"));
    const auto& PP=View->FinalPostProcessSettings;
    const TCHAR* Names[]={TEXT("stock.png"),TEXT("deck-hidden.png"),TEXT("reinforced.png")};
    Samples.Add(V(Make({{"file",FString(Names[Step])},{"eye",Actual.ToString()},{"rot",ActualRot.ToString()},{"fov",PC->PlayerCameraManager->GetFOVAngle()},
      {"exposure",Make({{"min",PP.AutoExposureMinBrightness},{"max",PP.AutoExposureMaxBrightness},{"bias",PP.AutoExposureBias}})},
      {"deckLocation",Deck->Bounds.Origin.ToString()},{"floorTop",Floor->Bounds.GetBox().Max.Z},{"liftTop",Deck->Bounds.GetBox().Max.Z},
      {"collision",int(Deck->GetCollisionEnabled())},{"deckAsset",Deck->GetStaticMesh()->GetPathName()},{"plateMaterial",Deck->GetMaterial(0)->GetName()},
      {"stockVisible",Deck->IsVisible()},{"newVisible",Piece->IsVisible()}})).Data);
    ShotPath=Directory/Names[Step];FScreenshotRequest::RequestScreenshot(ShotPath,true,false);Pending=true;return {};
 }
 if(IFileManager::Get().FileSize(*ShotPath)<=1024)return Warm<420?Map():Fail(TEXT("image timeout"));
 if(++Step==3){Deck->SetVisibility(true,false);Piece->DestroyComponent();return Make({{"passed",true},{"restored",Deck->IsVisible()},{"samples",Samples}});}
 Warm=0;Pending=false;return {};
}
