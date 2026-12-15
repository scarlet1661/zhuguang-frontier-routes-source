// Transport is signed on the quay. A box can spend another 4.07 seconds on
// the take-away rollers. Never let those units appear in two places at once.
int FWayfarerCargo::FeedingRack() const
{
    int n=0;
    if (!CustomRig)
        for (int i=FirstBatchReceipt; i<Received.Num(); ++i) {
            const auto& P=Received[i];
            if (FMath::IsNearlyEqual(P.Position.X,FaceRow,.001f) && P.BeltTime<BeltSeat)
                n+=P.Bay.Units;
        }
    return n;
}

// At T=2.8, the unloaded cart is midway down the clear straight. Lift and
// doors are already shut. Match the velocity of RackPosition exactly up
// to the splice. There is no reason to stop at an empty exchange scale.
namespace WFQuay {
struct ThroughLane {
    static constexpr float Coast=(FWayfarerCargo::FaceRow-6.44f)*1.7f/(4.2f*(1.f-.17f));
    static constexpr float Middle=(6.44f+FWayfarerCargo::FaceRow)*.5f;
    static constexpr float Braking=1.42f; // peak 5.70 m/s2, smooth onset and release
    const float Join,Park;
    float End() const {return Join+(Park-Middle)/Coast+Braking*.5f;}
    float X(float clock) const {
        const float left=End()-clock;
        if(left<=0.f)return Park;
        if(left>=Braking)return Middle+(clock-Join)*Coast;
        const float u=left/Braking;
        return Park-Coast*left*u*u*(1.f-.5f*u);
    }
};
}
bool FWayfarerCargo::CanRunThrough() const
{
    return FinalReturn() && LoadingHere() && ReturnTail.X>FaceRow+1.f;
}
float FWayfarerCargo::RunThroughStart() const
{
    return .55f+HeadDuration()+(ReturnStart-2.8f)/1.7f;
}
// Existing save files contain time on the original, two-stop motion. Keep
// the wire format and preserve physical position when resuming either way.
// This inversion runs only at a save/restore boundary, never on the drive.
float FWayfarerCargo::MapReturnClock(float Clock,bool Save) const
{
    if(!CanRunThrough()||Clock<=RunThroughStart())return Clock;
    const float Last=ReturnDuration(Save);
    if(Clock>=ReturnDuration(!Save))return Last;
    const float X=ReturnPosition(Clock,!Save).X;
    float Lo=RunThroughStart(), Hi=Last;
    for(int n=0;n<23;++n){
        const float M=(Lo+Hi)*.5f;
        if(ReturnPosition(M,Save).X<X)Lo=M;else Hi=M;
    }
    // A float position can round to the buffer a few ms before the job
    // switches. The saved marker still says that this is a live return.
    return FMath::Min((Lo+Hi)*.5f,Last-.0001f);
}
