// The K01 loading alley is 2.25 m clear. Turning circle: radius .96 m.
// Each store on the two sides is 1.40 x 1.50 m, arranged at a 2 m pitch.
// Reuse the ship's fork axis. Position is in the original game frame
// (longitudinal warehouse axis, vertical, fore-aft), in metres.
bool FWayfarerCargo::HasReceivingDock() const {
    return !CustomRig && Outbound && State && !Jobs.IsEmpty() &&
        In(S(M(State,"flight"),"dock"),{"haven","meadow","relay"});
}
FVector3f FWayfarerCargo::RackPosition(float T, bool Body) const {
    const int32 Slot=Jobs[0].Slot;
    const float Row=25.5f+2.f*(Slot/2);
    if(T>.70f){
        const float p=Clamp((4.9f-T)/4.2f);
        // Brake on the waterline of the selected bay before swinging the load.
        constexpr float r=.17f;
        const float x=(p<r?p*p/(2*r):p>1.f-r?1.f-r-FMath::Square(1.f-p)/(2*r):p-.5f*r)/(1.f-r);
        return {FMath::Lerp(6.44f,Row,x),-1.635f+(Body?0.f:.12f),0.f};
    }
    if(Body)return {Row,-1.635f,0.f};
    const float Lift=Smooth((.70f-T)/.77f);
    const float Extend=Smooth((-.48f-T)/1.13f);
    const float Seat=Smooth((-1.61f-T)/.39f);
    return {Row,-1.635f+.12f+.36f*Lift-.16f*Seat,(Slot%2==0?1.85f:-1.85f)*Extend};
}
float FWayfarerCargo::RackAngle(float T) const {
    return (Jobs[0].Slot%2==0?-90.f:90.f)*Smooth((.7f-T)/1.13f);
}
