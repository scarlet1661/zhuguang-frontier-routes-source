#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "WayfarerData.h"
#include "WayfarerCabinPresentation.generated.h"
class FWayfarerGameplay;
class UStaticMesh;
class ULightComponent;
class UMaterialInstanceDynamic;
class UWidgetComponent;
class UFont;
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
    FString BindingData;
    bool InitializeBindings();
    bool InitializeVesselInstruments(const WFData::Map& Bindings);
    void Apply(const FWayfarerGameplay& Game,float Delta,float BoardingExtension=-1);
    USceneComponent* Resolve(const FString& Path) const;
    FString Text(const FString& Key) const;
    bool TextVisible(const FString& Key) const;
    bool ScreenPoint(const FString& Station,FVector& Point) const;
    bool ScreenSurface(const FString& Station,FVector& Point,FVector& Normal) const;
    void PresentDevice(const WFUI226::FDevice& Device);
    int ActiveUpgradeContacts() const;
    int LightCount() const {return Lights.Num();}
    WFData::Map AuditPresentation(FWayfarerGameplay& Game);
    WFData::Map AuditSigns()const;
    WFData::Map AuditScreenLayouts(const FString& RenderedScreen=FString())const;
    bool Ready=false;
private:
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
    void SetText(const FString& Key,const FString& Value,bool Visible,FLinearColor Color);
};
