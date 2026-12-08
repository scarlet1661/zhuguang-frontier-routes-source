#pragma once
#include "WayfarerData.h"
#include "WayfarerVessel.h"
struct FWayfarerCase
{
    FString Kind,Role,Good,Code;
    // Derived display metadata only. Good keeps its original trade-only meaning;
    // neither field changes ownership, packing, collision or persistent state.
    FString ContentName,ContentGood;
    FVector3f Position=FVector3f::ZeroVector;
    FVector3f Size=FVector3f::ZeroVector;
    int32 Units=0;
};
struct FWayfarerBay
{
    int32 Index=0,Units=0;
    bool Upper=false;
    TArray<FWayfarerCase> Cases;
    TArray<WFData::Map> Contents;
};
// Authored ship-local UE centimetres. Converted once by the transfer model.
// A track runs from receipt (negative time), through park (time 0), to the bay.
struct FWayfarerCargoKey
{
    float Time=0;
    FVector3f CaseCm=FVector3f::ZeroVector,RoverCm=FVector3f::ZeroVector;
    float LiftCm=0,GateCm=0,Door=0;
    float Platform=0,DeckFlaps=0,GroundFlap=0;
};
struct FWayfarerCargoTrack
{
    TArray<FWayfarerCargoKey> Keys;
};

struct FWayfarerReceived {FWayfarerBay Bay;FVector3f Position;};

// Original packing and transfer timeline. All positions stay Unity metres in
// this pure model, converted once by the UE presentation adapter.
class WAYFARERRUNTIME_API FWayfarerCargo
{
public:
    FWayfarerCargo();
    bool ConfigureVessel(const WFVessel::FDefinition& Definition,int Capacity,const TArray<FWayfarerCargoTrack>& Routes,const WFData::Map& State);
    bool UsesCustomRig() const{return CustomRig;}
    int SlotCapacity(int Slot) const;
    static const int32 BayCapacity[5];
    static TArray<FWayfarerBay> Plan(const WFData::Map& D);
    // Pure planning; this does not select a ship or rebind the K01-only rover/presentation.
    static bool TryPlan(const WFData::Map& D,const WFVessel::FDefinition& Ship,int32 Capacity,TArray<FWayfarerBay>& Result);
    static FWayfarerBay ProfileFor(const TArray<WFData::Map>& Cells,int32 Index,bool Upper);
    static FWayfarerBay Profile(const TArray<WFData::Map>& Cells,int32 Index);
    TArray<FVector3f> Homes;
    TArray<FWayfarerBay> Visible;
    TArray<bool> BayVisible;
    FWayfarerBay Carrier;
    bool CarrierVisible=false,RoverVisible=false,Waiting=false,BoardingOpen=false;
    FVector3f CarrierPosition=FVector3f::ZeroVector,RoverPosition=FVector3f::ZeroVector,ToolTarget=FVector3f::ZeroVector;
    float Retract=1,Travel=0,LiftHeight=-1.635f,GateHeight=0,EntryOpening=0;
    bool Loaded=false;
    bool HasRoverPose=false;
    float WheelHeading=0;
    float Platform=0,DeckFlaps=0,GroundFlap=0;
    TArray<FWayfarerReceived> Received;
    int32 Revision=0;
    bool Busy() const {return !Jobs.IsEmpty();}
    bool HasCarrier() const {return Busy()&&!Returning;}
    bool BayMoving(int32 Index) const {return Busy()&&!Returning&&Jobs[0].Slot==Index;}
    FString Status() const;
    int RemainingTransfers() const {return Jobs.Num();}
    bool FinalReturn() const {return Returning&&Jobs.Num()==1;}
    int PendingUnits() const;
    bool TransferOutbound() const {return Outbound;}
    enum class EUnloadPhase { Idle, Fetch, Grip, LoadedTrip, Return, FinalReturn };
    EUnloadPhase UnloadPhase() const;
    int BayUnitsOnBoard(int Slot) const;
    int PendingOutboundAt(int Slot) const;
    int ReceivedThisBatch(int Slot=INDEX_NONE) const;
    bool Sync(const WFData::Map& D);
    bool Enqueue(const WFData::Map& Before,const WFData::Map& After);
    void Tick(float Delta,bool BoardingReady,const FVector3f* CrewFeet=nullptr);
    void Finish(const WFData::Map& D);
    void ClearWarehouse(){Received.Empty();FirstBatchReceipt=0;Revision++;}
private:
    bool CustomRig=false;
    WFVessel::FDefinition Vessel;
    int VesselCapacity=0;
    TArray<FWayfarerCargoTrack> Tracks;
    bool PlanCurrent(const WFData::Map& D,TArray<FWayfarerBay>& Out) const;
    FWayfarerCargoKey Sample(float Time) const;
    float TripEnd() const;
    float ReceiptTime() const;
    FVector3f ParkPosition() const;
    struct FJob{int32 Slot;bool Outbound;FWayfarerBay Load,After;};
    TArray<FJob> Jobs;
    int FirstBatchReceipt=0;
    WFData::Map State;
    bool Outbound=false,Returning=false,Approaching=false,Gripping=false,OriginPending=false;
    float Elapsed=0,ReturnClock=0,ReturnStart=0,ReturnEnd=0;
    FVector3f ReturnHead,ReturnTail;
    void SetBay(int32 Index,const FWayfarerBay& Bay);
    void StartJob();
    void BeginReturn(bool Approach);
    FVector3f At(float Time) const;
    FVector3f Base(float Time) const;
    float HeadDuration() const;
    float ReturnDuration() const;
    float ReturnTime(float Clock) const;
    FVector3f ReturnPosition(float Clock) const;
    static bool Occupied(FVector3f A,FVector3f B,const FVector3f* CrewFeet);
    void Machinery(float Time);
    void RoverPose(FVector3f BaseAt,FVector3f CaseAt,bool Carrying,float Retraction=1);
};
