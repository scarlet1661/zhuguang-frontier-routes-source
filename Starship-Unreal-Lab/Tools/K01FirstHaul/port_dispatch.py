"""Make the manifest visible before loading. Preserve purchase, order, release
and payment code paths. No dispatch input is synthesized by this code."""
def install(read,write,unit,patch,version):
    hud='WayfarerClientHUD.cpp'
    s=read(hud)
    if '#include "Engine/Texture2D.h"' not in s:
        s=patch(s,'#include "Engine/TextureRenderTarget2D.h"','#include "Engine/TextureRenderTarget2D.h"\n#include "Engine/Texture2D.h"')
    write(hud,s)
    f='WayfarerWorkbench298.inl'
    s=read(f)
    splice='void Orders299(TSharedRef<SVerticalBox> Mid,TSharedRef<SVerticalBox> Detail){'
    s=patch(s,splice,unit('wharf_ticket.inl')+'\n'+splice)
    s=patch(s,'Line(Left,Dock?WFEconomy::PortName(G.Flight.State.Dock):TEXT("作业"),28);','''Line(Left,Dock?WFEconomy::PortName(G.Flight.State.Dock):TEXT("作业"),28);
            Ruling(Left,12.f);''')
    s=patch(s,'if(DockSection==TEXT("market"))Trade298(Mid,Right);','''if(DockSection==TEXT("orders"))BalanceStub(Left);
                if(DockSection==TEXT("market"))Trade298(Mid,Right);''')
    s=patch(s,'Row298(Mid,AwayOrders?TEXT("委托"):TEXT("可选委托"),AwayOrders?TEXT("接单港"):TEXT("货量 / 上限 CR"));',
            '''if(AwayOrders)Row298(Mid,TEXT("委托"),TEXT("接单港"));
            else Mid->AddSlot().AutoHeight().Padding(0,4,0,10)[OfferColumns(Make(),false,true)];''')
    s=patch(s,'if(!Browsing)Line(Mid,S(Q,"name"),22);','if(!Browsing)CargoSlip(Mid,Q,D);')
    # Keep the same controls, focus, sort keys and context-sensitive labels on the away page.
    b=s.index('            const bool NumericAmount=!AwayOrders')
    e=s.index('            auto Row=SNew(SButton)',b)
    s=s[:b]+'''            TSharedRef<SWidget> Content=OfferColumns(Offer,Selected,false);
            if(AwayOrders)Content=SNew(SBox).Padding(FMargin(14,6))[DataRow(S(Offer,"name")+
                (Id==TEXT("meadow_return")&&I(WFRegion::Customer(E),"playerUnits")>0?TEXT("  ·  后续"):TEXT("")),
                Amount,WFBenchColor::Text,false)];
'''+s[e:]
    s=patch(s,'Mid->AddSlot().AutoHeight().Padding(0,2)[Row];',
              'Mid->AddSlot().AutoHeight().Padding(0,1)[Row];')
    s=patch(s,'Line(Detail,S(Q,"name"),30);Row298(Detail,TEXT("去向"),WFEconomy::PortName(S(Q,"destination")));',
            '''if(Browsing)ChartWindow(Detail,S(Q,"destination"),TEXT("送往"));
        Line(Detail,Browsing?S(Q,"name"):FString(TEXT("委托条款")),28);
        if(!Browsing)Row298(Detail,TEXT("交付港"),WFEconomy::PortName(S(Q,"destination")));
        Ruling(Detail,7.f);''')
    s=patch(s,'Row298(Detail,B(Q,"settled")?TEXT("已结算净收入"):Supply->Values.IsEmpty()?TEXT("净收入上限"):TEXT("本批净收入上限"),CR298(I(Bill,"net")),WFBenchColor::Text,true);',
             '''AccountTotal(Detail,B(Q,"settled")?TEXT("已结算净收入"):Supply->Values.IsEmpty()?TEXT("净收入上限"):TEXT("本批净收入上限"),I(Bill,"net"),B(Q,"settled"));''')
    # Use one port per bill, after the local order query has resolved the route.
    key='Line(Right,Cargo.Busy()?(Cargo.TransferOutbound()?TEXT("本次卸货"):TEXT("本次装货")):TEXT("装卸"),30);'
    s=patch(s,key,'''const auto Ticket=G.Session.Data();
    const bool InPort=G.Session.Stage()==TEXT("settled")||Cargo.TransferOutbound();
    const bool Promised=!InPort&&G.Session.Stage()!=TEXT("available")&&!S(Ticket,"destination").IsEmpty();
    ChartWindow(Right,Promised?S(Ticket,"destination"):G.Session.Dock(),Promised?TEXT("送往"):InPort?TEXT("交付港"):TEXT("停靠港"));
    Line(Right,Cargo.Busy()?(Cargo.TransferOutbound()?TEXT("本次卸货"):TEXT("本次装货")):TEXT("装卸"),28);''')
    s=patch(s,'Right->AddSlot().AutoHeight().Padding(0,7)[Dynamic([this](){return TruckStatus(Runtime->Game->Cargo);},23)];',
             '''auto StateLabel=Dynamic([this](){return TruckStatus(Runtime->Game->Cargo);},23);
    StateLabel->SetColorAndOpacity(TAttribute<FSlateColor>::CreateLambda([this](){
        if(!Runtime.IsValid()||!Runtime->Game)return FSlateColor(WFBenchColor::Secondary);
        const auto& Service=Runtime->Game->Cargo;
        return FSlateColor(Service.Waiting?WFBenchColor::Loss:Service.Busy()?WFBenchColor::Amber:WFBenchColor::Good);
    }));
    Right->AddSlot().AutoHeight().Padding(0,8)[StateLabel];''')
    s=patch(s,'Row298(Right,TEXT("运费已入账"),FString::Printf(TEXT("%+d CR"),I(LastReceipt,"net")),WFBenchColor::Good,true);',
            '''AccountTotal(Right,TEXT("运费已入账"),I(LastReceipt,"net"),true);''')
    s=patch(s,'Row298(Right,TEXT("收货地"),WFEconomy::PortName(S(Bound,"destination")));',
            '''if(!Promised)Row298(Right,TEXT("收货地"),WFEconomy::PortName(S(Bound,"destination")));
        PortStory(Right,S(OrderState,"order_key"));''')
    write(f,s)
