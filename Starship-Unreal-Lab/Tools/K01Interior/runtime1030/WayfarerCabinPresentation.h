#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "WayfarerData.h"
#include "StaticMeshResources.h"
#include "RHIGPUReadback.h"
#include "RenderingThread.h"
#include "Components/InstancedStaticMeshComponent.h"

#include "WayfarerCabinPresentation.generated.h"
class FWayfarerGameplay;
class UStaticMesh;
class UStaticMeshComponent;
class UMaterialInterface;
class ULightComponent;
class UMaterialInstanceDynamic;
class UTextureRenderTarget2D;
class UWidgetComponent;
class UFont;
class UBoxComponent;
class USpotLightComponent;
class STextBlock;
class SWayfarerInstrument225;
class SWayfarerDevice226;
namespace WFUI226 { struct FDevice; }
namespace WFUI225 { struct FSnapshot; }

UCLASS()
class WAYFARERRUNTIME_API AWayfarerCabinPresentation : public AActor
{
    GENERATED_BODY()
public:
    AWayfarerCabinPresentation();
    virtual void EndPlay(const EEndPlayReason::Type EndPlayReason) override;
    FString BindingData;
    bool InitializeBindings();
    bool InitializeVesselInstruments(const WFData::Map& Bindings);
    void Apply(const FWayfarerGameplay& Game,float Delta,float BoardingExtension=-1);
    USceneComponent* Resolve(const FString& Path) const;
    FString Text(const FString& Key) const;
    bool TextVisible(const FString& Key) const;
    bool ScreenPoint(const FString& Station,FVector& Point) const;
    bool ScreenSurface(const FString& Station,FVector& Point,FVector& Normal) const;
    bool HitLockerGlass(const FVector& Eye,const FVector& Direction,FVector& Hit) const;
    void UseLockerGlass(FWayfarerGameplay& Game);
    FString LockerReadout() const;
    FString LockerActionHint() const;
    FString BunkDoorAt(const FVector& Eye,const FVector& Direction,FVector& Hit) const;
    FString GalleyDoorAt(const FVector& Eye,const FVector& Forward,const AActor* Player) const;
    bool WarmerAt(const FVector& Eye,const FVector& Forward,const AActor* Player) const;
    bool IsWarmerOn() const {return WarmerOn;}
    void ToggleWarmer();
    bool GalleyDoorIsOpen(const FString& Id) const;
    void ToggleGalleyDoor(const FString& Id);
    bool BunkDoorIsOpen(const FString& Id) const;
    void ToggleBunkDoor(const FString& Id);
    void PresentDevice(const WFUI226::FDevice& Device);
    int ActiveUpgradeContacts() const;
    int LightCount() const {return Lights.Num();}
    WFData::Map AuditPresentation(FWayfarerGameplay& Game);
    WFData::Map AuditSigns()const;
    WFData::Map AuditScreenLayouts(const FString& RenderedScreen=FString())const;
    bool Ready=false;
    struct FInteriorPackStatus {
        FString Id;
        FString ManifestPath;
        int32 ExpectedModules=0;
        int32 MountedModules=0;
        int32 MountedInstances=0;
        int32 CollisionBoxes=0;
        TArray<FString> MissingAssets;
        bool Mounted=false;
    };
    int32 InstalledHelmModules() const { return HelmModuleCount; }
    int32 InstalledInteriorModules() const { return InteriorModuleCount; }
    int32 VisibleCargoDetails() const {int32 Count=0;for(const auto& Part:CargoMountBindings)if(Part.Component.IsValid() && Part.Component->IsVisible())++Count;return Count;}
    const TArray<FInteriorPackStatus>& InteriorPackStatuses() const { return InteriorPacks; }
    void SetHavenFootwellLighting(bool Docked);
private:
    int32 HelmModuleCount=0;
    int32 InteriorModuleCount=0;
    TArray<FInteriorPackStatus> InteriorPacks;
    enum class ECargoMountRule : uint8 { PalletPresent, ForeRowLow, ForeRowHigh, AftRowLow, AftRowHigh };
    struct FCargoMountBinding {
        TWeakObjectPtr<UPrimitiveComponent> Component;
        int32 Slot=INDEX_NONE;
        ECargoMountRule Rule=ECargoMountRule::PalletPresent;
        bool LastVisible=false;
    };
    TArray<FCargoMountBinding> CargoMountBindings;

    TArray<TWeakObjectPtr<ULightComponent>> FootwellHighBays;
    UPROPERTY() TObjectPtr<UMaterialInstanceDynamic> FootwellWindow;
    bool FootwellWindowActive=false;
    struct FHelmLCD {
        TWeakObjectPtr<UMaterialInstanceDynamic> Face;
        TWeakObjectPtr<UTextureRenderTarget2D> BoundTarget;
    };
    TMap<FString,FHelmLCD> HelmLCDs;
    bool InstallKestrelHelm(const TMap<FString,AActor*>& Actors);
    void InstallKestrelInteriorPacks(const TMap<FString,AActor*>& Actors, USceneComponent* AnchorFrame);
    struct FItem {WFData::Map Data;TWeakObjectPtr<UPrimitiveComponent> Part;TWeakObjectPtr<UMaterialInstanceDynamic> Tint;int Cell=-1,Group=-1,Bay=0;bool Contact=false,Hidden=false,HasTint=false;FLinearColor LastTint;};
    struct FTextSurface {WFData::Map Data;TWeakObjectPtr<UWidgetComponent> Widget;FString Text,TemperatureSample;bool Visible=false;FLinearColor Color=FLinearColor::White;TArray<TSharedPtr<STextBlock>> Labels;TArray<FString> Lines;TSharedPtr<SWayfarerInstrument225> Instrument;TSharedPtr<SWayfarerDevice226> Device;};
    bool VesselInstruments=false;
    WFUI225::FSnapshot ApplyInstruments(const FWayfarerGameplay& Game,float Delta,float BoardingExtension);
    float InstrumentClock=0,DeviceClock=0;
    WFData::Map Data;
    TArray<FItem> Items;
    struct FPivot {TWeakObjectPtr<USceneComponent> Node;int Role=7,Index=0,Level=0;float OpenAngle=0;};
    TArray<FPivot> Pivots;
    TArray<bool> Enabled;
    TOptional<bool> LastEmergency;
    uint64 TintWrites=0,LightWrites=0,WidgetBuilds=0,TextWrites=0;

    TMap<FString,FTextSurface> Texts;
    TMap<FString,TWeakObjectPtr<UPrimitiveComponent>> ById;
    TArray<TWeakObjectPtr<ULightComponent>> Lights;
    TArray<FLinearColor> NormalColors;
    TSet<FString> HiddenLabels;
    UPROPERTY() TMap<FString,TObjectPtr<USceneComponent>> Nodes;
    UPROPERTY() TArray<TObjectPtr<UStaticMesh>> Assets;
    UPROPERTY() TObjectPtr<UFont> Font;
    TWeakObjectPtr<USceneComponent> ServiceToolsLid;
    struct FBunkDoor {
        TWeakObjectPtr<USceneComponent> Leaf, Pull;
        FVector LeafClosed, PullClosed;
        float Slide=0.f;
        bool Open=false;
    };
    struct FGalleyDoor {
        TWeakObjectPtr<USceneComponent> Hinge;
        TWeakObjectPtr<UBoxComponent> Face, Pull;
        float Angle=0.f;
        bool Open=false;
    };
    FGalleyDoor GalleyDoors[3];
    TWeakObjectPtr<USpotLightComponent> GalleyColdLight;
    TWeakObjectPtr<UMaterialInstanceDynamic> WarmerLens;
    bool WarmerOn=false;
    void MountWarmer();
    void MountGalleyDoors();
    void AdvanceGalleyDoors(float Delta);
    FBunkDoor BunkDoors[2];
    bool MountBunkDoors();
    void AdvanceBunkDoors(float Delta);
    bool InitializePumpCore();
    void PresentPumpCore(const FWayfarerGameplay& Game,float Delta);
    void PresentLockerDrawer(const FWayfarerGameplay& Game,float Delta);
    enum class ELockerUse : uint8 { Open, Extending, Retracting, Terminal, Issue, Held, Empty, ReadOnly, Standby };
    void CreateLockerDisplay();
    ELockerUse LockerUse(const FWayfarerGameplay& Game,int32 Stored,bool Held) const;
    void UpdateLockerDisplay(const FWayfarerGameplay& Game,int32 Stored,bool Held);
    TWeakObjectPtr<UWidgetComponent> LockerDisplay;
    TSharedPtr<STextBlock> LockerInventory;
    TOptional<ELockerUse> DisplayedUse;
    int32 DisplayedStock=INDEX_NONE;
    bool DisplayedHeld=false;
    TWeakObjectPtr<UStaticMeshComponent> ScreenDrawer,DrawerRails,FlexLower,FlexTurn,FlexUpper;
    bool DrawerInUse=false;
    float DrawerProgress=0;
    TWeakObjectPtr<UStaticMeshComponent> RackCore,InstalledCore,BenchCore;
    TOptional<uint64> PumpEventSequence;
    float PumpExchangeTime=-1.f;
    TWeakObjectPtr<UStaticMeshComponent> KestrelFrontPane;
    UPROPERTY() TObjectPtr<UMaterialInterface> HavenDockGlass;
    void SetText(const FString& Key,const FString& Value,bool Visible,FLinearColor Color);
};
