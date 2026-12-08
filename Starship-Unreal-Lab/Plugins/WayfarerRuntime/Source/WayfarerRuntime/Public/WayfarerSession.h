#pragma once
#include "WayfarerData.h"
#include "WayfarerFlight.h"
#include "WayfarerEngineer.h"
#include "WayfarerRepair.h"
#include "WayfarerYard.h"

struct FWayfarerActionResult{bool Ok=false;FString Message;};
class WAYFARERRUNTIME_API FWayfarerSession
{
public:
    using Map=WFData::Map;
    FWayfarerSession(Map InitialState,TFunction<bool(const Map&)> Writer,TFunction<int32(int32,int32)> Random={});
    const Map& Data() const {return State;}
    bool IsValid() const {return State&&Valid(State);}
    bool ReadOnly=false;
    bool InterstellarCandidate=false; // Isolated admission only; no fee/equipment rule yet.
    bool BeginInterstellarTransfer(const FWayfarerFlightSnapshot& Gate,const FString& Origin);
    bool AdvanceInterstellarTransfer(double Delta);
    bool SetInterstellarPaused(bool Paused);
    bool CancelInterstellarTransfer();
    static bool ValidInterstellar(const Map& D);
    bool VesselCandidate=false; // Test-only until physical handover and client release pass.
    WFData::Map VesselQuote(const FString& Target) const;
    FWayfarerActionResult SwitchVessel(const WFData::Map& Quote);
    WFData::Map HaulQuote(const FString& Action,const FString& Target) const;
    FWayfarerActionResult ConfirmHaul(const WFData::Map& Quote);
    bool ShipbuildingCandidate=false; // Isolated commissioning prototype; not a saved switch.
    bool RapidQuantumCandidate=false; // MAIN439 isolated admission; new departures only.
    bool SmoothFlightCandidate=false; // Explicit isolated admission only; not a saved setting.
    bool DriveDamageCandidate=false; // Only affects newly signed tier III contracts.
    bool FreightPursuitCandidate=false; // Explicit new precision haven->relay admission, never a load migration.
    WFRepair::FEvents RepairEvents;
    TFunction<void()> Changed;
    TFunction<void(const FString&)> Notice;
    static Map Initial();
    static bool Valid(const Map& D);
    static Map FlightData(const FWayfarerFlightSnapshot& F);
    static FWayfarerFlightSnapshot FlightFrom(const Map& D);
    FString Stage() const;
    FString Dock() const;
    FString ContractId() const;
    int32 BatchCount() const;
    bool FreeFlight() const;
    FString DeliveryPort() const;
    bool AtFreightStopover() const;
    FString NavigationPort() const;
    TArray<FString> ReturnPorts() const;
    bool Divert(const FString& PortId);
    bool Arrived() const;
    bool Allowed(const FString& Action) const;
    bool SaveFlight(const Map& Flight);
    bool EnableStellarAtDock();
    bool BeginStellarTransfer(const FWayfarerFlightSnapshot& ClearedDeparture,const FString& Origin,bool Manual=false,double Speed=0);
    bool AdvanceStellarTransfer(double Delta);
    bool CommitStellarPilot(const WFData::Map& Proposed,double Consumed);
    bool CommitPursuit(const WFData::Map& Proposed,double Consumed);
    bool SetPursuitAuto(bool Enabled);
    bool SetPursuitDefense(bool Enabled);
    bool ChooseEscape();
    bool SetStellarRunning(bool Running);
    bool FinishStellarTransfer(); // Local approach only; never docking/settlement.
    static bool ValidStellar(const Map& D);
    static bool UnsupportedStellar(const Map& D);
    bool DepartFree(const Map& Flight,const FString& Destination);
    bool Flush();
    void AdvanceVoyage(double Delta);
    FWayfarerActionResult ChooseDestination(const FString& Id);
    FWayfarerActionResult SelectOrder(const FString& Key);
    FWayfarerActionResult ChooseTransportRoute(const FString& Id);
    Map OrderOffer(const FString& Key) const; // Pure quote and admission reasons.
    FWayfarerActionResult Act(const FString& Action);
    Map Quote(const FString& Good,int32 Qty,bool Buying) const;
    Map UpgradeQuote(const FString& Key) const;
    FWayfarerActionResult Trade(const Map& Quote);
    FWayfarerActionResult Upgrade(const Map& Quote);
    Map PumpCoreQuote() const;
    FWayfarerActionResult BuyPumpCore(const Map& Quote);
    Map RepairKitQuote() const;
    FWayfarerActionResult BuyRepairKit(const Map& Quote);
    FWayfarerActionResult MoveRepairKit(bool Take);
    FWayfarerActionResult AdvanceDrivePatch();
    FWayfarerActionResult RepairAtYard(const WFYard::FPreview& Quote);
    Map RelayQuote() const;
    FWayfarerActionResult RestoreRelay(const Map& Quote);
    Map ProcessingQuote() const;
    FWayfarerActionResult StartProcessing(const Map& Quote);
    FWayfarerActionResult CollectProcessing(int32 JobId);
    WFData::Map ShipbuildingQuote(const FString& Action,int32 Qty=0,int32 JobId=0) const;
    FWayfarerActionResult ConfirmShipbuilding(const WFData::Map& Quote);
    WFData::Map ManufacturingQuote(const FString& Recipe=TEXT("cold_chain_v1")) const;
    FWayfarerActionResult StartManufacturing(const WFData::Map& Quote);
    FWayfarerActionResult InstallManufacturedModule(int32 JobId);
    FWayfarerActionResult HireEngineer();
    FWayfarerActionResult DismissEngineer();
    FWayfarerActionResult ConfigureEngineer(bool Assist,bool Parts,int32 Budget,bool ChangeDuty=true);
    FWayfarerActionResult AdvanceEngineer(double Delta,const WFEngineer::FAttendance& Attendance);
private:
    Map State;
    TFunction<bool(const Map&)> Persist;
    TFunction<int32(int32,int32)> DrawRandom;
    Map Fresh() const;
    void ResetVoyage(const Map& D,const FString& Previous);
    static void PrepareDeparture(const Map& D);
    void NotifyChanged(const FString& Actor=TEXT("system"),const FString& Action=FString(),const FString& Text=FString());
    FWayfarerActionResult Commit(Map Candidate,const FString& Message,const FString& Actor=TEXT("player"),const FString& Action=FString(),const FString& Command=FString());
};
