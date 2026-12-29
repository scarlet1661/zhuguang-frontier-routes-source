// Keep destination, price and disclosure together, even on the signing page.
const auto Public391=FResearch391::Estimate(b,now,I(d,"credits"),false);
const auto Mine391=FResearch391::Estimate(b,now,I(d,"credits"),true);
auto Refusal391=[](int Why391)->FString{
    if(Why391==FS::Funds)return TEXT("余额超限");
    if(Why391==FS::NewFace)return TEXT("须换新岩层");
    if(Why391==FS::Pair)return TEXT("缺另一岩体");
    if(Why391==FS::Busy)return TEXT("暂不能交付");
    return TEXT("没有可交的报告");
};
auto ask=[&](bool deal,TSharedRef<SVerticalBox> box){
    const auto id=deal?FString(TEXT("stone")):FString(TEXT("open"));
    const auto& Price391=deal?Mine391:Public391;
    if(Price391.Reason!=FS::Ok)return false;
    const bool considering=Folio==id&&OfferRevision==serial&&OfferBore==number&&OfferTime==turn;
    box->AddSlot().AutoHeight().Padding(0,8)[BenchButton(TEXT("ask:")+id,
        considering?TEXT("留在船上"):TEXT("交付…"),
        [this,id,considering,serial,number,turn](){
            FoldDesk();FieldReply.Empty();
            if(!considering){Folio=id;OfferRevision=serial;OfferBore=number;OfferTime=turn;}
            Rebuild();
        },available,considering)];
    if(!considering)return false;
    Topic(right,deal?TEXT("石脊采掘队"):TEXT("北辰地质组"),26);
    Row298(right,TEXT("到账"),GroupCR(Price391.Cash,true)+TEXT(" CR"),WFBenchColor::Good,true);
    Row298(right,TEXT("交付"),b.Result?TEXT("双样与报告"):n==1?TEXT("原样"):TEXT("双样"));
    if(b.Result){
        Kicker(right,SlideId372(b));
        Ruling(right,12);
        if(deal){
            Kicker(right,TEXT("不改旧公报 · 不增回收资格"));
        }else if(Price391.Grants){
            Kicker(right,FString(TEXT("投资回收线另付 "))+CR298(FS::Cost));
            Kicker(right,TEXT("开工每班多收 1 U，共 4 班"));
            Kicker(right,TEXT("停工或满仓顺延"));
        }
    }
    Kicker(right,b.Result?(deal?TEXT("本批不再公开"):TEXT("本批不可再卖断")):
        (n==1?TEXT("交出后无法配对"):TEXT("交出后不能再读片")),WFBenchColor::Amber);
    op(deal?FS::Licence:FS::Deposit,deal?TEXT("确认卖断"):b.Result?TEXT("确认公开"):TEXT("确认交样"),true,true);
    return true;
};
if(b.Result){
    if(Folio!=TEXT("offer")){
        Kicker(mid,FString(TEXT("砾环报告    "))+SlideId372(b));
        Topic(mid,b.Result==1?TEXT("性状相近"):TEXT("差异显著"),35);
        Ruling(mid,12.f);
    }
    auto options=SNew(SHorizontalBox);
    bool confirming=false;
    const auto Chart391=WFEconomy::Observation(e,false);
    const int Area391=FS::listed(b.One)&&FS::listed(b.Two)?(1<<b.One.Rock)|(1<<b.Two.Rock):0;
    for(int i=0;i<2;i++){
        const bool buyout=i==1;
        const auto& Quote391=buyout?Mine391:Public391;
        auto column=SNew(SVerticalBox);
        const TCHAR* Name391=buyout?TEXT("石脊  ·  独家"):TEXT("北辰  ·  公开");
        if(Quote391.Reason!=FS::Ok){
            Kicker(column,Name391);
            Kicker(column,Refusal391(Quote391.Reason),WFBenchColor::Amber);
        }else{
            LeadAmount(column,Name391,GroupCR(Quote391.Cash,true),TEXT("CR"),WFBenchColor::Good,39);
            if(Quote391.Exclusive){
                Kicker(column,TEXT("只交石脊采掘队"));
                Kicker(column,(Chart391.PrivateMask&Area391)==Area391?TEXT("两地租金已可查"):TEXT("可预查两地租金"));
                Kicker(column,TEXT("不增回收资格"));
            }else if(Quote391.Filed){
                Kicker(column,Quote391.Bulletin?TEXT("结论写入北辰公报"):TEXT("北辰地质组公开归档"));
                Kicker(column,!b.Index?TEXT("查索引后可标定光谱"):lab?TEXT("可估两地夹杂量"):TEXT("装分析仪可估夹杂量"));
                if(Quote391.Grants)Kicker(column,TEXT("回收线投资资格 +1"));
            }
            if(buyout?foundry:home)confirming=ask(buyout,column);
            else navigate(column,buyout?TEXT("mine_surface"):TEXT("outer_hub"),buyout?TEXT("石脊矿港"):TEXT("北辰补给站"),false);
        }
        options->AddSlot().FillWidth(1).Padding(i?12:0,4,i?0:12,5)[column];
    }
    mid->AddSlot().AutoHeight()[options];
    Ruling(mid,8);
    Row298(mid,TEXT("暂留船上"),TEXT("仅船内可查  ·  0 CR"));
    FoldKey(mid,TEXT("offer"),TEXT("计价与回收"));
    if(!confirming){
        sketch((1<<b.One.Rock)|(1<<b.Two.Rock));
        Kicker(right,TEXT("金属品位"));
        for(const auto& specimen:{b.One,b.Two}){
            Row298(right,UTF8_TO_TCHAR(ZGAssay::Sites[specimen.Rock].Id),
                FString::Printf(TEXT("%.1f%%"),FS::body(specimen).Grade*.01),WFBenchColor::Text,true);
        }
        goal(1,TEXT("样本"));
    }
    return;
}
