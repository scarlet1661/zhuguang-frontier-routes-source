// The fee, loss and duration come from the same two actions as a real lot.
// Only the selling shift moves while the offer stays open. No assumed trip.
struct FRefine349 {
    ZGAssay::Lot Packed;
    int Wait=0,Fee=0,Port=0;
    static FRefine349 Preview(ZGAssay::Lot ore,bool toll,int site,int port,int at,int free){
        ZGAssay::Posting work,seal;
        if(!ZGAssay::operate(ore,work,toll?ZGAssay::Mill:ZGAssay::Wash,site,port,at,free,2147483647))return {};
        const int end=ore.Ready;
        if(!ZGAssay::operate(ore,seal,ZGAssay::Pack,site,port,end,free,0))return {};
        return {ore,end-at,work.Fee,port};
    }
    int Profit(int start)const{
        return ZGAssay::net(Packed,Port,start+Wait)-Packed.Cost;
    }
    bool NextShift(int start)const{
        return ZGAssay::turn(start)!=ZGAssay::turn(start+Wait);
    }
};