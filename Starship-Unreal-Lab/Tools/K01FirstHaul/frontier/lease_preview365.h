// The empty-bin quote models a real purchase, not an assumed free 8 U.
// Do not mutate the live simulation or reserve a single slot by looking.
namespace ZGLease365 {
using namespace ZGCharter;
struct Preview {int Units=0,Cost=0,Block=0,Available=0,Wait=0;};
inline Preview quoteExit(const State& market,const Book& owner,int wallet){
    Preview p;
    if(owner.Stored||!owner.Active||!valid(owner,market)||owner.End>market.Shift)return p;
    Book lease=owner;State x=market;
    int delta=0;
    p.Block=propose(lease,x,Rent,owner.Plan,0,owner.Own!=0,wallet,delta);
    if(p.Block!=Clear)return p;
    const int start=lease.Float;
    for(int n=8;n>0;--n){
        p.Block=propose(lease,x,BuyLot,owner.Plan,n,owner.Own!=0,wallet,delta);
        if(p.Block==Clear)break;
    }
    if(p.Block!=Clear)return p;
    p.Units=lease.Stored;p.Cost=start-lease.Float;
    lease.Stop=1;
    while(x.Shift<lease.End){
        Activity a;
        if(!advance(x,x.Shift+1,a)||!step(x,a,lease))return {};
    }
    p.Available=smaller(lease.Stored,ZGLease364::opening(x,lease));
    if(p.Available==0){
        const auto next=ZGLease364::estimate(x,lease);
        p.Wait=next.Steps;
        p.Available=next.Units;
    }
    return p;
}
}