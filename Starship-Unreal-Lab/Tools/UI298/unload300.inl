// Native audit only. Start from the archived industrial fixture and save the actual arrival
// for the independent normal-client runs at both resolutions.
auto UnloadCheck=[&]() -> Map {
    FString Seed;
    if(!FFileHelper::LoadFileToString(Seed,*FPlatformMisc::GetEnvironmentVariable(TEXT("WF300_ORE_SEED"))))return {};
    auto Store=FWayfarerSaveStore::Fixture(R.FixtureDirectory/TEXT("save_unload300"));
    auto Start=FWayfarerSaveStore::Decode(Seed);
    if(!Store||!FWayfarerSession::Valid(Start))return {};
    Store->Load();if(!Store->Persist(Start))return {};
    FString BindingBytes;
    if(!FFileHelper::LoadFileToString(BindingBytes,*FPlatformMisc::GetEnvironmentVariable(TEXT("WF300_BINDINGS"))))return {};
    const auto Slots=A(M(Parse(BindingBytes),"motion"),"cargoSlots");if(Slots.Num()!=5)return {};
    FWayfarerCargo Cargo;
    for(int J=0;J<5;++J){
        const auto P=A(M(Slots[J]->AsObject(),"home"),"position");if(P.Num()!=3)return {};
        Cargo.Homes[J]=FVector3f(P[0]->AsNumber(),P[1]->AsNumber(),-P[2]->AsNumber());
    }
    FWayfarerGameplay Game(Start,Cargo,[&](const Map& D){return Store->Persist(D);},[](int Lo,int){return Lo==0?99:18;});
    Game.StellarEnabled=true;Game.Resume();Game.SetPresentationView(false,true);
    auto Drain=[&](){for(int J=0;J<4000&&Cargo.Busy();++J)Cargo.Tick(.05f,true);return !Cargo.Busy();};
    if(!Game.StartProcessing(Game.Session.ProcessingQuote())||!Drain()||!Game.ChooseDestination(TEXT("relay"))||!Game.SelectOrder(TEXT("bulk"))||
       !Game.Act(TEXT("accept"))||!Game.Act(TEXT("load"))||!Drain()||!Game.Travel())return {};
    for(int J=0;J<20000&&Game.Session.Dock().IsEmpty();++J)Game.TickNavigation(.05f,true);
    if(Game.Session.Dock()!=TEXT("relay"))return {};
    auto Arrival=Clone(Game.Session.Data());
    if(!Game.Act(TEXT("deliver"))||Cargo.PendingUnits()!=20||Cargo.RemainingTransfers()!=3)return {};
    const FVector3f Obstacle(6.44f,0,0);const auto Position=Cargo.RoverPosition;
    Cargo.Tick(.2f,true,&Obstacle);
    if(!Cargo.Waiting||Cargo.PendingUnits()!=20||Cargo.RoverPosition!=Position||Game.ActionAccessible(TEXT("accept"),FString())||
       Game.SelectOrder(TEXT("bulk"))||Game.Trade(Game.Session.Quote(TEXT("ore"),1,false))||Game.Travel())return {};
    auto OnBoard=[&](){int N=0;for(int J=0;J<5;++J)N+=Cargo.BayUnitsOnBoard(J);return N;};
    using Phase=FWayfarerCargo::EUnloadPhase;
    List Steps;int PreviousPending=20;TArray<int> Milestones={20};double Time=0;
    auto Record=[&](){Steps.Add(V(Make({{"s",Time},{"phase",int(Cargo.UnloadPhase())},{"remaining",Cargo.PendingUnits()},
        {"onBoard",OnBoard()},{"received",Cargo.ReceivedThisBatch()},{"slot",Cargo.Carrier.Index+1}})).Data);};
    Record();
    for(int J=0;J<90000&&Cargo.Busy();++J){
        const auto Old=Cargo.UnloadPhase();Cargo.Tick(.001f,true);Time+=.001;
        const int Pending=Cargo.PendingUnits();const auto Now=Cargo.UnloadPhase();
        if(Pending+Cargo.ReceivedThisBatch()!=20||Cargo.BayUnitsOnBoard(3)<4||
           (Now==Phase::FinalReturn)!=(Cargo.Busy()&&Cargo.FinalReturn()))return {};
        if(Pending!=PreviousPending){Milestones.Add(Pending);PreviousPending=Pending;}
        if(Old!=Now)Record();
    }
    if(Cargo.Busy()||Milestones!=TArray<int>({20,12,4,0})||OnBoard()!=4||Cargo.ReceivedThisBatch(0)!=8||
       Cargo.ReceivedThisBatch(1)!=8||Cargo.ReceivedThisBatch(3)!=4||!FWayfarerSession::Valid(Store->Load()))return {};
    return Make({{"arrival",Arrival},{"phaseSamples",Steps},{"unblockedSeconds",Time},{"waitPreservesCargo",true},{"relayRejectsActions",true}});
};
const Map Unload300=UnloadCheck();
if(!Unload300){UE_LOG(LogTemp,Error,TEXT("MAIN300 unload native trip failed"));return {};}
