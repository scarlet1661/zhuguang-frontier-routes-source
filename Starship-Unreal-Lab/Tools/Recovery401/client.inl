// Fixed synthetic campaign only; no OS input. Normal gameplay commands, one
// actual high-risk shipment, two processes. Tick speed is explicitly reported.
Map Recovery401(AWayfarerGameRuntime& R,AWayfarerCharacter& Pilot)
{
    auto& G=*R.Game;auto& S0=G.Session;auto* PC=Cast<APlayerController>(Pilot.Controller);
    auto* HUD=PC?Cast<AWayfarerClientHUD>(PC->GetHUD()):nullptr;if(!HUD)return {};
    static int Stage=0,Warm=0;static bool Pending=false;static List Images;
    static Map Loaded;static int Cash=0,Total=0;static FString Name,Before;
    auto Result=[&](bool OK){return Make({{"passed",OK},{"normalEntry",ActionsDone},{"samples",Images},
        {"loadedState",Loaded},{"finalState",Clone(S0.Data())},{"simulationStep",1./30.},{"manualHelmTest",false}});};
    auto Fail=[&](const TCHAR* What){Check(What,false);return Result(false);};
    auto Click=[&](const TCHAR* Id){return HUD->ClickAuditButton(Id);};
    if(!ActionsDone){
        Loaded=Clone(S0.Data());
        if(!Click(TEXT("title:resume")))return Fail(TEXT("normal start menu resumes independent voyage"));
        ActionsDone=true;Pilot.SetExternal(true);G.SetPresentationView(true,false);G.Feet=FVector3f(1.3,.08,1.4);
        if(Phase==120){
            if(S0.Dock()!=TEXT("haven")||!S0.AtFreightStopover()||WFDriveDamage::Capacity(S0.Data(),true)!=1.)return Fail(TEXT("second process restores paid repair and undelivered cargo"));
            if(!G.Travel())return Fail(TEXT("repaired hauler resumes original delivery"));Stage=20;
        }
        return {};
    }
    // Waiting at a quote does not advance flight or its pending state.
    if(Stage<6||Stage==20||Stage==21)R.Simulate(1.f/30.f);
    R.Cabin->Apply(G,1.f/30.f,R.Ship->GetExtension());R.RefreshInput();
    if(G.Flight.SaveFailed)return Fail(TEXT("unexpected navigation save failure"));
    if(Stage==0){
        if(!G.ChooseDestination(TEXT("mine_surface"))||!G.SelectOrder(TEXT("mine_food"))||!G.Act(TEXT("accept"))||!G.Act(TEXT("load")))return Fail(TEXT("sign high-risk eight-unit food shipment at Qinghe"));
        if(I(M(M(S0.Data(),"contract_terms"),"security"),"tier")!=3)return Fail(TEXT("actual high-risk contract tier"));Stage=1;return {};
    }
    if(Stage==1){if(G.Cargo.Busy())return {};if(!G.Travel())return Fail(TEXT("depart after loading and rover return"));Stage=2;return {};}
    if(Stage==2){
        if(WFSecurity::Phase(S0.Data())!=TEXT("decision"))return {};
        R.Execute(TEXT("encounter:escape"));
        const auto Transfer=M(M(S0.Data(),"flight"),"stellar_transfer");
        // The fixture deliberately holds its ship for the incoming shot. Damage
        // uses the ordinary projectile/hull intersection, never an injected wound.
        if(!S0.CommitStellarPilot(Transfer,3.)||!S0.CommitStellarPilot(Transfer,1.)||WFDriveDamage::Capacity(S0.Data(),true)>=1.)return Fail(TEXT("high-risk projectile physically damages starboard drive"));
        Stage=3;return {};
    }
    if(Stage==3){
        if(WFSecurity::Phase(S0.Data())!=TEXT("await"))return {};
        if(!G.Travel()||G.ReturnSelection!=TEXT("mine_surface"))return Fail(TEXT("damaged return offers original consignment destination"));
        G.ReturnSelection=TEXT("haven");if(!G.Travel())return Fail(TEXT("choose haven without delivering freight"));Stage=4;return {};
    }
    if(Stage==4){
        if(S0.Dock().IsEmpty())return {};
        if(S0.Dock()!=TEXT("haven")||!S0.AtFreightStopover()||S0.Allowed(TEXT("deliver")))return Fail(TEXT("intermediate haven berth preserves contract cargo"));
        if(!Press(Pilot,EKeys::F2)||!Click(TEXT("yard:quote:right")))return Fail(TEXT("actual dock workbench opens scoped yard quote"));
        Cash=I(S0.Data(),"credits");Total=I(WFYard::Quote(S0.Data(),WFYard::Preview(S0.Data(),true,true)),"total");
        Name=TEXT("highrisk-yard-quote");Stage=6;Warm=0;return {};
    }
    if(Stage==7){
        const auto Path=R.Save->Path();FString Disk,After;FFileHelper::LoadFileToString(Disk,*Path);Before=Json(S0.Data());
        HANDLE Lock=CreateFileW(*(Path+TEXT(".lock")),GENERIC_READ|GENERIC_WRITE,0,nullptr,OPEN_ALWAYS,FILE_ATTRIBUTE_NORMAL,nullptr);
        if(Lock==INVALID_HANDLE_VALUE)return Fail(TEXT("lock only isolated save for yard refusal"));
        const bool Clicked=Click(TEXT("yard:confirm"));CloseHandle(Lock);FFileHelper::LoadFileToString(After,*Path);
        if(!Clicked||Disk!=After||Json(S0.Data())!=Before)return Fail(TEXT("refused yard save changes no cash goods or hull"));
        Name=TEXT("yard-save-failed");Stage=8;Warm=0;return {};
    }
    if(Stage==9){
        if(!Click(TEXT("yard:confirm")))return Fail(TEXT("same quote can retry at its original action"));
        const auto D=S0.Data(),Hull=M(D,"ship_drive");int Count=0;for(const auto& Row:A(M(D,"economy"),"ledger"))Count+=S(Row->AsObject(),"kind")==TEXT("yard_repair");
        if(I(D,"credits")!=Cash-Total||WFDriveDamage::Capacity(D,true)!=1.||B(M(Hull,"starboard_drive"),"breached")||Count!=1||Click(TEXT("yard:confirm")))return Fail(TEXT("retry charges once and fully repairs selected side"));
        Name=TEXT("yard-restored");Stage=10;Warm=0;return {};
    }
    if(Stage==20){
        if(S0.Dock().IsEmpty())return {};
        if(S0.Dock()!=TEXT("mine_surface")||!G.Act(TEXT("deliver")))return Fail(TEXT("same consignment reaches original mining destination"));
        Stage=21;return {};
    }
    if(Stage==21){
        if(G.Cargo.Busy())return {};
        if(S0.Stage()!=TEXT("settled")||G.Act(TEXT("deliver"))||WFDriveDamage::Capacity(S0.Data(),true)!=1.)return Fail(TEXT("settlement and repair survive entire delivery once"));
        if(!Press(Pilot,EKeys::F2)||!Click(TEXT("账本")))return Fail(TEXT("settlement ledger opens"));
        Name=TEXT("highrisk-settled");Stage=22;Warm=0;return {};
    }
    if(Stage==6||Stage==8||Stage==10||Stage==22){
        if(++Warm<18)return {};
        if(!Pending){Images.Add(V(Make({{"file",Name+TEXT(".png")},{"state",Clone(S0.Data())}})).Data);ShotPath=Directory/(Name+TEXT(".png"));FScreenshotRequest::RequestScreenshot(ShotPath,true,false);Pending=true;return {};}
        if(IFileManager::Get().FileSize(*ShotPath)<=1024){if(Warm<200)return {};return Fail(TEXT("recovery401 screenshot timeout"));}
        Pending=false;
        if(Stage==10||Stage==22){if(!G.PrepareExit())return Fail(TEXT("completed voyage segment durably saved"));return Result(true);}
        ++Stage;Warm=0;
    }
    return {};
}
