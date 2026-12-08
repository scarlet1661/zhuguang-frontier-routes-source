// Isolated C-prime before/after in the actual cooked Shipping scene. Never installed.
Map Terminal372(AWayfarerGameRuntime& R, AWayfarerCharacter& Pilot)
{
 auto& G=*R.Game;auto* PC=Cast<APlayerController>(Pilot.Controller);auto* HUD=PC?Cast<AWayfarerClientHUD>(PC->GetHUD()):nullptr;if(!HUD)return {};
 static int Step=0,Warm=0;static bool Applied=false,Pending=false;static List Images;static Map Loaded;static FString Name;
 static UStaticMeshComponent* Target=nullptr;static UStaticMesh* Baseline=nullptr;static UStaticMesh* Candidate=nullptr;
 struct FProtected {UStaticMeshComponent* C;UStaticMesh* Mesh;TArray<UMaterialInterface*> Mats;FTransform T;ECollisionEnabled::Type Collision;bool Shadow,Visible;};
 static TArray<FProtected> Protected;
 const bool CPU=FParse::Param(FCommandLine::Get(),TEXT("WayfarerStruts381CPU"));
 const TCHAR* Views[]={TEXT("seat"),TEXT("turn-left"),TEXT("turn-right"),TEXT("top-joint"),TEXT("lower-joint"),TEXT("full-length"),TEXT("exterior")};
 auto Need=[&](bool OK,const TCHAR* Why){return Check(Why,OK);};
 auto Result=[&](bool Pass){return Make({{"passed",Pass},{"samples",Images},{"finalState",Clone(G.Session.Data())},{"phase",Phase},{"testOnly",true},{"userSelectedSection","C-prime"},{"productionInstalled",false}});};
 auto SetMesh=[&](UStaticMesh* Mesh){Target->SetStaticMesh(Mesh);};
 auto Protect=[&](bool ExactTransforms){for(auto& P:Protected){
  if((P.C!=Target&&P.C->GetStaticMesh()!=P.Mesh)||P.C->GetCollisionEnabled()!=P.Collision||P.C->CastShadow!=P.Shadow||P.C->IsVisible()!=P.Visible||P.C->GetNumMaterials()!=P.Mats.Num())return false;
  if(ExactTransforms&&!P.C->GetComponentTransform().Equals(P.T,.00001))return false;
  for(int J=0;J<P.Mats.Num();++J)if(P.C->GetMaterial(J)!=P.Mats[J])return false;
 }return Equal(V(Loaded).Data,V(G.Session.Data()).Data);};
 if(!ActionsDone){
  if(!Need(Phase==108&&I(G.Session.Data(),"credits")==919,TEXT("review381 isolated fixture")))return Result(false);
  if(!Need(HUD->ClickAuditButton(TEXT("title:resume")),TEXT("review381 resume actual client")))return Result(false);
  if(Pilot.Seated)Pilot.ToggleSeat();Pilot.SetExternal(false);Pilot.SetActorTickEnabled(false);G.SetPresentationView(false,false);R.RefreshInput();Loaded=Clone(G.Session.Data());
  for(TActorIterator<AActor> It(R.GetWorld());It;++It){TArray<UStaticMeshComponent*> Cs;It->GetComponents(Cs);for(auto* C:Cs){
   UStaticMesh* M=C->GetStaticMesh();if(!M)continue;FProtected P;P.C=C;P.Mesh=M;P.T=C->GetComponentTransform();P.Collision=C->GetCollisionEnabled();P.Shadow=C->CastShadow;P.Visible=C->IsVisible();
   for(int J=0;J<C->GetNumMaterials();++J)P.Mats.Add(C->GetMaterial(J));Protected.Add(P);
   if(M->GetName()==TEXT("batch_010_part_01838")){if(!Need(!Target,TEXT("review381 unique original")))return Result(false);Target=C;Baseline=M;}
  }}
  Candidate=LoadObject<UStaticMesh>(nullptr,TEXT("/Game/Struts381/batch_010_part_01838.batch_010_part_01838"));
  if(!Need(Target&&Candidate&&Baseline,TEXT("review381 both native assets loaded")))return Result(false);
  if(!Need(Candidate->GetRenderData()&&Baseline->GetRenderData(),TEXT("review381 native render data")))return Result(false);
  auto& A=Baseline->GetRenderData()->LODResources[0];auto& B=Candidate->GetRenderData()->LODResources[0];
  if(!Need(A.GetNumTriangles()==106&&B.GetNumTriangles()==142&&B.VertexBuffers.StaticMeshVertexBuffer.GetNumTexCoords()==2,TEXT("review381 triangle counts and both native UV channels")))return Result(false);
  if(!Need(Target->GetNumMaterials()==1&&Target->GetMaterial(0)->GetName()==TEXT("MI_mat_0202")&&Target->GetCollisionEnabled()==ECollisionEnabled::NoCollision&&Candidate->GetStaticMaterials()[0].MaterialSlotName==TEXT("mat_0202"),TEXT("review381 original material slot and no collision")))return Result(false);
  // Persist the existing component override so the isolated mesh never picks a default material.
  auto* Material=Target->GetMaterial(0);Target->SetMaterial(0,Material);
  ActionsDone=true;return {};
 }
 const bool Last=Step==14;const bool After=!Last&&Step%2==1;const int View=Last?0:Step/2;
 if(!Applied){Name=Last?TEXT("restored"):FString(Views[View])+(After?TEXT("-after"):TEXT("-before"));for(auto& P:Protected)P.T=P.C->GetComponentTransform();SetMesh(After?Candidate:Baseline);
  if(!Need(Protect(true),TEXT("review381 only chosen mesh changes"))){SetMesh(Baseline);return Result(false);}Applied=true;Warm=0;}
 R.Cabin->Apply(G,0,R.Ship->GetExtension());R.RefreshInput();
 FVector Pos(725,0,187);FRotator Rot=FRotator::ZeroRotator;
 if(View==1)Rot.Yaw=-25;if(View==2)Rot.Yaw=25;if(View==3)Rot.Pitch=25;if(View==4)Rot.Pitch=-18;if(View==5)Pos=FVector(650,0,175);
 if(View==6){Pos=FVector(1250,-450,310);Rot=(FVector(900,0,180)-Pos).Rotation();}
 Pilot.Camera->bUsePawnControlRotation=false;Pilot.Camera->SetWorldLocationAndRotation(Pos,Rot);Pilot.Camera->SetFieldOfView(76);
 if(CPU){if(Step==0){Step=1;Applied=false;return {};}SetMesh(Baseline);return Result(Need(Protect(false),TEXT("review381 replace and restore native mesh")));}
 if(++Warm<90)return {};
 if(!Pending){if(!Need(Protect(false),TEXT("review381 protected geometry materials collision and session"))){SetMesh(Baseline);return Result(false);}
  Images.Add(V(Make({{"file",Name+TEXT(".png")},{"state",Clone(G.Session.Data())},{"firstScreen",false},{"candidate",After},{"mesh",Target->GetStaticMesh()->GetPathName()},{"material",Target->GetMaterial(0)->GetPathName()},{"camera",Pos.ToString()},{"rotation",Rot.ToString()},{"fov",76},{"protectedComponents",Protected.Num()}})).Data);
  ShotPath=Directory/(Name+TEXT(".png"));FScreenshotRequest::RequestScreenshot(ShotPath,true,false);Pending=true;return {};
 }
 if(IFileManager::Get().FileSize(*ShotPath)<=1024){if(Warm<300)return {};SetMesh(Baseline);Need(false,TEXT("review381 capture timeout"));return Result(false);}
 if(Last){SetMesh(Baseline);return Result(Need(Protect(false),TEXT("review381 restore completed")));}
 ++Step;Applied=Pending=false;return {};
}
