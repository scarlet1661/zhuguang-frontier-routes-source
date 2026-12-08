// In-memory setup for a new synthetic campaign. The Shipping client persists
// the resulting state through its regular isolated save store before spawning.
FWayfarerCargo Cargo;
for(int I=0;I<5;++I)Cargo.Homes[I]=FVector3f(0,0,-I*1.5f);
FWayfarerGameplay G(FWayfarerSession::Initial(),Cargo,[](const Map&){return true;},[](int Lo,int){return Lo==0?99:18;});
G.StellarEnabled=true;
G.Flight.ConfigureSurfacePorts({WFSurface::AgriculturalProfile(),WFSurface::MiningProfile()},
    [](FVector3f A,FVector3f B){return !A.ContainsNaN()&&!B.ContainsNaN();});
G.Resume();
auto Remote=[&](){G.External=true;G.Seated=false;G.ClosePanel();G.Feet=FVector3f(1.3f,.08f,1.4f);};
auto Advance=[&](TFunctionRef<bool()> Reached){
    for(int I=0;I<25000&&!Reached()&&!G.Flight.SaveFailed;++I)G.TickNavigation(.05f,true);
    return Reached()&&!G.Flight.SaveFailed;
};
Remote();
if(!G.ChooseDestination(TEXT("agri_surface"))||!G.Travel()||!Advance([&](){return G.Session.Dock()==TEXT("agri_surface");})){
    Error=TEXT("fixture could not reach food supplier");return false;
}
Remote();G.Session.DriveDamageCandidate=true;G.Session.SmoothFlightCandidate=true;
if(!G.ChooseDestination(TEXT("mine_surface"))||!G.SelectOrder(TEXT("mine_food"))||!G.Act(TEXT("accept"))||!G.Act(TEXT("load"))){
    Error=TEXT("fixture could not sign or load food");return false;
}
for(int I=0;I<3000&&Cargo.Busy();++I)G.TickCargo(.1f,true);
if(!G.Travel()||!Advance([&](){return WFSecurity::Phase(G.Session.Data())==TEXT("decision");})||!G.Session.ChooseEscape()){
    Error=TEXT("fixture could not reach interception");return false;
}
auto Transfer=[&](){return M(M(G.Session.Data(),"flight"),"stellar_transfer");};
if(!G.Session.CommitStellarPilot(Transfer(),3.)||!G.Session.CommitStellarPilot(Transfer(),1.)||
    !Advance([&](){return WFSecurity::Phase(G.Session.Data())==TEXT("await");})||G.Session.ReturnPorts().Num()!=2){
    Error=TEXT("fixture could not reach damaged return choice");return false;
}
Initial=Clone(G.Session.Data());
