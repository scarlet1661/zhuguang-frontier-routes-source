    auto Console=[](FRun& Run){
        Run.G->External=false;Run.G->Seated=false;Run.G->Feet=FWayfarerGameplay::Stations().FindChecked(TEXT("engineering"));
        return Run.G->OpenPanel(TEXT("engineering"));
    };
    auto Press=[](FRun& Run,const FString& Id){
        const int Key=WFView::Actions(*Run.G,Run.G->Panel).IndexOfByKey(Id);
        return Key>=0&&Key<5&&Run.G->Act(Id,Run.G->Panel);
    };
    auto Work=[](FRun& Run,int Frames){for(int N0=0;N0<Frames;++N0)Run.G->TickDrivePatch(.1);};
    auto Job=[&](){return M(M(F.D(),"ship_drive"),"field_job");};
    if(!Check(TEXT("injured physical terminal shows missing kit without an executable repair"),Console(F)&&
        WFView::Terminal(*F.G,TEXT("engineering")).Contains(TEXT("缺抢修包"))&&!Press(F,TEXT("drive_starboard"))))return Finish();
    F.Remote();
    {
        // Isolate alternate market conditions from the voyage which gets reopened below.
        const auto Probe=Clone(F.D()), Economy=M(Probe,"economy");
        Set(Probe,"credits",0);
        const auto Haven=M(M(Economy,"stocks"),"haven");
        Set(Haven,"parts",1);
        auto Marked=[&](){return WFDriveDamage::ShowKitSupply(Probe,TEXT("haven"));};
        Check(TEXT("damaged empty ship sees a supplier even with no money"),Marked());
        Set(M(M(Economy,"stocks"),"relay"),"parts",1);
        Check(TEXT("stocked relay can supply a kit without a repair yard"),WFDriveDamage::ShowKitSupply(Probe,TEXT("relay")));
        Check(TEXT("mine and unknown port are not spare suppliers"),!WFDriveDamage::ShowKitSupply(Probe,TEXT("mine_surface"))&&
            !WFDriveDamage::ShowKitSupply(Probe,TEXT("unknown")));
        Set(Haven,"parts",0);Check(TEXT("sold-out port has no supply badge"),!Marked());
        Set(Haven,"parts",1);Set(Economy,"repair_kits",1);Check(TEXT("onboard cabinet kit hides the supply badge"),!Marked());
        Set(Economy,"repair_kits",0);Set(Economy,"kit_issued",true);Check(TEXT("issued kit hides the supply badge"),!Marked());
        Set(Economy,"kit_issued",false);Set(M(M(Probe,"ship_drive"),"starboard_drive"),"patched",true);
        Check(TEXT("field-patched drive no longer calls for supplies"),!Marked());
        Set(Probe,"ship_drive",WFDriveDamage::Healthy());Check(TEXT("healthy ship has no emergency supply badge"),!Marked());
    }
    if(!Check(TEXT("buy a kit at current port price"),F.G->Session.BuyRepairKit(F.G->Session.RepairKitQuote()).Ok))return Finish();
    const auto WithKit=Clone(F.D());
    FRun Issued(Root/TEXT("save_issued"));
    if(!Check(TEXT("issued piece funds job with cabinet empty"),Issued.Seed(WithKit)&&
        Issued.G->Session.MoveRepairKit(true).Ok&&I(Issued.E(),"repair_kits")==0&&Console(Issued)&&Press(Issued,TEXT("drive_starboard"))&&
        !Issued.G->Session.MoveRepairKit(false).Ok))return Finish();
    Work(Issued,20);
    if(!Check(TEXT("hand piece stays in hand until installation"),B(Issued.E(),"kit_issued")&&Console(Issued)&&Press(Issued,TEXT("drive_bypass"))))return Finish();
    Work(Issued,40);
    Check(TEXT("hand piece consumed once with no cabinet or credit debit"),!B(Issued.E(),"kit_issued")&&I(Issued.E(),"repair_kits")==0&&
        I(Issued.D(),"credits")==I(WithKit,"credits")&&S(A(Issued.E(),"ledger").Last()->AsObject(),"source")==TEXT("issued"));

    // Reach exactly zero via ordinary trade at the actual prices in this save.
    const auto Goods=WFEconomy::Goods(F.E());
    TArray<int32> Basket;Basket.Init(0,Goods.Num());
    TFunction<bool(int,int,int)> Budget=[&](int Index,int Units,int Funds){
        if(Funds==0)return true;
        if(Index==Goods.Num()||!Units)return false;
        const auto& Good=Goods[Index];
        const int Max=WFEconomy::CanTrade(F.E(),F.G->Session.Dock(),Good,true)?FMath::Min(Units,WFEconomy::Stock(F.E(),F.G->Session.Dock(),Good)):0;
        for(int Qty=0;Qty<=Max;++Qty){
            const int Price=Qty?WFEconomy::TradeTotal(F.E(),F.G->Session.Dock(),Good,Qty,true):0;
            if(Price>Funds)break;
            Basket[Index]=Qty;if(Budget(Index+1,Units-Qty,Funds-Price))return true;
        }
        Basket[Index]=0;return false;
    };
    if(!Check(TEXT("find actual priced cargo for zero-credit test"),Budget(0,WFEconomy::Capacity(F.E()),I(F.D(),"credits"))))return Finish();
    for(int Index=0;Index<Goods.Num();++Index)if(Basket[Index]){
        if(!Check(TEXT("spend via trade quote ")+Goods[Index],F.G->Trade(F.G->Session.Quote(Goods[Index],Basket[Index],true))&&F.Drain()))return Finish();
    }
    if(!Check(TEXT("legal zero balance ship departs with one kit"),I(F.D(),"credits")==0&&F.G->ChooseDestination(TEXT("haven"))&&
        F.G->Travel()&&F.G->Session.Dock().IsEmpty()&&I(F.E(),"repair_kits")==1))return Finish();
    const double Damage=WFDriveDamage::Capacity(F.D(),true);
    Check(TEXT("remote repair forbidden"),!F.G->Act(TEXT("drive_starboard"),TEXT("engineering")));
    if(!Check(TEXT("physical console reserves the last cabinet kit at zero credits"),Console(F)&&Press(F,TEXT("drive_starboard"))&&
        I(F.E(),"repair_kits")==1&&!F.G->Session.MoveRepairKit(true).Ok))return Finish();
    const int Prior=F.Writes;
    F.G->Paused=true;Work(F,30);F.G->Paused=false;
    F.G->Feet=FWayfarerGameplay::Stations().FindChecked(TEXT("life"));Work(F,30);
    Console(F);Work(F,30);F.G->ClosePanel();Work(F,19);
    Check(TEXT("paused, away and terminal-open intervals do not advance work"),F.Writes==Prior&&S(Job(),"phase")==TEXT("isolate"));
    Work(F,1);
    if(!Check(TEXT("only damaged side goes offline at isolation; reload retains phase"),WFDriveDamage::Capacity(F.D(),true)==0.&&
        WFDriveDamage::Capacity(F.D(),false)==1.&&F.Reload()&&S(Job(),"phase")==TEXT("isolated")))return Finish();
    if(!Check(TEXT("explicit manual bypass once"),Console(F)&&Press(F,TEXT("drive_bypass"))&&!Press(F,TEXT("drive_bypass"))))return Finish();
    Work(F,39);
    const auto Before=Json(F.D()),Disk=Read(F.Store->Path());const int Writes=F.Writes;
    F.WriteOk=false;Work(F,100);
    if(!Check(TEXT("failed installation retains stock, credit, hull, ledger and disk without a write loop"),F.G->DrivePatchSaveFailed&&
        Json(F.D())==Before&&Read(F.Store->Path())==Disk&&F.Writes==Writes+1))return Finish();
    F.WriteOk=true;
    if(!Check(TEXT("retry saved from physical terminal"),Console(F)&&Press(F,TEXT("drive_retry"))))return Finish();
    const auto Side=M(M(F.D(),"ship_drive"),"starboard_drive");
    const auto Last=A(F.E(),"ledger").Last()->AsObject();
    Check(TEXT("one kit consumed and half of lost output recovered; breach remains"),I(F.E(),"repair_kits")==0&&
        !B(F.E(),"kit_issued")&&I(F.D(),"credits")==0&&S(Last,"kind")==TEXT("kit_install")&&S(Last,"source")==TEXT("cabinet")&&
        I(Last,"delta")==0&&B(Side,"breached")&&B(Side,"patched")&&FMath::IsNearlyEqual(WFDriveDamage::Capacity(F.D(),true),(1.+Damage)/2.,1.e-10)&&
        WFDriveDamage::Capacity(F.D(),false)==1.&&!WFDriveDamage::HasFieldJob(F.D()));
    const auto FinalLedger=Json(F.E());
    Check(TEXT("completed repair is not stackable"),Console(F)&&!Press(F,TEXT("drive_starboard"))&&!Press(F,TEXT("drive_retry"))&&Json(F.E())==FinalLedger);
    Set(Stats,"before",Damage);Set(Stats,"patched",WFDriveDamage::Capacity(F.D(),true));Set(Stats,"creditsAfter",I(F.D(),"credits"));
    return Finish();
