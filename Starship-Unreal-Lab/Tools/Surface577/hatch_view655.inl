// Private observer: attach only to the isolated K01 and discard on exit.
Map Console603(AWayfarerGameRuntime& R,AWayfarerCharacter& Pilot,bool=false)
{
 auto* PC=Cast<APlayerController>(Pilot.Controller);
 auto* HUD=PC?Cast<AWayfarerClientHUD>(PC->GetHUD()):nullptr;
 if(!HUD||!R.Ship||!R.Stations)return {};
 static UProceduralMeshComponent* Piece=nullptr;
 static UStaticMeshComponent* Hatch=nullptr;
 static USceneComponent* Site=nullptr;
 static int Step=0,OrbitTicks655=0;
 static bool Pending=false;
 static List Samples;
 auto Fail=[](const TCHAR* Why){return Make({{"passed",false},{"reason",FString(Why)}});};
 if(!Piece){
   if(!Check(TEXT("hatch655 paired berth views"),Phase==108&&!R.FixtureDirectory.IsEmpty()&&HUD->ClickAuditButton(TEXT("title:resume"))&&R.Game->Session.Dock()==TEXT("outer_hub")))return Fail(TEXT("fixture"));
   TArray<UStaticMeshComponent*> Meshes;R.Stations->GetComponents(Meshes);
   for(auto* M:Meshes)if(M->ComponentHasTag(FName(TEXT("outer_hub/006"))))Site=M->GetAttachParent();
   for(TActorIterator<AActor> It(R.GetWorld());It;++It)if(It->ActorHasTag(TEXT("part_02491"))&&It->ActorHasTag(TEXT("WayfarerLab")))
       Hatch=Cast<UStaticMeshComponent>(It->GetRootComponent());
   if(!Site||!Hatch||!Hatch->GetStaticMesh()||!Hatch->IsVisible()||!Hatch->GetStaticMesh()->GetName().Contains(TEXT("part_02491")))return Fail(TEXT("hatch source"));
   AActor* Owner=Hatch->GetOwner();Piece=NewObject<UProceduralMeshComponent>(Owner);Owner->AddInstanceComponent(Piece);
   Piece->SetMobility(EComponentMobility::Movable);Piece->SetupAttachment(Hatch);
   Piece->SetCollisionEnabled(ECollisionEnabled::NoCollision);Piece->SetCanEverAffectNavigation(false);Piece->SetGenerateOverlapEvents(false);Piece->RegisterComponent();
   const FVector Pivot=/* PIVOT */;
   if(!Hatch->GetComponentLocation().Equals(R.Ship->GetActorTransform().TransformPosition(Pivot),1.))return Fail(TEXT("hatch pivot"));
   Piece->SetWorldTransform(FTransform(R.Ship->GetActorQuat(),Hatch->GetComponentLocation()));
   const TArray<FVector> P={/* POINTS */};
   const int Faces[][4]={/* FACES */};
   const TCHAR* Mats[]={TEXT("/Game/Wayfarer/Materials/Instances/MI_mat_0237.MI_mat_0237"),TEXT("/Game/Wayfarer/Materials/Instances/MI_mat_0238.MI_mat_0238")};
   for(int Slot=0;Slot<2;++Slot){
      auto* Mat=LoadObject<UMaterialInterface>(nullptr,Mats[Slot]);if(!Mat)return Fail(TEXT("material"));
      TArray<FVector> V,N;TArray<FVector2D> UV;TArray<int32> Index;
      for(const auto& F:Faces)if(F[3]==Slot){
         const FVector A=P[F[0]],B=P[F[1]],C=P[F[2]],Normal=FVector::CrossProduct(B-A,C-A).GetSafeNormal();
         for(const auto& Pt:{A,C,B}){Index.Add(V.Num());V.Add(Pt);N.Add(Normal);UV.Add(FVector2D(Pt.X,Pt.Z)*.01);}
      }
      Piece->CreateMeshSection_LinearColor(Slot,V,Index,N,UV,TArray<FLinearColor>(),TArray<FProcMeshTangent>(),false);
      Piece->SetMaterial(Slot,Mat);
   }
   R.Game->ClosePanel();Pilot.SetExternal(true);R.Game->SetPresentationView(true,Pilot.Seated);Pilot.ResetOrbit();
 }
 if(!OrbitTicks655){
    Pilot.UpdateOrbit(0,true);
    const FVector Want=Site->GetComponentTransform().TransformVectorNoScale(Step<2?FVector(.56,-.82,.15):FVector(-.28,-.94,.20)).GetSafeNormal();
    if(Step%2==0){
       const auto Dir=Pilot.OrbitState().Direction;const auto Delta=FMath::FindDeltaAngleRadians(FMath::Atan2(Dir.Y,Dir.X),FMath::Atan2(Want.Y,Want.X));
       Pilot.ApplyLookDelta(-Delta/.025,(FMath::Asin(Want.Z)-FMath::Asin(FMath::Clamp(Dir.Z,-1.,1.)))/.025,true);
    }
    Piece->SetVisibility(Step%2!=0);Piece->SetCastShadow(Step%2!=0);
 }
 Pilot.UpdateOrbit(0,true);PC->PlayerCameraManager->UpdateCamera(0);
 if(++OrbitTicks655<90)return {};
 if(!Pending){
    const TCHAR* Files[]={TEXT("tank-before.png"),TEXT("tank-after.png"),TEXT("hall-before.png"),TEXT("hall-after.png")};
    auto* LP=PC->GetLocalPlayer();auto* VC=LP?LP->ViewportClient.Get():nullptr;if(!VC||!VC->Viewport)return Fail(TEXT("viewport"));
    FSceneViewFamilyContext Family(FSceneViewFamily::ConstructionValues(VC->Viewport,R.GetWorld()->Scene,VC->EngineShowFlags).SetRealtimeUpdate(true));
    FVector Eye;FRotator Rot;auto* View=LP->CalcSceneView(&Family,Eye,Rot,VC->Viewport);if(!View)return Fail(TEXT("scene view"));
    const auto& PP=View->FinalPostProcessSettings;
    Samples.Add(V(Make({{"file",FString(Files[Step])},{"eye",Eye.ToString()},{"rot",Rot.ToString()},{"fov",PC->PlayerCameraManager->GetFOVAngle()},
       {"exposure",Make({{"min",PP.AutoExposureMinBrightness},{"max",PP.AutoExposureMaxBrightness},{"bias",PP.AutoExposureBias}})},
       {"visible",Piece->IsVisible()},{"noCollision",Piece->GetCollisionEnabled()==ECollisionEnabled::NoCollision},{"source",Hatch->GetStaticMesh()->GetPathName()}})).Data);
    ShotPath=Directory/Files[Step];FScreenshotRequest::RequestScreenshot(ShotPath,true,false);Pending=true;return {};
 }
 if(IFileManager::Get().FileSize(*ShotPath)<=1024)return OrbitTicks655<390?Map():Fail(TEXT("capture timeout"));
 if(++Step==4){Piece->DestroyComponent();Piece=nullptr;return Make({{"passed",true},{"samples",Samples}});}
 OrbitTicks655=0;Pending=false;return {};
}
