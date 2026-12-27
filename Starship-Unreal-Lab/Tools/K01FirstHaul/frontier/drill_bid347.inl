// A quote never touches the selected core. Keep the same clock, extraction,
// rights and integer sale as a raw delivery at this shift's pit-head price.
struct FDrillBid347 {
    int Action=0,Units=0,Metal=0,Seconds=0,Advance=0,ShareBP=0,Sale=0,Net=0;
    bool Room=false,CanOrder=false;
    static FDrillBid347 Quote(ZGAssay::Lot sample,int op,int site,int port,int now,
                              int free,int cash,bool occupied,bool aboard){
        ZGAssay::Posting cut;
        const auto body=ZGAssay::face(site,sample.Lease,sample.Line);
        if(!ZGAssay::operate(sample,cut,op,site,port,now,body.Units,body.Fee))return {};
        FDrillBid347 q;
        q.Action=op;q.Units=sample.Units;q.Metal=sample.Metal;q.Seconds=sample.Ready-now;
        q.Advance=-cut.Delta;q.ShareBP=sample.ShareBP;
        ZGAssay::Posting load;
        if(!ZGAssay::operate(sample,load,ZGAssay::Load,site,port,sample.Ready,q.Units,0))return {};
        q.Sale=ZGAssay::net(sample,port,now);
        q.Net=q.Sale-q.Advance;
        q.Room=!occupied&&free>=q.Units;
        const bool ship=op==ZGAssay::ShipCut||op==ZGAssay::ShipSelective;
        q.CanOrder=q.Room&&cash>=q.Advance&&aboard==ship;
        return q;
    }
};