"""Show exactly the recovery point that passed the native reader. No save format change."""
def install(change, read, unit):
    change("SaveStore.cpp",
        ('if(!IFileManager::Get().FileExists(*FilePath))return TEXT("");return Read(FilePath,Text)?Digest(Text):TEXT("unreadable");',
         '''if(!IFileManager::Get().FileExists(*FilePath)){
#if PLATFORM_WINDOWS
    if(GetFileAttributesW(*FilePath)!=INVALID_FILE_ATTRIBUTES)return TEXT("unreadable");
    const DWORD Error=GetLastError();
    if(Error!=ERROR_FILE_NOT_FOUND && Error!=ERROR_PATH_NOT_FOUND)return TEXT("unreadable");
#endif
    return TEXT("");
}
return Read(FilePath,Text)?Digest(Text):TEXT("unreadable");'''),
        ('if(Read(FilePath,Text)){auto Header=Parse(Text);',
         '''// A blocked or oversized file has no trustworthy identity. Never treat
// that sentinel as an empty slot or use it to authorise a later swap.
if(Token==TEXT("unreadable") || (!Token.IsEmpty() && (!Read(FilePath,Text) || Digest(Text)!=Token))){
    ReadOnly=true;StatusCode=TEXT("unavailable");LoadKind=TEXT("protected");
    Warning=TEXT("暂时无法读取进度。请检查存档和访问权限后重新进入。");
    return FWayfarerSession::Initial();
}
if(!Token.IsEmpty()){auto Header=Parse(Text);'''),
        ('Warning=TEXT("已载入最近一份完整备份，原文件保留。");',
         '''Warning=Backup.Time>FDateTime::MinValue()
    ? FString::Printf(TEXT("已核验备份    %s UTC"),*Backup.Time.ToString(TEXT("%Y-%m-%d  %H:%M:%S")))
    : FString(TEXT("已核验备份    保存时间未知"));'''),
        ('bool OldValid=Exists&&Read(FilePath,OldText)&&Decode(OldText).IsValid();',
         '''if(Exists==Token.IsEmpty() || (Exists&&(!Read(FilePath,OldText)||Digest(OldText)!=Token))){
    StatusCode=TEXT("other");Warning=TEXT("存档有变动，请重新启动载入进度。");return false;
}
bool OldValid=Exists&&Decode(OldText).IsValid();'''),
        ('if(OldValid&&!MoveFileExW(*Backup,*(FilePath+TEXT(".bak")),MOVEFILE_REPLACE_EXISTING|MOVEFILE_WRITE_THROUGH))Warning=TEXT("进度已保存；上一份备份保留在独立备份文件中。");',
         '''if(OldValid){
    // Only the optional rotation remains. A successful payment cannot be
    // reported as failed merely because the rotating file is protected.
    const FString Rotation=FilePath+TEXT(".bak");
    FString Prior;
    const bool CanRotate=!IFileManager::Get().FileExists(*Rotation)
        || (Read(Rotation,Prior)&&!Future(Parse(Prior)));
    if(!CanRotate||!MoveFileExW(*Backup,*Rotation,MOVEFILE_REPLACE_EXISTING|MOVEFILE_WRITE_THROUGH)){
        StatusCode=TEXT("backup_kept");Warning=TEXT("进度已保存，上一份备份已单独保留。");
    }
}'''))
    change("ClientHUD.cpp",
        ('void DrawTitle(const WFStartMenu::FSnapshot& State){',
         '''void DrawTitle(const WFStartMenu::FSnapshot& Projected){
auto State=Projected;
const auto& Archive325=*Runtime->Save;
const bool FromBackup325=Archive325.LoadKind==TEXT("backup")&&!State.DefaultToExit;
if(FromBackup325){
    const auto& Captain325=*Runtime->Game;
    const FString Bay325=Captain325.Session.Dock();
    FString Place325=TEXT("航行中");
    if(!Bay325.IsEmpty())Place325=WFEconomy::PortName(Bay325)+TEXT(" · 已停靠");
    else if(!Captain325.Flight.Destination.IsEmpty())Place325=TEXT("航向")+WFEconomy::PortName(Captain325.Flight.Destination);
    State.Warning=Archive325.Warning;
    State.ResumeLine=Place325+FString::Printf(TEXT("     账户 %d CR     货舱 %d U"),
        WFData::I(Captain325.Session.Data(),"credits"),int32(WFView::CargoOnboard(*Runtime->Game)));
    State.Action=TEXT("从备份继续");
}else if(State.DefaultToExit){
    State.ResumeLine=TEXT("预览从初始状态开始，不会保存");
}'''),
        ('FString Status=Runtime->Player&&Runtime->Player->Seated?TEXT("驾驶座"):State.ResumeLine;',
         '''FString Status=(!FromBackup325&&!State.DefaultToExit&&Runtime->Player&&Runtime->Player->Seated)
    ? TEXT("驾驶座") : State.ResumeLine;'''))
