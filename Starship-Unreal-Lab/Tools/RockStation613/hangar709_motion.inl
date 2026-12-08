// Included only in the isolated copy of Advance, after the Ready guard.
static int64 PoseWrites709=0;
static bool Tested709=false;
FString AuditId709;
if(!Tested709 && FParse::Param(FCommandLine::Get(),TEXT("WayfarerCanopy657")) &&
   FParse::Value(FCommandLine::Get(),TEXT("WayfarerAuditId="),AuditId709)){
    Tested709=true;
    const auto SavedFlight=FlightPosition;
    const auto SavedApertures=Apertures;
    TMap<USceneComponent*,FVector> SavedPositions;
    TArray<FString> Failures;
    int32 Checks=0,PortsChecked=0;
    auto Expect=[&](bool Ok,const FString& Label){++Checks;if(!Ok)Failures.Add(Label);};
    for(const auto& Value:Hangars){
        const auto H=Value->AsObject();
        for(const auto& Leaf:H->GetArrayField(TEXT("leaves"))){
            if(auto* N=Resolve(Leaf->AsString()))SavedPositions.Add(N,N->GetRelativeLocation());
        }
        if(auto* N=Resolve(H->GetStringField(TEXT("warehouse"))))SavedPositions.Add(N,N->GetRelativeLocation());
    }
    int64 IdleWrites=0;
    for(const auto& Value:Hangars){
        const auto H=Value->AsObject();
        const FString Id=H->GetStringField(TEXT("port"));
        auto* Root=Resolve(H->GetStringField(TEXT("root")));
        auto* Warehouse=Resolve(H->GetStringField(TEXT("warehouse")));
        const auto& Leaves=H->GetArrayField(TEXT("leaves"));
        Expect(Root&&Warehouse&&Leaves.Num()==4,Id+TEXT(" bindings"));
        if(!Root||!Warehouse||Leaves.Num()!=4)continue;
        ++PortsChecked;
        auto Gate=[&](double Offset,const FString& Label){
            int32 Index=0;
            for(const auto& Leaf:Leaves){
                const FString Name=Leaf->AsString();
                auto* N=Resolve(Name);
                const FVector Expected=Rest[Name]+FVector(0,(Index%2?Offset:-Offset),0);
                Expect(N&&N->GetRelativeLocation().Equals(Expected,.01),Id+TEXT(" ")+Label+TEXT(" ")+Name);
                ++Index;
            }
        };
        auto Height=[&](double Z,const FString& Label){
            Expect(FMath::Abs(Warehouse->GetRelativeLocation().Z-Z)<.01,Id+TEXT(" ")+Label);
        };
        FlightPosition=Port(Id)+FVector(38000,0,0);
        Advance(2.f,Id,nullptr,false);
        Advance(.25f,FString(),nullptr,false);
        Gate(0,TEXT("closed at 380 m"));
        FlightPosition.X-=1;
        Advance(.25f,FString(),nullptr,false);
        Gate(147.68,TEXT("opens inside boundary"));
        FlightPosition.X+=2;
        Advance(.125f,FString(),nullptr,false);
        Gate(39.76,TEXT("reverses before full open"));
        FlightPosition.X-=2;
        Advance(2.f,FString(),nullptr,false);
        Gate(1420,TEXT("fully open"));
        Advance(2.f,Id,nullptr,false);
        Gate(0,TEXT("docking closes all leaves"));
        const FVector Feet=Root->GetComponentTransform().TransformPosition(FVector(0,2300,90));
        Advance(.25f,Id,&Feet,false);
        Height(247.5,TEXT("person enters"));
        Advance(.125f,Id,nullptr,false);
        Height(123.75,TEXT("person leaves while opening"));
        Advance(1.f,Id,&Feet,true);
        Advance(.5f,Id,nullptr,true);
        Height(550,TEXT("loading holds door after person exits"));
        Advance(.5f,Id,&Feet,false);
        Height(550,TEXT("person holds door after loading ends"));
        Advance(1.f,Id,nullptr,false);
        Height(0,TEXT("closes after both clear"));
        const int64 Start=PoseWrites709;
        for(int32 I=0;I<40;++I)Advance(1.f/60,Id,nullptr,false);
        IdleWrites+=PoseWrites709-Start;
    }
    Expect(PortsChecked==3&&SavedPositions.Num()==15,TEXT("all three hangars"));
    Expect(IdleWrites==0,TEXT("idle position writes"));
    FlightPosition=SavedFlight;
    Apertures=SavedApertures;
    for(const auto& Pair:SavedPositions)Pair.Key->SetRelativeLocation(Pair.Value);
    auto Report=MakeShared<FJsonObject>();
    Report->SetBoolField(TEXT("passed"),Failures.IsEmpty());
    Report->SetNumberField(TEXT("checks"),Checks);
    Report->SetNumberField(TEXT("ports"),PortsChecked);
    Report->SetNumberField(TEXT("steadyFrames"),PortsChecked*40);
    Report->SetNumberField(TEXT("steadyPositionWrites"),IdleWrites);
    TArray<TSharedPtr<FJsonValue>> Errors;
    for(const auto& S:Failures)Errors.Add(MakeShared<FJsonValueString>(S));
    Report->SetArrayField(TEXT("failures"),Errors);
    FString Json;
    FJsonSerializer::Serialize(Report,TJsonWriterFactory<>::Create(&Json));
    const FString File=FPaths::ProjectDir()/TEXT("Automation/Verification")/(TEXT("save_package_")+AuditId709)/TEXT("door-motion.json");
    FFileHelper::SaveStringToFile(Json,*File);
}
