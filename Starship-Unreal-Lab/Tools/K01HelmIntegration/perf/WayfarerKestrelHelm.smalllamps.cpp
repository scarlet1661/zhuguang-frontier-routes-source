#include "WayfarerCabinPresentation.h"
#include "Components/StaticMeshComponent.h"
#include "Components/WidgetComponent.h"
#include "Components/BoxComponent.h"
#include "Components/RectLightComponent.h"
#include "Components/PointLightComponent.h"
#include "Engine/StaticMesh.h"
#include "EngineUtils.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "HAL/FileManager.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"

using namespace WFData;
namespace {
FVector Coordinates(const List& Values)
{
    return FVector(Values[0]->AsNumber(),Values[1]->AsNumber(),Values[2]->AsNumber());
}
struct FHelmScreen {
    UWidgetComponent* Widget;
    FVector Centre,Normal,Up;
    double Width,Height;
};
}

bool AWayfarerCabinPresentation::InstallKestrelHelm(const TMap<FString,AActor*>& Actors)
{
    const FString Path=FPaths::ProjectContentDir()/TEXT("Vessels/K01/flightdeck.json");
    if(!IFileManager::Get().FileExists(*Path))return true;
    FString JsonText;
    if(!FFileHelper::LoadFileToString(JsonText,*Path))return false;
    const Map Plan=Parse(JsonText);
    const auto Modules=A(Plan,"modules");
    AActor* Frame=Actors.FindRef(TEXT("part_01693"));
    if(S(Plan,"schema")!=TEXT("k01-flightdeck/1") || !Frame || Modules.IsEmpty())return false;
    const auto Origin=A(Plan,"anchorOrigin");
    if(Origin.Num()!=3)return false;

    // Stage every dependency before changing what the player sees.
    TArray<UStaticMesh*> Meshes;
    for(const auto& Row:Modules){
        UStaticMesh* Mesh=LoadObject<UStaticMesh>(nullptr,*S(Row->AsObject(),"asset"));
        if(!Mesh){UE_LOG(LogTemp,Error,TEXT("K01 flightdeck missing module %s"),*S(Row->AsObject(),"asset"));return false;}
        Meshes.Add(Mesh);
    }
    TArray<UPrimitiveComponent*> Retired;
    for(const auto& Id:A(Plan,"retire")){
        AActor* Actor=Actors.FindRef(Id->AsString());
        auto* Primitive=Actor?Cast<UPrimitiveComponent>(Actor->GetRootComponent()):nullptr;
        if(!Primitive){UE_LOG(LogTemp,Error,TEXT("K01 flightdeck missing original %s"),*Id->AsString());return false;}
        Retired.Add(Primitive);
    }
    TArray<FHelmScreen> Screens;
    for(const auto& Row:A(Plan,"displays")){
        auto D=Row->AsObject();
        const FString Key=S(D,"key");
        auto* Surface=Texts.Find(Key);
        if(!Surface && Key==TEXT("instrument3")){
            FTextSurface Navigation;
            if(!IsRunningCommandlet()){
                auto* Nav=NewObject<UWidgetComponent>(this,TEXT("KestrelNavigationRepeater"));
                AddInstanceComponent(Nav);
                Nav->SetupAttachment(RootComponent);
                Nav->SetMobility(EComponentMobility::Movable);
                Nav->SetWidgetSpace(EWidgetSpace::World);
                Nav->SetManuallyRedraw(true);
                Nav->SetBlendMode(EWidgetBlendMode::Masked);
                Nav->SetDrawSize(FVector2D(1024,512));
                Nav->SetCollisionEnabled(ECollisionEnabled::NoCollision);
                Nav->SetGenerateOverlapEvents(false);
                Nav->SetCastShadow(false);
                Nav->SetCanEverAffectNavigation(false);
                Nav->RegisterComponent();
                Navigation.Widget=Nav;
            }
            Surface=&Texts.Add(Key,MoveTemp(Navigation));
        }
        const auto Centre=A(D,"centre"),Normal=A(D,"normal"),Up=A(D,"up");
        if(!Surface || Centre.Num()!=3 || Normal.Num()!=3 || Up.Num()!=3 || N(D,"width")<=0 || N(D,"height")<=0)return false;
        if(auto* Widget=Surface->Widget.Get())Screens.Add({Widget,Coordinates(Centre),Coordinates(Normal).GetSafeNormal(),Coordinates(Up).GetSafeNormal(),N(D,"width"),N(D,"height")});
    }
    auto* Rack=NewObject<USceneComponent>(this,TEXT("KestrelFlightdeck"));
    AddInstanceComponent(Rack);
    Rack->SetMobility(EComponentMobility::Movable);
    Rack->SetupAttachment(Frame->GetRootComponent());
    Rack->SetRelativeLocation(-Coordinates(Origin));
    Rack->RegisterComponent();
    const TMap<FString,FString> LCDKeys={{TEXT("flight"),TEXT("instrument0")},{TEXT("systems"),TEXT("instrument1")},{TEXT("berth"),TEXT("instrument2")},{TEXT("nav"),TEXT("instrument3")}};
    for(int32 I=0;I<Meshes.Num();++I){
        auto* Mesh=Meshes[I];
        auto* C=NewObject<UStaticMeshComponent>(this,Mesh->GetFName());
        AddInstanceComponent(C);
        C->SetMobility(EComponentMobility::Movable);
        C->SetupAttachment(Rack);
        C->SetStaticMesh(Mesh);
        C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
        C->SetGenerateOverlapEvents(false);
        C->SetCanEverAffectNavigation(false);
        C->RegisterComponent();
        if(const auto* Key=LCDKeys.Find(S(Modules[I]->AsObject(),"role"))){
            auto* Material=C->CreateDynamicMaterialInstance(0);
            if(Material)HelmLCDs.FindOrAdd(*Key).Face=Material;
        }
    }
    for(auto* C:Retired)C->SetVisibility(false,false);
    for(auto& Item:Items)if(Retired.Contains(Item.Part.Get()))Item.Hidden=true;
    for(const auto& Row:A(Plan,"solidEquipment")){
        const auto D=Row->AsObject();
        const auto Pos=A(D,"center"),Extent=A(D,"extent");
        if(Pos.Num()!=3||Extent.Num()!=3)continue;
        auto* Contact=NewObject<UBoxComponent>(this);
        AddInstanceComponent(Contact);
        Contact->SetMobility(EComponentMobility::Movable);
        Contact->SetupAttachment(Rack);
        Contact->SetRelativeLocation(Coordinates(Pos));
        Contact->SetRelativeRotation(FRotator(0,N(D,"yaw"),0));
        Contact->SetBoxExtent(Coordinates(Extent));
        Contact->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
        Contact->SetCollisionResponseToAllChannels(ECR_Ignore);
        Contact->SetCollisionResponseToChannel(ECC_Pawn,ECR_Block);
        Contact->CanCharacterStepUpOn=ECB_No;
        Contact->ComponentTags.Add(FName(*S(D,"name")));
        Contact->SetGenerateOverlapEvents(false);
        Contact->SetCanEverAffectNavigation(false);
        Contact->SetHiddenInGame(true);
        Contact->RegisterComponent();
    }
    for(const auto& Screen:Screens){
        auto* Widget=Screen.Widget;
        Widget->AttachToComponent(Rack,FAttachmentTransformRules::KeepRelativeTransform);
        Widget->SetRelativeLocation(Screen.Centre);
        Widget->SetRelativeRotation(FRotationMatrix::MakeFromXZ(Screen.Normal,Screen.Up).ToQuat());
        // ApplyInstruments uses a 1024 x 512 canvas. Physical size belongs to the new glass.
        Widget->SetRelativeScale3D(FVector(1.,Screen.Width/1024.,Screen.Height/512.));
        // Slate drives the emissive layer inside the modelled glass stack.
        // Offscreen ticking also keeps a side station live while the pilot faces forward.
        Widget->SetTickWhenOffscreen(true);
        Widget->SetRenderInMainPass(false);
        Widget->SetRenderInDepthPass(false);
        Widget->SetVisibility(true);
        Widget->RequestRedraw();
    }
    for(const auto& Row:A(Plan,"lamps")){
        const auto D=Row->AsObject();
        const auto P=A(D,"centre"),Nrm=A(D,"direction"),Col=A(D,"rgb");
        if(P.Num()!=3||Nrm.Num()!=3||Col.Num()!=3)continue;
        auto* Lamp=NewObject<URectLightComponent>(this);
        AddInstanceComponent(Lamp);
        Lamp->SetMobility(EComponentMobility::Movable);
        Lamp->SetupAttachment(Rack);
        Lamp->SetRelativeLocation(Coordinates(P));
        Lamp->SetRelativeRotation(Coordinates(Nrm).Rotation());
        const FVector RGB=Coordinates(Col);
        Lamp->SetLightColor(FLinearColor(RGB.X,RGB.Y,RGB.Z));
        Lamp->SetIntensityUnits(ELightUnits::Candelas);
        Lamp->SetIntensity(N(D,"cd"));
        Lamp->SetSourceWidth(N(D,"width"));
        Lamp->SetSourceHeight(N(D,"height"));
        Lamp->SetAttenuationRadius(N(D,"radius"));
		Lamp->SetCastShadows(N(D,"cd")>=1.0); // perf candidate: fill lamps under 1 cd light but do not shadow
        Lamp->SpecularScale=0.f;
        Lamp->RegisterComponent();
    }
    for(const auto& Row:A(Plan,"cockpitFixtures")){
        const auto D=Row->AsObject();
        auto* Actor=Actors.FindRef(S(D,"id"));
        auto* Light=Actor?Actor->FindComponentByClass<UPointLightComponent>():nullptr;
        if(!Light)continue;
        Light->SetIntensity(Light->Intensity*N(D,"gain"));
        Light->SetSpecularScale(N(D,"specular"));
        Light->SetSoftSourceRadius(N(D,"radius"));
    }
    HelmModuleCount=Meshes.Num();
    UE_LOG(LogTemp,Display,TEXT("K-01 native cockpit mounted: %d modules, %d original surfaces retired, %d instruments"),Meshes.Num(),Retired.Num(),Screens.Num());
    return true;
}

void AWayfarerCabinPresentation::EndPlay(const EEndPlayReason::Type EndPlayReason)
{
    SetHavenFootwellLighting(false);
    Super::EndPlay(EndPlayReason);
}

void AWayfarerCabinPresentation::SetHavenFootwellLighting(bool Docked)
{
    if(!HelmModuleCount || FootwellWindowActive==Docked)return;
    FootwellWindowActive=Docked;
    if(Docked && !FootwellWindow){
        auto* Glass=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/K01HelmNative/Materials/M_K01_FootwellWindowTransmission.M_K01_FootwellWindowTransmission"));
        if(!Glass)return;
        FootwellWindow=UMaterialInstanceDynamic::Create(Glass,this);
        // The original K-01 and its fixed Haven berth share these ship-space axes.
        // Only the light that reaches the recessed pedal box passes this filter.
        FootwellWindow->SetVectorParameterValue(TEXT("FFootCenter"),FLinearColor(810,0,62,1));
        for(TActorIterator<AActor> It(GetWorld());It;++It){
            const bool Bay=It->ActorHasTag(TEXT("light_wpart_00454")) || It->ActorHasTag(TEXT("light_wpart_00461"))
                || It->ActorHasTag(TEXT("light_wpart_00488")) || It->ActorHasTag(TEXT("light_wpart_00495"));
            if(Bay)if(auto* Light=It->FindComponentByClass<UPointLightComponent>())FootwellHighBays.Add(Light);
        }
    }
    if(!FootwellWindow)return;
    for(const auto& Item:FootwellHighBays)if(auto* Light=Item.Get()){
        if(Docked && !Light->LightFunctionMaterial)Light->SetLightFunctionMaterial(FootwellWindow);
        else if(!Docked && Light->LightFunctionMaterial==FootwellWindow)Light->SetLightFunctionMaterial(nullptr);
    }
}
