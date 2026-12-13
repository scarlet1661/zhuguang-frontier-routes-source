"""One consignment and one personal load share the lift, not the account."""
def install(read,write,unit,patch,version):
    f='WayfarerWorkbench298.inl'
    s=read(f)
    a='// The invoice settles at the counter.'
    s=patch(s,a,unit('counter_offer.inl')+'\n'+a)
    s=patch(s,'Svc.Session.Stage()!=TEXT("available")',
            '!In(Svc.Session.Stage(),{"available","settled"})')
    s=patch(s,'if(Car.Waiting)return FString(TEXT("搬运车正在让行，请让出货梯和通道。"));',
            '''if(!Car.Busy())return FString(TEXT("装卸完成。"));
        if(Car.Waiting)return FString(TEXT("搬运车正在让行，请让出货梯和通道。"));''')
    s=patch(s,'if(Car.FinalReturn())return FString(TEXT("空车归位后就能接单。"));\n        return FString(TEXT("搬运中，可先挑选下一单。"));',
            '''return FString(TEXT("搬运车归位后才能接单或启航。"));''')
    s=patch(s,'const bool CanRefresh=G.RemoteServices()&&!Cargo.Busy();',
            '''if(CanReadOreBid())BenchAction(TEXT("work:ore-bid"),TEXT("查看矿料卖价"),[this](){OpenOreBid();});
        const bool CanRefresh=G.RemoteServices()&&!Cargo.Busy();''')
    s=patch(s,'if(!ReturnOrder.IsEmpty()&&DockSection!=TEXT("orders"))BenchAction(',
            '''if(BidFromReceipt())BenchAction(TEXT("work:receipt"),TEXT("返回交货单"),[this](){
                if(BidFromReceipt())Switch298(EBench::Work);
            });
            else if(!ReturnOrder.IsEmpty()&&DockSection!=TEXT("orders"))BenchAction(''')
    s=patch(s,'Profit<0?TEXT("亏损"):TEXT("预计收益"),CR298(Profit)',
            'Trade.Buying?(Profit<0?TEXT("预计亏损"):TEXT("预计差价")):TEXT("本笔差价"),CR298(Profit)')
    s=patch(s,'TEXT("回程捎货   矿料 4 U")','TEXT("自营矿料   4 U")')
    s=patch(s,'TEXT("两批一起运，余舱 %d U")','TEXT("回程一起运，余舱 %d U")')
    s=patch(s,'return Handling.Busy()?DepartureCause():FString();',
            '''if(!Handling.Busy())return DockReady()?FString(TEXT("可以启航。")):DepartureCause();
            return DepartureCause();''')
    write(f,s)

    f='WayfarerClientHUD.cpp'
    s=read(f)
    a='return FString::Printf(TEXT("货位 %d   %d U"),Which+1,Count);'
    s=patch(s,a,'''// Do not infer ownership from crate colour or a fixed slot. A tray
            // can include BOTH goods. During transit the materialised bay lags.
            if(Count>0&&!M.Busy()&&M.Visible.IsValidIndex(Which)){
                int32 Own=0;
                for(const auto& Piece:M.Visible[Which].Cases)
                    if(Piece.Role==TEXT("trade"))Own+=Piece.Units;
                if(Own>0&&Own<=Count)return FString::Printf(TEXT("货位 %d   %d U  ·  自营 %d U"),Which+1,Count,Own);
            }
            '''+a)
    write(f,s)
