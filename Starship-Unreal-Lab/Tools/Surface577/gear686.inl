// Haven fixture: change only the finish on the two visible gear legs. The
// white coating is a sensitivity control under the original hangar lighting.
Map Console603(AWayfarerGameRuntime& R, AWayfarerCharacter& Pilot, bool=false)
{
 auto* PC=Cast<APlayerController>(Pilot.Controller);
 auto* HUD=PC?Cast<AWayfarerClientHUD>(PC->GetHUD()):nullptr;
 if(!HUD||!R.Ship)return {};
 static TArray<UStaticMeshComponent*> Parts;
 static TArray<UMaterialInterface*> Original;
 static UMaterialInterface* Paint=nullptr;
 static int Step=0, Warm=0;
 static bool Pending=false;
 static List Samples;
 const FVector Eye(1266.192681,2310.751,515.187958);
 const FRotator Rotation(-8.435337,-120.825222,0);
 auto Fail=[](const TCHAR* Why){return Make({{"passed",false},{"reason",FString(Why)}});};
 if(!Paint){
   if(!Check(TEXT("Haven gear686 finish"),!R.FixtureDirectory.IsEmpty()&&HUD->ClickAuditButton(TEXT("title:resume"))&&R.Game->Flight.State.Dock==TEXT("haven")))return Fail(TEXT("fixture"));
   const TSet<FName> Tags={TEXT("part_02214"),TEXT("part_02215"),TEXT("part_02216"),TEXT("part_02218"),TEXT("part_02225"),TEXT("part_02226"),TEXT("part_02227"),TEXT("part_02229")};
   TSet<FName> Found;
   for(TActorIterator<AActor> It(R.GetWorld());It;++It){
     for(FName Tag:It->Tags)if(Tags.Contains(Tag)){
       auto* C=Cast<UStaticMeshComponent>(It->GetRootComponent());
       if(!C||!C->GetMaterial(0)||!C->IsVisible()||It->IsHidden()||Found.Contains(Tag))return Fail(TEXT("gear ownership"));
       Found.Add(Tag);Parts.Add(C);Original.Add(C->GetMaterial(0));
     }
   }
   Paint=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/Wayfarer/Materials/Instances/MI_mat_0015.MI_mat_0015"));
   if(!Paint||Parts.Num()!=Tags.Num())return Fail(TEXT("missing components or coating"));
   R.Game->ClosePanel();Pilot.SetExternal(true);R.Game->SetPresentationView(true,Pilot.Seated);
   Pilot.SetActorTickEnabled(false);Pilot.Camera->bUsePawnControlRotation=false;
   Pilot.Camera->SetWorldLocationAndRotation(Eye,Rotation);Pilot.Camera->SetFieldOfView(76);
 }
 if(!Warm)for(int I=0;I<Parts.Num();++I)Parts[I]->SetMaterial(0,Step==1?Paint:Original[I]);
 PC->PlayerCameraManager->UpdateCamera(0);
 if(++Warm<90)return {};
 if(!Pending){
   auto* LP=PC->GetLocalPlayer();auto* VC=LP?LP->ViewportClient.Get():nullptr;
   if(!VC||!VC->Viewport)return Fail(TEXT("viewport"));
   FSceneViewFamilyContext Family(FSceneViewFamily::ConstructionValues(VC->Viewport,R.GetWorld()->Scene,VC->EngineShowFlags).SetRealtimeUpdate(true));
   FVector Actual;FRotator Rot;auto* View=LP->CalcSceneView(&Family,Actual,Rot,VC->Viewport);
   if(!View||!Actual.Equals(Eye,.1)||!Rot.Equals(Rotation,.01))return Fail(TEXT("rendered pose"));
   const auto& PP=View->FinalPostProcessSettings;
   const TCHAR* Names[]={TEXT("gear-stock.png"),TEXT("gear-coating.png"),TEXT("gear-restored.png")};
   List Bindings;
   for(int I=0;I<Parts.Num();++I)Bindings.Add(V(Make({{"mesh",Parts[I]->GetStaticMesh()->GetName()},{"material",Parts[I]->GetMaterial(0)->GetName()},{"original",Original[I]->GetName()},{"centre",Parts[I]->Bounds.Origin.ToString()}})).Data);
   Samples.Add(V(Make({{"file",FString(Names[Step])},{"eye",Actual.ToString()},{"rot",Rot.ToString()},{"fov",PC->PlayerCameraManager->GetFOVAngle()},{"exposure",Make({{"min",PP.AutoExposureMinBrightness},{"max",PP.AutoExposureMaxBrightness},{"bias",PP.AutoExposureBias}})},{"bindings",Bindings}})).Data);
   ShotPath=Directory/Names[Step];FScreenshotRequest::RequestScreenshot(ShotPath,true,false);Pending=true;return {};
 }
 if(IFileManager::Get().FileSize(*ShotPath)<=1024)return Warm<420?Map():Fail(TEXT("screenshot timeout"));
 if(++Step==3)return Make({{"passed",true},{"samples",Samples}});
 Warm=0;Pending=false;return {};
}
