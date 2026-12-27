// Explicit sale only. Preserve the old full-lot order and its exact receipt.
// A smaller lot can fill the origin's actual residual intake, not a reservation.
namespace ZGLease364 {
using namespace ZGCharter;
inline int opening(const State& x,const Book& b){
    return space(x,Roads[b.Plan.Lane].From);
}
inline int portion(const State& x,const Book& b){
    const int spaceNow=opening(x,b);
    return spaceNow<b.Stored?spaceNow:0;
}
inline int commit(Book& b,State& x,int op,const Terms& p,int n,bool own,int wallet,int& delta){
    if(op!=ClearLot||!n)return propose(b,x,op,p,n,own,wallet,delta);
    delta=0;
    if(n<1||!valid(b,x)||n>=b.Stored||n!=portion(x,b))return Unsafe;
    const int cost=int(static_cast<long long>(b.Basis)*n/b.Stored);
    if(cost<=0||cost>=b.Basis)return Unsafe;
    // The normal liquidation handles prices, ship ownership, signed terms,
    // overflow, the in-flight claim and serial exactly once on private values.
    Book part=b;
    State y=x;
    part.Stored=n;part.Basis=cost;
    int change=0;
    const int code=propose(part,y,op,p,0,own,wallet,change);
    if(code!=Clear)return code;
    part.Stored=b.Stored-n;part.Basis=b.Basis-cost;
    if(change||!valid(part,y))return Unsafe;
    b=part;x=y;
    return Clear;
}
struct Window { int Steps=0,Units=0; };
inline Window estimate(State x,Book b){
    if(!valid(b,x)||!b.Active||!b.Stored||opening(x,b))return {};
    // If the pilot elects to keep the stock, when could a local buyer next
    // take it? Committed flights still arrive even when departures are paused.
    b.Stop=1;
    for(int i=1;i<=96;++i){
        Activity a;
        if(!advance(x,x.Shift+1,a)||!step(x,a,b))return {};
        const int room=opening(x,b);
        if(room>0)return {i,smaller(room,b.Stored)};
    }
    return {};
}
}
