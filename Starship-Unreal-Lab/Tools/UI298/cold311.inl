// Test host only. Replay both outcomes from the same saved, in-flight pump fault.
auto ColdBranches311=[&]() -> Map {
    const Map Original=Clone(Initial);
    ON_SCOPE_EXIT{Initial=Original;};
    auto Check=[&](bool Good,const TCHAR* Point){
        if(!Good)UE_LOG(LogTemp,Error,TEXT("WF311 %s: %s, %s"),Point,*R.Game->Message,*Json(R.Game->Session.Data()));
        return Good;
    };
    if(!Fixture(TEXT("cold311_origin")))return {};
    auto& Seed=*R.Game;
    Seed.SetPresentationView(false,true);
    Seed.Feet=FVector3f(0,0,5.9);
    if(!Check(Seed.ChooseDestination(TEXT("relay"))&&Seed.EngineerCommand(TEXT("hire"))&&Seed.EngineerCommand(TEXT("assist"))&&
        Seed.SelectOrder(TEXT("medical"))&&Seed.Act(TEXT("accept"))&&Seed.Act(TEXT("load")),TEXT("load medical contract")))return {};
    for(int J=0;J<3000&&Seed.Cargo.Busy();++J)Seed.TickCargo(.05f,true);
    if(!Check(!Seed.Cargo.Busy()&&Seed.Travel(),TEXT("depart for relay")))return {};
    for(int J=0;J<10000&&!WFCold::Broken(Seed.Session.Data())&&Seed.Session.Dock().IsEmpty();++J)Seed.TickNavigation(.05f,true);
    if(!Check(WFCold::Broken(Seed.Session.Data())&&S(M(Seed.Session.Data(),"voyage"),"event")==TEXT("pump")&&
        Seed.CheckpointNavigation(),TEXT("pump fault checkpoint")))return {};
    Initial=Clone(Seed.Session.Data());
    const auto Fork=Json(Initial);
    List Branches;
    for(bool Crew:{false,true}){
        if(!Fixture(Crew?TEXT("cold311_crew"):TEXT("cold311_player")))return {};
        auto& G=*R.Game;
        if(!Check(Json(G.Session.Data())==Fork,TEXT("identical fork")))return {};
        G.Feet=FVector3f(0,0,5.9);G.SetPresentationView(false,true);
        if(!G.Flight.Cruise&&!Check(G.Travel(),TEXT("resume navigation")))return {};
        List Frames;
        auto Note=[&](const TCHAR* Event){
            auto D=G.Session.Data(),V0=M(D,"voyage");auto UI=WFRepairUI::Read(G);
            Frames.Add(V(Make({{"event",FString(Event)},{"dock",G.Session.Dock()},{"panel",G.Panel},{"seated",G.Seated},
                {"auto",G.Flight.Cruise},{"broken",WFCold::Broken(D)},{"temperatureC",N(V0,"temperature")},{"quality",N(V0,"quality")},
                {"step",I(V0,"step")},{"materialCr",I(V0,"parts")},{"cashCr",I(D,"credits")},{"spare",B(D,"spare")},
                {"plan",UI.Plan},{"crew",UI.Engineer},{"next",UI.Next}})).Data);
        };
        auto WalkTo=[&](FVector3f Feet){
            G.Feet=Feet;
            R.Player->SetActorLocation(AWayfarerMechanisms::Unity(Feet.X,Feet.Y,Feet.Z)+FVector(0,0,92),false,nullptr,ETeleportType::TeleportPhysics);
        };
        auto Open=[&](const FString& Station){G.ClosePanel();WalkTo(FWayfarerGameplay::Stations().FindChecked(Station));return G.OpenPanel(Station);};
        Note(TEXT("fault-at-helm"));G.SetPresentationView(false,false);
        R.Player->Seated=false;R.Player->SetExternal(false);WalkTo(FVector3f(0,0,4.3f));
        if(!Crew){
            const TCHAR* Actions[]={TEXT("diagnose"),TEXT("isolate"),TEXT("spare"),TEXT("replace"),TEXT("retest")};
            for(const TCHAR* Action:Actions){
                auto At=WFRepair::Station(Action);
                if(!Check(!At.IsEmpty()&&Open(At)&&G.ActionAccessible(Action,At),Action))return {};
                if(FString(Action)==TEXT("replace")){
                    const FString Path=R.Save->Path();FString Before,After;const FString State=Json(G.Session.Data());
                    if(!FFileHelper::LoadFileToString(Before,*Path))return {};
                    {
                        TUniquePtr<IFileHandle> Lock(FPlatformFileManager::Get().GetPlatformFile().OpenWrite(*(Path+TEXT(".lock")),false,false));
                        if(!Check(Lock.IsValid()&&!G.Act(Action,At),TEXT("refuse player replacement")))return {};
                    }
                    if(!Check(Json(G.Session.Data())==State&&FFileHelper::LoadFileToString(After,*Path)&&After==Before,TEXT("failed write keeps part and money")))return {};
                    Note(TEXT("replace-write-failed"));
                    if(!Check(G.CheckpointNavigation(),TEXT("retry checkpoint")))return {};
                }
                if(!Check(G.Act(Action,At),Action))return {};
                Note(Action);
                G.ClosePanel();
            }
        }else{
            auto Tick=[&](){
                R.UpdateEngineer(.05f);
                if(R.Engineer){auto Feet=R.Engineer->Feet();R.Ship->Advance(.05f,nullptr,&Feet);}
                G.TickNavigation(.05f,true);
            };
            bool Authorized=false;int LastStep=-1;bool HadSpare=false;
            for(int J=0;J<5000&&WFCold::Broken(G.Session.Data());++J){
                Tick();auto D=G.Session.Data(),Job=M(M(D,"engineer"),"job");const int Step=I(M(D,"voyage"),"step");
                if(Step!=LastStep||B(D,"spare")!=HadSpare){Note(TEXT("crew-progress"));LastStep=Step;HadSpare=B(D,"spare");}
                if(!Authorized&&S(Job,"phase")==TEXT("permission")){
                    Note(TEXT("authorization-required"));
                    if(!Check(Open(TEXT("crew"))&&G.EngineerCommand(TEXT("parts")),TEXT("grant one pump budget")))return {};
                    Note(TEXT("material-authorized"));Authorized=true;G.ClosePanel();WalkTo(FVector3f(0,0,4.3f));
                }
                if(G.EngineerSaveFailed)break;
            }
            if(!Check(Authorized&&!G.EngineerSaveFailed&&!WFCold::Broken(G.Session.Data()),TEXT("crew completes physical repair")))return {};
        }
        G.ClosePanel();G.Feet=FVector3f(0,0,5.9);G.SetPresentationView(false,true);Note(TEXT("back-at-helm"));
        if(!Check(!WFCold::Broken(G.Session.Data())&&I(M(G.Session.Data(),"voyage"),"parts")==120,TEXT("one pump fitted")))return {};
        if(G.Session.Dock().IsEmpty()&&!G.Flight.Cruise&&!G.Flight.Docking&&!Check(G.Travel(),TEXT("resume after repair")))return {};
        for(int J=0;J<20000&&G.Session.Dock().IsEmpty();++J)G.TickNavigation(.05f,true);
        Note(TEXT("arrived"));
        if(!Check(G.Session.Dock()==TEXT("relay")&&G.Act(TEXT("deliver")),TEXT("settle repaired cargo")))return {};
        Note(TEXT("paid"));auto Data=G.Session.Data();const auto Receipt=Clone(M(Data,"receipt"));
        auto Reload=FWayfarerSaveStore::Fixture(R.FixtureDirectory/(Crew?TEXT("save_cold311_crew"):TEXT("save_cold311_player")));
        if(!Check(Reload&&Equal(V(Reload->Load()).Data,V(Data).Data)&&!G.Session.Allowed(TEXT("deliver")),TEXT("persisted settlement")))return {};
        Branches.Add(V(Make({{"actor",Crew?"engineer":"player"},{"frames",Frames},{"receipt",Receipt},{"contract",G.Session.ContractId()}})).Data);
    }
    return Make({{"branches",Branches},{"origin",Clone(Initial)},{"sameFault",true},{"syntheticSaveOnly",true}});
};
auto Cold311=ColdBranches311();
if(!Cold311)return {};
