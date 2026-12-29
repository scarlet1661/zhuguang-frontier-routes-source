// Stagger whole-ship changes within the existing hysteresis bands.
// A new, very close or two-band arrival has priority. Never hold a pose,
// lamp, clearance, landing leg, or the only silhouette for a new visitor.
struct FRise410 {
    uint64 Frame=0;
    int32 Swaps=0;
    bool Allow(int32 Old,int32 Next,double Metres){
        if(Old<=Next||Old>Next+1||Metres<(Next==0?91.:260.))return true;
        if(Frame!=GFrameCounter){Swaps=0;Frame=GFrameCounter;}
        if(Swaps>=3)return false;
        ++Swaps;
        return true;
    }
};
static FRise410 Rise410;
// Present a network sample with a continuous velocity at packet arrival.
// Two identical exponential stages solved together, not two frame lerps.
// Never lead the reported point or carry a filter across a scene change.
static void Present410(FPeer& P,double Dt){
    if(P.Fresh){P.Filtered=P.Stage410=P.Position;return;}
    const double a=30.*FMath::Clamp(Dt,0.,.25);
    const double e=FMath::Exp(-a);
    const FVector r=P.Stage410-P.Position;
    P.Filtered=P.Position+((P.Filtered-P.Position)+r*a)*e;
    P.Stage410=P.Position+r*e;
}
