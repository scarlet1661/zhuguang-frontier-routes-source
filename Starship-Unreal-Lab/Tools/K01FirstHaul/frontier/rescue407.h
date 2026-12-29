#ifndef ZG_RESCUE_1
#define ZG_RESCUE_1
// The three ports feed one another. When none of them can open, nothing left in their stores will change that.
// The station outside the loop then sends one small lot. Only the shift clock asks for it: docking, starting
// the game and time away from it do not.
namespace ZGRescue {
constexpr int Every=6;       // shifts between two sailings of the supply boat
constexpr int Forecast=12;      // look this far. A region that works never stands that long
constexpr int Parts=4,Food=2;
// No plant opens in any of the coming shifts, with everything that is still under way.
inline bool stopped(ZGRegion::State s){
    for(int i=0;i<Forecast;++i){
        ZGRegion::Activity a;
        if(!ZGRegion::advance(s,s.Shift+1,a)||a.Made[0]||a.Made[1]||a.Made[2])return false;
    }
    return true;
}
inline bool due(const ZGRegion::State& s){return s.Shift>0&&s.Shift%Every==0&&stopped(s);}
inline int wait(int shift){return Every-shift%Every;}
}
#endif
