// Explicit diagnostic only: inspect the frame after native camera update.
// Does not pause, move cameras, change materials, or add a GPU pass.
static List Quantum546Frames;
static FDelegateHandle Quantum546Handle;
void ArmQuantum546(AWayfarerGameRuntime& R,AWayfarerCharacter& Pilot,const FString& Name)
{
 check(!Quantum546Handle.IsValid());
 const TWeakObjectPtr<AWayfarerGameRuntime> Runtime(&R);
 const TWeakObjectPtr<AWayfarerCharacter> Player(&Pilot);
 Quantum546Handle=FWorldDelegates::OnWorldPostActorTick.AddLambda([Runtime,Player,Name](UWorld* World,ELevelTick,float)
 {
  if(!Runtime.IsValid()||!Player.IsValid()||World!=Runtime->GetWorld())return;
  auto* PC=Cast<APlayerController>(Player->Controller);if(!PC)return;
  FVector Eye;FRotator Rotation;PC->GetPlayerViewPoint(Eye,Rotation);
  int W=0,H=0;PC->GetViewportSize(W,H);const double Fov=PC->PlayerCameraManager->GetFOVAngle();
  auto Vec=[](FVector V){return Array({V.X,V.Y,V.Z});};
  List References;
  for(TActorIterator<AWayfarerWorldReference> It(World);It;++It)
  {
   auto* C=Cast<UStaticMeshComponent>(It->GetRootComponent());if(!C||!C->GetStaticMesh())continue;
   const auto Bounds=C->GetStaticMesh()->GetBoundingBox();List Corners;
   for(const FVector V:{FVector(Bounds.Min.X,Bounds.Min.Y,0),FVector(Bounds.Max.X,Bounds.Min.Y,0),FVector(Bounds.Max.X,Bounds.Max.Y,0),FVector(Bounds.Min.X,Bounds.Max.Y,0)})
   {
    FVector2D Pixel;const auto Point=C->GetComponentTransform().TransformPosition(V);
    const bool Projected=PC->ProjectWorldLocationToScreen(Point,Pixel,true);
    Corners.Add(WFData::V(Make({{"worldCm",Vec(Point)},{"projected",Projected},{"pixel",Array({Pixel.X,Pixel.Y})}})).Data);
   }
   auto* D=It->Material();List Bodies;
   for(int I=0;I<4;++I)
   {
    const auto N=FString::FromInt(I);const auto Direction=D->K2_GetVectorParameterValue(*(TEXT("Direction")+N));
    Bodies.Add(V(Make({{"index",I},{"direction",Array({Direction.R,Direction.G,Direction.B})},
     {"sinRadius",D->K2_GetScalarParameterValue(*(TEXT("Radius")+N))},
     {"gap",D->K2_GetScalarParameterValue(*(TEXT("Gap")+N))},
     {"distanceGm",D->K2_GetScalarParameterValue(*(TEXT("Distance")+N))}})).Data);
   }
   const double Depth=N(It->Inspect(),"renderBackgroundCm");
   References.Add(V(Make({{"corners",Corners},{"bodies",Bodies},{"visible",C->IsVisible()},
    {"centerCm",Vec(C->GetComponentLocation())},{"expectedCenterCm",Vec(Eye+Rotation.Vector()*Depth)},
    {"centerErrorCm",(C->GetComponentLocation()-(Eye+Rotation.Vector()*Depth)).Length()},
    {"normal",Vec(C->GetUpVector())},{"eyeForward",Vec(Rotation.Vector())},
    {"mesh",C->GetStaticMesh()->GetPathName()},{"depthCm",Depth}})).Data);
  }
  Quantum546Frames.Add(V(Make({{"file",Name+TEXT(".png")},{"frame",double(GFrameCounter)},
   {"postActorTick",true},{"width",W},{"height",H},{"cameraCm",Vec(Eye)},
   {"pitchYawRoll",Array({Rotation.Pitch,Rotation.Yaw,Rotation.Roll})},{"fov",Fov},
   {"viewForward",Vec(Rotation.Vector())},{"viewRight",Vec(Rotation.Quaternion().GetRightVector())},
   {"viewUp",Vec(Rotation.Quaternion().GetUpVector())},{"references",References}})).Data);
  FWorldDelegates::OnWorldPostActorTick.Remove(Quantum546Handle);Quantum546Handle.Reset();
 });
}
