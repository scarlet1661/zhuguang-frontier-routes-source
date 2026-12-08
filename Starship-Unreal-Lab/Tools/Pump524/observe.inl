// Ordinary-client observer. Real job/mover; camera and capture holds are synthetic.
Map Pump524(AWayfarerGameRuntime& R,AWayfarerCharacter& Pilot)
{
 static int Step=0,Warm=0,PumpFrames=0;static bool Started=false,Holding=false,Pending=false,PausedChecked=false;
 static List Images;static Map Held;static FVector Contact,RetractionPosition;static double TipError=-1;
 auto& G=*R.Game;auto* PC=Cast<APlayerController>(Pilot.Controller);
 auto* HUD=PC?Cast<AWayfarerClientHUD>(PC->GetHUD()):nullptr;if(!HUD)return {};
 auto Need=[&](bool OK,const TCHAR* Why){return Check(Why,OK);};
 auto Finish=[&](bool OK){return Make({{"passed",OK},{"normalEntry",Started},{"actualJob",true},{"pausePassed",PausedChecked},{"tipErrorCm",TipError},{"samples",Images},{"captureTimeHeld",true},{"fixedCamera",true},{"workerPresent",R.Engineer!=nullptr},{"blockedReason",R.Engineer?R.Engineer->RobotBlockReason:TEXT("not spawned")},{"workerPosition",R.Engineer?R.Engineer->GetActorLocation().ToString():TEXT("")},{"finalState",Clone(G.Session.Data())},{"personalSaveAccessed",false}});};
 auto Job=[&](){return M(M(G.Session.Data(),"engineer"),"job");};
 auto Tip=[&](){auto* C=R.Engineer->RobotBody.Get();auto* M=Cast<USkeletalMesh>(C->GetSkinnedAsset());const auto& Skeleton=M->GetRefSkeleton();int I0=Skeleton.FindBoneIndex(TEXT("arm_tool"));FTransform Rest=Skeleton.GetRefBonePose()[I0];while((I0=Skeleton.GetParentIndex(I0))!=INDEX_NONE)Rest=Rest*Skeleton.GetRefBonePose()[I0];return C->GetComponentTransform().TransformPosition(C->GetBoneTransformByName(TEXT("arm_tool"),EBoneSpaces::ComponentSpace).TransformPosition(Rest.InverseTransformPosition(FVector(2.4763141,21.4750004,115.))));};
 if(!ActionsDone){
  if(!Need(Phase==108&&!R.FixtureDirectory.IsEmpty()&&HUD->ClickAuditButton(TEXT("title:resume")),TEXT("pump524 normal title entry")))return Finish(false);
  FVector Feet;double Yaw=0;
  if(!Need(R.VesselBinding&&R.VesselBinding->IsC03()&&R.VesselBinding->ServiceStation(TEXT("pump"),Feet,Contact,Yaw)&&WFEngineer::Target(G.Session.Data())==TEXT("pump"),TEXT("pump524 exact C03 pump job and contact")))return Finish(false);
  Pilot.SetActorTickEnabled(false);Pilot.GetCharacterMovement()->SetComponentTickEnabled(false);
  Pilot.SetExternal(false);Pilot.Seated=false;G.External=false;G.SetPresentationView(false,false);G.ClosePanel();
  Pilot.SetActorLocation(FVector(-1100,230,70));Started=true;ActionsDone=true;
 }
 const auto Root=R.VesselPlayerRoot->GetComponentTransform();const auto Eye=Root.TransformPosition(FVector(-1100,230,135)),Target=Root.TransformPosition(FVector(-865,270,95));
 Pilot.Camera->bUsePawnControlRotation=false;Pilot.Camera->SetWorldLocationAndRotation(Eye,(Target-Eye).Rotation());Pilot.Camera->SetFieldOfView(76);PC->PlayerCameraManager->UpdateCamera(0);
 if(!Holding){
  if(++PumpFrames>5000){Need(false,TEXT("pump524 actual job timeout"));return Finish(false);}
  R.UpdateEngineer(FMath::Min(R.GetWorld()->GetDeltaSeconds(),.1f));auto* Worker=R.Engineer.Get();
  if(!Worker)return {};
  const bool Ready=Step==0?Worker->Attendance.AtStation&&S(Job(),"phase")==TEXT("permission"):
                   Step==1?Worker->WorkPose().Work>=1.:
                   I(M(G.Session.Data(),"voyage"),"step")==3&&!Worker->WorkPose().Active;
  if(Step==2&&Worker->WorkPose().Active&&!Need(Worker->GetActorLocation().Equals(RetractionPosition,.01),TEXT("pump524 withdraw before moving")))return Finish(false);
  if(!Ready)return {};
  if(Step==1){TipError=FVector::Distance(Tip(),Contact);if(!Need(TipError<=.5,TEXT("pump524 real tool touches cabinet")))return Finish(false);
   const auto Before=Json(G.Session.Data());const auto P=Tip();G.Paused=true;for(int I0=0;I0<10;++I0)R.UpdateEngineer(.05f);G.Paused=false;
   PausedChecked=Json(G.Session.Data())==Before&&Tip().Equals(P,.001);if(!Need(PausedChecked,TEXT("pump524 pause freezes job and arm")))return Finish(false);
  }
  Holding=true;Held=Clone(G.Session.Data());Warm=0;
 }
 if(!Need(Equal(V(Held).Data,V(G.Session.Data()).Data),TEXT("pump524 capture hold preserves job")))return Finish(false);
 if(++Warm<45)return {};
 if(!Pending){
  const TCHAR* Names[]={TEXT("pump-waiting"),TEXT("pump-contact"),TEXT("pump-retracted")};const FString Name=FString(Names[Step])+TEXT(".png");
  Images.Add(V(Make({{"file",Name},{"camera",Eye.ToString()},{"rotation",(Target-Eye).Rotation().ToString()},{"work",R.Engineer->WorkPose().Work},{"active",R.Engineer->WorkPose().Active},{"feet",R.Engineer->Feet().ToString()},{"state",Clone(G.Session.Data())}})).Data);
  ShotPath=Directory/Name;FScreenshotRequest::RequestScreenshot(ShotPath,true,false);Pending=true;return {};
 }
 if(IFileManager::Get().FileSize(*ShotPath)<=1024){if(Warm<240)return {};Need(false,TEXT("pump524 screenshot timeout"));return Finish(false);}
 if(Step==0&&!Need(G.Session.ConfigureEngineer(true,true,120,false).Ok,TEXT("pump524 existing parts authorization")))return Finish(false);
 if(Step==1)RetractionPosition=R.Engineer->GetActorLocation();
 if(++Step==3){int Count=0;for(auto Entry:A(M(G.Session.Data(),"economy"),"ledger"))if(S(Entry->AsObject(),"kind")==TEXT("pump_install"))++Count;
  return Finish(Need(G.Session.IsValid()&&Count==1&&!B(G.Session.Data(),"spare"),TEXT("pump524 one installation and valid save")));}
 Holding=Pending=false;Warm=PumpFrames=0;return {};
}
