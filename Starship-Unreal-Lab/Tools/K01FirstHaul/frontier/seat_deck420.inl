// The guest cannot reach a local checkout while borrowing another pilot's controls.
bool BridgeOverlay420(const TSharedRef<SOverlay>& Frame){
    using namespace WFData;
    auto& G=*Runtime->Game;
    const auto D420=WFLane::Cabin420();
    const auto State420=S(D420,"phase"),Token420=S(D420,"ticket");
    const bool Visitor=WFLane::Passenger420(),Guard=WFLane::Guard420();
    const bool Team=In(State420,{"crew","pilot"}),Host=B(D420,"captain");
    const bool Online=WFLane::HasQuay()&&G.Seated&&!G.External;
    const bool Here420=Online&&G.Flight.State.Dock==TEXT("haven");
    const bool Panel420=WFLane::Deck420();
    if(!Online||(!Here420&&!In(State420,{"open","request","crew","pilot"})&&!Panel420))return false;
    const auto Aqua=Ink298(TEXT("8ae5d5")),Gold=Ink298(TEXT("ffbe78"));
    const auto Mark=S(D420,"ship").Left(6).ToUpper();
    auto Toggle420=[this](){WFLane::Order420(TEXT("panel"),FString());Rebuild();};
    if(!Guard){
        const TCHAR* Name420=Panel420?TEXT("收起同船"):State420==TEXT("open")?TEXT("等待搭班"):
            State420==TEXT("request")?(Host?TEXT("同船申请"):TEXT("等待船主")):Team?TEXT("同船 · 主驾"):TEXT("同船");
        Frame->AddSlot().HAlign(HAlign_Center).VAlign(VAlign_Top).Padding(0,22,0,0)
            [BenchButton(TEXT("seat:panel"),Name420,Toggle420,true,Panel420,false,false,EBenchControl::Glance)];
    }else{
        auto Head=SNew(SHorizontalBox);
        Head->AddSlot().AutoWidth().VAlign(VAlign_Center)[WatchLabel(TEXT("同船   /   ")+Mark,23,WFBenchColor::Text)];
        Head->AddSlot().AutoWidth().Padding(22,0).VAlign(VAlign_Center)
            [WatchLabel(Host?TEXT("副驾掌舵    X 收回"):State420==TEXT("pilot")?TEXT("你在驾驶    X 交还"):TEXT("船主掌舵    X 离船"),21,Host?Gold:Aqua)];
        Head->AddSlot().AutoWidth()[BenchButton(TEXT("seat:panel"),Panel420?TEXT("收起"):TEXT("交接"),Toggle420,true,Panel420,false,false,EBenchControl::Glance)];
        Frame->AddSlot().HAlign(HAlign_Left).VAlign(VAlign_Top).Padding(34,22)[Head];
        if(Visitor)Frame->AddSlot().HAlign(HAlign_Right).VAlign(VAlign_Top).Padding(0,27,36,0)
            [Dynamic([](){auto V420=WFLane::Cabin420();
                return FString::Printf(TEXT("%03d°      %.1f m/s"),
                    int32(FMath::RoundToInt(FRotator::ClampAxis(-FMath::RadiansToDegrees(N(V420,"angle")))))%360,N(V420,"speed"));},23)];
    }
    if(!Panel420)return Guard;
    static const FSlateRoundedBoxBrush Back420(FLinearColor(.006f,.016f,.026f,.975f),10.f);
    auto Rows=SNew(SVerticalBox);
    auto Button420=[this,Rows,Token420](const TCHAR* Verb,FString Title,bool Primary=false,bool Enabled=true,FString Offer=FString(),FString Suffix=FString()){
        const auto Operation=FString(Verb),Key420=Offer.IsEmpty()?Token420:Offer;
        Rows->AddSlot().AutoHeight().Padding(0,3)
            [SNew(SBox).MinDesiredHeight(50)[BenchButton(FString(TEXT("seat:"))+Operation+Suffix,Title,[this,Operation,Key420](){
                WFLane::Order420(Operation,Key420);Rebuild();},Enabled&&!WFLane::Busy420(),false,Primary)]];
    };
    Kicker(Rows,Mark.IsEmpty()?TEXT("启明港    /    临时副驾"):FString(TEXT("同船    /    "))+Mark,Aqua);
    if(Team){
        Topic(Rows,Host?TEXT("你是船主"):TEXT("你在副驾"),29);
        Row298(Rows,TEXT("手动驾驶"),State420==TEXT("pilot")?TEXT("副驾"):TEXT("船主"),Aqua);
        Row298(Rows,TEXT("离港与改航"),TEXT("船主"));
        Row298(Rows,TEXT("货物作业"),TEXT("船主"));
        Row298(Rows,TEXT("付款"),TEXT("船主"));
        if(Host){
            if(State420==TEXT("pilot"))Button420(TEXT("take"),TEXT("收回驾驶    X"),true);
            else if(G.Flight.State.Dock.IsEmpty()&&!G.Flight.Docking)Button420(TEXT("give"),TEXT("交给副驾"),true);
            else Kicker(Rows,TEXT("离港后可交舵"),Gold);
        }else if(State420==TEXT("pilot"))Button420(TEXT("return"),TEXT("交还驾驶    X"),true);
        else Kicker(Rows,TEXT("自己的船和货留在港内"));
        Button420(TEXT("leave"),Host?TEXT("结束同船"):TEXT("离开副驾"));
    }else if(State420==TEXT("request")){
        Topic(Rows,Host?TEXT("有人申请副驾"):TEXT("等待船主确认"),27);
        Kicker(Rows,TEXT("船主交舵后，副驾可手动驾驶"));
        Kicker(Rows,TEXT("货物作业和付款归船主"));
        if(Host)Button420(TEXT("accept"),TEXT("同意上船"),true);
        Button420(TEXT("leave"),Host?TEXT("拒绝申请"):TEXT("取消申请"));
    }else if(State420==TEXT("open")){
        Topic(Rows,TEXT("副驾已开放"),27);
        Kicker(Rows,TEXT("把上方船号告诉搭档"));
        Button420(TEXT("leave"),TEXT("关闭副驾"));
    }else if(State420==TEXT("alone")&&!Token420.IsEmpty()){
        Topic(Rows,TEXT("启明港内搭班"),27);
        Kicker(Rows,TEXT("同型船可加入，断线后各自接管"));
        for(auto V420:A(D420,"offers")){
            if(!V420||V420->Type!=EJson::Object)continue;
            const auto Offer=V420->AsObject();
            const auto Code=S(Offer,"ship").Left(6).ToUpper();
            Button420(TEXT("request"),TEXT("加入    ")+Code,true,true,S(Offer,"ticket"),TEXT(":")+Code);
        }
        Button420(TEXT("open"),TEXT("开放我的副驾"),!A(D420,"offers").Num());
    }else{
        Topic(Rows,State420.IsEmpty()?TEXT("查找搭档…"):State420==TEXT("unsupported")?TEXT("此联营未开放副驾"):
            !Here420?TEXT("回启明港再搭班"):TEXT("请先完成当前作业或交班"),23);
    }
    Frame->AddSlot().HAlign(HAlign_Right).VAlign(VAlign_Top).Padding(0,92,34,0)
        [SNew(SBox).WidthOverride(426).MaxDesiredHeight(595)
            [SNew(SBorder).BorderImage(&Back420).Padding(25,17)
                [SNew(SScrollBox)+SScrollBox::Slot()[Rows]]]];
    return true;
}
