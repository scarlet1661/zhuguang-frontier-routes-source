// Farwatch's register. The captain's local chart uses the assigned sill as
// its origin. Every other sill is then a known displacement, not a copy
// of the player's landing point. This code also runs in the offline survey.
namespace WFQuay {
// Native 14.2 metre single-leaf travel. f.Open is already eased by Ferry.
constexpr double LeafStrokeCM=1420.;
struct FCall {
    int Turn=1;
    int Bay=-1;                 // -1, 0, +1, from the port side
    int Outbound=0,Inbound=1;
    double Wait=0.;
    int Number() const {return Bay+2;}
    bool Cleared() const {return Wait<=0.;}
};
inline double less(double x,double y){return x<y?x:y;}
inline double more(double x,double y){return x>y?x:y;}
// Arrival turn counts a *new port*, never save generations or docking retries.
// Identical rule on both sides of the ledger's market_tick.
inline FCall Book(int cycle,bool here,double service){
    FCall board;
    board.Turn=(cycle>0?cycle:0)+(here?0:1);
    // In an active shift a relief craft is already on the way in and one
    // bay is being unloaded. The third can be finishing a transfer too.
    const int rotation=(board.Turn+2)%3;
    double clearAfter[3]={};
    clearAfter[(rotation+1)%3]=54.;
    clearAfter[(rotation+2)%3]=96.;
    if(board.Turn>2 && board.Turn%4==3)clearAfter[rotation]=18.;
    int first=0;
    for(int i=1;i<3;i++)if(clearAfter[i]<clearAfter[first])first=i;
    board.Bay=first-1;
    board.Outbound=(first+1)%3-1;
    board.Inbound=(first+2)%3-1;
    board.Wait=here?0.:more(0.,clearAfter[first]-service);
    return board;
}
enum class Job : int { Requested,Inbound,Working,Outbound,Clear };
struct FCraft {
    Job State=Job::Requested;
    double D=0.,Y=0.,Z=0.,Open=0.,Crane=0.;
    int Bay=0;
    bool Held()const{return State!=Job::Clear&&State!=Job::Requested;}
};
inline double ease(double sec,double start,double span){
    const double t=less(1.,more(0.,(sec-start)/span));
    return t*t*(3.-2.*t);
}
// Two independently scheduled freight runs. Before and after the transfer
// the craft is out on its feeder leg. No looping or respawning in a slip.
// The sidestep clears the entire lip before the ship changes height.
inline FCraft Ferry(FCall call,int route,double t){
    FCraft v;
    v.Bay=route?call.Inbound:call.Outbound;
    const double side=v.Bay<call.Bay?-1.:1.;
    const double first=route?1.5:-61.;
    const double dock=route?24.:-30.;
    const double leave=route?75.:8.;
    const double end=leave+10.;
    const bool inbound=t<dock;
    v.State=t<first?Job::Requested:inbound?Job::Inbound:t<leave?Job::Working:t<end?Job::Outbound:Job::Clear;
    const double u=more(0.,inbound?dock-t:t-leave);
    // Ease off a physical support with continuous speed at the pad and at
    // the end of the glass corridor. Tail first on inbound, bow first outbound.
    const double h=less(u,9.);
    const double forward=1.72*h*h+30.96*more(0.,u-9.);
    const double turn=more(0.,forward-96.);
    v.D=forward+.005*turn*turn;
    v.Z=2.55+.65*ease(u,0.,2.25)+(route?-.57:.73)*turn*ease(turn,0.,175.);
    v.Y=side*turn*(route?.36:.58)*ease(turn,0.,110.);
    // Doors open before the approach reaches the throat. They shut again
    // only once the entire hull and its engine guards are out.
    v.Open=more(ease(t,dock-11.,3.)*(1.-ease(t,dock+.6,2.7)),
                 ease(t,leave-4.,3.)*(1.-ease(t,leave+7.,3.)));
    v.Crane=ease(t,dock+3.5,4.)*(1.-ease(t,leave-9.,4.));
    return v;
}
}
