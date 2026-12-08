Map RunOutlets293(AWayfarerGameRuntime& R,bool)
{
    List Cases;bool Passed=true;
    FString Native;
    if(!FFileHelper::LoadFileToString(Native,*FPlatformMisc::GetEnvironmentVariable(TEXT("WF316_INPUT"))))return {};
    const auto Flight=M(M(Parse(Native),"cold311"),"origin");
    if(!FWayfarerSession::Valid(Flight)||!S(M(Flight,"flight"),"dock").IsEmpty())return {};
    const FString Good=FWayfarerSaveStore::Encode(Flight);
    for(const FString Kind:{TEXT("new"),TEXT("primary"),TEXT("backup"),TEXT("corrupt"),TEXT("future")}){
        const auto Dir=R.FixtureDirectory/(TEXT("save_")+Kind);
        auto Store=FWayfarerSaveStore::Fixture(Dir);
        if(!Store||IFileManager::Get().DirectoryExists(*Dir))return {};
        IFileManager::Get().MakeDirectory(*Dir,true);
        const auto File=Store->Path(),Backup=File+TEXT(".bak");const bool New=Kind==TEXT("new"),Recovered=Kind==TEXT("backup");
        const bool Protected=Kind==TEXT("future")||Kind==TEXT("corrupt");
        const FString Primary=Kind==TEXT("primary")?Good:Kind==TEXT("future")?TEXT("{\"version\":999999}"):TEXT("{}");
        if(!New&&!FFileHelper::SaveStringToFile(Primary,*File))return {};
        if(Recovered&&!FFileHelper::SaveStringToFile(Good,*Backup))return {};
        TArray<uint8> Prior,PriorBackup,After,AfterBackup;
        if(!New&&!FFileHelper::LoadFileToArray(Prior,*File))return {};
        if(Recovered&&!FFileHelper::LoadFileToArray(PriorBackup,*Backup))return {};
        int Writes=0;FWayfarerCargo Cargo;
        auto Data=Store->Load();
        FWayfarerGameplay Game(Data,Cargo,[&](const Map& Candidate){++Writes;return Store->Persist(Candidate);});
        Game.Session.ReadOnly=Store->ReadOnly;
        const auto Title=WFStartMenu::Read(Game,*Store);const bool Quit=Game.PrepareExit();
        const FString Expected=New?TEXT("开始游戏"):Protected?TEXT("只读预览"):TEXT("继续航程");
        const bool Source=Protected?Store->LoadKind==TEXT("protected"):Store->LoadKind==Kind;
        const bool Unchanged=(New?!IFileManager::Get().FileExists(*File):(FFileHelper::LoadFileToArray(After,*File)&&After==Prior))&&
            (Recovered?(FFileHelper::LoadFileToArray(AfterBackup,*Backup)&&PriorBackup==AfterBackup):!IFileManager::Get().FileExists(*Backup));
        const bool Summary=Protected||New||Recovered?Title.ResumeLine.IsEmpty():Title.ResumeLine.StartsWith(TEXT("航向"));
        const int TitleWrites=Writes;
        Game.Resume();Game.Pause();
        const bool Ok=Title.Show&&Title.Action==Expected&&Title.DefaultToExit==Protected&&Source&&Summary&&
            Title.Warning.IsEmpty()==(!Protected&&!Recovered)&&Quit&&TitleWrites==0&&Unchanged&&!WFStartMenu::Read(Game,*Store).Show;
        Passed&=Ok;Cases.Add(V(Make({{"input",Kind},{"loadKind",Store->LoadKind},{"action",Title.Action},{"context",Title.ResumeLine},
            {"reason",Title.Warning},{"defaultExit",Title.DefaultToExit},{"writes",TitleWrites},{"unchanged",Unchanged},{"passed",Ok}})).Data);
    }
    return Make({{"passed",Passed},{"readOnlyProjection",true},{"receipts",List()},{"cases",Cases}});
}
