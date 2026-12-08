// Included only in the isolated editor commandlet.
List Rates292;
for(const float Dt : {1.f/120.f, 1.f/60.f, 1.f/30.f, .1f}){
    for(const float StartYaw : {-3.12f, 3.12f}){
        FWayfarerFlight Flight;
        const auto Pad=Flight.Port(TEXT("relay"));
        Flight.Destination=TEXT("relay");
        Flight.State.SceneContext=Flight.Destination;
        Flight.State.Position=Pad+FVector3f(0,0,-121);
        Flight.State.Dock.Empty();Flight.Docking=true;Flight.State.Yaw=StartYaw;
        Flight.Persist=[](const auto&,bool){return true;};
        double Peak=0;int Steps=0;bool Direction=true,Aligned=true;
        while(Flight.State.Dock.IsEmpty()&&++Steps<4000){
            const float Before=Flight.State.Yaw;
            Flight.Tick(Dt,true);
            const double Turn=FMath::FindDeltaAngleRadians(Before,Flight.State.Yaw);
            Peak=FMath::Max(Peak,FMath::Abs(Turn)/Dt);
            Direction &= FMath::Abs(Flight.State.Yaw)<=FMath::Abs(Before)+1e-6;
            if(Flight.Distance()<89)Aligned &= FMath::Abs(Flight.State.Yaw)<.0011;
        }
        Check(TEXT("rate, shortest turn and aligned before crossing the mouth"),
            Peak>.64&&Peak<.6501&&Direction&&Aligned&&Flight.State.Dock==TEXT("relay"));
        Rates292.Add(V(Make({{"dt",Dt},{"startYaw",StartYaw},{"peakRadPerSec",Peak},{"steps",Steps}})).Data);
    }
}
