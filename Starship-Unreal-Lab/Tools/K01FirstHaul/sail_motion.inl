// Presentation only. No accumulated clock, no independent save or event source.
// Compression is derived from the instantaneous rate, current from distance.
// A charge builds at zero velocity; an exit relaxes without throwing a flash.
struct FPassage {
    float Coupling=0, Distance=0, Rate=0, Hum=0, Field=0;
    static FPassage At(int Segment,double UnitTime,double Projected,double RelativeSpeed) {
        FPassage Sample;
        auto Sat=[](double V){return V>1.?1.:(V<0.?0.:V);};
        auto Ease=[](double V){return V*V*V*(10.+V*(-15.+6.*V));};
        const double T=Sat(UnitTime),Q=Ease(T);
        if(Segment==1){
            Sample.Coupling=float(.222*Q);
            Sample.Hum=float(.47*Q);
            Sample.Field=float(.23*Q);
        }else if(Segment==2){
            // Legacy and interstellar passages don't have a continuous system position.
            const double V=RelativeSpeed<0.?16.*T*T*(1.-T)*(1.-T):Sat(RelativeSpeed/1.875);
            const double W=V*(1.46-.46*V);
            Sample.Distance=float(Projected<0.?Q:Sat(Projected));
            Sample.Rate=float(W);
            Sample.Coupling=float(.222+.778*W);
            Sample.Hum=float(.47+.213*W);
            Sample.Field=float(.23+.641*W);
        }else if(Segment==3){
            Sample.Coupling=float(.222*(1.-Q));
            Sample.Distance=1.f;
            Sample.Hum=float(.47*(1.-Q));
            Sample.Field=float(.23*(1.-Q));
        }
        return Sample;
    }
};
