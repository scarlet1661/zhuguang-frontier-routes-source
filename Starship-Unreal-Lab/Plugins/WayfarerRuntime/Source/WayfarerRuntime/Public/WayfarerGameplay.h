#pragma once
#include "WayfarerSession.h"
#include "WayfarerCargo.h"
#include "WayfarerStellarTransit.h"
#include "WayfarerInterstellar.h"
#include "WayfarerTransitPresentation.h"
#include "WayfarerApproachHistory.h"
#include "WayfarerFreightPursuit.h"

// One owner of action authorization, persistence boundaries and simulation
// clocks, shared by the actual client and synthetic full-flow verification.
class WAYFARERRUNTIME_API FWayfarerGameplay
{
public:
    FWayfarerGameplay(WFData::Map Initial,FWayfarerCargo& CargoModel,TFunction<bool(const WFData::Map&)> Writer,TFunction<int32(int32,int32)> Random={});
    FWayfarerSession Session;
    FWayfarerFlight Flight;
    FWayfarerApproachHistory ApproachHistory;
    FWayfarerCargo& Cargo;
    bool Paused=true,Started=false,ReportOpen=false,External=true,Seated=false,ManualEmergency=false,ExitSaveFailed=false;
    FVector3f Feet=FVector3f(1.3f,.08f,1.4f);
    FString Panel,Message;
    // Transient physical-counter access. Never saved as a player position.
    FString StationService;
    FString SaveStatusCode,LastLoadedSituation,InterfaceNoticeId,InterfaceNoticeOriginal;
    TMap<FString,FString> InterfaceNoticeFields;
    bool LoadedResumeNoticePending=false;
    void InterfaceNotice(const FString& Id,const TMap<FString,FString>& Fields={}){InterfaceNoticeId=Id;InterfaceNoticeOriginal=Message;InterfaceNoticeFields=Fields;}
    bool Blocked() const {return Paused||ReportOpen;}
    // Physical ship configuration only; these anchors are never persisted.
    TMap<FString,FVector3f> VesselStations;
    TOptional<FBox> VesselAboardArea;
    const TMap<FString,FVector3f>& StationPoints() const {return VesselAboardArea.IsSet()?VesselStations:Stations();}
    bool Aboard() const {return VesselAboardArea.IsSet()?VesselAboardArea->IsInsideOrOn(FVector(Feet)):FMath::Abs(Feet.X)<3&&Feet.Y>-.8f&&FMath::Abs(Feet.Z)<11;}
    bool RemoteServices() const;
    bool EmergencyLocked() const;
    bool EmergencyLighting() const;
    bool StationInRange(const FString& Id) const;
    FString NearbyStation() const;
    FString Interaction() const;
    static const TMap<FString,FVector3f>& Stations();
    static bool StationAction(const FString& Station,const FString& Action);
    void RefreshFlight();
    void Resume();
    void Pause();
    bool OpenPanel(const FString& Id);
    void ClosePanel(){Panel.Empty();StationService.Empty();ClearPresentationCue();}
    bool ToggleEmergency();
    double EscapeSeconds() const;
    bool Travel();
    FString ReturnSelection;
    void Stop();
    void TickNavigation(float Delta,bool BoardingStowed,FVector3f Manual=FVector3f::ZeroVector,float Vertical=0);
    void TickCargo(float Delta,bool BoardingReady);
    // Called by the physical crew executor only; pauses use the same gameplay clock.
    bool TickEngineer(double Delta,const WFEngineer::FAttendance& Attendance);
    bool EngineerSaveFailed=false;
    void TickDrivePatch(double Delta,bool Engineer=false);
    bool DriveCrewAtStation() const;
    bool DriveCrewAllowed(const FString& Action) const;
    bool DriveCrewCommand(const FString& Action);
    bool DrivePatchSaveFailed=false;
    WFRepairUI::FEngineerTelemetry RepairTelemetry;
    bool ActionAccessible(const FString& Action,const FString& Station) const;
    bool RetryEngineer();
    bool EngineerCommand(const FString& Command);
    bool EngineerCommandAllowed(const FString& Command) const;
    FString EngineerBrief() const;
    bool ChooseDestination(const FString& Id);
    bool SelectOrder(const FString& Key);
    bool ChooseTransportRoute(const FString& Id);
    bool Act(const FString& Action,const FString& Station=TEXT(""));
    bool Trade(const WFData::Map& Quote);
    bool Upgrade(const WFData::Map& Quote);
    bool RestoreRelay(const WFData::Map& Quote);
    bool StartProcessing(const WFData::Map& Quote);
    bool CollectProcessing(int32 JobId);
    TFunction<bool(const WFData::Map&)> VesselSwitch;
    bool SwitchVessel(const WFData::Map& Quote);
    bool ConfirmShipbuilding(const WFData::Map& Quote);
    bool ConfirmHaul(const WFData::Map& Quote);
    bool StartManufacturing(const WFData::Map& Quote);
    bool InstallManufacturedModule(int32 JobId);
    bool PrepareExit();
    // Legacy in-flight saves keep their navigator until a new departure at berth.
    bool StellarEnabled=false;
    bool CheckpointNavigation();
    // Persistence still stops the flight. Only its unsolicited cabin message is optional.
    bool ShowNavigationSaveFailure() const {return Flight.SaveFailed && !QuietPickupCheckpoint;}
    FString NavigationStatus() const;
    FString NavigationDistance() const;
    FString NavigationGuidance() const;
    FString ApproachFeedback() const;
    bool NavigationBoardingStowed() const {return BoardingStowedForNavigation;}
    FString LocalSceneContext() const;
    FVector NavigationPosition() const;
    FQuat NavigationRotation() const;
    TFunction<bool(const WFTransit::FPlan&,const WFTransit::FState&,const WFTransit::FState&)> StellarClearance;
    bool InterstellarSample(WFInterstellar::FPlan& Plan,WFInterstellar::FState& State) const;
    bool NeedsInterstellarResume() const {return InterstellarResumeRequired;}
    bool StellarSample(WFTransit::FPlan& Plan,WFTransit::FState& State) const;
    bool PursuitSample(WFFreightPursuit::FState& State) const;
    bool RequestPursuitDefense(bool Enabled);
    WFTransitPresentation::FSnapshot TransitPresentation() const;
    void SetPresentationView(bool IsExternal,bool IsSeated);
    void DiscardTransitPresentationCue(){ClearPresentationCue();}
    void FocusLost(){Pause();}
private:
    double DrivePatchSeconds=0.;
    const FGuid PresentationEpoch=FGuid::NewGuid();
    uint64 PresentationSequence=0;
    double PresentationCueAge=0;
    WFTransitPresentation::ECue PresentationCue=WFTransitPresentation::ECue::None;
    bool PresentationSessionAdmitted=false;
    void ClearPresentationCue();
    void AgePresentationCue(float Delta);
    void EmitPresentationCue(WFTransitPresentation::ECue Cue);
    void AdvancePresentation(const WFTransitPresentation::FSnapshot& Before);
    // Live mechanism telemetry; deliberately absent from the persisted session.
    bool BoardingStowedForNavigation=false;
    FString LastFlightNotice;
    bool QuietPickupCheckpoint=false;
    FString CargoProgressMessage,CargoCompletionMessage;
    void FlightNotice();
    bool CrossSystemRoute() const;
    bool BeginInterstellar();
    bool ResumeInterstellar();
    void StopInterstellar();
    void TickInterstellar(float Delta);
    bool CheckpointInterstellar();
    double InterstellarPending=0.;
    bool InterstellarResumeRequired=false;
    double StellarPending=0;
    WFTransit::FState StellarPreview;
    TOptional<WFFreightPursuit::FState> PursuitPreview;
    bool HasStellarPreview=false;
    void TickStellar(float Delta,FVector3f Manual,float Vertical);
    void TickFreightPursuit(float Delta,FVector3f Manual,float Vertical);
    bool StellarFailure();
};
