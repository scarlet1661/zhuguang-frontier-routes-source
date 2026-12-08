#include "WayfarerManufacturingPanel.h"
#include "WayfarerGameplay.h"
#include "WayfarerManufacturing.h"
#include "WayfarerShipProfile.h"
using namespace WFData;

FString FWayfarerManufacturingPanel::ContextOf(const FWayfarerGameplay& G)
{
    return G.Flight.State.Dock+TEXT("|")+G.Flight.Destination+TEXT("|")+Json(G.Session.Data());
}
FString FWayfarerManufacturingPanel::Guard(const FWayfarerGameplay& G)
{
    if(G.Session.ReadOnly)return TEXT("只读存档无法制造或安装。");
    if(G.Cargo.Busy())return TEXT("搬运车归位后可操作。");
    if(!G.RemoteServices())return TEXT("请在停靠后操作。");
    return {};
}
void FWayfarerManufacturingPanel::Cancel(){Quote.Reset();Feedback.Empty();}
void FWayfarerManufacturingPanel::Synchronize(const FWayfarerGameplay& G)
{
    const FString Next=ContextOf(G);
    if(Context!=Next){Cancel();Context=Next;}
}
Map FWayfarerManufacturingPanel::Read(const FWayfarerGameplay& G)
{
    Synchronize(G);
    const auto D=G.Session.Data(),E=M(D,"economy"),Job=WFManufacturing::Status(D);
    const bool Owned=WFShipProfile::OwnedCold(E),Active=B(Job,"active");
    auto View=Make({{"owned",Owned},{"active",Active},{"quoted",false},{"canAct",false},
        {"parts",I(M(M(E,"hold"),"parts"),"units")},{"feedback",Feedback}});
    if(Owned){Set(View,"phase","owned");return View;}
    FString Reason=Guard(G);
    if(Active){
        Set(View,"phase",B(Job,"ready")?"ready":"working");Set(View,"job",I(Job,"id"));
        Set(View,"remaining",I(Job,"remaining"));Set(View,"factoryCost",I(Job,"cost"));
        if(Reason.IsEmpty())Reason=S(Job,"reason");
        Set(View,"action","module:install");Set(View,"canAct",Reason.IsEmpty()&&B(Job,"canInstall"));
        Set(View,"caption",Feedback.IsEmpty()?"安装组件":"重试安装");
    }else{
        const auto Offer=G.Session.ManufacturingQuote();
        if(Quote&&!Equal(V(Quote).Data,V(Offer).Data))Cancel();
        const bool Quoted=Quote&&B(Quote,"ok");
        Set(View,"phase",Quoted?"quote":"browse");Set(View,"quoted",Quoted);
        Set(View,"inputUnits",WFManufacturing::Input);Set(View,"fee",WFManufacturing::Fee);
        Set(View,"arrivals",WFManufacturing::Cycles);
        if(Reason.IsEmpty()&&!B(Offer,"ok"))Reason=S(Offer,"message");
        Set(View,"action",Quoted?"module:confirm":"module:quote");
        Set(View,"caption",Quoted?(Feedback.IsEmpty()?"确认制造":"重试制造"):"查看价格");
        Set(View,"canAct",Reason.IsEmpty()&&B(Offer,"ok"));
        if(Quoted)Set(View,"afterCredits",I(D,"credits")-I(Quote,"price"));
    }
    Set(View,"reason",Reason);Set(View,"feedback",Feedback);
    return View;
}
bool FWayfarerManufacturingPanel::Preview(FWayfarerGameplay& G)
{
    Synchronize(G);Cancel();
    if(!Guard(G).IsEmpty())return false;
    const auto Offer=G.Session.ManufacturingQuote();if(!B(Offer,"ok"))return false;
    Quote=Clone(Offer);return true;
}
bool FWayfarerManufacturingPanel::Confirm(FWayfarerGameplay& G)
{
    const auto View=Read(G);
    if(S(View,"action")!=TEXT("module:confirm")||!B(View,"canAct"))return false;
    if(!G.StartManufacturing(Quote)){Feedback=G.Message;return false;}
    Cancel();Context=ContextOf(G);return true;
}
bool FWayfarerManufacturingPanel::Install(FWayfarerGameplay& G,int32 ExpectedJob)
{
    const auto View=Read(G);
    if(S(View,"action")!=TEXT("module:install")||!B(View,"canAct")||I(View,"job")!=ExpectedJob)return false;
    if(!G.InstallManufacturedModule(ExpectedJob)){Feedback=G.Message;return false;}
    Cancel();Context=ContextOf(G);return true;
}
