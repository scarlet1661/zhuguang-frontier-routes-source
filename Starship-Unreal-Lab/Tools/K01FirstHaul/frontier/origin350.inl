// Derive provenance from replayed transactions. Never persist a second inventory.
// Payment, material and installation are separate facts, also on legacy saves.
struct FVein350 {
    int Batch=0,Site=-1,Hole=0,Ore=0,Loaded=0,Feed=0,Made=0,Used=0;
    int FaceMetal=0,Cost=0,Charge=0,Start=0,Picked=0,Opened=0,Posted=0,Share=0;
    bool Mill=false;
};
struct FWorkshop350 {
    int Order=0,Begin=0,Due=0,Fit=-1,Debit=0,PartsCost=0,Money=0,Need=0,Other=0;
    bool Direct=false,Usable=false,OK=true,Started=false;
    TArray<FVein350> Veins;
};
static FWorkshop350 Origin350(const Map& economy,bool jumping){
    namespace SA=ZGAssay;
    FWorkshop350 summary;
    summary.Need=jumping?WFManufacturing::JumpInput:WFManufacturing::Input;
    const FString recipe=jumping?TEXT("jump_core_v1"):TEXT("cold_chain_v1");
    const auto ledger=A(economy,"ledger");
    Map direct;
    for(const auto& item:WFFleet::EquipmentRows(economy)){
        const auto e=item->AsObject();
        if(S(e,"kind")==TEXT("module_fit")&&S(e,"recipe")==recipe){
            summary.Order=I(e,"id");summary.Fit=I(e,"cycle");
        }else if(!jumping&&S(e,"kind")==TEXT("ship_fit")&&B(e,"purchase"))direct=e;
    }
    summary.Direct=direct.IsValid();
    summary.Usable=jumping?WFManufacturing::OwnedJump(economy):WFShipProfile::Current(economy)==TEXT("cold_chain");
    const auto active=M(M(economy,"manufacturing"),"job");
    if(S(active,"recipe")==recipe)summary.Order=I(active,"id");
    TMap<int,FVein350> byBatch;
    TArray<FString> Slots;
    TArray<int> labels;
    int cash=I(economy,"opening");
    // Other goods occupy real slots. A later crate can fill an earlier hole.
    // Use the same allocation / withdrawal order as TradeCells.
    auto take=[&](int seq){
        const auto* found=byBatch.Find(seq);
        if(!found||found->Made<=0){++summary.Other;return;}
        for(auto& used:summary.Veins)if(used.Batch==seq){++used.Used;return;}
        FVein350 used=*found;used.Used=1;summary.Veins.Add(used);
    };
    for(auto V:ledger){
        const auto entry350=V->AsObject();
        cash+=I(entry350,"delta");
        const auto kind350=S(entry350,"kind");
        int origin=0;
        const int no=I(entry350,"batch");
        if(no>0&&(kind350==TEXT("assay_ping")||kind350==TEXT("assay_work")||kind350==TEXT("assay_intake"))){
            auto& data=byBatch.FindOrAdd(no);
            data.Batch=no;
            const int op=I(entry350,"op");
            if(kind350==TEXT("assay_intake")){
                if(data.Feed>0&&I(entry350,"to")==data.Ore)data.Posted=I(entry350,"at");
            }else{
                data.Site=I(entry350,"site");
                if(SA::probeCast(op)||op==SA::Probe){
                    data.Hole=I(entry350,"line");data.Start=I(entry350,"at");
                    const auto core=SA::face(data.Site,SA::lease(data.Start),data.Hole);
                    data.FaceMetal=core.Grade*core.Units;
                }
                if(op==SA::Share||op==SA::Selective)data.Share=65;
                if(op==SA::Load){
                    data.Loaded=I(entry350,"metal");data.Ore=I(entry350,"qty");
                    if(!data.Share)data.Share=100;
                }
                if(op==SA::Mill)data.Mill=true;
                if(op==SA::MakeParts){
                    data.Feed=I(entry350,"metal");data.Opened=I(entry350,"at");
                    data.Charge=-I(entry350,"delta");
                }
                if(op==SA::Collect){
                    data.Made=I(entry350,"qty");data.Cost=I(entry350,"cost");data.Picked=I(entry350,"at");
                    origin=no;
                }
            }
        }
        const bool module=summary.Order>0&&kind350==TEXT("module_start")&&I(entry350,"id")==summary.Order&&S(entry350,"recipe")==recipe;
        const bool match=module||(summary.Direct&&entry350==direct);
        if(match){
            summary.Started=true;summary.Money=cash;
            summary.Begin=I(entry350,"cycle");summary.Due=I(entry350,"ready_cycle");
            summary.Debit=I(entry350,"fee");summary.PartsCost=I(entry350,module?"input_cost":"cost");
        }
        /* TradeCells 308 */
        if(match)break;
    }
    if(!summary.Started){
        if(summary.Order||summary.Direct)summary.OK=false;
        int n=0;
        for(int j=Slots.Num()-1;j>=0&&n<summary.Need;--j)
            if(Slots[j]==TEXT("parts")){take(labels[j]);++n;}
    }
    int drawn=summary.Other;
    for(const auto& found:summary.Veins){
        drawn+=found.Used;
        if(found.Site<0||found.Site>=4||found.Used>found.Made||found.Loaded<found.Feed||
           found.Feed<=0||found.Picked<found.Posted||found.Posted<found.Opened)summary.OK=false;
    }
    if(summary.Started&&drawn!=summary.Need)summary.OK=false;
    return summary;
}
