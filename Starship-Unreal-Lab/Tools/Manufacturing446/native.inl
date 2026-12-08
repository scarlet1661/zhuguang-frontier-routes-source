    const FString Out=FPlatformMisc::GetEnvironmentVariable(TEXT("WF446_OUT"));
    auto Export=[&](const TCHAR* Name,const Map& D){FFileHelper::SaveStringToFile(Json(D),*(Out/Name),FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);};
    const auto Seed=Parse(Read(FPlatformMisc::GetEnvironmentVariable(TEXT("WF446_SEED"))));
    const auto Ready=Parse(Read(FPlatformMisc::GetEnvironmentVariable(TEXT("WF446_READY"))));
    FWayfarerManufacturingPanel P;
    if(!Check(TEXT("same accepted synthetic seed loads"),F.Seed(Seed)))return Finish();
    const int BeforeWrites=F.Writes;const auto Before=Json(F.D());const auto Disk=Read(F.Store->Path());
    auto View=P.Read(*F.G);Export(TEXT("browse.json"),View);
    Check(TEXT("browsing exposes current parts and fee but no post-payment number or write"),S(View,"phase")==TEXT("browse")&&B(View,"canAct")&&I(View,"parts")==4&&I(View,"fee")==150&&!Has(View,"afterCredits")&&F.Writes==BeforeWrites);
    const bool Preview=P.Preview(*F.G);View=P.Read(*F.G);Export(TEXT("quote.json"),View);P.Cancel();
    Check(TEXT("quote and cancel leave exact campaign and disk unchanged"),Preview&&I(View,"afterCredits")==9050&&!P.Confirm(*F.G)&&Json(F.D())==Before&&Read(F.Store->Path())==Disk&&F.Writes==BeforeWrites);
    P.Preview(*F.G);F.WriteOk=false;const bool Failed=!P.Confirm(*F.G);View=P.Read(*F.G);Export(TEXT("start-failed.json"),View);
    Check(TEXT("refused write retains quote and inline retry, money and materials unchanged"),Failed&&B(View,"quoted")&&S(View,"caption")==TEXT("重试制造")&&S(View,"feedback")==TEXT("保存失败，本次操作未生效。")&&Json(F.D())==Before&&Read(F.Store->Path())==Disk);
    F.WriteOk=true;const int CommitBefore=F.Writes;const bool Accepted=P.Confirm(*F.G);View=P.Read(*F.G);Export(TEXT("unloading.json"),View);
    Check(TEXT("retry commits once and repeat confirmation cannot create a second job"),Accepted&&!P.Confirm(*F.G)&&F.Writes==CommitBefore+1&&I(F.D(),"credits")==9050&&B(View,"active")&&!B(View,"quoted")&&!B(View,"canAct")&&S(View,"reason")==TEXT("搬运车归位后可操作。"));
    Check(TEXT("controller reload reads persisted work without reviving an old quote"),F.Drain()&&F.Reload()&&S(P.Read(*F.G),"phase")==TEXT("working")&&!P.Confirm(*F.G));
    Check(TEXT("outside haven the existing factory page can read remaining work"),F.G->ChooseDestination(TEXT("meadow"))&&F.Fly(TEXT("meadow"))&&I(P.Read(*F.G),"remaining")==1&&!B(P.Read(*F.G),"canAct"));Export(TEXT("away.json"),P.Read(*F.G));
    {FRun R(Root/TEXT("save_stale"));FWayfarerManufacturingPanel C;R.Seed(Seed);C.Preview(*R.G);const bool Changed=R.G->ChooseDestination(TEXT("meadow"));const int Writes=R.Writes;
        Check(TEXT("route change invalidates stale preview without submitting"),Changed&&!C.Confirm(*R.G)&&!B(C.Read(*R.G),"quoted")&&R.Writes==Writes);}
    {FRun R(Root/TEXT("save_readonly"));FWayfarerManufacturingPanel C;R.Seed(Seed);C.Preview(*R.G);R.G->Session.ReadOnly=true;const int Writes=R.Writes;
        View=C.Read(*R.G);Check(TEXT("read-only reason remains adjacent to a non-submitting action"),!B(View,"canAct")&&S(View,"reason")==TEXT("只读存档无法制造或安装。")&&!C.Confirm(*R.G)&&R.Writes==Writes);}
    {FRun R(Root/TEXT("save_missing"));FWayfarerManufacturingPanel C;R.Seed(Seed);const bool Sold=R.G->Trade(R.G->Session.Quote(TEXT("parts"),1,false))&&R.Drain();View=C.Read(*R.G);
        Check(TEXT("three parts displays real missing-material reason and hides projected balance"),Sold&&!B(View,"canAct")&&S(View,"reason")==TEXT("需要自备 4 U 工程配件。")&&!Has(View,"afterCredits")&&!C.Preview(*R.G));}
    if(!Check(TEXT("reuse accepted finished-module save rather than replaying another whole journey"),F.Seed(Ready)))return Finish();
    View=P.Read(*F.G);Export(TEXT("ready.json"),View);const int Job=I(View,"job");
    Check(TEXT("ready view gives one installation action with factory basis and no price charge"),S(View,"phase")==TEXT("ready")&&B(View,"canAct")&&I(View,"factoryCost")==472&&!Has(View,"fee")&&!P.Install(*F.G,Job+1));
    const auto PreFit=Json(F.D());F.WriteOk=false;const bool FitFailed=!P.Install(*F.G,Job);View=P.Read(*F.G);Export(TEXT("fit-failed.json"),View);
    Check(TEXT("installation failure offers inline retry and keeps ready object"),FitFailed&&S(View,"caption")==TEXT("重试安装")&&B(View,"canAct")&&Json(F.D())==PreFit);
    F.WriteOk=true;const int FitWrites=F.Writes;const bool Fit=P.Install(*F.G,Job);View=P.Read(*F.G);Export(TEXT("owned.json"),View);
    Check(TEXT("successful retry removes action and repeat input cannot charge or install twice"),Fit&&B(View,"owned")&&!Has(View,"action")&&!P.Install(*F.G,Job)&&F.Writes==FitWrites+1&&I(F.D(),"credits")==9050);
    const auto Rows=WFUILayout::ReadLedgerRows(*F.G);int Starts=0,Fits=0;bool RowValues=true;
    for(const auto& Row:Rows){if(Row.Kind==TEXT("module_start")){Starts++;RowValues&=Row.Caption==TEXT("委托制造 · 冷链组件")&&Row.CashDelta.IsSet()&&Row.CashDelta.GetValue()==-150;}
        if(Row.Kind==TEXT("module_fit")){Fits++;RowValues&=Row.Caption==TEXT("安装 · 冷链组件")&&Row.Cost.IsSet()&&Row.Cost.GetValue()==472&&Row.CashDelta.IsSet()&&Row.CashDelta.GetValue()==0;}}
    Check(TEXT("history names actual manufacturing entries and never presents basis as a second charge"),Starts==1&&Fits==1&&RowValues&&I(WFBusiness::Summary(F.D()),"manufacturingCost")==0);
    Check(TEXT("fresh controller after reopening shows permanent ownership without transient success notice"),F.Reload()&&B(FWayfarerManufacturingPanel().Read(*F.G),"owned")&&S(P.Read(*F.G),"feedback").IsEmpty());
    return Finish();
