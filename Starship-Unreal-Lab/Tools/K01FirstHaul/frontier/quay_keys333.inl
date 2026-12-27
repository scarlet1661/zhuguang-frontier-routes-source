// Remember a navigation focus only while the same dock sheet is rebuilt.
TMap<FString,TWeakPtr<SButton>> DockKeys333;
FString DockSheet333,RequestedKey333;
void CaptureKey333(){
    if(Bench!=EBench::Dock||DockSheet333!=DockSection||!Runtime.IsValid()||!Runtime->Game||
       Runtime->Game->Paused||!Runtime->Game->Panel.IsEmpty()){
        RequestedKey333.Reset();
    }else if(RequestedKey333.IsEmpty()&&FSlateApplication::IsInitialized()){
        const auto current=FSlateApplication::Get().GetUserFocusedWidget(0);
        if(current.IsValid())for(const auto& kv:DockKeys333){
            const auto button=kv.Value.Pin();
            if(!button.IsValid()||button.Get()!=current.Get())continue;
            const auto cause=button->HasUserFocus(0);
            if(cause.IsSet()&&cause.GetValue()!=EFocusCause::Mouse)RequestedKey333=kv.Key;
            break;
        }
    }
    DockKeys333.Reset();
    DockSheet333=DockSection;
}
void RestoreKey333(){
    if(RequestedKey333.IsEmpty())return;
    const auto key=MoveTemp(RequestedKey333);
    RequestedKey333.Reset();
    if(Bench!=EBench::Dock||!FSlateApplication::IsInitialized()||!Runtime.IsValid()||
       !Runtime->Game||Runtime->Game->Paused||!Runtime->Game->Panel.IsEmpty())return;
    auto target=DockKeys333.FindRef(key).Pin();
    if((!target||!target->IsEnabled())&&DockSection==TEXT("market"))
        target=DockKeys333.FindRef(TEXT("good:")+Good298).Pin();
    if(target&&target->IsEnabled()&&target->GetVisibility().IsVisible())
        FSlateApplication::Get().SetUserFocus(0,target,EFocusCause::Navigation);
}
TSharedRef<SWidget> BlockedSlot333(const FString& Text,int Size){
    auto box=SNew(SHorizontalBox);
    box->AddSlot().AutoWidth().VAlign(VAlign_Center).Padding(0,0,9,0)
        [SNew(SBox).WidthOverride(24).HeightOverride(27)[Tint245(EPrismInk::Latch)]];
    box->AddSlot().FillWidth(1).VAlign(VAlign_Center)[WatchLabel(Text,Size,WFBenchColor::Amber)];
    return box;
}
