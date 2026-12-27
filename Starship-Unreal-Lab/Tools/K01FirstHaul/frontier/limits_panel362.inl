static const TCHAR* GapName362(int reason){
    switch(reason){
        case ZGCharter::Scarce:return TEXT("货源缺");
        case ZGCharter::Filled:return TEXT("到货仓缺");
        case ZGCharter::Expensive:return TEXT("进价超限");
        case ZGCharter::LowBid:return TEXT("售价差");
        case ZGCharter::Unprofitable:return TEXT("净利差");
        case ZGCharter::Cash:return TEXT("周转金缺");
        case ZGCharter::Overflow:return TEXT("超出限额");
        default:return TEXT("待核对");
    }
}
static FString Missing362(const ZGLimits362::Gap& gap){
    const int r=gap.Code;
    const auto* unit362=(r==ZGCharter::Scarce||r==ZGCharter::Filled)?TEXT("U"):
        (r==ZGCharter::Expensive||r==ZGCharter::LowBid)?TEXT("CR/U"):TEXT("CR");
    return FString::Printf(TEXT("%d %s"),gap.N,unit362);
}
static FString Result362(const ZGLimits362::Trial& t){
    if(t.Code)return FString(MandateWhy298(t.Code));
    if(t.Departed)return TEXT("预计发船");
    if(t.After.Count){
        const auto& g=t.After.Gaps[0];
        if(t.After.Count>1)return FString::Printf(TEXT("仍缺 %d 项"),t.After.Count);
        return FString(GapName362(g.Code))+TEXT(" ")+Missing362(g);
    }
    if(t.Stopped)return TEXT("仍暂停");
    return t.After.First?FString(MandateWhy298(t.After.First)):TEXT("符合条件");
}
void Gaps362(TSharedRef<SVerticalBox> box,const ZGRegion::State& x,const ZGCharter::Book& b,
             const ZGLimits362::Facts& f,int wallet,bool options){
    namespace Ch=ZGCharter;
    namespace Lim=ZGLimits362;
    if(b.Mode||b.Run>=b.Plan.Runs||f.First==Ch::Unsafe)return;
    for(int i=0;i<f.Count;++i){
        const auto& g=f.Gaps[i];
        Row298(box,GapName362(g.Code),Missing362(g),WFBenchColor::Amber);
    }
    if(!options||(!f.Count&&!b.Stop))return;
    FoldKey(box,TEXT("limits362"),TEXT("试算调整"));
    if(Folio!=TEXT("limits362"))return;
    const int funding=f.gap(Ch::Cash);
    if(b.Stop){
        const auto resume=Lim::tryOrder(x,b,Ch::Resume,0,wallet);
        Row298(box,TEXT("原单复航"),Result362(resume));
    }
    if(funding){
        const auto funds=Lim::tryOrder(x,b,Ch::Deposit,funding,wallet);
        Row298(box,FString::Printf(TEXT("补 %d CR"),funding),wallet<funding?
            FString::Printf(TEXT("账户差 %d CR"),funding-wallet):Result362(funds));
    }
    if(b.Plan.Units>1&&f.Count){
        if(b.Pledged)Row298(box,TEXT("减载"),TEXT("锁价中"));
        else{
            const auto less=Lim::smallerLoad(x,b,wallet);
            if(less.N)Row298(box,FString::Printf(TEXT("改签 %d U"),less.N),Result362(less));
            else Row298(box,TEXT("改签减载"),Result362(less));
        }
    }
    if(b.Stored){
        const auto cleared=Lim::tryOrder(x,b,Ch::ClearLot,0,wallet);
        const auto label=cleared.Code?FString(TEXT("清始发仓")):FString::Printf(TEXT("清仓 +%d CR"),cleared.Returned);
        Row298(box,label,cleared.Code==Ch::Filled?FString(TEXT("始发港无仓位")):Result362(cleared));
    }
    const auto next=Lim::waitOne(x,b);
    Row298(box,TEXT("等一班 · 估计"),Result362(next));
}
