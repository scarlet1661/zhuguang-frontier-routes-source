// Method inserted into the isolated Slate class, never included in the game.
public:
Map ProbeFactory292(bool& Writes){
    auto& G=*Runtime->Game;List Checks;bool Passed=true;
    auto Test=[&](const FString& Name,bool Ok){Passed&=Ok;Checks.Add(V(Make({{"name",Name},{"passed",Ok}})).Data);return Ok;};
    auto Result=[&](){return Make({{"passed",Passed},{"checks",Checks}});};
    Tab=TEXT("market");Rebuild();
    auto Press=[&](const TCHAR* Name){auto B0=AuditButtons.FindRef(Name).Pin();if(!B0||!B0->IsEnabled())return false;B0->SimulateClick();return true;};
    auto Texts=[&](){TArray<FString> Rows;
        TFunction<void(TSharedRef<SWidget>)> Visit=[&](TSharedRef<SWidget> W){
            if(!W->GetVisibility().IsVisible())return;
            if(W->GetTypeAsString()==TEXT("STextBlock"))Rows.Add(StaticCastSharedRef<STextBlock>(W)->GetText().ToString());
            auto Children=W->GetChildren();for(int I=0;I<Children->Num();++I)Visit(Children->GetChildAt(I));
        };Visit(Root.ToSharedRef());return Rows;};
    auto Front=[&](){auto Rows=Texts();int Factory=Rows.IndexOfByKey(TEXT("委托加工"));return Factory>=0&&Factory<Rows.IndexOfByKey(TEXT("数量"));};
    auto Drain=[&](){for(int I=0;I<3000&&G.Cargo.Busy();++I)G.TickCargo(.1f,true);};
    auto Fly=[&](const TCHAR* Dest){
        if(!G.ChooseDestination(Dest)||!G.Travel())return false;
        G.External=false;
        for(int J=0;J<30000&&G.Session.Dock().IsEmpty();++J){G.TickNavigation(.04f,true);if(G.Flight.SaveFailed)break;}
        G.External=true;Rebuild();return G.Session.Dock()==Dest;};
    const FString Failure=TEXT("保存失败，本次操作未生效。");
    auto Disk=[&](){FString Bytes;FFileHelper::LoadFileToString(Bytes,*Runtime->Save->Path());return Bytes;};
    if(!Test(TEXT("held ore promotes factory before quantity and opens price"),Front()&&Press(TEXT("查看加工价格"))))return Result();
    const auto Before=Json(G.Session.Data()),Saved=Disk();Writes=false;
    Test(TEXT("failed confirmation keeps accounts and disk intact and returns to quote"),
        Press(TEXT("确认加工"))&&G.Message==Failure&&ProcessingError&&Texts().Contains(Failure)&&
        !ProcessingQuote&&!G.Cargo.Busy()&&Before==Json(G.Session.Data())&&Saved==Disk());
    Writes=true;
    if(!Test(TEXT("real quote and confirmation accept one paid job"),Press(TEXT("查看加工价格"))&&Press(TEXT("确认加工"))&&B(WFProcessing::Status(G.Session.Data()),"active")))return Result();
    Drain();Rebuild();
    Test(TEXT("waiting has one status and stays above quantity"),Front()&&!Texts().Contains(TEXT("加工尚未完成。"))&&!Press(TEXT("领取成品")));
    if(!Test(TEXT("relay keeps return-to-haven reason"),Fly(TEXT("relay"))&&Front()&&Texts().Contains(TEXT("请回启明港领取。"))))return Result();
    if(!Test(TEXT("back at factory after two arrivals"),Fly(TEXT("haven"))&&B(WFProcessing::Status(G.Session.Data()),"canCollect")))return Result();
    const auto Ready=Json(G.Session.Data()),ReadyDisk=Disk(); Writes=false;
    Test(TEXT("failed collection retains completed goods, disk, ledger and retry button"),
        Press(TEXT("领取成品"))&&G.Message==Failure&&ProcessingError&&Texts().Contains(Failure)&&Ready==Json(G.Session.Data())&&ReadyDisk==Disk()&&!G.Cargo.Busy());
    Writes=true;
    Test(TEXT("after retry the original Slate button retains receipt across ledger and widget refresh"),Press(TEXT("领取成品")));
    Drain();Rebuild();
    const FString Receipt=TEXT("已领取 · 工程配件 4 U 已装船");
    Test(TEXT("receipt and four paid parts survive rebuild"),!ProcessingError&&Front()&&Texts().Contains(Receipt)&&
        !Texts().Contains(Failure)&&I(M(M(M(G.Session.Data(),"economy"),"hold"),"parts"),"units")==4);
    Test(TEXT("next price clears prior receipt"),Press(TEXT("查看加工价格"))&&!Texts().Contains(Receipt));
    return Result();
}
private:
