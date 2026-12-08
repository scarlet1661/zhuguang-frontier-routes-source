    const FString Out=FPlatformMisc::GetEnvironmentVariable(TEXT("WF451_OUT"));
    auto Export=[&](const TCHAR* Name,const Map& D){return FFileHelper::SaveStringToFile(Json(D),*(Out/Name),FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);};
    const auto Phase=FPlatformMisc::GetEnvironmentVariable(TEXT("WF451_PHASE"));
    if(Phase==TEXT("core")){
        Export(TEXT("core.json"),Make({{"freight",WFReliabilityAudit::Freight()},{"transport",WFTransportAudit::Run()},{"farm",WFFarmTradeAudit::Run()},{"mine",WFMineTradeAudit::Run()},{"repair",WFRepairAudit::Run()},{"crew",WFEngineerAudit::Run()}}));return Finish();
    }
    const auto* Ship=WFVessel::Find(TEXT("snowowl_c03"),1,false);if(!Check(TEXT("prototype definition available without playable selection"),Ship&&!WFVessel::Find(TEXT("snowowl_c03"),1)))return Finish();
    TArray<FWayfarerCargoTrack> Routes;
    List RouteData;
    for(int J=0;J<4;++J){
        const float X=-600+J*250;FWayfarerCargoTrack T;
        auto K=[&](float Time,FVector3f Box,FVector3f Rover,float Lift,float Gate,float Door){FWayfarerCargoKey Key;Key.Time=Time;Key.CaseCm=Box;Key.RoverCm=Rover;Key.LiftCm=Lift;Key.GateCm=Gate;Key.Door=Door;T.Keys.Add(Key);};
        K(-2,FVector3f(200+J*200,-1900,-260),FVector3f(200+J*200,-1900,-260),-260,0,0);
        K(0,FVector3f(0,-1800,-248),FVector3f(0,-1800,-260),-260,0,0);
        K(4,FVector3f(0,-450,-248),FVector3f(0,-450,-260),-260,100,1);
        K(6,FVector3f(0,-450,-18),FVector3f(0,-450,-30),-30,100,1);
        K(8,FVector3f(X,-350,-18),FVector3f(X,-350,-30),-30,100,1);
        K(10+J*.5f,FVector3f(X,-100,-30),FVector3f(X,-250,-30),-30,100,1);
        Routes.Add(T);List Keys;for(auto A:T.Keys)Keys.Add(V(Make({{"time",A.Time},{"caseCm",Array({A.CaseCm.X,A.CaseCm.Y,A.CaseCm.Z})},{"roverCm",Array({A.RoverCm.X,A.RoverCm.Y,A.RoverCm.Z})}})).Data);RouteData.Add(V(Make({{"slot",J},{"keys",Keys}})).Data);
    }
    Export(TEXT("synthetic-routes.json"),Make({{"prototypeOnly",true},{"geometryApproved",false},{"coordinateSpace","ship-local UE centimetres"},{"routes",RouteData}}));
    const auto Seed=Parse(Read(FPlatformMisc::GetEnvironmentVariable(TEXT("WF451_SEED"))));
    if(Phase==TEXT("reopen")){
        auto Expected=Parse(Read(Out/TEXT("transaction-final.json")));
        Check(TEXT("second process keeps factory inventory and exact wallet ledger"),F.G->Session.IsValid()&&Json(F.D())==Json(Expected)&&I(M(WFShipbuilding::Book(F.E()),"job"),"units")==3);
        Check(TEXT("second process reconstructs four bay cargo from persistent ownership without saving paths"),F.Cargo.ConfigureVessel(*Ship,32,Routes,F.D())&&F.Cargo.Visible.Num()==4&&F.Cargo.Visible[3].Units==1&&!Has(F.D(),"cargo_routes"));
        auto Q=F.G->Session.ShipbuildingQuote(TEXT("supply"),1,1);
        Check(TEXT("reopened campaign can deposit last part and complete custom unload"),F.G->ConfirmShipbuilding(Q)&&F.Drain()&&F.Cargo.ReceivedThisBatch()==1&&I(F.Held("parts"),"units")==0&&I(M(WFShipbuilding::Book(F.E()),"job"),"units")==4);
        Export(TEXT("reopened.json"),F.D());return Finish();
    }
    auto Populate=[&](int U){auto D=Clone(Seed),E=M(D,"economy");Set(D,"stage","available");Set(D,"loaded",0);Set(E,"ledger",Array());for(auto G:WFEconomy::Goods(E))Set(M(E,"hold"),TCHAR_TO_UTF8(*G),Make({{"units",0},{"cost",0},{"quality",100.}}));Set(M(E,"hold"),"parts",Make({{"units",U},{"cost",U*37},{"quality",100.}}));return D;};
    auto Empty=Populate(0),Full=Populate(32);
    auto Fingerprint=[](const FWayfarerCargo& C){List Homes,Units;for(auto P:C.Homes)Homes.Add(V(Array({P.X,P.Y,P.Z})).Data);for(int J=0;J<C.Visible.Num();++J)Units.Add(V(C.BayUnitsOnBoard(J)).Data);return Json(Make({{"homes",Homes},{"units",Units},{"busy",C.Busy()},{"jobs",C.RemainingTransfers()},{"pending",C.PendingUnits()},{"revision",C.Revision},{"rover",Array({C.RoverPosition.X,C.RoverPosition.Y,C.RoverPosition.Z})},{"carrier",Array({C.CarrierPosition.X,C.CarrierPosition.Y,C.CarrierPosition.Z})}}));};
    FWayfarerCargo C;
    if(!Check(TEXT("four physical eight-unit bays bind one-time centimetre conversion"),C.ConfigureVessel(*Ship,32,Routes,Empty)&&C.Homes.Num()==4&&C.Homes[0].Equals(FVector3f(-1,-.3f,-6),.0001f)&&C.SlotCapacity(2)==8))return Finish();
    auto Before=Fingerprint(C);bool Invalid=true;
    {auto Bad=Routes;Bad[1].Keys[2].Time=Bad[1].Keys[1].Time;Invalid&=!C.ConfigureVessel(*Ship,32,Bad,Empty)&&Fingerprint(C)==Before;}
    {auto Bad=Routes;Bad[2].Keys[1].RoverCm.X+=1;Invalid&=!C.ConfigureVessel(*Ship,32,Bad,Empty)&&Fingerprint(C)==Before;}
    {auto Bad=Routes;Bad[0].Keys.Last().Door=2;Invalid&=!C.ConfigureVessel(*Ship,32,Bad,Empty)&&Fingerprint(C)==Before;}
    {auto Bad=Routes;Bad[0].Keys[2].CaseCm.X=std::numeric_limits<float>::quiet_NaN();Invalid&=!C.ConfigureVessel(*Ship,32,Bad,Empty)&&Fingerprint(C)==Before;}
    Invalid&=!C.ConfigureVessel(*Ship,33,Routes,Empty)&&!C.ConfigureVessel(*Ship,32,Routes,Populate(33))&&!C.Sync(Populate(33))&&!C.Enqueue(Empty,Populate(33))&&Fingerprint(C)==Before;
    Check(TEXT("invalid timing coordinates door capacity and overfill reject atomically"),Invalid);
    Check(TEXT("32U loading schedules four real transfers"),C.Enqueue(Empty,Full)&&C.RemainingTransfers()==4&&C.PendingUnits()==32);
    Before=Fingerprint(C);Check(TEXT("busy layout change cannot teleport moving cargo"),!C.ConfigureVessel(*Ship,32,Routes,Empty)&&Fingerprint(C)==Before);
    C.Tick(.1f,false);Check(TEXT("boarding pause holds actual cargo trajectory"),Fingerprint(C)==Before);
    auto Crew=C.RoverPosition;C.Tick(.1f,true,&Crew);Check(TEXT("occupied origin prevents spawning or advancing rover"),C.Waiting&&Fingerprint(C)==Before&&!C.RoverVisible);
    List Trace;bool Finite=true;int Frames=0;
    auto Tick=[&](){C.Tick(.05f,true);Finite&=!C.RoverPosition.ContainsNaN()&&!C.CarrierPosition.ContainsNaN();if(Frames++%10==0)Trace.Add(V(Make({{"time",Frames*.05},{"phase",int(C.UnloadPhase())},{"pending",C.PendingUnits()},{"busy",C.Busy()},{"received",C.ReceivedThisBatch()},{"rover",Array({C.RoverPosition.X,C.RoverPosition.Y,C.RoverPosition.Z})}})).Data);};
    for(int J=0;J<4000&&C.Busy();++J)Tick();bool Packed=!C.Busy()&&Finite;for(int J=0;J<4;++J)Packed&=C.BayVisible[J]&&C.Visible[J].Units==8&&!C.Visible[J].Upper;
    Check(TEXT("continuous loading fills all four bays including third full-height bay"),Packed&&C.Received.IsEmpty()&&!C.RoverVisible&&!C.BoardingOpen);
    Check(TEXT("32U unload schedules all four bays"),C.Enqueue(Full,Empty)&&C.PendingUnits()==32);
    for(int J=0;J<1000&&C.UnloadPhase()!=FWayfarerCargo::EUnloadPhase::LoadedTrip;++J)Tick();
    Check(TEXT("gripping removal does not count cargo received"),C.UnloadPhase()==FWayfarerCargo::EUnloadPhase::LoadedTrip&&C.PendingUnits()==32&&C.ReceivedThisBatch()==0);
    Before=Fingerprint(C);Crew=C.RoverPosition;C.Tick(.1f,true,&Crew);Check(TEXT("crew obstruction freezes loaded movement and clears on next free tick"),C.Waiting&&Fingerprint(C)==Before);Tick();Check(TEXT("clearing obstruction resumes same transfer"),!C.Waiting&&Fingerprint(C)!=Before);
    for(int J=0;J<4000&&!(C.FinalReturn()&&C.PendingUnits()==0);++J)Tick();
    Check(TEXT("last received load still blocks departure until empty rover parks"),C.Busy()&&C.FinalReturn()&&C.PendingUnits()==0&&C.ReceivedThisBatch()==32);
    Before=Fingerprint(C);C.Tick(.1f,false);Check(TEXT("last return also respects boarding pause"),Before==Fingerprint(C));
    for(int J=0;J<4000&&C.Busy();++J)Tick();
    Check(TEXT("all unloading ends at park with four distinct receipts and empty bays"),!C.Busy()&&C.Received.Num()==4&&C.ReceivedThisBatch()==32&&C.RoverPosition.Equals(FVector3f(-18,-2.6f,0),.001f)&&!C.BoardingOpen);
    Check(TEXT("warehouse must be cleared before rebinding assets"),!C.ConfigureVessel(*Ship,32,Routes,Empty));C.ClearWarehouse();Check(TEXT("safe idle rebind remains possible"),C.ConfigureVessel(*Ship,32,Routes,Empty));
    Export(TEXT("transfer-trace.json"),Make({{"syntheticGeometry",true},{"frames",Trace},{"sampleStepSeconds",.5}}));
    if(!Check(TEXT("real independent campaign and custom cargo configured"),F.Seed(Seed)&&F.Cargo.ConfigureVessel(*Ship,32,Routes,F.D())))return Finish();
    auto Q=F.G->Session.ShipbuildingQuote(TEXT("supply"),4,0);const auto Original=Json(F.D()),Disk=Read(F.Store->Path());F.WriteOk=false;
    Check(TEXT("shipyard refusal does not create custom transfer or consume materials"),!F.G->ConfirmShipbuilding(Q)&&Json(F.D())==Original&&Read(F.Store->Path())==Disk&&!F.Cargo.Busy());F.WriteOk=true;
    Check(TEXT("one retry supplies once through custom runtime and blocks departure"),F.G->ConfirmShipbuilding(Q)&&F.Cargo.Busy()&&!F.G->ConfirmShipbuilding(Q)&&!F.G->Travel()&&F.Drain()&&F.Cargo.ReceivedThisBatch()==4);
    Q=F.G->Session.ShipbuildingQuote(TEXT("return"),1,1);
    Check(TEXT("withdrawing one stored part uses same four-bay queue and conserves cost"),F.G->ConfirmShipbuilding(Q)&&F.Drain()&&I(F.Held("parts"),"units")==1&&I(F.Held("parts"),"cost")+I(M(WFShipbuilding::Book(F.E()),"job"),"input_cost")==322);
    Export(TEXT("transaction-final.json"),F.D());
    // Use the actual installed cargo library, actors and Pawn collision in NullRHI.
    const bool PreviousClient=GIsClient;GIsClient=true; // LoadMap must not start a listen server in a commandlet.
    UWorld* PreviousWorld=GWorld;auto Instance=NewObject<UGameInstance>(GEngine);Instance->AddToRoot();Instance->InitializeStandalone();
    ON_SCOPE_EXIT {if(auto W=Instance->GetWorld()){W->BeginTearingDown();W->EndPlay(EEndPlayReason::Quit);Instance->Shutdown();W->DestroyWorld(false);GEngine->DestroyWorldContext(W);}Instance->RemoveFromRoot();GWorld=PreviousWorld;GIsClient=PreviousClient;};
    FString LoadError;if(!Check(TEXT("native world loads for dynamic cargo assets"),GEngine->LoadMap(*Instance->GetWorldContext(),FURL(nullptr,TEXT("/Game/Wayfarer/Maps/WayfarerPlay"),TRAVEL_Absolute),nullptr,LoadError)))return Finish();
    auto World=Instance->GetWorld();auto Visual=World->SpawnActor<AWayfarerCargoPresentation>();Visual->BindingData=Read(FPaths::ProjectDir()/TEXT("SourceData/runtime-cargo-bindings.json"));
    if(!Check(TEXT("existing assets support four-bay presentation without a K01 mechanism actor"),Visual->InitializeBindings()&&Visual->ConfigureVessel(*Ship,32,Routes,Empty)))return Finish();
    Visual->Enqueue(Empty,Full);bool Contacts=true;int VisualFrames=0;
    auto VisualTick=[&](){Visual->Advance(.1f,true);int Expected=Visual->Model.Received.Num()+(Visual->Model.RoverVisible?38:0)+(Visual->Model.HasCarrier()&&Visual->Model.CarrierVisible?1:0);for(bool V0:Visual->Model.BayVisible)Expected+=V0?1:0;Contacts&=Visual->CollisionCount()==Expected;++VisualFrames;};
    for(int J=0;J<3000&&Visual->Model.Busy();++J)VisualTick();
    bool Overlap=true;for(auto P:Visual->Model.Homes){TArray<FOverlapResult> Hits;World->OverlapMultiByChannel(Hits,AWayfarerMechanisms::Unity(P.X,P.Y+.3f,P.Z),FQuat::Identity,ECC_Pawn,FCollisionShape::MakeSphere(5));Overlap&=Hits.ContainsByPredicate([&](const FOverlapResult& H){return H.GetActor()==Visual;});}
    TArray<UTextRenderComponent*> Texts;Visual->GetComponents(Texts);int FullLabels=0;for(auto T:Texts)FullLabels+=T->Text.ToString()==TEXT("8 U / 8 U");
    Check(TEXT("four reused physical bays block Pawn at correct coordinates and show 8U capacity"),!Visual->Model.Busy()&&Overlap&&FullLabels==4&&Contacts);
    auto BadVisual=Populate(33);Set(BadVisual,"secured",!B(Full,"secured"));Visual->Sync(BadVisual);Visual->Enqueue(Full,BadVisual);
    TArray<UTextRenderComponent*> AfterReject;Visual->GetComponents(AfterReject);
    Check(TEXT("invalid visual state leaves existing cargo components and transfer queue unchanged"),AfterReject==Texts&&!Visual->Model.Busy()&&Visual->Model.Visible[0].Units==8);
    Visual->Enqueue(Full,Empty);for(int J=0;J<3000&&Visual->Model.Busy();++J)VisualTick();
    Check(TEXT("native unload follows custom path with correct contact lifecycle"),!Visual->Model.Busy()&&Visual->Model.ReceivedThisBatch()==32&&Contacts&&Visual->CollisionCount()==4);
    Visual->ClearWarehouse();Check(TEXT("clearing warehouse removes all received collision components"),Visual->CollisionCount()==0);
    Export(TEXT("presentation.json"),Make({{"passed",Contacts&&Overlap&&FullLabels==4},{"frames",VisualFrames},{"labels8of8",FullLabels},{"collisionOverlap",Overlap},{"gpuVerified",false},{"syntheticGeometry",true}}));Visual->Destroy();
    return Finish();
