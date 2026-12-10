#include "WayfarerCabinPresentation.h"
#include "WayfarerMechanisms.h"
#include "Components/StaticMeshComponent.h"
#include "Components/InstancedStaticMeshComponent.h"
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
struct FAirlockLeafBinding {
    USceneComponent* Leaf=nullptr;
    FTransform ClosedRelativeTransform=FTransform::Identity;
};
bool ResolveAirlockLeafBinding(UWorld* World, USceneComponent* AnchorFrame, const FVector& AnchorOriginCm,
                               const FString& MovesWith, FAirlockLeafBinding& Out, FString& OutReason)
{
    double Sign=0.0;
    if(MovesWith==TEXT("n01115"))Sign=-1.0;
    else if(MovesWith==TEXT("n01127"))Sign=1.0;
    else { OutReason=TEXT("unrecognized_target:")+MovesWith; return false; }
    if(!World || !AnchorFrame){ OutReason=TEXT("missing_world_or_anchor"); return false; }
    AWayfarerMechanisms* Ship=nullptr;
    for(TActorIterator<AWayfarerMechanisms> It(World);It;++It){ if(It->Resolve(TEXT("n01114"))){if(Ship){OutReason=TEXT("ambiguous_ship");return false;} Ship=*It;} }
    if(!Ship || !Ship->IsReady()){ OutReason=TEXT("mechanisms_not_ready"); return false; }
    USceneComponent* DoorRoot=Ship->Resolve(TEXT("n01114"));
    USceneComponent* Leaf=Ship->Resolve(MovesWith);
    if(!DoorRoot || !Leaf){ OutReason=TEXT("missing_door_node:")+MovesWith; return false; }
    if(Leaf->GetAttachParent()!=DoorRoot){ OutReason=TEXT("unexpected_door_parent:")+MovesWith; return false; }
    // Verify the linear local-Y airlock leaf slide contract (halfWidth=0.9m -> closed +/-45cm, open +/-140cm)
    // without mutating or resetting the door if it is already partially/fully open at startup.
    const FVector RelLoc=Leaf->GetRelativeLocation();
    const double SignedY=Sign*RelLoc.Y;
    if(FMath::Abs(RelLoc.X)>0.5 || FMath::Abs(RelLoc.Z)>0.5 || !Leaf->GetRelativeRotation().IsNearlyZero(0.5f)
       || SignedY<44.5 || SignedY>140.5){
        OutReason=TEXT("door_contract_or_version_mismatch:")+MovesWith;
        return false;
    }
    const double ClosedLocalY=Sign*45.0;
    const FTransform ClosedLeafWorld=FTransform(FRotator::ZeroRotator,FVector(0.0,ClosedLocalY,0.0))*DoorRoot->GetComponentTransform();
    const FTransform RackWorld=FTransform(FRotator::ZeroRotator,-AnchorOriginCm)*AnchorFrame->GetComponentTransform();
    Out.Leaf=Leaf;
    Out.ClosedRelativeTransform=RackWorld.GetRelativeTransform(ClosedLeafWorld);
    return true;
}
}

bool AWayfarerCabinPresentation::InstallKestrelHelm(const TMap<FString,AActor*>& Actors)
{
    const FString Path=FPaths::ProjectContentDir()/TEXT("Vessels/K01/flightdeck.json");
    if(!IFileManager::Get().FileExists(*Path)){
        if(AActor* FallbackFrame=Actors.FindRef(TEXT("part_01693")))
            InstallKestrelInteriorPacks(Actors,FallbackFrame->GetRootComponent());
        return true;
    }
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
    InstallKestrelInteriorPacks(Actors,Frame->GetRootComponent());
    return true;
}

void AWayfarerCabinPresentation::InstallKestrelInteriorPacks(const TMap<FString,AActor*>& Actors, USceneComponent* AnchorFrame)
{
    InteriorPacks.Reset();
    CargoMountBindings.Reset();
    InteriorModuleCount=0;
    if(!AnchorFrame)return;
    const FString Dir=FPaths::ProjectContentDir()/TEXT("Vessels/K01");
    TArray<FString> Files;
    IFileManager::Get().FindFiles(Files,*(Dir/TEXT("interior-*.json")),true,false);
    Files.Sort();
    for(const FString& FileName:Files){
        FInteriorPackStatus Status;
        Status.ManifestPath=TEXT("Vessels/K01/")+FileName;
        Status.Id=FPaths::GetBaseFilename(FileName);
        FString JsonText;
        if(!FFileHelper::LoadFileToString(JsonText,*(Dir/FileName))){
            Status.MissingAssets.Add(Status.ManifestPath+TEXT(":unreadable"));
            UE_LOG(LogTemp,Warning,TEXT("K01 interior pack unreadable: %s"),*Status.ManifestPath);
            InteriorPacks.Add(MoveTemp(Status));
            continue;
        }
        const Map Plan=Parse(JsonText);
        if(!Plan || S(Plan,"schema")!=TEXT("k01-interior-pack/1")){
            Status.MissingAssets.Add(Status.ManifestPath+TEXT(":invalid_schema"));
            UE_LOG(LogTemp,Warning,TEXT("K01 interior pack invalid schema: %s"),*Status.ManifestPath);
            InteriorPacks.Add(MoveTemp(Status));
            continue;
        }
        const FString ExplicitId=S(Plan,"id");
        if(!ExplicitId.IsEmpty())Status.Id=ExplicitId;
        const auto Origin=A(Plan,"anchorOrigin");
        const auto Modules=A(Plan,"modules");
        Status.ExpectedModules=Modules.Num();
        if(Origin.Num()!=3 || Modules.IsEmpty()){
            Status.MissingAssets.Add(Status.ManifestPath+TEXT(":empty_or_bad_origin"));
            UE_LOG(LogTemp,Warning,TEXT("K01 interior pack %s missing anchorOrigin or modules"),*Status.Id);
            InteriorPacks.Add(MoveTemp(Status));
            continue;
        }
        // Stage every mesh and retired original before mutating what the player sees.
        // If the zone's independent container (e.g. K01HabitatNative_998_P) is absent,
        // LoadObject fails cleanly, the pack is skipped without crashing, and MissingAssets is reported.
        TMap<FString,FAirlockLeafBinding> ReadyLeaves;
        TArray<UStaticMesh*> Meshes;
        Meshes.Reserve(Modules.Num());
        for(const auto& Row:Modules){
            const auto D=Row->AsObject();
            const FString AssetPath=S(D,"asset");
            UStaticMesh* Mesh=AssetPath.IsEmpty()?nullptr:LoadObject<UStaticMesh>(nullptr,*AssetPath);
            if(!Mesh)Status.MissingAssets.Add(AssetPath.IsEmpty()?TEXT("<empty_asset>"):AssetPath);
            for(const auto& Instance:A(D,"instances")){
                const Map Transform=Instance->AsObject();
                const List Location=A(Transform,"location");
                if(Location.Num()!=3 || !Number(Location[0]) || !Number(Location[1]) || !Number(Location[2]))
                    Status.MissingAssets.Add(AssetPath+TEXT(":invalid_location"));
            }
            const auto Follow=S(D,"movesWith");
            if(!Follow.IsEmpty()){
                FAirlockLeafBinding Link;
                FString Why;
                if(!ResolveAirlockLeafBinding(GetWorld(),AnchorFrame,Coordinates(Origin),Follow,Link,Why))
                    Status.MissingAssets.Add(AssetPath+TEXT(":")+Why);
                else ReadyLeaves.Add(Follow,Link);
            }
            Meshes.Add(Mesh);
        }
        TArray<UPrimitiveComponent*> Retired;
        for(const auto& IdVal:A(Plan,"retire")){
            const FString Tag=IdVal->AsString();
            AActor* Actor=Actors.FindRef(Tag);
            auto* Primitive=Actor?Cast<UPrimitiveComponent>(Actor->GetRootComponent()):nullptr;
            if(!Primitive)Status.MissingAssets.Add(TEXT("retire:")+Tag);
            else Retired.Add(Primitive);
        }
        if(!Status.MissingAssets.IsEmpty()){
            UE_LOG(LogTemp,Warning,TEXT("K01 interior pack %s skipped (%d missing assets/targets); keeping original compartment"),*Status.Id,Status.MissingAssets.Num());
            InteriorPacks.Add(MoveTemp(Status));
            continue;
        }
        auto* Rack=NewObject<USceneComponent>(this,FName(*(TEXT("KestrelInterior_")+Status.Id)));
        AddInstanceComponent(Rack);
        Rack->SetMobility(EComponentMobility::Movable);
        Rack->SetupAttachment(AnchorFrame);
        Rack->SetRelativeLocation(-Coordinates(Origin));
        Rack->RegisterComponent();

        for(int32 I=0;I<Modules.Num();++I){
            const auto D=Modules[I]->AsObject();
            UStaticMesh* Mesh=Meshes[I];
            const FString MovesWith=S(D,"movesWith");
            bool bHasCargoMount=false;
            int32 CargoSlot=INDEX_NONE;
            ECargoMountRule CargoRule=ECargoMountRule::PalletPresent;
            if(D->HasField(TEXT("cargoMount"))){
                const Map CM=M(D,"cargoMount");
                CargoSlot=WFData::I(CM,"slot");
                const FString RuleStr=S(CM,"rule");
                bool bRuleOk=true;
                if(RuleStr==TEXT("pallet_present"))CargoRule=ECargoMountRule::PalletPresent;
                else if(RuleStr==TEXT("fore_row_low"))CargoRule=ECargoMountRule::ForeRowLow;
                else if(RuleStr==TEXT("fore_row_high"))CargoRule=ECargoMountRule::ForeRowHigh;
                else if(RuleStr==TEXT("aft_row_low"))CargoRule=ECargoMountRule::AftRowLow;
                else if(RuleStr==TEXT("aft_row_high"))CargoRule=ECargoMountRule::AftRowHigh;
                else bRuleOk=false;
                if(CargoSlot<0 || CargoSlot>=5 || !bRuleOk){
                    Status.MissingAssets.Add(S(D,"asset")+TEXT(":invalid_cargoMount"));
                    continue;
                }
                bHasCargoMount=true;
            }

            USceneComponent* AttachParent=Rack;
            FTransform AttachRelative=FTransform::Identity;
            if(!MovesWith.IsEmpty()){
                const auto& Binding=ReadyLeaves.FindChecked(MovesWith);
                AttachParent=Binding.Leaf;
                AttachRelative=Binding.ClosedRelativeTransform;
            }
            const bool CastShadow=!D->HasField(TEXT("castShadow")) || B(D,"castShadow");
            const double CullCm=D->HasField(TEXT("cullDistanceCm"))?N(D,"cullDistanceCm"):0.0;
            const auto Instances=A(D,"instances");
            if(!Instances.IsEmpty()){
                auto* ISMC=NewObject<UInstancedStaticMeshComponent>(this);
                AddInstanceComponent(ISMC);
                ISMC->SetMobility(EComponentMobility::Movable);
                ISMC->SetupAttachment(AttachParent);
                if(!MovesWith.IsEmpty())ISMC->SetRelativeTransform(AttachRelative);
                ISMC->SetStaticMesh(Mesh);
                ISMC->SetCastShadow(CastShadow);
                if(CullCm>0.0)ISMC->SetCachedMaxDrawDistance(float(CullCm));
                ISMC->SetCollisionEnabled(ECollisionEnabled::NoCollision);
                ISMC->SetGenerateOverlapEvents(false);
                ISMC->SetCanEverAffectNavigation(false);
                int32 CustomFloats=0;
                for(const auto& InstVal:Instances){
                    const auto Inst=InstVal->AsObject();
                    CustomFloats=FMath::Max(CustomFloats,A(Inst,"customData").Num());
                }
                if(CustomFloats>0)ISMC->NumCustomDataFloats=CustomFloats;
                ISMC->RegisterComponent();
                for(const auto& InstVal:Instances){
                    const auto Inst=InstVal->AsObject();
                    const auto Loc=A(Inst,"location");

                    const auto Rot=A(Inst,"rotation");
                    const auto Scl=A(Inst,"scale");
                    const FRotator R=Rot.Num()==3?FRotator(Rot[0]->AsNumber(),Rot[1]->AsNumber(),Rot[2]->AsNumber()):FRotator::ZeroRotator;
                    const FVector Sc=Scl.Num()==3?Coordinates(Scl):FVector::OneVector;
                    const int32 Idx=ISMC->AddInstance(FTransform(R,Coordinates(Loc),Sc),false);
                    const auto Custom=A(Inst,"customData");
                    for(int32 CIdx=0;CIdx<Custom.Num();++CIdx)ISMC->SetCustomDataValue(Idx,CIdx,float(Custom[CIdx]->AsNumber()),false);
                    Status.MountedInstances++;
                }
                if(CustomFloats>0)ISMC->MarkRenderStateDirty();
                Status.MountedModules++;
            }else{
                auto* C=NewObject<UStaticMeshComponent>(this);
                AddInstanceComponent(C);
                C->SetMobility(EComponentMobility::Movable);
                C->SetupAttachment(AttachParent);
                if(!MovesWith.IsEmpty())C->SetRelativeTransform(AttachRelative);
                C->SetStaticMesh(Mesh);
                C->SetCastShadow(CastShadow);
                if(CullCm>0.0)C->SetCachedMaxDrawDistance(float(CullCm));
                C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
                C->SetGenerateOverlapEvents(false);
                C->SetCanEverAffectNavigation(false);
                C->RegisterComponent();
                if(bHasCargoMount){
                    C->SetVisibility(false,false);
                    CargoMountBindings.Add({C,CargoSlot,CargoRule,false});
                }
                Status.MountedModules++;
                Status.MountedInstances++;
            }
        }
        for(auto* C:Retired)C->SetVisibility(false,false);
        for(auto& Item:Items)if(Retired.Contains(Item.Part.Get()))Item.Hidden=true;

        auto MountBoxes=[&](const List& Boxes){
            for(const auto& Row:Boxes){
                const auto D=Row->AsObject();
                const auto Pos=A(D,"center"),Extent=A(D,"extent");
                if(Pos.Num()!=3||Extent.Num()!=3)continue;
                auto* Contact=NewObject<UBoxComponent>(this);
                AddInstanceComponent(Contact);
                Contact->SetMobility(EComponentMobility::Movable);
                Contact->SetupAttachment(Rack);
                Contact->SetRelativeLocation(Coordinates(Pos));
                const auto Rot=A(D,"rotation");
                Contact->SetRelativeRotation(Rot.Num()==3?FRotator(Rot[0]->AsNumber(),Rot[1]->AsNumber(),Rot[2]->AsNumber()):FRotator(0,N(D,"yaw"),0));
                Contact->SetBoxExtent(Coordinates(Extent));
                Contact->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
                Contact->SetCollisionResponseToAllChannels(ECR_Ignore);
                Contact->SetCollisionResponseToChannel(ECC_Pawn,ECR_Block);
                Contact->CanCharacterStepUpOn=ECB_No;
                const FString Tag=S(D,"name");
                if(!Tag.IsEmpty())Contact->ComponentTags.Add(FName(*Tag));
                Contact->SetGenerateOverlapEvents(false);
                Contact->SetCanEverAffectNavigation(false);
                Contact->SetHiddenInGame(true);
                Contact->RegisterComponent();
                Status.CollisionBoxes++;
            }
        };
        MountBoxes(A(Plan,"solidEquipment"));
        MountBoxes(A(Plan,"collisionBoxes"));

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
            Lamp->SpecularScale=0.f;
            Lamp->SetCastShadows(false);
            Lamp->RegisterComponent();
        }
        Status.Mounted=Status.MissingAssets.IsEmpty();
        InteriorModuleCount+=Status.MountedModules;
        UE_LOG(LogTemp,Display,TEXT("K-01 interior pack %s mounted: %d modules (%d instances), %d retired, %d collision boxes"),
            *Status.Id,Status.MountedModules,Status.MountedInstances,Retired.Num(),Status.CollisionBoxes);
        InteriorPacks.Add(MoveTemp(Status));
    }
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
