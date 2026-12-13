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
namespace WFBerth {void FitServiceCar(AActor&,USceneComponent*);}
using namespace WFData;
namespace
{
FVector Unity(FVector3f P){return AWayfarerMechanisms::Unity(P.X,P.Y,P.Z);}
FVector Vector(const List& L){return FVector(L[0]->AsNumber(),L[1]->AsNumber(),L[2]->AsNumber());}
FTransform Transform(const List& V){FMatrix M=FMatrix::Identity;const int P[]={2,0,1};for(int R=0;R<3;R++)for(int C=0;C<3;C++)M.M[R][C]=V[P[C]*4+P[R]]->AsNumber();for(int C=0;C<3;C++)M.M[3][C]=V[P[C]*4+3]->AsNumber()*100;return FTransform(M);}
void Contact(UPrimitiveComponent* C){C->SetCollisionObjectType(ECC_WorldDynamic);C->SetCollisionEnabled(ECollisionEnabled::QueryAndPhysics);C->SetCollisionResponseToAllChannels(ECR_Ignore);C->SetCollisionResponseToChannel(ECC_Pawn,ECR_Block);C->SetCollisionResponseToChannel(ECC_Visibility,ECR_Block);C->ComponentTags.Add(TEXT("CargoCollision"));C->SetCanEverAffectNavigation(false);}
// ZG-K01-FIRSTHAUL-CRADLE-01. K01 only: pallet bands, foot plates, interlayer pads and a deck mat.
// Pallet-local centimetres, +X fore, the frame of the case nodes. Every part is an existing 12-triangle
// cargo box mesh with its own imported material, fitted once when a pallet is built. No tick, no new asset.
// source/cradle_check.py reads these constants; keep one "constexpr double Name=Value;" per line.
namespace K01Cradle
{
constexpr double DeckTop=17.25;      // top of the pallet deck cpart_00002
constexpr double CaseBase=18.;       // FWayfarerCargo::ProfileFor seats level 0 at .18 m
constexpr double LayerGap=3.5;       // .535 m level pitch less the .50 m case
constexpr double Inset=1.;           // mat and pads sit this far inside the case shell
// ZG-K01-FIRSTHAUL-CARRIAGE-03. The pallet band now runs on the line of the case straps (16 cm from the
// row centre) and is 1 mm larger all round, so each case strap sits inside it: one band from rail to rail
// where there were two 5.5 cm apart. Same count, same feet, same rails. source/carriage_check.py proves it.
constexpr double BandOffset=16.;     // from the row centre; the case straps cpart_00470.. are at 14.25..17.75
constexpr double BandHalf=1.85;
constexpr double BandTopGap=.1;      // the case top strap starts at .2 and is 1.2 thick
constexpr double BandThick=1.4;
constexpr double BandSpanY=57.35;    // top band half length, out to the side band face
constexpr double BandInnerY=55.95;   // side band faces; the case side straps are 56.05..57.25
constexpr double BandOuterY=57.35;
constexpr double FootHalf=4.;        // foot plate over the band where it enters the deck
constexpr double FootHigh=5.5;
constexpr double FootThick=.8;
// ZG-K01-FIRSTHAUL-CARRIAGE-02. Deck-top rim, cut from the tan carriage pad cpart_00569.
constexpr double DeckHalfX=54.;      // deck plate cpart_00002
constexpr double DeckHalfY=59.;
constexpr double ChockInner=52.2;    // end chock; the case shells end at 51.25, the outer foot plates at 51.75
constexpr double ChockHigh=2.25;
constexpr double RailInnerY=55.95;   // tie-down rail under the band feet; the case sides are at 55.75
constexpr double RailOuterY=58.9;
constexpr double RailHigh=.75;       // up to CaseBase, where the case straps start
constexpr double RailHalfX=52.05;    // on the carriage and in the upper berths
constexpr double RailHalfXBerth=43.9;// lower berths: stops short of the ship strap lane 44.35..51.15
}
// ZG-K01-FIRSTHAUL-CARRIAGE-02. K01 only: the two side pods get an end beam each, so the carriage is one frame
// around the pallet instead of two loose rails. Rover centimetres, +X fore. Fitted boxes from loaded
// carriage parts with their own materials, built once under one node. No collision, no tick, no motion.
// source/carriage_check.py reads these constants; keep one "constexpr double Name=Value;" per line.
namespace K01Carriage
{
const TCHAR* const TrimKey=TEXT("k01/carriage-trim"); // RoverNodes entry; data ids all start with "rover/"
constexpr double BeamHalfY=61.;      // inner faces of the pods cpart_00566/00587
constexpr double BeamInner=56.4;     // web, slate as the pods
constexpr double BeamOuter=58.8;     // the pods end at 59
constexpr double BeamLow=13.5;       // the skirts end at 12.5
constexpr double BeamHigh=24.;
constexpr double CapInner=55.2;      // tan flange towards the pallet; the deck ends at 54
constexpr double CapHigh=25.05;      // underside of the pod pads cpart_00569/00590
constexpr double LampHalfY=6.;       // amber centre marker between the corner markers cpart_00578..
constexpr double LampOuter=59.6;
constexpr double LampLow=17.5;
constexpr double LampHigh=22.5;
// ZG-K01-FIRSTHAUL-CARRIAGE-03. The empty carriage was a hollow rectangle and read as a pallet frame. One
// cross tie per half joins the skirts under the pallet; the aft one carries a pad and two amber studs, so
// the drive end shows which way the carriage faces when it turns. |X| 7..21 is the only free lane: the
// pallet runners take 0..5 and 44..54, the fork 23.25..32.75, a steered wheel reaches in to 35.1.
constexpr double TieNear=7.;
constexpr double TieFar=21.;
constexpr double TieHalfY=59.;       // inner faces of the skirts cpart_00570/00591, which stand 2 cm in from the pods
constexpr double TieLow=8.;          // above the dock bridge crest, see the check
constexpr double TieHigh=11.;
constexpr double WearNear=12.5;      // fore tie: one tan wear strip
constexpr double WearFar=15.5;
constexpr double WearHigh=11.4;
constexpr double DrivePadInset=1.5;  // aft tie: pad as on the pods
constexpr double DrivePadHalfY=47.;
constexpr double DrivePadHigh=11.75; // the pallet deck comes down to 12.75
constexpr double DriveLampNear=11.;
constexpr double DriveLampFar=17.;
constexpr double DriveLampInnerY=51.;
constexpr double DriveLampOuterY=57.;
}
// Stretch one source box so that its imported bounds land exactly on Min..Max. Turned lays its X along Y,
// which keeps a long face long instead of smearing a short one.
FTransform Seat(const Map& D,const FVector& Min,const FVector& Max,bool Turned)
{
    const FVector O=Vector(A(D,"origin")),B0=Vector(A(D,"boundsMin")),B1=Vector(A(D,"boundsMax")),Size=B1-B0,Want=Max-Min;
    const FQuat Turn=Turned?FQuat(FVector::UpVector,FMath::DegreesToRadians(90.)):FQuat::Identity;
    const FVector Scale=Turned?FVector(Want.Y/Size.X,Want.X/Size.Y,Want.Z/Size.Z):Want/Size;
    return FTransform(Turn,(Min+Max)*.5-Turn.RotateVector(Scale*((B0+B1)*.5-O)),Scale);
}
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
USceneComponent* AWayfarerCargoPresentation::Visual(const FWayfarerBay& Bay,bool Secured,bool ShipStrapAtOuterEdge)
{
    auto Root=Node(RootComponent);float High=.18f;TMap<FString,Map> CradlePart;
    for(auto V:A(Data,"models")){auto D=V->AsObject();const auto Id=S(D,"id");if(In(Id,{"cpart_00002","cpart_00003","cpart_00004","cpart_00005"}))AddMesh(D,Root,FTransform(Vector(A(D,"origin"))));
        // Deck plate, case tray, L4 handles and L4 strap set: the sources of the cradle parts below.
        // cpart_00569 is the tan pad on the carriage; the deck rim is cut from it.
        if(In(Id,{"cpart_00002","cpart_00456","cpart_00510","cpart_00512","cpart_00514","cpart_00515","cpart_00516","cpart_00569"}))CradlePart.Add(Id,D);}
    for(auto Case:Bay.Cases){auto Parent=Node(Root);Parent->SetRelativeLocation(Unity(Case.Position));auto Prefix=TEXT("CasePrototypes/")+Case.Kind+TEXT("_")+(Case.Units==4?TEXT("L4"):TEXT("S1"))+((Secured||Case.Role==TEXT("trade"))?TEXT("_secured/"):TEXT("_loose/"));for(auto V:A(Data,"models")){auto D=V->AsObject();if(S(D,"sourcePath").StartsWith(Prefix))AddMesh(D,Parent,FTransform(Vector(A(D,"origin"))));}WFCargoLabelPresentation::Add(Case,Parent,PrintedLabels);High=FMath::Max(High,Case.Position.Y+Case.Size.Y);}
    auto Box=NewObject<UBoxComponent>(this);AddInstanceComponent(Box);Box->SetMobility(EComponentMobility::Movable);Box->SetupAttachment(Root);Box->SetBoxExtent(FVector(55,60,(High+.02f)*50));Box->SetRelativeLocation(FVector(0,0,(High+.02f)*50));Contact(Box);Box->RegisterComponent();
    if(Ship&&!Model.UsesCustomRig()&&CradlePart.Num()==8)
    {
        using namespace K01Cradle;
        // Stretch one source box so that its imported bounds land exactly on Min..Max.
        auto Fit=[&](const TCHAR* Id,const FVector& Min,const FVector& Max){
            const Map& D=CradlePart.FindChecked(Id);const FVector O=Vector(A(D,"origin")),B0=Vector(A(D,"boundsMin")),B1=Vector(A(D,"boundsMax"));
            const FVector Scale=(Max-Min)/(B1-B0);AddMesh(D,Root,FTransform(FQuat::Identity,(Min+Max)*.5-Scale*((B0+B1)*.5-O),Scale));};
        // Row 0 is fore (+X), row 1 aft, as packed by FWayfarerCargo::ProfileFor.
        struct FRow{int Small=0,Low=0,Large=0;bool Tied=true;double X=0,Top=0;};FRow Rows[2];
        FBox2D Foot(ForceInit);
        for(const auto& Case:Bay.Cases){
            const FVector At=Unity(Case.Position);const FVector2D Half(Case.Size.Z*50.,Case.Size.X*50.);const bool Stacked=At.Z>CaseBase+1.;
            auto& Row=Rows[At.X>0?0:1];Row.X=At.X;Row.Top=FMath::Max(Row.Top,At.Z+Case.Size.Y*100.);Row.Tied&=Secured||Case.Role==TEXT("trade");
            if(Case.Units==4)Row.Large++;else{Row.Small++;if(!Stacked)Row.Low++;}
            // Upper case: a recessed pad fills the 3.5 cm between the two shells.
            if(Stacked)Fit(TEXT("cpart_00456"),FVector(At.X-Half.X+Inset,At.Y-Half.Y+Inset,At.Z-LayerGap),FVector(At.X+Half.X-Inset,At.Y+Half.Y-Inset,At.Z));
            else{Foot+=FVector2D(At.X-Half.X,At.Y-Half.Y);Foot+=FVector2D(At.X+Half.X,At.Y+Half.Y);}
        }
        // One mat under the bottom layer closes the .75 cm between deck and shells.
        if(Foot.bIsValid)Fit(TEXT("cpart_00002"),FVector(Foot.Min.X+Inset,Foot.Min.Y+Inset,DeckTop),FVector(Foot.Max.X-Inset,Foot.Max.Y-Inset,CaseBase));
        for(const auto& Row:Rows){
            // Same completeness rule as the C02 berth straps: a band spans both columns, so it needs both.
            const bool Whole=Row.Large==1?Row.Small==0:Row.Large==0&&(Row.Small==4||(Row.Small==2&&Row.Low==2));
            if(!Whole||!Row.Tied)continue;
            for(double Side:{-1.,1.}){
                if(ShipStrapAtOuterEdge&&Side*Row.X>0)continue;
                const double X=Row.X+Side*BandOffset;
                Fit(TEXT("cpart_00514"),FVector(X-BandHalf,-BandSpanY,Row.Top+BandTopGap),FVector(X+BandHalf,BandSpanY,Row.Top+BandTopGap+BandThick));
                Fit(TEXT("cpart_00515"),FVector(X-BandHalf,-BandOuterY,DeckTop+RailHigh),FVector(X+BandHalf,-BandInnerY,Row.Top+BandTopGap+BandThick*.5));
                Fit(TEXT("cpart_00516"),FVector(X-BandHalf,BandInnerY,DeckTop+RailHigh),FVector(X+BandHalf,BandOuterY,Row.Top+BandTopGap+BandThick*.5));
                Fit(TEXT("cpart_00510"),FVector(X-FootHalf,-BandOuterY-FootThick,DeckTop+RailHigh),FVector(X+FootHalf,-BandOuterY,DeckTop+FootHigh));
                Fit(TEXT("cpart_00512"),FVector(X-FootHalf,BandOuterY,DeckTop+RailHigh),FVector(X+FootHalf,BandOuterY+FootThick,DeckTop+FootHigh));
            }
        }
        // CARRIAGE-02: a chock across each deck end and a tie-down rail along each side. The band feet stand on
        // the rails; with the ship strap at the outer edge the rails stop short of its lane.
        const Map& Rim=CradlePart.FindChecked(TEXT("cpart_00569"));const double RailX=ShipStrapAtOuterEdge?RailHalfXBerth:RailHalfX;
        for(double Side:{-1.,1.}){
            AddMesh(Rim,Root,Seat(Rim,FVector(Side>0?ChockInner:-DeckHalfX,-DeckHalfY,DeckTop),FVector(Side>0?DeckHalfX:-ChockInner,DeckHalfY,DeckTop+ChockHigh),true));
            AddMesh(Rim,Root,Seat(Rim,FVector(-RailX,Side>0?RailInnerY:-RailOuterY,DeckTop),FVector(RailX,Side>0?RailOuterY:-RailInnerY,DeckTop+RailHigh),false));
        }
    }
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
    const FQuat Yaw(FVector::UpVector,FMath::DegreesToRadians(double(Model.ReceiveYaw)));
    const FQuat Body=Tilt*Yaw;
    Rover->SetRelativeTransform(FTransform(Body,At));if(!Model.HasRoverPose)return;auto R=M(M(Data,"motion"),"rover");
    const double Roll=Interior?SurfaceWheelTravel:Model.Travel,Heading=Interior?SurfaceHeading:Model.WheelHeading;
    if(Roll>0)for(auto V:A(R,"wheels")){auto Wheel=ResolveRover(V->AsString());if(Wheel&&Wheel->GetAttachParent()){auto* Axle=Wheel->GetAttachParent();
        const FVector Hub=Axle->GetRelativeLocation();
        const double Sign=(!Model.HasCarrier()?-1.:1.)*FMath::Sign(double(Model.ReceiveYaw));
        const double Azimuth=FMath::Abs(Model.ReceiveYaw)>.03f?FMath::Atan2(Sign*Hub.X,-Sign*Hub.Y):Heading;
        Axle->SetRelativeRotation(FQuat(FVector::UpVector,Azimuth));
        Wheel->SetRelativeRotation(FQuat(FVector::RightVector,-Roll-Model.PivotRoll));}}
    float Reach=FMath::Clamp((Model.Retract-.25f)/.75f,0.f,1.f);auto Offset=Model.ToolTarget-Model.RoverPosition;
    if(Interior || Ship){auto Target=Unity(Model.ToolTarget);
        if(Ship)Target.Z+=K01LiftDeck::CargoOffsetCm(Target,Model.LiftHeight*100.);
        const auto Local=Body.UnrotateVector(Target-At);Offset=FVector3f(Local.Y,Local.Z,Local.X)/100.f;}
    Offset.X*=Reach;Offset.Y=FMath::Lerp(.02f,Offset.Y,FMath::Clamp(Model.Retract/.25f,0.f,1.f));
    if(auto Tool=ResolveRover(S(R,"tool"))){Tool->SetRelativeLocation(Unity(Offset));if(Interior || Ship)Tool->SetRelativeRotation(Tilt.Inverse());}
    for(auto V:A(R,"guides")){auto D=V->AsObject();if(auto C=ResolveRover(S(D,"id"))){float H=FMath::Max(.06f,Offset.Y+.055f);C->SetRelativeLocation(Unity(FVector3f(N(D,"side")*.665f,.04f+H*.5f,-N(D,"z"))));auto Scale=C->GetRelativeScale3D();Scale.Z=H/.1f;C->SetRelativeScale3D(Scale);}}
    for(auto V:A(R,"reaches")){auto D=V->AsObject();if(auto C=ResolveRover(S(D,"id"))){float Length=.12f+FMath::Abs(Offset.X)/3;auto Scale=C->GetRelativeScale3D();Scale.Y=Length/.12f;C->SetRelativeScale3D(Scale);C->SetRelativeLocation(Unity(FVector3f(N(D,"side")*.665f+Offset.X*(N(D,"stage")+.5f)/3,Offset.Y+.095f,-N(D,"z"))));}}
    for(auto V:A(R,"tines")){auto D=V->AsObject();if(auto C=ResolveRover(S(D,"id")))C->SetRelativeLocation(Unity(FVector3f(N(D,"side")*(.665f-.13f*N(D,"stage")*(Model.Loaded?Reach:Model.Retract)),.095f+((Ship&&!Model.UsesCustomRig())?(.01f+.002f*N(D,"stage"))*(Model.Loaded?Reach:Model.Retract):0.f),-N(D,"z"))));}
}
void AWayfarerCargoPresentation::Apply()
{
    if(!Ready||Model.Visible.Num()!=Model.Homes.Num())return;bool Secured=B(State,"secured");
    if(Interior&&!Interior->SetCargoPose(Model.EntryOpening,Model.Platform,Model.DeckFlaps,Model.GroundFlap)){RigError=TEXT("C03 cargo mechanism sequence violates interlocks");return;}
    if(Bays.Num()!=Model.Visible.Num()){for(auto C:Bays)Erase(C);Bays.Empty();Bays.SetNum(Model.Visible.Num());BayKeys.Empty();BayKeys.SetNum(Model.Visible.Num());}
    for(int J=0;J<Model.Visible.Num();J++){auto K=Key(Model.Visible[J],Secured);if(K!=BayKeys[J]){Erase(Bays[J]);Bays[J]=Model.Visible[J].Units>0?Visual(Model.Visible[J],Secured,!Model.Visible[J].Upper):nullptr;BayKeys[J]=K;}if(Bays[J])Bays[J]->SetRelativeLocation(Unity(Model.Homes[J]));Active(Bays[J],Model.BayVisible[J]);}
    // Stock on the dispatch shelf exists before the next cart comes
    // around. Transfer ownership of the visual at exactly the grip edge.
    if(Ship||Staging.Num()){
        if(Staging.IsEmpty())Staging.SetNum(2);
        for(int k=0;k<2;++k){
            const auto* Tray=Ship?Model.PackedTray(k):nullptr;
            if(Tray){
                const auto Id=Key(*Tray,true);
                if(!Staging[k]||PreparedKey[k]!=Id){
                    Erase(Staging[k]);PreparedKey[k]=Id;
                    auto* Holder=Visual(*Tray,true);Staging[k]=Holder;
                    Holder->SetRelativeLocationAndRotation(FVector(k?-185.:185.,2750.,-131.5),FRotator(0.,k?90.:-90.,0.));
                }
            }else if(Staging[k]){
                Erase(Staging[k]);Staging[k]=nullptr;PreparedKey[k].Empty();
            }
        }
    }
    if(Model.HasCarrier()){auto K=Key(Model.Carrier,true);if(!Carrier||K!=CarrierKey){Erase(Carrier);Carrier=Visual(Model.Carrier,true);CarrierKey=K;}auto CargoAt=Unity(Model.CarrierPosition); if(Ship)CargoAt.Z+=K01LiftDeck::CargoOffsetCm(CargoAt,Model.LiftHeight*100.); Carrier->SetRelativeLocationAndRotation(CargoAt,FRotator(0.,Model.ReceiveYaw,0.));Active(Carrier,Model.CarrierVisible);}else{Erase(Carrier);Carrier=nullptr;CarrierKey.Empty();}
    if(Received.Num()>Model.Received.Num()){for(auto C:Received)Erase(C);Received.Empty();}
    while(Received.Num()<Model.Received.Num()){const auto& Item=Model.Received[Received.Num()];auto C=Visual(Item.Bay,true);C->SetRelativeLocation(Unity(Item.Position));
        if(Ship&&!Model.UsesCustomRig()&&FMath::IsNearlyEqual(Item.Position.Y,-1.315f,.001f))
            C->SetRelativeRotation(FRotator(0.,Item.Position.Z>0?-90.:90.,0.));
        Received.Add(C);}
    // CARRIAGE-02: the Kestrel end beams. Built the first time this actor serves the Kestrel, never again.
    const bool Kestrel=Ship&&!Model.UsesCustomRig();
    if(Kestrel&&!RoverNodes.Contains(FString(K01Carriage::TrimKey)))
    {
        using namespace K01Carriage;
        auto Chassis=ResolveRover(TEXT("rover/PoweredChassis"));auto Trim=Node(Chassis?Chassis:Rover.Get());RoverNodes.Add(FString(TrimKey),Trim);WFBerth::FitServiceCar(*this,Trim);
        TMap<FString,Map> Part;for(auto V:A(Data,"models")){auto D=V->AsObject();const auto Id=S(D,"id");if(In(Id,{"cpart_00566","cpart_00569","cpart_00578"}))Part.Add(Id,D);}
        if(Part.Num()==3){
            for(double End:{-1.,1.}){
                // Min..Max of a box mirrored to this end.
                auto Lay=[&](const TCHAR* Id,double X0,double X1,double HalfY,double Z0,double Z1,bool Turned){
                    const Map& D=Part.FindChecked(Id);AddMesh(D,Trim,Seat(D,FVector(End>0?X0:-X1,-HalfY,Z0),FVector(End>0?X1:-X0,HalfY,Z1),Turned));};
                Lay(TEXT("cpart_00566"),BeamInner,BeamOuter,BeamHalfY,BeamLow,BeamHigh,true);
                Lay(TEXT("cpart_00569"),CapInner,BeamOuter,BeamHalfY,BeamHigh,CapHigh,true);
                Lay(TEXT("cpart_00578"),BeamOuter,LampOuter,LampHalfY,LampLow,LampHigh,false);
                // CARRIAGE-03: the cross tie of this half, skirt to skirt.
                Lay(TEXT("cpart_00566"),TieNear,TieFar,TieHalfY,TieLow,TieHigh,true);
            }
            // CARRIAGE-03: fore tie (+X) plain with a wear strip, aft tie (-X) is the drive end.
            auto Put=[&](const TCHAR* Id,const FVector& Min,const FVector& Max,bool Turned){const Map& D=Part.FindChecked(Id);AddMesh(D,Trim,Seat(D,Min,Max,Turned));};
            Put(TEXT("cpart_00569"),FVector(WearNear,-DrivePadHalfY,TieHigh),FVector(WearFar,DrivePadHalfY,WearHigh),true);
            Put(TEXT("cpart_00569"),FVector(-TieFar+DrivePadInset,-DrivePadHalfY,TieHigh),FVector(-TieNear-DrivePadInset,DrivePadHalfY,DrivePadHigh),true);
            for(double Side:{-1.,1.})Put(TEXT("cpart_00578"),FVector(-DriveLampFar,Side>0?DriveLampInnerY:-DriveLampOuterY,TieHigh),FVector(-DriveLampNear,Side>0?DriveLampOuterY:-DriveLampInnerY,DrivePadHigh),false);
        }
    }
    PoseRover();Active(Rover,Model.RoverVisible);
    if(!Kestrel)if(auto Other=ResolveRover(FString(K01Carriage::TrimKey)))Active(Other,false);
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
