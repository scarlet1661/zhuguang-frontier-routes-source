// Pure receipt math used by the player report and the native replay test.
// No stock or money is minted here. A zero, stale or duplicate mark adds nothing.
namespace ZGIntake434 {
enum Source { Pilot, Partner, Shuttle, Company };
struct Mark {
    int Received=0, Through=0, Before=0, After=0;
    bool Filled=false;
};
inline Mark compare(int previous,int through,int before,int after,int required,int shift,int& lastFill){
    if(previous<0 || through<=previous || before<0 || after<before || after-before>through-previous)return {};
    const bool filled=before<required && after>=required && lastFill!=shift;
    if(filled)lastFill=shift;
    return {through-previous,through,before,after,filled};
}
// Receive before consumption and production, in the same order as ZGRegion::land.
// Reading the net end-of-shift change mislabels consumption as a missed delivery.
template<class Receiver> inline void landings(const ZGRegion::State& start,const ZGRegion::Activity& step,Receiver put){
    auto prior=start;
    for(int i=0;i<ZGRegion::Ships;++i){
        const auto ride=step.Landed[i];
        if(!ride.Units)continue;
        const int at=ZGRegion::Roads[ride.Road].To;
        put(i,at,prior.Qty[at],ride.Units);
        prior.Qty[at]+=ride.Units;
    }
}
}
