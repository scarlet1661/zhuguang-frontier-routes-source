// Measure two poses against the navigation samples that produced them,
// not against Slate or the render loop. Some frames have no simulation tick.
struct Navigation402:Motion {
    double Stamp=-1.,StationaryTime=0.;
    void At(const Gauge& G,double Clock,double DisplayDelta){
        if(!G.Valid || !(Clock>=0.) || !(DisplayDelta>0.)){
            *this={};return;
        }
        if(Stamp<0. || Clock<Stamp || Clock-Stamp>.35){
            *this={};
            Stamp=Clock;
            Started=true;
            Previous=G.ToStop;
            return;
        }
        if(Clock==Stamp){
            StationaryTime+=DisplayDelta;
            if(StationaryTime>.35)*this={};
            return;
        }
        StationaryTime=0.;
        const double Step=Clock-Stamp;
        Stamp=Clock;
        Sample(G,Step);
    }
};
