// Compiled into the isolated Shipping observer only.
#include "Components/BoxComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/CapsuleComponent.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "Dom/JsonObject.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"

class FTL26Inspection
{
    using J=TSharedPtr<FJsonObject>;
    using JA=TArray<TSharedPtr<FJsonValue>>;
    J Plan,Report=MakeShared<FJsonObject>(),Walk;
    TMap<FString,UStaticMeshComponent*> Parts;
    TArray<UBoxComponent*> Boxes;
    AActor* Ship=nullptr;
    USceneComponent* Root=nullptr;
    FVector Origin;
    FString Out;
    JA Passage,Walks,Track,Images;
    int32 Frame=0,Route=0,Waypoint=0,RouteTicks=0,Stuck=0,Shot=0,Warm=0;
    double LastDistance=0,MaxError=0;
    bool Started=false,Waiting=false,PhotosOnly=false;
    static FVector Vec(const JA& A){return FVector(A[0]->AsNumber(),A[1]->AsNumber(),A[2]->AsNumber());}
    static JA JsonVec(FVector V){return {MakeShared<FJsonValueNumber>(V.X),MakeShared<FJsonValueNumber>(V.Y),MakeShared<FJsonValueNumber>(V.Z)};}
    static void Append(JA& A,J O){A.Add(MakeShared<FJsonValueObject>(O));}
    void Save() const{
        FString Text;
        const auto Writer=TJsonWriterFactory<>::Create(&Text);
        FJsonSerializer::Serialize(Report.ToSharedRef(),Writer);
        FFileHelper::SaveStringToFile(Text,*(Out/TEXT("tl26-run.json")),FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);
    }
    template<class T> T* Child(){
        T* C=NewObject<T>(Ship);
        Ship->AddInstanceComponent(C);
        C->SetMobility(EComponentMobility::Movable);C->SetupAttachment(Root);
        return C;
    }
    void Box(const FString& Name,FVector Lo,FVector Hi){
        auto* C=Child<UBoxComponent>();
        C->ComponentTags.Add(FName(*Name));
        C->SetRelativeLocation((Lo+Hi)*.5);C->InitBoxExtent((Hi-Lo)*.5);
        C->SetCollisionObjectType(ECC_WorldStatic);
        C->SetCollisionEnabled(ECollisionEnabled::QueryAndPhysics);
        C->SetCollisionResponseToAllChannels(ECR_Block);
        C->SetCanEverAffectNavigation(false);C->SetGenerateOverlapEvents(false);
        C->SetWalkableSlopeOverride(FWalkableSlopeOverride());
        C->RegisterComponent();Boxes.Add(C);
    }
    void Light(FVector Pos,float Cd,float Reach){
        auto* C=Child<UPointLightComponent>();C->SetRelativeLocation(Pos);
        C->SetIntensityUnits(ELightUnits::Candelas);
        C->SetIntensity(Cd*Plan->GetNumberField(TEXT("inspectionLightScale")));C->SetAttenuationRadius(Reach);
        C->SetLightColor(FLinearColor(.94f,.97f,1.f));C->SetSourceRadius(8);C->SetCastShadows(true);
        C->RegisterComponent();
    }
    FString HitName(FVector A,FVector B){
        FHitResult Hit;FCollisionQueryParams Params;
        const bool Block=Ship->GetWorld()->SweepSingleByChannel(Hit,Origin+A,Origin+B,FQuat::Identity,ECC_Visibility,FCollisionShape::MakeSphere(1),Params);
        if(!Block)return TEXT("");
        auto* C=Hit.GetComponent();return C&&!C->ComponentTags.IsEmpty()?C->ComponentTags[0].ToString():GetNameSafe(C);
    }
    void SetState(const J& Transforms,bool Reset){
        if(Reset)for(auto& Item:Parts)Item.Value->SetRelativeTransform(FTransform::Identity);
        for(const auto& Item:Parts){
            const JA* Values=nullptr;
            if(!Transforms->TryGetArrayField(Item.Key,Values))continue;
            const auto& A=*Values;
            auto Axis=[&](int I){return FVector(A[I]->AsNumber(),A[I+4]->AsNumber(),A[I+8]->AsNumber());};
            const FVector X=Axis(0),Y=Axis(1),Z=Axis(2),P=Axis(3);
            FMatrix M=FMatrix::Identity;M.SetAxis(0,X);M.SetAxis(1,Y);M.SetAxis(2,Z);
            auto* C=Item.Value;
            C->SetRelativeTransform(FTransform(FQuat(M).GetNormalized(),P));
            const FTransform& T=C->GetComponentTransform();
            MaxError=FMath::Max(MaxError,FVector::Distance(T.GetLocation()-Origin,P));
            for(int I=0;I<3;I++)MaxError=FMath::Max(MaxError,FVector::Distance(T.GetUnitAxis(static_cast<EAxis::Type>(I+1)),Axis(I)));
        }
    }
    FVector Foot(AWayfarerCharacter& P)const{
        return P.GetActorLocation()-Origin-FVector(0,0,P.GetCapsuleComponent()->GetScaledCapsuleHalfHeight());
    }
public:
    bool Initialize(AWayfarerCharacter& P,const FString& Directory){
        Out=Directory;FString Source;
        if(!FFileHelper::LoadFileToString(Source,*(Out/TEXT("tl26-plan.json")))||!FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Source),Plan)||!Plan)return false;
        PhotosOnly=FParse::Param(FCommandLine::Get(),TEXT("WayfarerTL26PhotosOnly"));
        Origin=P.GetActorLocation()+FVector(0,0,25000);
        Ship=P.GetWorld()->SpawnActor<AActor>();
        Root=NewObject<USceneComponent>(Ship);Ship->SetRootComponent(Root);
        Root->SetMobility(EComponentMobility::Movable);Root->RegisterComponent();Ship->SetActorLocation(Origin);
        JA Meshes;
        for(const auto& E:Plan->GetArrayField(TEXT("parts"))){
            const J Row=E->AsObject();const FString Id=Row->GetStringField(TEXT("id"));
            const FString Path=Row->GetStringField(TEXT("asset"))+TEXT(".")+Id;
            auto* Mesh=LoadObject<UStaticMesh>(nullptr,*Path);
            if(!Mesh||!Mesh->GetRenderData()||Mesh->GetRenderData()->LODResources.IsEmpty())return false;
            const int32 Tris=Mesh->GetRenderData()->LODResources[0].GetNumTriangles();
            const FString Material=GetNameSafe(Mesh->GetMaterial(0));
            if(Tris!=Row->GetIntegerField(TEXT("triangles"))||Material!=(Id==TEXT("SM_TL26_Glass")?TEXT("M_Glass_TwoSided"):TEXT("MI_TL26_Surface")))return false;
            auto* C=Child<UStaticMeshComponent>();C->SetStaticMesh(Mesh);
            C->SetCollisionEnabled(ECollisionEnabled::NoCollision);C->SetCanEverAffectNavigation(false);C->RegisterComponent();
            if(C->GetAttachParent()!=Root||!C->GetRelativeTransform().Equals(FTransform::Identity))return false;
            Parts.Add(Id,C);
            J R=MakeShared<FJsonObject>();R->SetStringField(TEXT("id"),Id);R->SetNumberField(TEXT("triangles"),Tris);R->SetStringField(TEXT("material"),Material);Append(Meshes,R);
        }
        Report->SetArrayField(TEXT("meshes"),Meshes);
        for(const auto& E:Plan->GetArrayField(TEXT("boxes"))){
            const J B=E->AsObject();Box(B->GetStringField(TEXT("name")),Vec(B->GetArrayField(TEXT("min"))),Vec(B->GetArrayField(TEXT("max"))));
        }
        Report->SetNumberField(TEXT("submittedBoxCount"),Boxes.Num());
        for(const auto& E:Plan->GetArrayField(TEXT("openings"))){
            const J Q=E->AsObject();const auto& Trace=Q->GetArrayField(TEXT("trace"));
            const FVector A=Vec(Trace[0]->AsArray()),B=Vec(Trace[1]->AsArray());
            J R=MakeShared<FJsonObject>();const FString Id=Q->GetStringField(TEXT("name"));R->SetStringField(TEXT("wall"),Id);
            FString Before=HitName(A,B);R->SetStringField(TEXT("submittedHit"),Before);
            const FVector Lo=Vec(Q->GetArrayField(TEXT("oldMin")));
            for(int I=0;I<Boxes.Num();I++){
                auto* C=Boxes[I];
                if(C->ComponentHasTag(FName(*Id))&&(C->GetRelativeLocation()-C->GetUnscaledBoxExtent()).Equals(Lo,.01)){
                    C->DestroyComponent();Boxes.RemoveAt(I);break;
                }
            }
            for(const auto& V:Q->GetArrayField(TEXT("pieces"))){
                J H=V->AsObject();Box(H->GetStringField(TEXT("name")),Vec(H->GetArrayField(TEXT("min"))),Vec(H->GetArrayField(TEXT("max"))));
            }
            R->SetStringField(TEXT("isolatedHit"),HitName(A,B));Append(Passage,R);
        }
        Report->SetArrayField(TEXT("samplePassages"),Passage);
        Report->SetNumberField(TEXT("shipCollisionBoxes"),Boxes.Num());
        const double Ground=Plan->GetNumberField(TEXT("ground"));
        Box(TEXT("inspection_ground"),FVector(-4500,-4500,Ground-30),FVector(4500,4500,Ground));
        if(auto* Cube=LoadObject<UStaticMesh>(nullptr,TEXT("/Engine/BasicShapes/Cube.Cube"))){
            auto* C=Child<UStaticMeshComponent>();C->SetStaticMesh(Cube);C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
            C->SetRelativeLocation(FVector(0,0,Ground-16));C->SetRelativeScale3D(FVector(90,90,.3));C->RegisterComponent();
        }
        // Ship has no lighting layout. Each enclosed room has the same neutral inspection rig at both resolutions.
        Report->SetNumberField(TEXT("inspectionLightScale"),Plan->GetNumberField(TEXT("inspectionLightScale")));
        Light({980,-259,210},160,600);Light({570,300,212},165,540);Light({225,303,212},165,540);
        Light({713,130,290},280,700);Light({987,315,405},300,900);
        auto* Move=P.GetCharacterMovement();
        Report->SetStringField(TEXT("pawn"),P.GetClass()->GetPathName());
        Report->SetStringField(TEXT("movement"),Move->GetClass()->GetPathName());
        Report->SetNumberField(TEXT("radius"),P.GetCapsuleComponent()->GetScaledCapsuleRadius());
        Report->SetNumberField(TEXT("halfHeight"),P.GetCapsuleComponent()->GetScaledCapsuleHalfHeight());
        Report->SetNumberField(TEXT("stepHeight"),Move->MaxStepHeight);Report->SetNumberField(TEXT("walkableSlope"),Move->GetWalkableFloorAngle());
        Report->SetBoolField(TEXT("photosOnly"),PhotosOnly);
        Report->SetArrayField(TEXT("origin"),JsonVec(Origin));Save();
        return true;
    }
    bool Tick(AWayfarerCharacter& P){
        const auto& Cycle=Plan->GetArrayField(TEXT("cycle"));
        if(!PhotosOnly&&Frame<Cycle.Num()){
            const J Sample=Cycle[Frame++]->AsObject();SetState(Sample->GetObjectField(TEXT("transforms")),false);
            if(Frame==Cycle.Num()){
                Report->SetNumberField(TEXT("mechanismFrames"),Frame);Report->SetNumberField(TEXT("drivenMechanisms"),Plan->GetArrayField(TEXT("mechanisms")).Num());
                Report->SetNumberField(TEXT("matrixReadbackMaxError"),MaxError);Save();
            }
            return false;
        }
        const auto& Routes=Plan->GetArrayField(TEXT("routes"));
        if(!PhotosOnly&&Route<Routes.Num()){
            const auto R=Routes[Route]->AsObject();const auto& Points=R->GetArrayField(TEXT("points"));
            auto* M=P.GetCharacterMovement();
            if(!Started){
                SetState(R->GetObjectField(TEXT("transforms")),true);FVector Start=Vec(Points[0]->AsArray());
                M->StopMovementImmediately();P.SetBase(static_cast<UPrimitiveComponent*>(nullptr));
                P.GetCapsuleComponent()->SetCollisionEnabled(ECollisionEnabled::QueryAndPhysics);
                P.SetActorLocation(Origin+Start+FVector(0,0,P.GetCapsuleComponent()->GetScaledCapsuleHalfHeight()+2.15),false,nullptr,ETeleportType::TeleportPhysics);
                M->SetMovementMode(MOVE_Walking);M->SetComponentTickEnabled(true);
                Walk=MakeShared<FJsonObject>();Walk->SetStringField(TEXT("route"),R->GetStringField(TEXT("name")));
                Walk->SetArrayField(TEXT("closed"),R->GetArrayField(TEXT("closed")));Walk->SetArrayField(TEXT("initialFoot"),JsonVec(Foot(P)));
                Track.Reset();Waypoint=1;RouteTicks=Stuck=0;LastDistance=1e10;Started=true;return false;
            }
            const FVector Here=Foot(P),Goal=Vec(Points[Waypoint]->AsArray());
            const FVector Delta(Goal.X-Here.X,Goal.Y-Here.Y,0);
            const double D=Delta.Size();++RouteTicks;
            if(RouteTicks%8==1)Track.Add(MakeShared<FJsonValueArray>(JsonVec(Here)));
            if(D<2.8&&FMath::Abs(Here.Z-Goal.Z)<9&&M->IsMovingOnGround()){
                Waypoint++;LastDistance=1e10;Stuck=0;
                if(Waypoint<Points.Num())return false;
            }else{
                if(D<LastDistance-.12){Stuck=0;LastDistance=D;}else{++Stuck;}
                if(Stuck<100&&RouteTicks<3500&&Here.Z>-40){
                    M->AddInputVector(Delta.GetSafeNormal()*FMath::Clamp(D/36.,.10,1.),true);
                    return false;
                }
            }
            M->StopMovementImmediately();Walk->SetBoolField(TEXT("walked"),Waypoint==Points.Num());
            Walk->SetNumberField(TEXT("reachedWaypoints"),Waypoint);Walk->SetNumberField(TEXT("waypoints"),Points.Num());
            Walk->SetNumberField(TEXT("ticks"),RouteTicks);Walk->SetArrayField(TEXT("endFoot"),JsonVec(Here));
            Walk->SetBoolField(TEXT("grounded"),M->IsMovingOnGround());Walk->SetArrayField(TEXT("footTrack"),Track);
            if(Waypoint!=Points.Num()){
                FHitResult H;FCollisionQueryParams Q;Q.AddIgnoredActor(&P);
                bool Block=P.GetWorld()->SweepSingleByChannel(H,P.GetActorLocation(),P.GetActorLocation()+Delta.GetSafeNormal()*35,FQuat::Identity,ECC_Pawn,P.GetCapsuleComponent()->GetCollisionShape(.2f),Q);
                Walk->SetStringField(TEXT("forwardBlocker"),Block&&H.GetComponent()&&!H.GetComponent()->ComponentTags.IsEmpty()?H.GetComponent()->ComponentTags[0].ToString():TEXT(""));
            }
            Append(Walks,Walk);Report->SetArrayField(TEXT("routes"),Walks);Save();++Route;Started=false;return false;
        }
        const auto& Shots=Plan->GetArrayField(TEXT("shots"));
        const auto S=Shots[Shot]->AsObject();const FVector Eye=Vec(S->GetArrayField(TEXT("eye"))),Aim=Vec(S->GetArrayField(TEXT("target")));
        if(Warm==0){P.GetCharacterMovement()->DisableMovement();SetState(S->GetObjectField(TEXT("transforms")),true);}
        P.Camera->bUsePawnControlRotation=false;P.Camera->SetWorldLocationAndRotation(Origin+Eye,(Aim-Eye).Rotation());P.Camera->SetFieldOfView(76);
        if(++Warm<65)return false;
        const FString File=S->GetStringField(TEXT("name"))+TEXT(".png");
        if(!Waiting){FScreenshotRequest::RequestScreenshot(Out/File,false,false);Waiting=true;return false;}
        if(IFileManager::Get().FileSize(*(Out/File))<=1024)return false;
        J Img=MakeShared<FJsonObject>();Img->SetStringField(TEXT("file"),File);Img->SetArrayField(TEXT("eye"),JsonVec(Eye));Img->SetArrayField(TEXT("target"),JsonVec(Aim));Append(Images,Img);
        Report->SetArrayField(TEXT("images"),Images);Save();Warm=0;Waiting=false;
        return ++Shot==Shots.Num();
    }
};
