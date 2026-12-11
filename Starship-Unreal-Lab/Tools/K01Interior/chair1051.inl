// Only used by the isolated living deck. Do not move or disable the standing capsule.
#include "WayfarerCharacter.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "Camera/CameraComponent.h"
#include "ProceduralMeshComponent.h"
#include "Misc/Base64.h"

bool AWayfarerCabinPresentation::BindMessSeat(UStaticMeshComponent* Original,const FString& Encoded)
{
    constexpr int32 Count=9127,Stride=21,IndexCount=16626*3;
    TArray<uint8> Bytes;
    if(!Original || !Original->GetMaterial(0) || !FBase64::Decode(Encoded,Bytes)
       || Bytes.Num()!=Count*Stride*4+IndexCount*4)return false;
    TArray<int32> Faces;
    Faces.SetNumUninitialized(IndexCount);
    FMemory::Memcpy(Faces.GetData(),Bytes.GetData()+Count*Stride*4,IndexCount*4);
    for(int32 Id:Faces)if(Id<0||Id>=Count)return false;
    TArray<FVector2D> UV;
    TArray<FColor> Colors;
    for(int32 J=0;J<Count;++J){
        float Row[Stride];
        FMemory::Memcpy(Row,Bytes.GetData()+J*Stride*4,sizeof(Row));
        for(float Value:Row)if(!FMath::IsFinite(Value))return false;
        FMessCushionVertex V;
        V.Rest={Row[0],Row[1],Row[2]};
        V.Offset={Row[3],Row[4],Row[5]};
        if(!V.Rest.Equals(FVector(228,173.4,51),26.)||V.Offset.Size()>2.7)return false;
        V.Normal={Row[6],Row[7],Row[8]};V.LoadNormal={Row[9],Row[10],Row[11]};
        UV.Emplace(Row[12],Row[13]);
        V.Tangent={Row[14],Row[15],Row[16]};V.LoadTangent={Row[17],Row[18],Row[19]};
        V.bFlip=Row[20]>.5f;
        MessCover.Add(V);
        MessPositions.Add(V.Rest);
        MessNormals.Add(V.Normal);
        MessTangents.Emplace(V.Tangent,V.bFlip);
    }
    auto* Cover=NewObject<UProceduralMeshComponent>(this);
    AddInstanceComponent(Cover);
    Cover->SetupAttachment(Original->GetAttachParent());
    Cover->SetRelativeTransform(Original->GetRelativeTransform());
    Cover->SetMobility(EComponentMobility::Movable);
    Cover->SetCollisionEnabled(ECollisionEnabled::NoCollision);
    Cover->SetGenerateOverlapEvents(false);
    Cover->SetCanEverAffectNavigation(false);
    Cover->SetMaterial(0,Original->GetMaterial(0));
    Cover->CreateMeshSection(0,MessPositions,Faces,MessNormals,UV,Colors,MessTangents,false);
    Cover->SetVisibility(false);
    Cover->RegisterComponent();
    MessRest=Original;MessDeform=Cover;
    return true;
}

bool AWayfarerCabinPresentation::MessSeatAt(const FVector& Eye,const FVector& Forward,const AActor* Avatar) const
{
    if(!MessDeform.IsValid() || !MessRest.IsValid() || MessGuest.IsValid() || MessWeight>0.f)return false;
    const FTransform Chair=MessRest->GetComponentTransform();
    const FVector P=Chair.InverseTransformPosition(Eye);
    const FVector Ray=Chair.InverseTransformVectorNoScale(Forward);
    if(P.Y>143.||P.Y<53.||P.Z<125.||P.Z>183.||FMath::Abs(P.X-228.)>73.||Ray.Z>-.4)return false;
    const double D=(54.55-P.Z)/Ray.Z;
    const FVector Q=P+Ray*D-FVector(228,173.4,54.55);
    if(D>170.||FMath::Abs(Q.X)>23.||FMath::Abs(Q.Y)>19.||Q.Size2D()>28.)return false;
    FCollisionQueryParams Ignore(SCENE_QUERY_STAT(MessSeat),false,Avatar);
    FHitResult Hit;
    if(GetWorld()->LineTraceSingleByChannel(Hit,Eye,Eye+Forward*(D-5.),ECC_Visibility,Ignore)
        && (Chair.InverseTransformPosition(Hit.Location).Z>64.||Hit.Distance<D-18.))return false;
    return !GetWorld()->SweepSingleByChannel(Hit,Eye,Chair.TransformPosition(FVector(228,171,126)),
        FQuat::Identity,ECC_Camera,FCollisionShape::MakeSphere(9),Ignore);
}

void AWayfarerCabinPresentation::ToggleMessSeat(AWayfarerCharacter* Pilot)
{
    if(MessGuest.IsValid()){
        if(MessGuest.Get()==Pilot&&!MessLeaving){
            MessLeaveFacing=Pilot->GetControlRotation();
            MessLeaveFrom=MessTravel;
            MessLeaving=true;
        }
        return;
    }
    if(!Pilot||!Pilot->Controller||Pilot->Seated||Pilot->External||!MessDeform.IsValid()
       ||!Pilot->GetCharacterMovement()->IsMovingOnGround())return;
    MessGuest=Pilot;
    MessLeaving=false;
    MessEye=MessStart=Pilot->Camera->GetComponentLocation();
    MessFacing=Pilot->GetControlRotation();
    Pilot->StopJumping();
    Pilot->GetCharacterMovement()->StopMovementImmediately();
    Pilot->GetCharacterMovement()->DisableMovement();
    Pilot->Camera->SetUsingAbsoluteLocation(true);
    Pilot->Camera->SetWorldLocation(MessStart);
}

void AWayfarerCabinPresentation::AdvanceMessSeat(float Dt)
{
    if(!MessRest.IsValid()||!MessDeform.IsValid()||Dt<=0.f||(!MessGuest.IsValid()&&MessWeight==0.f))return;
    const int32 Steps=FMath::Max(1,FMath::CeilToInt(Dt*120.f));
    const float H=Dt/Steps;
    auto* Guest=MessGuest.Get();
    const bool Sitting=Guest&&!MessLeaving;
    const float Prev=MessTravel;
    auto Curve=[](float T){T=FMath::Clamp(T,0.f,1.f);return T*T*(3.f-2.f*T);};
    for(int32 J=0;J<Steps;++J){
        MessTravel=FMath::Clamp(MessTravel+H*(Sitting?1.25f:-1.52f),0.f,1.f);
        const float Target=Curve((MessTravel-.58f)/.42f);
        // Foam recovers more slowly than it yields under load. No overshoot past the pan.
        const float K=Target>MessWeight?20.f:8.5f;
        MessWeight+=(Target-MessWeight)*(1.f-FMath::Exp(-K*H));
        if(Target==0.f&&MessWeight<.0003f)MessWeight=0.f;
        if(Target==1.f&&MessWeight>.9997f)MessWeight=1.f;
    }
    if(Guest&&Guest->Controller){
        const auto Basis=MessRest->GetComponentTransform();
        const FVector SeatedEye=Basis.TransformPosition(FVector(228.,171.,129.-MessWeight*2.5377));
        const float T=Curve(MessTravel);
        MessEye=FMath::Lerp(MessStart,SeatedEye,T)+FVector(0,0,5.5f*4.f*T*(1.f-T));
        Guest->Camera->SetWorldLocation(MessEye);
        if(Prev!=MessTravel){
            const FRotator End=Basis.TransformVectorNoScale(FVector(-.187,1,-.48)).Rotation();
            const auto AtTable=MessLeaving?MessLeaveFacing:End;
            const float Fraction=MessLeaving?Curve(MessTravel/FMath::Max(MessLeaveFrom,.0001f)):T;
            Guest->Controller->SetControlRotation(FQuat::Slerp(MessFacing.Quaternion(),AtTable.Quaternion(),Fraction).Rotator());
        }
    }
    if(Guest&&MessTravel<=0.f&&MessLeaving){
        Guest->Camera->SetUsingAbsoluteLocation(false);
        Guest->Camera->SetRelativeLocation(FVector(0,0,76));
        Guest->GetCharacterMovement()->SetMovementMode(MOVE_Walking);
        MessGuest.Reset();
        MessLeaving=false;
    }
    if(MessLast==MessWeight)return;
    MessLast=MessWeight;
    if(MessWeight>0.f){
        for(int32 J=0;J<MessCover.Num();++J){
            const auto& V=MessCover[J];
            MessPositions[J]=V.Rest+V.Offset*MessWeight;
            MessNormals[J]=FMath::Lerp(V.Normal,V.LoadNormal,MessWeight).GetSafeNormal();
            MessTangents[J]=FProcMeshTangent(FMath::Lerp(V.Tangent,V.LoadTangent,MessWeight).GetSafeNormal(),V.bFlip);
        }
        MessDeform->UpdateMeshSection(0,MessPositions,MessNormals,TArray<FVector2D>(),TArray<FColor>(),MessTangents);
    }
    MessRest->SetVisibility(MessWeight==0.f);
    MessDeform->SetVisibility(MessWeight>0.f);
}
