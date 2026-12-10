#include "WayfarerCargoPresentation.h"
#include "K01LiftDeck960.h"
#include "WayfarerMechanisms.h"
#include "WayfarerVesselInterior.h"
#include "Engine/World.h"
#include "Components/SceneComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Components/BoxComponent.h"
#include "Components/TextRenderComponent.h"
#include "Engine/StaticMesh.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "WayfarerCargoLabelPresentation.inl"
using namespace WFData;
namespace
{
FVector Unity(FVector3f P){return AWayfarerMechanisms::Unity(P.X,P.Y,P.Z);}
FVector Vector(const List& L){return FVector(L[0]->AsNumber(),L[1]->AsNumber(),L[2]->AsNumber());}
FTransform Transform(const List& V){FMatrix M=FMatrix::Identity;const int P[]={2,0,1};for(int R=0;R<3;R++)for(int C=0;C<3;C++)M.M[R][C]=V[P[C]*4+P[R]]->AsNumber();for(int C=0;C<3;C++)M.M[3][C]=V[P[C]*4+3]->AsNumber()*100;return FTransform(M);}
void Contact(UPrimitiveComponent* C){C->SetCollisionObjectType(ECC_WorldDynamic);C->SetCollisionEnabled(ECollisionEnabled::QueryAndPhysics);C->SetCollisionResponseToAllChannels(ECR_Ignore);C->SetCollisionResponseToChannel(ECC_Pawn,ECR_Block);C->SetCollisionResponseToChannel(ECC_Visibility,ECR_Block);C->ComponentTags.Add(TEXT("CargoCollision"));C->SetCanEverAffectNavigation(false);}
}
AWayfarerCargoPresentation::AWayfarerCargoPresentation(){PrimaryActorTick.bCanEverTick=false;RootComponent=CreateDefaultSubobject<USceneComponent>(TEXT("CargoRoot"));RootComponent->SetMobility(EComponentMobility::Movable);Bays.SetNum(5);BayKeys.SetNum(5);}
USceneComponent* AWayfarerCargoPresentation::Node(USceneComponent* Parent){auto C=NewObject<USceneComponent>(this);AddInstanceComponent(C);C->SetMobility(EComponentMobility::Movable);C->SetupAttachment(Parent);C->RegisterComponent();return C;}
bool AWayfarerCargoPresentation::InitializeBindings(AWayfarerMechanisms* Mechanisms)
{
    if(Ready)return true;Data=Parse(BindingData);if(!Data||I(Data,"schema")!=1||A(M(Data,"motion"),"cargoSlots").Num()!=5)return false;
    // Resolve every required asset before mutating the world.
    for(auto V:A(Data,"models")){auto D=V->AsObject();auto Path=S(D,"asset");auto Mesh=LoadObject<UStaticMesh>(nullptr,*Path);if(!Mesh)return false;ByAsset.Add(Path,Mesh);Meshes.AddUnique(Mesh);}
    Ship=Mechanisms;auto Slots=A(M(Data,"motion"),"cargoSlots");for(int J=0;J<5;J++){auto P=Vector(A(M(Slots[J]->AsObject(),"home"),"position"));Model.Homes[J]=FVector3f(P.X,P.Y,-P.Z);}
    Rover=Node(RootComponent);TMap<FString,USceneComponent*> ById,ByPath;TMap<FString,FTransform> Full;
    for(auto V:A(Data,"nodes")){auto D=V->AsObject();if(S(D,"group")!=TEXT("Rover"))continue;auto Id=S(D,"id"),Parent=S(D,"parent");auto T=Transform(A(D,"matrix"));auto C=Node(ById.Contains(Parent)?ById[Parent]:Rover.Get());C->SetRelativeTransform(Full.Contains(Parent)?T.GetRelativeTransform(Full[Parent]):T);ById.Add(Id,C);ByPath.Add(S(D,"path"),C);Full.Add(Id,T);RoverNodes.Add(S(D,"sourceId"),C);}
    for(auto V:A(Data,"models")){auto D=V->AsObject();auto Path=S(D,"sourcePath");if(!Path.StartsWith(TEXT("CargoRover/")))continue;auto Found=ByPath.Find(Path);if(!Found)return false;auto Parent=*Found;auto Relative=FTransform(Vector(A(D,"origin"))).GetRelativeTransform(Parent->GetComponentTransform().GetRelativeTransform(GetActorTransform()));AddMesh(D,Parent,Relative);}
    for(auto V:A(M(M(Data,"motion"),"rover"),"wheels")){
        auto C=ResolveRover(V->AsString());if(C)WheelCentres.Add(C->GetComponentTransform().GetRelativeTransform(Rover->GetComponentTransform()).GetLocation());
    }
    Active(Rover,false);Ready=true;return true;
}
void AWayfarerCargoPresentation::AddMesh(const Map& D,USceneComponent* Parent,const FTransform& Local)
{
    auto C=NewObject<UStaticMeshComponent>(this);AddInstanceComponent(C);C->SetMobility(EComponentMobility::Movable);C->SetupAttachment(Parent);C->SetRelativeTransform(Local);C->SetStaticMesh(ByAsset.FindChecked(S(D,"asset")));C->SetCastShadow(B(D,"shadow"));C->SetCanEverAffectNavigation(false);
    // Do not modify MI_cmat_0004: 126 other imported parts share it.
    if(In(S(D,"id"),{"cpart_00470","cpart_00471","cpart_00472","cpart_00473","cpart_00474","cpart_00475"})
        &&S(D,"sourcePath").StartsWith(TEXT("CasePrototypes/supplies_S1_secured/"))
        &&C->GetNumMaterials()==1&&C->GetMaterial(0)&&C->GetMaterial(0)->GetName()==TEXT("MI_cmat_0004"))
    {
        auto* Base=C->GetMaterial(0);
        if(!SecuredStrapMaterial){
            SecuredStrapMaterial=UMaterialInstanceDynamic::Create(Base,this,TEXT("MI_cmat_0004_S1SecuredStrap"));
            SecuredStrapMaterial->SetVectorParameterValue(TEXT("Tint"),FLinearColor(.60f,.42f,.14f,1));
            SecuredStrapMaterial->SetScalarParameterValue(TEXT("Broad"),.12f);
        }
        if(SecuredStrapMaterial->Parent==Base)C->SetMaterial(0,SecuredStrapMaterial);
    }
    if(S(D,"kind")==TEXT("collision")){Contact(C);C->SetHiddenInGame(true);C->SetVisibility(false);C->SetCastShadow(false);}else C->SetCollisionEnabled(ECollisionEnabled::NoCollision);C->RegisterComponent();
}
void AWayfarerCargoPresentation::Active(USceneComponent* Part,bool Enabled)
{
    if(!Part)return;TArray<USceneComponent*> PartChildren;Part->GetChildrenComponents(true,PartChildren);PartChildren.Add(Part);for(auto C:PartChildren){bool Collision=C->ComponentHasTag(TEXT("CargoCollision"));C->SetVisibility(Enabled&&!Collision,false);if(auto P=Cast<UPrimitiveComponent>(C))P->SetCollisionEnabled(Enabled&&Collision?ECollisionEnabled::QueryAndPhysics:ECollisionEnabled::NoCollision);}
}
void AWayfarerCargoPresentation::Erase(USceneComponent* Part){if(!Part)return;TArray<USceneComponent*> PartChildren;Part->GetChildrenComponents(true,PartChildren);for(int J=PartChildren.Num()-1;J>=0;J--)PartChildren[J]->DestroyComponent();Part->DestroyComponent();}
FString AWayfarerCargoPresentation::Key(const FWayfarerBay& Bay,bool Secured) const{FString R=FString::FromInt(Bay.Index)+(Secured?TEXT("S"):TEXT("L"))+(Bay.Upper?TEXT("U"):TEXT("D"))+FString::FromInt(Model.SlotCapacity(Bay.Index));for(auto C:Bay.Cases)R+=TEXT("|")+C.Kind+TEXT(":")+C.Role+TEXT(":")+C.Good+TEXT(":")+C.ContentGood+TEXT(":")+C.ContentName+FString::FromInt(C.Units);return R;}
USceneComponent* AWayfarerCargoPresentation::Visual(const FWayfarerBay& Bay,bool Secured)
{
    auto Root=Node(RootComponent);float High=.18f;
    for(auto V:A(Data,"models")){auto D=V->AsObject();if(In(S(D,"id"),{"cpart_00002","cpart_00003","cpart_00004","cpart_00005"}))AddMesh(D,Root,FTransform(Vector(A(D,"origin"))));}
    for(auto Case:Bay.Cases){auto Parent=Node(Root);Parent->SetRelativeLocation(Unity(Case.Position));auto Prefix=TEXT("CasePrototypes/")+Case.Kind+TEXT("_")+(Case.Units==4?TEXT("L4"):TEXT("S1"))+((Secured||Case.Role==TEXT("trade"))?TEXT("_secured/"):TEXT("_loose/"));for(auto V:A(Data,"models")){auto D=V->AsObject();if(S(D,"sourcePath").StartsWith(Prefix))AddMesh(D,Parent,FTransform(Vector(A(D,"origin"))));}WFCargoLabelPresentation::Add(Case,Parent);High=FMath::Max(High,Case.Position.Y+Case.Size.Y);}
    auto Box=NewObject<UBoxComponent>(this);AddInstanceComponent(Box);Box->SetMobility(EComponentMobility::Movable);Box->SetupAttachment(Root);Box->SetBoxExtent(FVector(55,60,(High+.02f)*50));Box->SetRelativeLocation(FVector(0,0,(High+.02f)*50));Contact(Box);Box->RegisterComponent();
    // The bay's units are already on the wall plates (bay0..bay4 in WayfarerCabinPresentation); a free-floating
    // two-sided text above the load read mirrored from aft.
    return Root;
}
bool AWayfarerCargoPresentation::ConfigureVessel(const WFVessel::FDefinition& Definition,int Capacity,const TArray<FWayfarerCargoTrack>& Routes,const Map& Value)
{
    if(!Ready||Ship||!Model.ConfigureVessel(Definition,Capacity,Routes,Value))return false;
    for(auto C:Bays)Erase(C);Bays.Empty();BayKeys.Empty();Erase(Carrier);Carrier=nullptr;CarrierKey.Empty();
    State=Clone(Value);Apply();return true;
}
void AWayfarerCargoPresentation::Sync(const Map& D){if(!Ready||!Model.Sync(D))return;State=Clone(D);Apply();}
void AWayfarerCargoPresentation::Enqueue(const Map& Before,const Map& After){if(!Ready||!Model.Enqueue(Before,After))return;State=Clone(After);Apply();}
void AWayfarerCargoPresentation::Advance(float Delta,bool BoardingReady,const FVector3f* Crew){if(!Ready||!RigError.IsEmpty())return;Model.Tick(Delta,BoardingReady,Crew);Apply();}
void AWayfarerCargoPresentation::ClearWarehouse(){Model.ClearWarehouse();Apply();}
USceneComponent* AWayfarerCargoPresentation::ResolveRover(const FString& Source) const{auto P=RoverNodes.Find(Source);return P?P->Get():nullptr;}
void AWayfarerCargoPresentation::PoseRover()
{
    FVector At=Unity(Model.RoverPosition);FQuat Tilt=FQuat::Identity;
    if(Interior&&Model.RoverVisible&&!FollowSurface(At,Tilt)){RigError=TEXT("C03 rover has no complete wheel support");return;}
    if(Ship && Model.RoverVisible && WheelCentres.Num()==4){
        // Each axle samples the separate dock bridge, then the level deck.
        double Rise[4], Mean=0., YH=0., YY=0.;
        for(int32 I=0;I<4;++I){
            Rise[I]=K01LiftDeck::CargoOffsetCm(At+WheelCentres[I],Model.LiftHeight*100.);
            Mean+=Rise[I]*.25;
        }
        double YMean=0.;for(const FVector& P:WheelCentres)YMean+=P.Y*.25;
        for(int32 I=0;I<4;++I){double Y=WheelCentres[I].Y-YMean;YH+=Y*(Rise[I]-Mean);YY+=Y*Y;}
        double Grade=YY>0. ? YH/YY : 0.;
        Tilt=FQuat::FindBetweenNormals(FVector::UpVector,FVector(0.,-Grade,1.).GetSafeNormal());
        At.Z+=Mean-Grade*YMean;
    }
    Rover->SetRelativeTransform(FTransform(Tilt,At));if(!Model.HasRoverPose)return;auto R=M(M(Data,"motion"),"rover");
    const double Roll=Interior?SurfaceWheelTravel:Model.Travel,Heading=Interior?SurfaceHeading:Model.WheelHeading;
    if(Roll>0)for(auto V:A(R,"wheels")){auto Wheel=ResolveRover(V->AsString());if(Wheel&&Wheel->GetAttachParent()){Wheel->GetAttachParent()->SetRelativeRotation(FQuat(FVector::UpVector,Heading));Wheel->SetRelativeRotation(FQuat(FVector::RightVector,-Roll));}}
    float Reach=FMath::Clamp((Model.Retract-.25f)/.75f,0.f,1.f);auto Offset=Model.ToolTarget-Model.RoverPosition;
    if(Interior || Ship){auto Target=Unity(Model.ToolTarget);
        if(Ship)Target.Z+=K01LiftDeck::CargoOffsetCm(Target,Model.LiftHeight*100.);
        const auto Local=Tilt.UnrotateVector(Target-At);Offset=FVector3f(Local.Y,Local.Z,Local.X)/100.f;}
    Offset.X*=Reach;Offset.Y=FMath::Lerp(.02f,Offset.Y,FMath::Clamp(Model.Retract/.25f,0.f,1.f));
    if(auto Tool=ResolveRover(S(R,"tool"))){Tool->SetRelativeLocation(Unity(Offset));if(Interior || Ship)Tool->SetRelativeRotation(Tilt.Inverse());}
    for(auto V:A(R,"guides")){auto D=V->AsObject();if(auto C=ResolveRover(S(D,"id"))){float H=FMath::Max(.06f,Offset.Y+.055f);C->SetRelativeLocation(Unity(FVector3f(N(D,"side")*.665f,.04f+H*.5f,-N(D,"z"))));auto Scale=C->GetRelativeScale3D();Scale.Z=H/.1f;C->SetRelativeScale3D(Scale);}}
    for(auto V:A(R,"reaches")){auto D=V->AsObject();if(auto C=ResolveRover(S(D,"id"))){float Length=.12f+FMath::Abs(Offset.X)/3;auto Scale=C->GetRelativeScale3D();Scale.Y=Length/.12f;C->SetRelativeScale3D(Scale);C->SetRelativeLocation(Unity(FVector3f(N(D,"side")*.665f+Offset.X*(N(D,"stage")+.5f)/3,Offset.Y+.095f,-N(D,"z"))));}}
    for(auto V:A(R,"tines")){auto D=V->AsObject();if(auto C=ResolveRover(S(D,"id")))C->SetRelativeLocation(Unity(FVector3f(N(D,"side")*(.665f-.13f*N(D,"stage")*(Model.Loaded?Reach:Model.Retract)),.095f,-N(D,"z"))));}
}
void AWayfarerCargoPresentation::Apply()
{
    if(!Ready||Model.Visible.Num()!=Model.Homes.Num())return;bool Secured=B(State,"secured");
    if(Interior&&!Interior->SetCargoPose(Model.EntryOpening,Model.Platform,Model.DeckFlaps,Model.GroundFlap)){RigError=TEXT("C03 cargo mechanism sequence violates interlocks");return;}
    if(Bays.Num()!=Model.Visible.Num()){for(auto C:Bays)Erase(C);Bays.Empty();Bays.SetNum(Model.Visible.Num());BayKeys.Empty();BayKeys.SetNum(Model.Visible.Num());}
    for(int J=0;J<Model.Visible.Num();J++){auto K=Key(Model.Visible[J],Secured);if(K!=BayKeys[J]){Erase(Bays[J]);Bays[J]=Model.Visible[J].Units>0?Visual(Model.Visible[J],Secured):nullptr;BayKeys[J]=K;}if(Bays[J])Bays[J]->SetRelativeLocation(Unity(Model.Homes[J]));Active(Bays[J],Model.BayVisible[J]);}
    if(Model.HasCarrier()){auto K=Key(Model.Carrier,true);if(!Carrier||K!=CarrierKey){Erase(Carrier);Carrier=Visual(Model.Carrier,true);CarrierKey=K;}auto CargoAt=Unity(Model.CarrierPosition); if(Ship)CargoAt.Z+=K01LiftDeck::CargoOffsetCm(CargoAt,Model.LiftHeight*100.); Carrier->SetRelativeLocation(CargoAt);Active(Carrier,Model.CarrierVisible);}else{Erase(Carrier);Carrier=nullptr;CarrierKey.Empty();}
    if(Received.Num()>Model.Received.Num()){for(auto C:Received)Erase(C);Received.Empty();}
    while(Received.Num()<Model.Received.Num()){const auto& Item=Model.Received[Received.Num()];auto C=Visual(Item.Bay,true);C->SetRelativeLocation(Unity(Item.Position));Received.Add(C);}
    PoseRover();Active(Rover,Model.RoverVisible);
    if(Ship&&!Model.UsesCustomRig()){Ship->SetDoor(1,Model.BoardingOpen);Ship->SetLift(Model.LiftHeight,Model.GateHeight);Ship->SetEntryGate(Model.EntryOpening);}
}
FTransform AWayfarerCargoPresentation::RoverPoseInShip() const{return Rover?Rover->GetRelativeTransform():FTransform::Identity;}
bool AWayfarerCargoPresentation::FollowSurface(FVector& At,FQuat& Rotation)
{
    if(WheelCentres.Num()!=4)return false;
    const FTransform ShipPose=GetActorTransform();double H[4]={};UPrimitiveComponent* Support=nullptr;
    FCollisionQueryParams Query(SCENE_QUERY_STAT(Cargo455Wheel),false,this);
    for(int Iter=0;Iter<4;++Iter){
        for(int J=0;J<4;++J){const auto Off=Rotation.RotateVector(WheelCentres[J]);const auto P=At+Off;FHitResult Hit;
            if(!GetWorld()->SweepSingleByChannel(Hit,ShipPose.TransformPosition(FVector(P.X,P.Y,At.Z+80)),ShipPose.TransformPosition(FVector(P.X,P.Y,At.Z-90)),ShipPose.GetRotation(),ECC_Pawn,FCollisionShape::MakeSphere(8.5),Query))return false;
            H[J]=ShipPose.InverseTransformPosition(Hit.Location).Z;
            if(J==0)Support=Hit.GetComponent();else if(Support!=Hit.GetComponent())Support=nullptr;
        }
        // Symmetric four-wheel chassis; use the imported centres rather than array order.
        double XH=0,YH=0,XX=0,YY=0;
        for(int J=0;J<4;++J){XH+=WheelCentres[J].X*H[J];YH+=WheelCentres[J].Y*H[J];XX+=FMath::Square(WheelCentres[J].X);YY+=FMath::Square(WheelCentres[J].Y);}
        Rotation=FQuat::FindBetweenNormals(FVector::UpVector,FVector(-XH/XX,-YH/YY,1).GetSafeNormal());
        At.Z=-1e9;for(int J=0;J<4;++J)At.Z=FMath::Max(At.Z,H[J]-Rotation.RotateVector(WheelCentres[J]).Z);
    }
    WheelGapCm=0;for(int J=0;J<4;++J)WheelGapCm=FMath::Max(WheelGapCm,At.Z+Rotation.RotateVector(WheelCentres[J]).Z-H[J]);
    const FVector SupportAt=Support?ShipPose.InverseTransformPosition(Support->GetComponentLocation()):FVector::ZeroVector;
    if(SurfaceReady){FVector Move=At-LastSurfaceAt;if(Support&&LastWheelSupport.Get()==Support)Move-=SupportAt-LastSupportAt;
        const double Distance=Move.Size2D();if(Distance>.001&&Distance<300){SurfaceWheelTravel+=Distance/8.5;SurfaceHeading=FMath::Atan2(Move.Y,Move.X);}}
    SurfaceReady=true;LastWheelSupport=Support;LastSupportAt=SupportAt;LastSurfaceAt=At;return true;
}
int32 AWayfarerCargoPresentation::CollisionCount() const{TArray<UPrimitiveComponent*> Parts;GetComponents(Parts);int N=0;for(auto C:Parts)if(C->ComponentHasTag(TEXT("CargoCollision"))&&C->GetCollisionEnabled()!=ECollisionEnabled::NoCollision)N++;return N;}

FWayfarerCargo AWayfarerCargoPresentation::KestrelModel(const Map& Value) const
{
    FWayfarerCargo Result;const auto Slots=A(M(Data,"motion"),"cargoSlots");
    for(int J=0;J<5;++J){const auto P=Vector(A(M(Slots[J]->AsObject(),"home"),"position"));Result.Homes[J]=FVector3f(P.X,P.Y,-P.Z);}
    Result.Sync(Value);return Result;
}
void AWayfarerCargoPresentation::AdoptVessel(FWayfarerCargo&& Replacement,const Map& Value,AWayfarerMechanisms* Legacy,WFVesselInterior::FScene* Scene)
{
    for(auto C:Bays)Erase(C);Bays.Empty();BayKeys.Empty();for(auto C:Received)Erase(C);Received.Empty();
    Erase(Carrier);Carrier=nullptr;CarrierKey.Empty();Interior=Scene;Ship=Legacy;
    Model=MoveTemp(Replacement);State=Clone(Value);SurfaceReady=false;LastWheelSupport.Reset();SurfaceWheelTravel=0;RigError.Empty();Apply();
}
