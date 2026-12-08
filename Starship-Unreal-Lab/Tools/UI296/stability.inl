public:
Map Measure296(){
    auto& G=*Runtime->Game;
    if(!G.ChooseDestination(TEXT("relay"))||!G.Travel())return Make({{"error","fixture departure failed"}});
    G.Seated=true;G.External=false;Tab=TEXT("route");Rebuild();
    Map Out=Make();
    const uint64 InitialBuilds=Builds;
    TArray<double> RefreshUs;
    for(int I=0;I<660;++I){
        const double Start=FPlatformTime::Seconds();
        RefreshStructure();
        const double Us=(FPlatformTime::Seconds()-Start)*1.e6;
        if(I>=60)RefreshUs.Add(Us);
    }
    RefreshUs.Sort();
    Set(Out,"refreshSamples",RefreshUs.Num());Set(Out,"refreshP50Us",RefreshUs[299]);
    Set(Out,"refreshP95Us",RefreshUs[569]);Set(Out,"refreshP99Us",RefreshUs[593]);
    Set(Out,"unexpectedRebuilds",int32(Builds-InitialBuilds));
    auto S=WFUI225::Read(G);S.DynamicVisible=true;S.Docked=false;S.Cold=false;
    S.Eta=-1;S.Guide.Valid=true;S.ModeId=TEXT("manual");S.Segment=TEXT("approach");
    List Counts;
    for(int Screen=0;Screen<3;++Screen){
        auto W=SNew(SWayfarerInstrument225).Font(Font).Index(Screen);
        auto V0=S;W->Update(V0);
        int Redraws=0;
        for(int I=1;I<=600;++I){
            V0.Guide.RightDegrees=I*.1;V0.Pitch=I*.1;V0.Progress=I/600.;V0.Speed=30.+I*.02;
            Redraws+=W->Update(V0);
        }
        Counts.Add(V(Redraws).Data);
        if(Screen==1){V0.Fault=!V0.Fault;Set(Out,"faultTintInvalidates",W->Update(V0));}
        if(Screen==2){
            V0.Cold=true;V0.Temperature=8.0;W->Update(V0);V0.Temperature=8.01;
            Set(Out,"overheatTintInvalidates",W->Update(V0));
            V0.Ramp=TEXT("展开");Set(Out,"rampInvalidates",W->Update(V0));
        }
    }
    Set(Out,"turnUpdates600",Counts);
    int Switches=0;
    for(double Distance:{400.,1500.}){
        int32 Lod=WFFlightVisuals::SelectBuoyLOD(Distance,INDEX_NONE);
        for(int I=0;I<240;++I){
            const int32 Next=WFFlightVisuals::SelectBuoyLOD(Distance+(I%2?-.5:.5),Lod);
            Switches+=Next!=Lod;Lod=Next;
        }
    }
    Set(Out,"buoyJitterSwitches",Switches);
    Set(Out,"buoyCrossingsPassed",WFFlightVisuals::SelectBuoyLOD(413,0)==1&&WFFlightVisuals::SelectBuoyLOD(387,1)==0&&
        WFFlightVisuals::SelectBuoyLOD(1546,1)==2&&WFFlightVisuals::SelectBuoyLOD(1454,2)==1&&
        WFFlightVisuals::SelectBuoyLOD(100,2)==0&&WFFlightVisuals::SelectBuoyLOD(3000,0)==2&&WFFlightVisuals::SelectBuoyLOD(6001,1)==INDEX_NONE);
    const FString Before=Json(G.Session.Data());
    const auto Rows=WFUILayout::ReadLedgerRows(G,MAX_int32);
    const bool SourceValid=Rows.Num()==A(M(G.Session.Data(),"economy"),"ledger").Num()&&
        Rows.Num()>0&&Rows[0].EntryIndex==Rows.Num()-1&&WFUILayout::ReadLedgerRows(G,0).IsEmpty();
    bool Costs=false;
    for(auto& Row:Rows)if(Row.Kind==TEXT("processing_collect")&&Row.Cost.IsSet()&&Row.Cost.GetValue()==326)Costs=true;
    Set(Out,"ledgerProjection",SourceValid&&Costs&&Before==Json(G.Session.Data()));
    return Out;
}
