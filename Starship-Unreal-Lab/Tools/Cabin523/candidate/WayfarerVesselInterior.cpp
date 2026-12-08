#include "WayfarerVesselInterior.h"
#include "WayfarerLighting.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Components/SpotLightComponent.h"
#include "EngineUtils.h"
#include "GameFramework/Actor.h"
#include "Components/BoxComponent.h"
#include "Components/StaticMeshComponent.h"
#include "ProceduralMeshComponent.h"
#include "Engine/World.h"
#include "Engine/StaticMesh.h"
using namespace WFData;
namespace
{
FVector Vector(const List& L){return L.Num()==3?FVector(L[0]->AsNumber(),L[1]->AsNumber(),L[2]->AsNumber()):FVector(NAN,NAN,NAN);}
FTransform Matrix(const List& Rows)
{
    FMatrix M0=FMatrix::Identity;
    if(Rows.Num()!=4)return FTransform(FVector(NAN,NAN,NAN));
    for(int I=0;I<4;++I){const auto& R=Rows[I]->AsArray();if(R.Num()!=4)return FTransform(FVector(NAN,NAN,NAN));for(int J=0;J<4;++J)M0.M[J][I]=R[J]->AsNumber();}
    return FTransform(M0);
}
void Collision(UPrimitiveComponent* C)
{
    C->SetCollisionEnabled(ECollisionEnabled::QueryOnly);C->SetCollisionObjectType(ECC_WorldStatic);C->SetCollisionResponseToAllChannels(ECR_Block);C->SetCanEverAffectNavigation(false);
}
}
WFVesselInterior::FScene::~FScene(){Clear();}
void WFVesselInterior::FScene::Clear(){if(Owner.IsValid())Owner->Destroy();Owner.Reset();Parts.Empty();Positions.Empty();Data.Reset();}
USceneComponent* WFVesselInterior::FScene::Part(const FString& Id) const {auto P=Parts.Find(Id);return P?P->Get():nullptr;}
bool WFVesselInterior::FScene::Build(UWorld& W,const Map& D,FString& Error)
{
    if(Owner.IsValid()){Error=TEXT("scene already bound");return false;}
    if(!D||S(D,"schema")!=TEXT("vessel-interior/1")){Error=TEXT("unknown scene schema");return false;}
    auto O=W.SpawnActor<AActor>();if(!O)return false;Owner=O;Data=D;
    auto Root=NewObject<USceneComponent>(O,TEXT("VesselRoot"));O->AddInstanceComponent(Root);O->SetRootComponent(Root);Root->RegisterComponent();
    auto Fail=[&](FString E){Error=E;Clear();return false;};
    for(auto Value:A(D,"meshes")){
        auto Row=Value->AsObject();const auto Id=S(Row,"id");auto Asset=LoadObject<UStaticMesh>(nullptr,*S(Row,"path"));
        if(!Asset||Parts.Contains(Id))return Fail(TEXT("mesh missing or duplicate: ")+Id);
        auto Pivot=NewObject<USceneComponent>(O,*Id);O->AddInstanceComponent(Pivot);Pivot->SetupAttachment(Root);Pivot->RegisterComponent();Parts.Add(Id,Pivot);
        auto Mesh=NewObject<UStaticMeshComponent>(O);O->AddInstanceComponent(Mesh);Mesh->SetupAttachment(Pivot);Mesh->SetStaticMesh(Asset);Mesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);Mesh->RegisterComponent();
    }
    // All meshes use canonical ship coordinates. Identity-relative pivots preserve those
    // coordinates while the parent chain composes telescope / swing / counter-swivel.
    for(auto& Entry:M(D,"parents")->Values){
        auto Child=Part(FString(Entry.Key.ToView()));const auto ParentName=Entry.Value->AsString();
        auto Parent=ParentName==TEXT("ship")?Root:Part(ParentName);
        if(!Child||!Parent)return Fail(TEXT("missing mechanical parent"));
        Child->AttachToComponent(Parent,FAttachmentTransformRules::KeepRelativeTransform);
    }
    for(auto Value:A(D,"boxes")){
        auto Row=Value->AsObject();const FVector Lo=Vector(A(Row,"min")),Hi=Vector(A(Row,"max"));
        if(Lo.ContainsNaN()||Hi.ContainsNaN()||Lo.X>=Hi.X||Lo.Y>=Hi.Y||Lo.Z>=Hi.Z)return Fail(TEXT("invalid box"));
        auto Box=NewObject<UBoxComponent>(O,*S(Row,"name"));O->AddInstanceComponent(Box);Box->SetupAttachment(Root);Box->SetRelativeLocation((Hi+Lo)/2);Box->SetBoxExtent((Hi-Lo)/2);Collision(Box);Box->RegisterComponent();
    }
    for(auto Value:A(D,"convex")){
        auto Row=Value->AsObject();const auto Part=S(Row,"part");USceneComponent* Parent=Root;
        if(!Part.IsEmpty()){auto Found=Parts.Find(Part);if(!Found||!Found->IsValid())return Fail(TEXT("convex parent missing"));Parent=Found->Get();}
        TArray<FVector> Points;for(auto V0:A(Row,"vertices")){const auto P=Vector(V0->AsArray());if(P.ContainsNaN())return Fail(TEXT("nonfinite convex"));Points.Add(P);}
        if(Points.Num()<4)return Fail(TEXT("empty convex"));
        auto Body=NewObject<UProceduralMeshComponent>(O,*S(Row,"id"));O->AddInstanceComponent(Body);Body->SetupAttachment(Parent);Body->bUseComplexAsSimpleCollision=false;Body->bUseAsyncCooking=false;Collision(Body);Body->RegisterComponent();Body->AddCollisionConvexMesh(Points);Body->SetVisibility(false);
    }
    // The actual inner skin supplies roof and sloping-wall contacts missing from 2D box checks.
    const auto L=M(D,"liner");TArray<FVector> Verts;TArray<int32> Indices;
    for(auto V0:A(L,"vertices")){auto P=Vector(V0->AsArray());if(P.ContainsNaN())return Fail(TEXT("invalid liner"));Verts.Add(P);}
    for(auto V0:A(L,"triangles")){const int32 I=int32(V0->AsNumber());if(I<0||I>=Verts.Num())return Fail(TEXT("invalid liner index"));Indices.Add(I);}
    if(Indices.IsEmpty()||Indices.Num()%3)return Fail(TEXT("invalid liner triangles"));
    auto Skin=NewObject<UProceduralMeshComponent>(O,TEXT("InnerSkinContact"));O->AddInstanceComponent(Skin);Skin->SetupAttachment(Root);Skin->bUseComplexAsSimpleCollision=true;Skin->bUseAsyncCooking=false;Collision(Skin);Skin->RegisterComponent();
    Skin->CreateMeshSection(0,Verts,Indices,TArray<FVector>(),TArray<FVector2D>(),TArray<FColor>(),TArray<FProcMeshTangent>(),true);Skin->SetVisibility(false);
    const auto Outer=M(D,"outerSkin");Verts.Empty();Indices.Empty();
    for(auto P:A(Outer,"vertices"))Verts.Add(Vector(P->AsArray()));
    for(auto I:A(Outer,"triangles"))Indices.Add(int32(I->AsNumber()));
    auto Belly=NewObject<UProceduralMeshComponent>(O,TEXT("OuterSkinContact"));O->AddInstanceComponent(Belly);Belly->SetupAttachment(Root);Belly->bUseComplexAsSimpleCollision=true;Belly->bUseAsyncCooking=false;Collision(Belly);Belly->RegisterComponent();
    Belly->CreateMeshSection(0,Verts,Indices,TArray<FVector>(),TArray<FVector2D>(),TArray<FColor>(),TArray<FProcMeshTangent>(),true);Belly->SetVisibility(false);
    for(auto Row:A(D,"jointMechanisms"))if(!SetMechanism(S(Row->AsObject(),"id"),0))return Fail(TEXT("initial joint pose failed"));
    // Candidate vessel lights share K01's calibrated photometry, not its world
    // transform or mutable emergency colour. Owned by this scene for changeover.
    const auto Profile=WFLighting::ReadProfile();TSet<FString> LightIds;
    for(auto V0:A(D,"lights")){
        const auto Row=V0->AsObject();const auto Id=S(Row,"id"),Type=S(Row,"type");
        const auto Position=Vector(A(Row,"position")),Direction=Vector(A(Row,"direction")),RGB=Vector(A(Row,"color"));
        const double Intensity=N(Row,"sourceIntensity"),Range=N(Row,"rangeCm"),Cone=N(Row,"coneDegrees");
        if(Id.IsEmpty()||LightIds.Contains(Id)||!In(Type,{"point","spot"})||Position.ContainsNaN()||Direction.ContainsNaN()||RGB.ContainsNaN()
            ||!FMath::IsNearlyEqual(Direction.SizeSquared(),1.,.001)||!FMath::IsFinite(Intensity)||Intensity<0||!FMath::IsFinite(Range)||Range<=0
            ||!FMath::IsFinite(Cone)||Cone<=0||Cone>=180)return Fail(FString::Printf(TEXT("invalid vessel light: %s type=%s duplicate=%d direction=%s norm2=%.9f intensity=%.6f range=%.3f cone=%.3f"),*Id,*Type,LightIds.Contains(Id),*Direction.ToString(),Direction.SizeSquared(),Intensity,Range,Cone));
        // Optional per-fixture dimensions preserve the calibrated profile when absent.
        const double SourceRadius=N(Row,"sourceRadiusCm",Profile.Worklight?Profile.SourceRadius:0.);
        const double SoftRadius=N(Row,"softSourceRadiusCm",Profile.Worklight?Profile.SourceRadius*2.:0.);
        const double InnerCone=N(Row,"innerConeDegrees",Profile.Worklight?50.:0.);
        const double OuterCone=N(Row,"outerConeDegrees",Profile.Worklight?FMath::Max(Cone/2.,78.):Cone/2.);
        if((Has(Row,"sourceRadiusCm")&&(!FMath::IsFinite(SourceRadius)||SourceRadius<0||SourceRadius>12))
            ||(Has(Row,"softSourceRadiusCm")&&(!FMath::IsFinite(SoftRadius)||SoftRadius<0||SoftRadius>24))
            ||(Type==TEXT("spot")&&(Has(Row,"innerConeDegrees")||Has(Row,"outerConeDegrees"))
                &&(!FMath::IsFinite(InnerCone)||!FMath::IsFinite(OuterCone)||InnerCone<0||InnerCone>78||OuterCone<InnerCone||OuterCone>89)))
            return Fail(TEXT("invalid vessel light shape: ")+Id);
        AActor* Preset=nullptr;const FName PresetTag(*S(Row,"preset"));
        for(TActorIterator<AActor> It(&W);It;++It)if(It->ActorHasTag(PresetTag)){Preset=*It;break;}
        if(!Preset||WFLighting::CabinRole(Preset)==WFLighting::ERole::Unmanaged)return Fail(TEXT("vessel light preset missing: ")+Id);
        LightIds.Add(Id);
        UPointLightComponent* Light=Type==TEXT("spot")?NewObject<USpotLightComponent>(O,*Id):NewObject<UPointLightComponent>(O,*Id);
        O->AddInstanceComponent(Light);Light->SetupAttachment(Root);Light->SetMobility(EComponentMobility::Movable);
        Light->SetRelativeLocation(Position);Light->SetRelativeRotation(Direction.Rotation());
        Light->SetUseInverseSquaredFalloff(true);Light->SetIntensityUnits(ELightUnits::Candelas);
        Light->SetIntensity(Intensity*WFLighting::LampScale(Preset,Profile));Light->SetAttenuationRadius(Range);
        Light->SetLightFColor(FColor(FMath::RoundToInt(RGB.X*255),FMath::RoundToInt(RGB.Y*255),FMath::RoundToInt(RGB.Z*255)));
        Light->SetSourceRadius(SourceRadius);Light->SetSoftSourceRadius(SoftRadius);
        if(Profile.Worklight){
            Light->SetSpecularScale(Profile.SpecularScale);Light->SetIndirectLightingIntensity(Profile.IndirectScale);}
        if(auto Spot=Cast<USpotLightComponent>(Light)){
            Spot->SetInnerConeAngle(InnerCone);Spot->SetOuterConeAngle(OuterCone);
        }
        Light->ComponentTags.Add(TEXT("C03CabinLight"));Light->RegisterComponent();
        const auto Fixture=M(Row,"fixture");
        if(Has(Row,"fixture")){
            auto Asset=LoadObject<UStaticMesh>(nullptr,*S(Fixture,"mesh"));
            auto Housing=LoadObject<UMaterialInterface>(nullptr,*S(Fixture,"housing"));
            auto Lens=LoadObject<UMaterialInterface>(nullptr,*S(Fixture,"lens"));
            const auto Transform=Matrix(A(Fixture,"matrix"));
            if(!Asset||!Housing||!Lens||Transform.ContainsNaN()||Asset->GetStaticMaterials().Num()!=2)
                return Fail(TEXT("invalid light fixture: ")+Id);
            auto Mesh=NewObject<UStaticMeshComponent>(O,*(Id+TEXT("_fixture")));
            O->AddInstanceComponent(Mesh);Mesh->SetupAttachment(Root);Mesh->SetMobility(EComponentMobility::Movable);
            Mesh->SetStaticMesh(Asset);Mesh->SetRelativeTransform(Transform);Mesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
            Mesh->SetCanEverAffectNavigation(false);Mesh->SetCastShadow(false);
            Mesh->bAffectDynamicIndirectLighting=false;Mesh->bAffectDistanceFieldLighting=false;
            auto Dynamic=UMaterialInstanceDynamic::Create(Lens,Mesh);
            if(!Dynamic)return Fail(TEXT("fixture material failed: ")+Id);
            Dynamic->SetVectorParameterValue(TEXT("Tint"),Light->GetLightColor());
            Mesh->SetMaterial(0,Housing);Mesh->SetMaterial(1,Dynamic);
            Mesh->ComponentTags.Add(TEXT("C03Fixture"));Mesh->ComponentTags.Add(FName(*Id));Mesh->RegisterComponent();
        }

    }

    Error.Empty();return true;
}
bool WFVesselInterior::FScene::SetMechanism(const FString& Id,double Position)
{
    if(!Owner.IsValid()||!FMath::IsFinite(Position)||Position<0||Position>1)return false;
    // A flap must be folded before its platform moves. Deck / ground are distinct endpoints.
    if(Id==TEXT("cargo_lift")&&Position!=Positions.FindRef(Id)){
        if(Positions.FindRef(TEXT("lift_ramp_fore"))>0||Positions.FindRef(TEXT("lift_ramp_aft"))>0||Positions.FindRef(TEXT("lift_ramp_ground"))>0)return false;
    }
    if(Id.StartsWith(TEXT("lift_ramp_"))&&Position>0){
        const double Expected=Id==TEXT("lift_ramp_ground")?1:0;
        if(FMath::Abs(Positions.FindRef(TEXT("cargo_lift"))-Expected)>.0001)return false;
    }
    for(auto R0:A(Data,"jointMechanisms")){
        const auto R=R0->AsObject();if(S(R,"id")!=Id)continue;
        for(auto P0:A(R,"parts")){
            const auto P=P0->AsObject();auto C=Part(S(P,"id"));const auto K=A(P,"keys");
            int32 I=1;while(I<K.Num()-1&&Position>N(K[I]->AsObject(),"t"))++I;
            const auto A0=K[I-1]->AsObject(),B0=K[I]->AsObject();
            const double T=(Position-N(A0,"t"))/(N(B0,"t")-N(A0,"t"));
            const auto Lo=Matrix(A(A0,"matrix")),Hi=Matrix(A(B0,"matrix"));const FVector Pivot=Vector(A(P,"pivot"));
            const auto Q=FQuat::Slerp(Lo.GetRotation(),Hi.GetRotation(),T).GetNormalized();
            const auto L=Lo.GetTranslation()-(Pivot-Lo.GetRotation().RotateVector(Pivot));
            const auto H=Hi.GetTranslation()-(Pivot-Hi.GetRotation().RotateVector(Pivot));
            C->SetRelativeTransform(FTransform(Q,Pivot-Q.RotateVector(Pivot)+FMath::Lerp(L,H,T)),false,nullptr,ETeleportType::TeleportPhysics);
        }
        Positions.Add(Id,Position);return true;
    }
    Map Mechanism;
    for(auto Row:A(Data,"mechanisms"))if(S(Row->AsObject(),"id")==Id){Mechanism=Row->AsObject();break;}
    if(!Mechanism)return false;
    const FVector Pivot=Vector(A(Mechanism,"pivotUECm"));if(Pivot.ContainsNaN())return false;
    TArray<TPair<USceneComponent*,FTransform>> Pending;
    for(auto& Item:M(Mechanism,"partTransforms")->Values){
        auto Found=Parts.Find(FString(Item.Key.ToView()));if(!Found||!Found->IsValid())return false;auto T=Item.Value->AsObject();
        auto Lo=Matrix(A(T,"t0")),Hi=Matrix(A(T,"t1"));double Alpha=Position;
        if(Has(T,"tMid")){
            const double Mid=N(T,"midAt");if(Mid<=0||Mid>=1)return false;
            if(Position<=Mid){Hi=Matrix(A(T,"tMid"));Alpha=Position/Mid;}else{Lo=Matrix(A(T,"tMid"));Alpha=(Position-Mid)/(1-Mid);}
        }
        if(Lo.ContainsNaN()||Hi.ContainsNaN())return false;
        const auto Q=FQuat::Slerp(Lo.GetRotation(),Hi.GetRotation(),Alpha).GetNormalized();
        const FVector A0=Lo.GetTranslation()-(Pivot-Lo.GetRotation().RotateVector(Pivot));
        const FVector A1=Hi.GetTranslation()-(Pivot-Hi.GetRotation().RotateVector(Pivot));
        FTransform Pose(Q,Pivot-Q.RotateVector(Pivot)+FMath::Lerp(A0,A1,Alpha));
        if(Pose.ContainsNaN())return false;Pending.Emplace(Found->Get(),Pose);
    }
    for(auto& Item:Pending)Item.Key->SetRelativeTransform(Item.Value,false,nullptr,ETeleportType::TeleportPhysics);
    if(Id==TEXT("cargo_lift")){
        const double U=FMath::Clamp((Position-.5)*2.,0.,1.);
        const double Height=2.2+115.*U,Span=FMath::Sqrt(190.*190.-Height*Height);
        const double InitialSpan=FMath::Sqrt(190.*190.-2.2*2.2);
        const double Angle=FMath::Asin(Height/190.)-FMath::Asin(2.2/190.);
        for(auto Value:A(Data,"liftSupports")){
            const auto R=Value->AsObject();auto C=Part(S(R,"id"));if(!C)return false;
            FTransform Local=FTransform::Identity;
            if(S(R,"motion")==TEXT("turn")){
                const auto SupportPivot=Vector(A(R,"pivot"));const FQuat Q(FVector::ForwardVector,Angle*N(R,"sign"));
                Local=FTransform(Q,SupportPivot-Q.RotateVector(SupportPivot));
            }else if(S(R,"motion")==TEXT("slide"))Local.SetTranslation(FVector(0,Span-InitialSpan,0));
            C->SetRelativeTransform(Local,false,nullptr,ETeleportType::TeleportPhysics);
        }
    }
    Positions.Add(Id,Position);
    return true;
}
bool WFVesselInterior::FScene::SetCargoPose(double Door,double Lift,double DeckFlaps,double GroundFlap)
{
    for(double P:{Door,Lift,DeckFlaps,GroundFlap})if(!FMath::IsFinite(P)||P<0||P>1)return false;
    if((DeckFlaps>0&&Lift!=0)||(GroundFlap>0&&Lift!=1)||(Lift>0&&Door<1))return false;
    // Close flaps before moving the lift. Opening only occurs at its matching endpoint.
    if(Lift!=Positions.FindRef(TEXT("cargo_lift")))
        if(!SetMechanism(TEXT("lift_ramp_fore"),0)||!SetMechanism(TEXT("lift_ramp_aft"),0)||!SetMechanism(TEXT("lift_ramp_ground"),0))return false;
    return SetMechanism(TEXT("cargo_door_aft"),Door)&&SetMechanism(TEXT("cargo_lift"),Lift)
        &&SetMechanism(TEXT("lift_ramp_fore"),DeckFlaps)&&SetMechanism(TEXT("lift_ramp_aft"),DeckFlaps)&&SetMechanism(TEXT("lift_ramp_ground"),GroundFlap);
}
bool WFVesselInterior::FScene::Marker(const FString& Id,FTransform& Result) const
{
    auto Marks=M(Data,"markers");if(!Marks||!Marks->HasField(Id)||!Owner.IsValid())return false;
    auto Row=Marks->GetObjectField(Id);const auto P=Vector(A(Row,"position")),F=Vector(A(Row,"forward")),U=Vector(A(Row,"up"));
    if(P.ContainsNaN()||F.ContainsNaN()||U.ContainsNaN())return false;
    Result=FTransform(FRotationMatrix::MakeFromXZ(F,U).ToQuat(),P)*Owner->GetActorTransform();return true;
}
