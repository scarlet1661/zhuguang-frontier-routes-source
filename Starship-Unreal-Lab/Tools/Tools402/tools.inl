// MAIN402 isolated placement probe: real map, collision queries and existing robot mover.
Map Terminal372(AWayfarerGameRuntime& R, AWayfarerCharacter& Pilot)
{
 auto& G=*R.Game;auto* PC=Cast<APlayerController>(Pilot.Controller);auto* HUD=PC?Cast<AWayfarerClientHUD>(PC->GetHUD()):nullptr;if(!HUD)return {};
 static int Step=0,Warm=0,RobotFrames=0;static bool Applied=false,Pending=false,RobotReady=false,RobotReturned=false;
 static List Images,Passages,AssetStatus;static Map Loaded;static FString Name;static TArray<UStaticMeshComponent*> Parts;static AWayfarerEngineerPawn* Worker=nullptr;
 static double MinRobotBoxGap=DBL_MAX,MinPlayerGap=DBL_MAX;static bool Placement=true;static FVector OriginalPilot;static double WorkFrames=0;
 
 auto Need=[&](bool OK,const TCHAR* Why){return Check(Why,OK);};
 auto Result=[&](bool Pass){return Make({{"passed",Pass},{"samples",Images},{"assetStatus",AssetStatus},{"finalState",Clone(G.Session.Data())},{"phase",Phase},{"testOnly",true},{"productionInstalled",false},{"placementPassed",Placement},{"playerPassages",Passages},{"minimumPlayerCapsuleGapCm",MinPlayerGap},{"robotReady",RobotReady},{"robotReturned",RobotReturned},{"robotFrames",RobotFrames},{"minimumRobotBoundsGapCm",MinRobotBoxGap}});};
 auto Vertices=[&](){TArray<FVector> Verts;for(auto* C:Parts){auto& L=C->GetStaticMesh()->GetRenderData()->LODResources[0];for(uint32 I=0;I<L.VertexBuffers.PositionVertexBuffer.GetNumVertices();++I)Verts.Add(C->GetComponentTransform().TransformPosition(FVector(L.VertexBuffers.PositionVertexBuffer.VertexPosition(I))));}return Verts;};
 auto Configure=[&](double Angle){Parts[1]->SetRelativeRotation(FRotator(0,0,-Angle));};
 if(!ActionsDone){
  if(!Need(Phase==108&&I(G.Session.Data(),"credits")==919,TEXT("tools402 isolated fixture")))return Result(false);
  if(!Need(HUD->ClickAuditButton(TEXT("title:resume")),TEXT("tools402 actual title entry")))return Result(false);
  if(Pilot.Seated)Pilot.ToggleSeat();Pilot.SetExternal(false);Pilot.SetActorTickEnabled(false);G.SetPresentationView(false,false);R.RefreshInput();Loaded=Clone(G.Session.Data());OriginalPilot=Pilot.GetActorLocation();
  const TCHAR* Names[]={TEXT("CaseBase"),TEXT("CaseLid"),TEXT("Diagnostic"),TEXT("InsulatedTool")};
  TArray<UStaticMeshComponent*> InstalledParts;R.Cabin->GetComponents(InstalledParts);
  for(int I=0;I<4;++I){const FString Asset=FString(TEXT("/Game/Tools402/SM_ServiceTools_"))+Names[I];auto* M=LoadObject<UStaticMesh>(nullptr,*(Asset+TEXT(".SM_ServiceTools_")+Names[I]));
   AssetStatus.Add(V(Make({{"asset",Asset},{"loaded",M!=nullptr},{"renderData",M&&M->GetRenderData()},{"lodCount",M&&M->GetRenderData()?M->GetRenderData()->LODResources.Num():-1}})).Data);
   if(!Need(M&&M->GetRenderData()&&M->GetRenderData()->LODResources.Num()==3,TEXT("tools402 native cooked assets and LOD")))return Result(false);
   UStaticMeshComponent* C=nullptr;for(auto* Existing:InstalledParts)if(Existing->GetName()==FString(TEXT("ServiceTools402_"))+Names[I])C=Existing;
   if(!Need(C&&C->GetStaticMesh()==M,TEXT("tools402 production presentation components")))return Result(false);Parts.Add(C);
   for(int J=0;J<C->GetNumMaterials();++J)if(!Need(C->GetMaterial(J)&&C->GetMaterial(J)->GetName().StartsWith(TEXT("M_ServiceTools_")),TEXT("tools402 semantic materials")))return Result(false);
  }
  TArray<UBoxComponent*> Contacts;R.Cabin->GetComponents(Contacts);int ContactCount=0;
  for(auto* C:Contacts)if(C->GetName().StartsWith(TEXT("ServiceTools402_Contact"))){++ContactCount;
   if(!Need(C->GetCollisionEnabled()==ECollisionEnabled::QueryOnly&&C->GetCollisionResponseToChannel(ECC_Pawn)==ECR_Block&&C->CanCharacterStepUpOn==ECB_No,TEXT("tools402 capsule contacts")))return Result(false);
   for(int Channel=0;Channel<=ECC_GameTraceChannel18;++Channel)if(Channel!=ECC_Pawn&&!Need(C->GetCollisionResponseToChannel(ECollisionChannel(Channel))==ECR_Ignore,TEXT("tools402 other channels unchanged")))return Result(false);
  }
  if(!Need(ContactCount==1,TEXT("tools402 case and opening sweep contact only")))return Result(false);
  TArray<FVector> ClosedStops;
  // Actual existing collision; compare against the visible tool volume, including its rounded-foot capsule overlap.
  auto* Cap=Pilot.GetCapsuleComponent();const double Radius=Cap->GetScaledCapsuleRadius(),Half=Cap->GetScaledCapsuleHalfHeight();
  FCollisionQueryParams Q(SCENE_QUERY_STAT(Tools402),false,&Pilot);if(R.Engineer)Q.AddIgnoredActor(R.Engineer);
  for(double Angle:{0.,105.}){Configure(Angle);const auto Verts=Vertices();
   for(double X:{-920.,-900.,-885.,-870.,-840.}){
    const FVector Start(X,75,Half+3.65),End(X,215,Half+3.65);FHitResult H;
    const bool Hit=R.GetWorld()->SweepSingleByChannel(H,Start,End,FQuat::Identity,ECC_Pawn,FCollisionShape::MakeCapsule(Radius,Half),Q);
    const FVector Stop=Hit?FMath::Lerp(Start,End,FMath::Max(0.,H.Time-.0001)):End;
    if(Angle==0)ClosedStops.Add(Stop);
    double Gap=DBL_MAX;const FVector A=Stop-FVector(0,0,Half-Radius),B=Stop+FVector(0,0,Half-Radius);
    for(const FVector& V:Verts)Gap=FMath::Min(Gap,FVector::Dist(V,FMath::ClosestPointOnSegment(V,A,B))-Radius);
    MinPlayerGap=FMath::Min(MinPlayerGap,Gap);if(Gap<-.05)Placement=false;
    Passages.Add(V(Make({{"openDegrees",Angle},{"start",Start.ToString()},{"end",Stop.ToString()},{"blockedBy",GetNameSafe(H.GetActor())},{"startPenetrating",H.bStartPenetrating},{"minimumVisibleVertexToCapsuleCm",Gap}})).Data);
   }
  }
  // A player stopped by the closed kit must also remain outside the opening lid.
  for(int Angle=0;Angle<=105;Angle+=5){Configure(Angle);for(const FVector& Stop:ClosedStops){
   const FVector A=Stop-FVector(0,0,Half-Radius),B=Stop+FVector(0,0,Half-Radius);
   for(const FVector& V:Vertices()){const double Gap=FVector::Dist(V,FMath::ClosestPointOnSegment(V,A,B))-Radius;MinPlayerGap=FMath::Min(MinPlayerGap,Gap);if(Gap<-.05)Placement=false;}
  }}
  if(!Need(Placement,TEXT("tools402 closed open and moving lid clear player capsule")))return Result(false);
  Configure(105);Pilot.SetActorLocation(FVector(200,-100,100),false);Worker=R.SpawnEngineer();
  if(!Need(Worker&&Worker->HasEngineerRobot(),TEXT("tools402 production robot spawned")))return Result(false);
  ActionsDone=true;return {};
 }
 if(!RobotReturned){
  // Fixed-delta engineering route, not a claim of manually played movement.
  for(int I=0;I<20&&!RobotReturned;++I){
   const bool At=Worker->AdvanceToDriveConsole(.05,RobotReady&&WorkFrames>=80,true);++RobotFrames;
   if(At){RobotReady=true;++WorkFrames;}
   if(Worker->RobotBody){Worker->RobotBody->UpdateBounds();const FBox Box=Worker->RobotBody->Bounds.GetBox();double Dist=DBL_MAX;for(const auto& P:Vertices())Dist=FMath::Min(Dist,FMath::Sqrt(Box.ComputeSquaredDistanceToPoint(P)));MinRobotBoxGap=FMath::Min(MinRobotBoxGap,Dist);}
   RobotReturned=RobotReady&&WorkFrames>=80&&Worker->AtGoal()&&FVector::Dist2D(Worker->Feet(),Worker->StandbyFeet())<5;
   if(RobotFrames>3000){Need(false,TEXT("tools402 robot route or return timeout"));return Result(false);}
  }
  if(!RobotReturned)return {};
  if(MinRobotBoxGap<=.05)Placement=false;
  if(!Need(Equal(V(Loaded).Data,V(G.Session.Data()).Data),TEXT("tools402 no campaign writes")))return Result(false);
  if(!Need(Placement,TEXT("tools402 robot route and return clear tools")))return Result(false);
 }
 if(!Applied){Configure(Step==0?0:105);Name=Step==0?TEXT("tools-closed"):Step==1?TEXT("tools-open"):TEXT("tools-passage");Applied=true;Warm=0;}
 R.Cabin->Apply(G,0,R.Ship->GetExtension());Configure(Step==0?0:105);R.RefreshInput();
 const FVector Eye=Step==2?FVector(-780,80,172):FVector(-895,83,171);const FVector Aim=Step==2?FVector(-885,177,35):FVector(-885,182,67);
 Pilot.Camera->bUsePawnControlRotation=false;Pilot.Camera->SetWorldLocationAndRotation(Eye,(Aim-Eye).Rotation());Pilot.Camera->SetFieldOfView(76);
 if(++Warm<75)return {};
 if(!Pending){Images.Add(V(Make({{"file",Name+TEXT(".png")},{"state",Clone(G.Session.Data())},{"firstScreen",false},{"candidate",true},{"camera",Eye.ToString()},{"target",Aim.ToString()},{"placementPassed",Placement}})).Data);ShotPath=Directory/(Name+TEXT(".png"));FScreenshotRequest::RequestScreenshot(ShotPath,true,false);Pending=true;return {};}
 if(IFileManager::Get().FileSize(*ShotPath)<=1024){if(Warm<300)return {};Need(false,TEXT("tools402 screenshot timeout"));return Result(false);}
 if(Step==2){Worker->Destroy();Pilot.SetActorLocation(OriginalPilot,false);return Result(Need(Equal(V(Loaded).Data,V(G.Session.Data()).Data),TEXT("tools402 complete and no save writes")));}
 ++Step;Applied=Pending=false;return {};
}
