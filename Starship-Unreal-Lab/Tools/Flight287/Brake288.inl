// Inserted only in the synthetic commandlet. Interrupt the ACTUAL loaded relay
// journey before docking; then send the same X and C commands as the player.
if(!BrakeObserved && R.Game->Flight.Docking && R.Game->Flight.Distance()<30 && R.Game->Flight.Speed>12){
    auto& LocalFlight=R.Game->Flight;
    const FVector3f Position0=LocalFlight.State.Position;
    Step();
    const FVector3f Start=LocalFlight.State.Position;
    const FVector3f Incoming=(Start-Position0).GetSafeNormal();
    const double Facing=Incoming.Dot(LocalFlight.Forward());
    const double StartSpeed=LocalFlight.Speed;
    R.Execute(TEXT("stop"));Step();
    const double First=(LocalFlight.State.Position-Start).Dot(Incoming);
    R.Execute(TEXT("stop"));
    for(int N=0;N<40 && LocalFlight.Speed>0;++N)Step();
    const FVector3f Travel=LocalFlight.State.Position-Start;
    const double Along=Travel.Dot(Incoming);
    const double Side=(Travel-Incoming*float(Along)).Size();
    const FVector3f Rest=LocalFlight.State.Position;
    for(int N=0;N<10;++N)Step();
    const bool Stopped=LocalFlight.State.Position==Rest && LocalFlight.Speed==0 && LocalFlight.State.Dock.IsEmpty();
    BrakeObserved=true;
    BrakeEvidence=Make({{"facingDotVelocity",Facing},{"inputSpeed",StartSpeed},{"first0_1sMetres",First},
        {"brakeDistanceM",Along},{"lateralDriftM",Side},{"stoppedUndocked",Stopped},{"expectedM",StartSpeed*StartSpeed/40.}});
    Check(TEXT("tested astern with live X, repeated X, and at rest without docking"),Stopped&&Facing<-.9);
    R.Execute(TEXT("travel"));
}
