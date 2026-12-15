// K-01. All dimensions are local to the real carrier or hinge. Never
// approximate a moving component by animating an unrelated second mesh.
#ifndef WF_KESTREL_FORMED_SKINS
#define WF_KESTREL_FORMED_SKINS
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "GameFramework/Actor.h"
namespace WFKestrelSkin
{
struct FFinish
{
    const TCHAR* Slot;
    FLinearColor Prime;
    float Rough, Metal, Print;
};
static inline UStaticMesh* Find(const TCHAR* Model)
{
    return LoadObject<UStaticMesh>(nullptr,*FString::Printf(TEXT("/Game/FirstHaulKestrel/%s.%s"),Model,Model));
}
static inline bool Lay(UStaticMeshComponent* Parent, const TCHAR* Model, TArrayView<const FFinish> Recipe)
{
    UStaticMesh* Piece=Find(Model);
    UMaterialInterface* Enamel=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/FirstHaulKestrel/M_Carrier.M_Carrier"));
    if(!Piece || !Parent || !Parent->GetOwner() || !Enamel || Piece->GetStaticMaterials().Num()!=Recipe.Num())return false;
    AActor* Owner=Parent->GetOwner();
    auto* Trim=NewObject<UStaticMeshComponent>(Owner);
    Owner->AddInstanceComponent(Trim);
    Trim->SetMobility(EComponentMobility::Movable);
    Trim->SetupAttachment(Parent);
    Trim->SetStaticMesh(Piece);
    Trim->bUseDefaultCollision=false;
    Trim->SetCollisionEnabled(ECollisionEnabled::NoCollision);
    Trim->SetCanEverAffectNavigation(false);
    Trim->SetGenerateOverlapEvents(false);
    for(int32 J=0;J<Recipe.Num();++J)
    {
        const FFinish& Part=Recipe[J];
        const FName SlotName=Piece->GetStaticMaterials()[J].MaterialSlotName;
        if(!SlotName.IsNone() && SlotName!=FName(Part.Slot))return false;
        auto* Coating=UMaterialInstanceDynamic::Create(Enamel,Trim);
        if(!Coating)return false;
        Coating->SetVectorParameterValue(TEXT("DrawingOrigin"),FLinearColor(0,0,0,1));
        Coating->SetVectorParameterValue(TEXT("Prime"),Part.Prime);
        Coating->SetScalarParameterValue(TEXT("Sheen"),Part.Rough);
        Coating->SetScalarParameterValue(TEXT("FixedMetal"),Part.Metal);
        Coating->SetScalarParameterValue(TEXT("Projection"),Part.Print);
        Trim->SetMaterial(J,Coating);
    }
    Trim->RegisterComponent();
    UE_LOG(LogTemp,Display,TEXT("Kestrel formed skin %s follows %s"),Model,*Parent->GetName());
    return true;
}
}
#endif
