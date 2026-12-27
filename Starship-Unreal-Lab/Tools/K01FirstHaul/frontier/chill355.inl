// T0052. Inspector is a reversible view of a quote or the actual onboard lot.
// Changing the wait assumption never edits the quote, cargo, route or Alt+Enter.
bool Inspect355=false;
int Delay355=0;
void Close355(){Inspect355=false;Delay355=0;}
void ColdPage355(TSharedRef<SVerticalBox> side,const Map& state355,int qty355,double grade355){
    using namespace ZGChill355;
    auto& game355=*Runtime->Game;
    const auto ec355=M(state355,"economy");
    const auto start355=game355.Session.Dock();
    const auto end355=game355.Session.FreeFlight()?WFEconomy::Destination(state355):game355.Flight.Destination;
    const auto lot355=Inspect(state355,end355,qty355,grade355,game355.Session.FreeFlight());
    const float limit355=lot355.Bypass?FMath::Min(100.f,game355.Flight.PropulsionLimit):game355.Flight.PropulsionLimit;
    const auto path355=Schedule(start355,end355,limit355,game355.Session.RapidQuantumCandidate);
    const auto preview355=WFRoutePreview::ForSession(game355.Session,end355);
    const bool jump355=B(preview355,"valid")&&B(preview355,"interstellar");
    const int eta355=jump355?int(FMath::CeilToInt(N(preview355,"durationSeconds"))):path355.Seconds();
    const bool cold355=WFShipProfile::Current(ec355)==TEXT("cold_chain");
    const bool thermo355=WFEconomy::Equipped(ec355,ZGBus::Thermo);
    const int sec355=eta355>0?eta355+Delay355:0;
    const auto std355=Estimate(lot355,sec355,false,false);
    const auto ice355=Estimate(lot355,sec355,true,false);
    const auto rig355=Estimate(lot355,sec355,cold355,thermo355);
    const auto tint355=WFBenchColor::Secondary;
    auto pair355=[&](const FString& caption355,const FString& val355,FLinearColor ink355){
        side->AddSlot().AutoHeight().Padding(0,3)[DataRow(caption355,val355,ink355)];
    };
    auto note355=[&](const FString& caption355,FLinearColor ink355){
        side->AddSlot().AutoHeight().Padding(0,3)[WatchLabel(caption355,16,ink355)];
    };
    if(eta355>0){
        pair355(WFEconomy::PortName(end355)+FString::Printf(TEXT(" · %d U"),qty355),
          jump355?FString::Printf(TEXT("跃迁段约 %d 秒"),eta355):FString::Printf(TEXT("自动约 %d 秒"),eta355),WFBenchColor::Text);
        auto delays355=SNew(SHorizontalBox);
        for(int t355:{0,60,120}){
            const auto tag355=FString::Printf(TEXT("cold:wait:%d"),t355);
            const auto label355=t355?FString::Printf(TEXT("+%d 秒"),t355):FString(TEXT("准点"));
            delays355->AddSlot().FillWidth(1).Padding(0,5,4,7)[BenchButton(tag355,label355,[this,t355](){
                Delay355=t355;Rebuild();
            },true,Delay355==t355,false,false,EBenchControl::Row,17)];
        }
        side->AddSlot().AutoHeight()[delays355];
        if(rig355.CanSell)pair355(TEXT("正常到港"),GroupCR(rig355.Best)+TEXT(" CR"),WFBenchColor::Good);
        else note355(lot355.Ahead?TEXT("本站余仓不足"):TEXT("目的港不收药品"),WFBenchColor::Amber);
        if(lot355.Protected||lot355.Legacy){
            note355(lot355.Legacy?TEXT("旧航次无温损"):TEXT("备用冷却自动接管"),tint355);
        }else{
            if(lot355.Bypass)note355(TEXT("旁路已开 · 限速 100 m/s"),tint355);
            else if(lot355.Broken)note355(TEXT("已失冷 · 按不抢修、不续冷估算"),WFBenchColor::Amber);
            else if(lot355.Chance>0)note355(FString::Printf(TEXT("故障 %d%% · 按最早失冷、未干预"),lot355.Chance),tint355);
            else note355(TEXT("本程无新故障"),tint355);
            auto trace355=[&](const TCHAR* name355,const FPrice& item355,bool now355){
                Ruling(side,6.f);
                const FString equip355=FString::Printf(TEXT("%s %d U%s"),name355,item355.Space,now355?TEXT(" · 当前"):TEXT(""));
                if(!item355.Fits){
                    pair355(equip355,FString::Printf(TEXT("超载 %d U"),lot355.Other+lot355.Qty-item355.Space),WFBenchColor::Loss);return;
                }
                const FString deadline355=item355.Safe?FString::Printf(TEXT("失冷后 %d 秒内转运"),item355.Safe):FString(TEXT("立即转运"));
                pair355(equip355,lot355.Chance>0?deadline355:FString(),now355?WFBenchColor::Text:tint355);
                const int floor355=int(FMath::FloorToInt(item355.Low));
                const int ceil355=int(FMath::CeilToInt(item355.High));
                auto qual355=floor355==ceil355?FString::Printf(TEXT("品质 %d%%"),floor355):FString::Printf(TEXT("品质 %d–%d%%"),floor355,ceil355);
                auto values355=!item355.CanSell?FString(TEXT("—")):item355.Worst==item355.Best?
                    GroupCR(item355.Best)+TEXT(" CR"):GroupCR(item355.Worst)+TEXT("–")+GroupCR(item355.Best)+TEXT(" CR");
                pair355(qual355,values355,item355.Worst<item355.Best?WFBenchColor::Amber:WFBenchColor::Good);
            };
            trace355(TEXT("通用"),std355,!cold355&&!thermo355);
            if(thermo355)trace355(TEXT("保冷机"),rig355,true);
            trace355(TEXT("冷链"),ice355,cold355);
            if(rig355.CanSell&&rig355.Worst<rig355.Best)
                pair355(TEXT("当前最多损失"),GroupCR(rig355.Best-rig355.Worst)+TEXT(" CR"),WFBenchColor::Loss);
            if(thermo355)note355(TEXT("换冷链须先拆保冷机"),tint355);
        }
        note355(jump355?TEXT("仅计跃迁段 · 估价随行情变动"):TEXT("按到港行情估算 · 非锁价"),tint355);
    }else note355(TEXT("航时待定，暂不估价"),WFBenchColor::Amber);
    BenchAction(TEXT("cold:back"),TEXT("返回交易"),[this](){Close355();Rebuild();},true,true);
}