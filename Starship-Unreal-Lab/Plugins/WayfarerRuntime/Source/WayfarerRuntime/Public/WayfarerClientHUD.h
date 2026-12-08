#pragma once
#include "WayfarerCharacter.h"
#include "WayfarerData.h"
#include "WayfarerClientHUD.generated.h"
class SWidget;
class UFont;
UCLASS()
class WAYFARERRUNTIME_API AWayfarerClientHUD : public AHUD
{
    GENERATED_BODY()
public:
    UPROPERTY() TObjectPtr<UFont> InterfaceFont;
    void ToggleDetails();
    bool DetailsShown()const;
    bool WorkbenchKey(FKey Key);
    void OpenStationServices(const FString& Section);
    bool AuditTitleKeys(bool Protected);
    WFData::Map AuditPractice387();
    WFData::Map AuditPursuit404()const;
    bool AuditReduced388(bool Value);
    bool AuditPracticeKey387(bool Repeat);
    bool ClickAuditButton(const FString& Caption);
    WFData::Map AuditPointerButton(const FString& Id, bool SecondClick);
    WFData::Map AuditCancelPointer389(const FString& Id);
    WFData::Map AuditInput390(const FString& Op,const FString& Id=FString());
    WFData::Map AuditPresentation();
    WFData::Map AuditLayout()const;
    WFData::Map AuditManufacturingPreview(bool Exercise);
    WFData::Map AuditRepair()const;
    TArray<FVector4f> FlightEffectMasks()const;
    bool AuditScroll(float Offset);
    WFData::Map AuditGameplayIcons()const;
    WFData::Map AuditBusinessDetails();
    WFData::Map AuditTradePanel();
    WFData::Map AuditNavigation580();
    bool AuditStarMap581(float Wheel);
    bool AuditNavigationKey580(FKey Key,bool Repeat);
    bool SetAuditIconsMissing(bool Value);
    virtual void BeginPlay() override;

    virtual void EndPlay(const EEndPlayReason::Type Reason) override;
private:
    TSharedPtr<SWidget> Interface;
};
UCLASS()
class WAYFARERRUNTIME_API AWayfarerPlayGameMode : public AWayfarerGameMode
{
    GENERATED_BODY()
public:
    AWayfarerPlayGameMode();
};

WAYFARERRUNTIME_API WFData::Map WayfarerPursuitHUD404Audit();
