#include "FirstHaulLamp.h"
#include "Engine/World.h"
#include "Engine/Level.h"
#include "Engine/PointLight.h"
#include "Engine/SpotLight.h"
#include "Components/SpotLightComponent.h"

// No desktop selection, BSP, clipboard or GUnrealEd.  The Python commandlet
// runs with UEditorEngine, not the interactive UUnrealEdEngine.
AActor* UFirstHaulLamp::ReplaceFixture(AActor* Previous, AActor* Source)
{
    if (!IsRunningCommandlet() || !IsValid(Previous) || !IsValid(Source)
        || Previous->GetClass() != APointLight::StaticClass() || Source->GetClass() != ASpotLight::StaticClass()
        || !Previous->ActorHasTag(TEXT("light_part_01315")) || !Source->ActorHasTag(TEXT("light_part_00931")))
        return nullptr;
    UWorld* World = Previous->GetWorld();
    if (!World || World->WorldType != EWorldType::Editor || World != Source->GetWorld()
        || Previous->GetLevel() != Source->GetLevel() || Previous->GetAttachParentActor()
        || World->GetOutermost()->GetName() != TEXT("/Game/Wayfarer/Maps/WayfarerPlay"))
        return nullptr;

    FActorSpawnParameters Params;
    Params.Template = Source;
    Params.OverrideLevel = Previous->GetLevel();
    Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
    ASpotLight* Lamp = World->SpawnActor<ASpotLight>(Source->GetClass(), Previous->GetActorTransform(), Params);
    if (!IsValid(Lamp))
        return nullptr;
    USpotLightComponent* Cone = Lamp->FindComponentByClass<USpotLightComponent>();
    if (!Cone || Cone->GetOwner() != Lamp || Lamp->GetActorGuid() == Source->GetActorGuid()
        || !World->EditorDestroyActor(Previous, true))
    {
        World->EditorDestroyActor(Lamp, false);
        return nullptr;
    }
    Cone->InvalidateLightingCache();
    Lamp->MarkPackageDirty();
    return Lamp;
}
