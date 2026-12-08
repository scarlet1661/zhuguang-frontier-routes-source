// Injected in the isolated NullRHI commandlet only. Start with exactly the
// same game-written industrial campaign as the off-screen Shipping journey.
FString SeedBytes;
const auto SeedPath=FPlatformMisc::GetEnvironmentVariable(TEXT("WAYFARER_291_SEED"));
if(!Check(TEXT("load the known isolated ore campaign"),FFileHelper::LoadFileToString(SeedBytes,*SeedPath)&&F.Seed(FWayfarerSaveStore::Decode(SeedBytes))))return Finish();
auto Seat=[&](){F.G->Session.SmoothFlightCandidate=true;F.G->SetPresentationView(false,true);};
Seat();
const auto InitialQuote=F.G->Session.ProcessingQuote();
const int Job291=I(M(InitialQuote,"event"),"id"),Credits291=I(F.D(),"credits");
if(!Check(TEXT("four owned ore at haven cost 80 once"),I(F.Held("ore"),"units")==8 && F.G->StartProcessing(InitialQuote)&&!F.G->StartProcessing(InitialQuote)&&I(F.Held("ore"),"units")==4&&I(F.D(),"credits")==Credits291-80&&F.Drain()))return Finish();
if(!Check(TEXT("accept bulk freight with paid industrial order at factory"),F.G->ChooseDestination(TEXT("relay"))&&F.G->SelectOrder(TEXT("bulk"))&&F.G->Act(TEXT("accept"))&&F.G->Act(TEXT("load"))&&F.Drain()))return Finish();
int MaxLights=0,IntermediateRates=0,StablePairs=0;bool Relayed=false,Stopped=false,Cruise=false,Rest=false,Wide=false,Unique=true;
WFFlightVisuals::FState FX;
for(const FString Port:{FString(TEXT("relay")),FString(TEXT("haven"))}){
    if(!Check(TEXT("navigation starts without moving the fixture"),F.G->Travel()))return Finish();
    TMap<int,FVector3d> Prev;FVector3d PreviousShip=FVector3d::ZeroVector;
    for(int J=0;J<15000&&F.G->Session.Dock().IsEmpty();++J){
        F.G->TickNavigation(.05f,true);
        auto Space=WFFlightSpace::Read(*F.G);FX.Advance(Space,.05,true);
        TSet<int> Slots;for(const auto& L:Space.LaneLights)Slots.Add(L.Slot);
        Unique&=Space.Valid&&Slots.Num()==Space.LaneLights.Num()&&Slots.Num()<=WFFlightSpace::FSnapshot::LaneSlots;
        MaxLights=FMath::Max(MaxLights,Slots.Num());
        // Check physically fixed sections against port coordinates as the ship moves.
        TMap<int,FVector3d> Current;
        if(auto Loc=WFStellar::Find(Space.LocalContext)){
            for(auto L:Space.LaneLights){
                const FVector3d UE=F.G->NavigationRotation().RotateVector(L.FromShipCm)*.01;
                const auto Fixed=Space.ShipSystemMetres+Loc->Frame.Right*UE.Y+Loc->Frame.Up*UE.Z-Loc->Frame.Back*UE.X;
                const auto D=Fixed-Loc->Frame.Origin;const double Axial=-D.Dot(Loc->Frame.Back);
                Wide|=Axial>10000;
                Unique&=FMath::Abs(FMath::Sqrt(FMath::Square(D.Dot(Loc->Frame.Up))+FMath::Square(D.Dot(Loc->Frame.Right)))-300.)<.02;
                if(Prev.Contains(L.Slot)&&(Fixed-Prev[L.Slot]).Size()<.02&&(PreviousShip-Space.ShipSystemMetres).Size()>.1)++StablePairs;
                Current.Add(L.Slot,Fixed);
            }
        }
        Prev=MoveTemp(Current);PreviousShip=Space.ShipSystemMetres;
        Cruise|=FX.FlowRate>.99;if(Space.Transit.Phase==TEXT("cruise")&&FX.FlowRate>.01&&FX.FlowRate<.9)++IntermediateRates;
        Rest|=Space.Transit.Phase==TEXT("exit")&&FX.FlowRate<.001;
        if(!Relayed&&Space.Transit.Phase==TEXT("cruise")){
            if(!Check(TEXT("in-flight durable reopen keeps the same paid order"),F.Reload()&&I(F.Status(),"remaining")==2&&I(F.Status(),"id")==Job291))return Finish();
            Seat();F.G->Stop();for(int K=0;K<80;K++)F.G->TickNavigation(.05f,true);
            const auto At=WFFlightSpace::Read(*F.G);Stopped=At.MotionSpeedMps<.001;
            if(!Check(TEXT("player can resume after actual stellar stop"),Stopped&&F.G->Travel()))return Finish();
            Relayed=true;
        }
        if(F.G->Flight.SaveFailed)break;
    }
    if(!Check(TEXT("real docking at ")+Port,F.G->Session.Dock()==Port))return Finish();
    if(Port==TEXT("relay")){
        if(!Check(TEXT("freight delivered, one cycle remains, early collection refused"),F.G->Act(TEXT("deliver"))&&F.Drain()&&F.G->Session.Stage()==TEXT("settled")&&I(F.Status(),"remaining")==1&&!F.G->CollectProcessing(Job291)&&F.G->ChooseDestination(TEXT("haven"))))return Finish();
    }
}
Check(TEXT("fixed lane samples cover orbital space and reuse bounded unique slots"),Unique&&Wide&&StablePairs>100&&MaxLights>0);
Check(TEXT("cruise flow reaches full rate, slows through intermediate rates and stops on exit"),Cruise&&IntermediateRates>5&&Rest);
const int AfterFreight=I(F.D(),"credits");
if(!Check(TEXT("two arrivals enable one collection, four parts and durable original cost"),B(F.Status(),"canCollect")&&F.G->CollectProcessing(Job291)&&!F.G->CollectProcessing(Job291)&&F.Drain()&&F.Reload()&&I(F.Held("parts"),"units")==4&&I(F.Held("parts"),"cost")==326&&I(F.D(),"credits")==AfterFreight&&!B(F.Status(),"active")))return Finish();
Set(Stats,"maxLaneLights",MaxLights);Set(Stats,"worldAnchoredPairs",StablePairs);Set(Stats,"partialCruiseRateSteps",IntermediateRates);Set(Stats,"partsUnits",I(F.Held("parts"),"units"));Set(Stats,"partsCost",I(F.Held("parts"),"cost"));Set(Stats,"fee",80);Set(Stats,"job",Job291);
return Finish();
