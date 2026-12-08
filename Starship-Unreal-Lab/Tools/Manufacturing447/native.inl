    const FString Out=FPlatformMisc::GetEnvironmentVariable(TEXT("WF446_OUT"));
    auto Export=[&](const TCHAR* Name,const Map& D){FFileHelper::SaveStringToFile(Json(D),*(Out/Name),FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);};
    const auto Seed=Parse(Read(FPlatformMisc::GetEnvironmentVariable(TEXT("WF446_SEED"))));
    const auto Ready=Parse(Read(FPlatformMisc::GetEnvironmentVariable(TEXT("WF446_READY"))));
    FWayfarerManufacturingPanel P;
    if(!Check(TEXT("accepted synthetic seed opens"),F.Seed(Seed)))return Finish();
    if(!Check(TEXT("one manufacture and real unloading completes at haven without another voyage"),P.Preview(*F.G)&&P.Confirm(*F.G)&&F.Drain()))return Finish();
    auto View=P.Read(*F.G);Export(TEXT("working-haven.json"),View);
    auto Working=WFBusiness::Summary(F.D());Export(TEXT("summary-working.json"),Working);
    Check(TEXT("M8 haven idle rover has two remaining arrivals and no install"),S(View,"phase")==TEXT("working")&&I(View,"remaining")==2&&!B(View,"canAct")&&S(View,"reason")==TEXT("组件制造中。"));
    Check(TEXT("M12 summary actually retains 472 factory cost before installation"),I(Working,"manufacturingCost")==472&&I(M(Working,"ongoing"),"investment")==0);
    {FRun R(Root/TEXT("save_readonly"));FWayfarerManufacturingPanel C;if(!Check(TEXT("read-only seed opens"),R.Seed(Seed)))return Finish();R.G->Session.ReadOnly=true;
        View=C.Read(*R.G);Export(TEXT("readonly.json"),View);Check(TEXT("M8 protected session uses real disabled action"),!B(View,"canAct")&&S(View,"reason")==TEXT("只读存档无法制造或安装。"));}
    {FRun R(Root/TEXT("save_missing"));FWayfarerManufacturingPanel C;if(!Check(TEXT("missing parts derived by actual one-unit sale"),R.Seed(Seed)&&R.G->Trade(R.G->Session.Quote(TEXT("parts"),1,false))&&R.Drain()))return Finish();
        View=C.Read(*R.G);Export(TEXT("missing-parts.json"),View);Check(TEXT("M8 missing-material snapshot is three actual parts"),I(View,"parts")==3&&!B(View,"canAct")&&S(View,"reason")==TEXT("需要自备 4 U 工程配件。"));}
    {FRun R(Root/TEXT("save_ready_cargo"));FWayfarerManufacturingPanel C;if(!Check(TEXT("ready cargo derived by actual purchase"),R.Seed(Ready)&&R.G->Trade(R.G->Session.Quote(TEXT("parts"),1,true))&&R.Drain()))return Finish();
        View=C.Read(*R.G);Export(TEXT("ready-with-cargo.json"),View);Check(TEXT("M8 completed module remains in factory when hold is not empty"),S(View,"phase")==TEXT("ready")&&!B(View,"canAct")&&S(View,"reason")==TEXT("请先清空货舱。")&&I(View,"factoryCost")==472);}
    {FRun R(Root/TEXT("save_contract"));FWayfarerManufacturingPanel C;if(!Check(TEXT("contract snapshot follows real accept"),R.Seed(Ready)&&R.G->SelectOrder(TEXT("bulk"))&&R.G->Act(TEXT("accept"))))return Finish();
        View=C.Read(*R.G);Export(TEXT("active-contract.json"),View);Check(TEXT("M8 active contract blocks completed-module installation"),!B(View,"canAct")&&S(View,"reason")==TEXT("请先完成当前委托。"));}
    if(!Check(TEXT("accepted ready save and one actual install"),F.Seed(Ready)&&P.Install(*F.G,I(P.Read(*F.G),"job"))))return Finish();
    const auto Installed=WFBusiness::Summary(F.D());Export(TEXT("summary-installed.json"),Installed);
    Check(TEXT("M12 actual summary moves 472 into ongoing investment without another debit"),I(Installed,"manufacturingCost")==0&&I(M(Installed,"ongoing"),"investment")==472&&I(F.D(),"credits")==9050);
    return Finish();
