// One reversible *interpretation* of position, no elapsed manoeuvre timer in the save.
// The two legacy legs, manual capture and takeoff keep the existing surface solver.
// The active descent changes the ship, never the player's camera.
namespace WFLowFinal {
struct Solution {float Above=0,Along=0,Pitch=0;};
static double ease(double t){
    return t<=0.?0.:t>=1.?1.:t*t*(3.-2.*t);
}
// Reserve a little more range for the low turn. The terminal slopes
// still vanish. The maximum of 2t(1-t)(4.65-3.3t) is less than 1.61.
static double advance(double t){
    if(t<=0.||t>=1.)return ease(t);
    const double z=t*(1.-t);
    return ease(t)+1.65*z*z;
}
static bool next(double across,double h,double remaining,double ceiling,double length,
                 double descend,double speedLimit,double align,double seconds,Solution& out){
    // Preserve old records already midway through a square approach. Only
    // acquire the curve on centre, to millimetre precision at local-map scale.
    if(!(ceiling>0.&&length>0.&&seconds>0.&&seconds<=60.&&descend>0.&&align>0.&&speedLimit>0.
        &&h>0.&&h<=ceiling+.001&&across>=-.0001&&across<=.0001))return false;
    const double at=length*advance(h/ceiling);
    const bool early=!(remaining>=at-.003&&remaining<=at+.003);
    if(early){
        const double oldAt=length*ease(h/ceiling);
        if(!(remaining>=oldAt-.003&&remaining<=oldAt+.003))return false;
    }
    if(remaining==0.&&at>.00032)return false;
    if(h>ceiling)h=ceiling;
    const double rate=descend<4.?descend:4.;
    const double limit=align<speedLimit?align:speedLimit;
    // Limit the entire swept step using the maximum derivative. Ease the
    // change from orbital deceleration and flare before the last metre.
    const double slope=1.61*length/ceiling;
    const double cap=limit/FMath::Sqrt(1.+slope*slope);
    const double v=rate<cap?rate:cap;
    const double start=FMath::Sqrt(.009+(.991/6.5)*(ceiling-h));
    const double end=FMath::Sqrt(.006+(.994/7.8)*h);
    const double moveBy=(seconds>.25?.25:seconds)*v*(start<1.?start:end<1.?end:1.);
    const double height=h>moveBy?h-moveBy:0.;
    out.Above=float(height);
    out.Along=float(length*(early?ease(height/ceiling):advance(height/ceiling)));
    // Low gear attitude. Clear the whole hull above the ground before
    // rotating; fly the last metres level and check final rotation in sweep.
    // Settle on the valley first, track the narrowing pad as it moves
    // beneath the bow. Flare with the horizon back in view before touchdown.
    const double attitude=.269+.039*ease((91.-height)/21.);
    out.Pitch=float(-attitude*ease((ceiling-height)/15.)*ease((height-12.)/26.));
    return true;
}
}
