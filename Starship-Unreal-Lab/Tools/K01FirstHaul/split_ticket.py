"""Keep the customer's cargo and the pilot's receipts separate after a shared trip."""


def install(read,write,unit,patch,version):
    k='WayfarerWorkbench298.inl'
    s=read(k)
    def swap(a,b):
        nonlocal s
        s=patch(s,a,b)
    # Never offer to repurchase the entire lot as the default action on a sale.
    swap('TEXT("trade:cancel"),TEXT("取消报价")','TEXT("trade:cancel"),BidFromReceipt()?TEXT("返回矿料行情"):TEXT("取消报价")')
    swap('Row298(Details,TEXT("持货"),FString::Printf(TEXT("%d U"),Held));','''const bool SoldOut=Trade.Phase==Phase::Receipt&&!TradePanel.Buying&&Held==0;
            if(SoldOut){
                const auto Sales=A(E,"ledger");
                if(Sales.Num()&&Sales.Last()->Type==EJson::Object){
                    const auto Sold=Sales.Last()->AsObject();
                    if(S(Sold,"kind")==TEXT("sell")&&S(Sold,"good")==Good&&S(Sold,"port")==G.Session.Dock()&&I(Sold,"delta")==I(TradePanel.LastSubmitted,"total")){
                        Row298(Details,TEXT("已售"),FString::Printf(TEXT("%d U"),I(Sold,"qty")));
                        Row298(Details,TEXT("本笔差价"),FString::Printf(TEXT("%+d CR"),I(Sold,"profit")),I(Sold,"profit")<0?WFBenchColor::Loss:WFBenchColor::Good,true);
                    }
                }
                if(!G.Cargo.Busy())Line(Details,TEXT("已卸完。"),18);
                BenchAction(TEXT("trade:finish"),TEXT("继续交易"),[this](){
                    if(Runtime->Game->Cargo.Busy())return;
                    TradePanel.Clear();QuantityChosen=false;Rebuild();
                },!G.Cargo.Busy(),!BidFromReceipt());
            }else{
            Row298(Details,TEXT("持货"),FString::Printf(TEXT("%d U"),Held));''')
    swap('Buying==!SellFirst);','Buying==!SellFirst);\n            }')
    swap('if(BidFromReceipt())Switch298(EBench::Work);\n            });','if(BidFromReceipt())Switch298(EBench::Work);\n            },true,TradePanel.Completed);')
    swap('if(CanReadOreBid())BenchAction(TEXT("work:ore-bid"),TEXT("查看矿料卖价"),[this](){OpenOreBid();});','''const bool QuoteOnLanding=CanReadOreBid();
            if(QuoteOnLanding)BenchAction(TEXT("work:ore-bid"),TEXT("查看矿料卖价"),[this](){OpenOreBid();},true,true);''')
    swap('OpenNextOrders();},CanRefresh,CanRefresh);','OpenNextOrders();},CanRefresh,CanRefresh&&!QuoteOnLanding);')
    # Read only operations posted after this particular signed freight bill.
    swap('Line(Right,Cargo.Busy()?(Cargo.TransferOutbound()?TEXT("本次卸货"):TEXT("本次装货")):TEXT("装卸"),28);','''const auto PortTrade=[&]()->Map{
        if(G.Session.Stage()!=TEXT("settled")||S(M(Ticket,"receipt"),"id")!=G.Session.ContractId())return Map();
        const auto Journal=A(M(Ticket,"economy"),"ledger");
        Map Latest;
        for(int n=Journal.Num()-1;n>=0;--n){
            if(Journal[n]->Type!=EJson::Object)continue;
            const auto Entry=Journal[n]->AsObject();
            const auto LabelType=S(Entry,"kind");
            if(LabelType==TEXT("contract"))return S(Entry,"id")==G.Session.ContractId()?Latest:Map();
            if(!Latest.IsValid()&&In(LabelType,{"buy","sell"})&&I(Entry,"qty")>0&&S(Entry,"port")==G.Session.Dock())Latest=Entry;
        }
        return Map();
    }();
    const bool SplitBill=PortTrade.IsValid()&&I(PortTrade,"qty")>0;
    Line(Right,SplitBill?(Cargo.Busy()?TEXT("自营装卸"):TEXT("本港收支")):Cargo.Busy()?(Cargo.TransferOutbound()?TEXT("本次卸货"):TEXT("本次装货")):TEXT("装卸"),28);''')
    swap('if(Cargo.Busy()||Cargo.ReceivedThisBatch()>0)ParcelGauge(Right);','if(Cargo.Busy()||(!SplitBill&&Cargo.ReceivedThisBatch()>0))ParcelGauge(Right);')
    swap('AccountTotal(Right,TEXT("运费已入账"),I(LastReceipt,"net"),true);','''if(SplitBill){
            const auto SignedOrder=G.Session.OrderOffer(S(OrderState,"order_key"));
            const FString LineItem=FString::Printf(TEXT("%s %d U · 运费"),*S(SignedOrder,"name"),I(SignedOrder,"units"));
            Ruling(Right,9.f);
            Row298(Right,LineItem,FString::Printf(TEXT("%+d CR"),I(LastReceipt,"net")),WFBenchColor::Good,true);
            const auto OwnPrice=I(PortTrade,"delta");
            Row298(Right,FString::Printf(TEXT("%s%s %d U"),S(PortTrade,"kind")==TEXT("buy")?TEXT("买入"):TEXT("卖出"),
                *WFEconomy::GoodName(S(PortTrade,"good")),I(PortTrade,"qty")),
                FString::Printf(TEXT("%+d CR"),OwnPrice),OwnPrice<0?WFBenchColor::Text:WFBenchColor::Good,true);
            Ruling(Right,9.f);
        }else AccountTotal(Right,TEXT("运费已入账"),I(LastReceipt,"net"),true);''')
    write(k,s)
