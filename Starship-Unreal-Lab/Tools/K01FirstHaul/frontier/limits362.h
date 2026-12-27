// All decisions continue to pass through the real quote, propose and step.
// A view owns no book, inventory, wallet or event stream.
namespace ZGLimits362 {
using namespace ZGCharter;
struct Gap {
    int Code=0,N=0;
};
struct Facts {
    int First=0,Count=0,Required=0,Profit=0;
    Gap Gaps[7]{};
    void add(int why,int n){if(n>0)Gaps[Count++]={why,n};}
    int gap(int why)const{
        for(int i=0;i<Count;i++)if(Gaps[i].Code==why)return Gaps[i].N;
        return 0;
    }
};
inline Facts inspect(const State& x,const Book& b){
    Facts f;
    const auto& p=b.Plan;
    if(!valid(b,x)){f.First=Unsafe;return f;}
    const auto q=quote(x,b);
    f.First=q.ReasonCode;
    if(b.Mode||b.Run>=p.Runs)return f;
    const int prepaid=q.Stock?b.Basis*q.Stock/b.Stored:0;
    f.Required=q.Cost-prepaid+q.Fees;
    f.Profit=q.Gross-q.Cost-q.Fees;
    f.add(Scarce,p.Units-q.Stock-usable(x,p.Lane));
    if(!b.Pledged)f.add(Filled,p.Units-space(x,Roads[p.Lane].To));
    f.add(Expensive,q.Buy-p.Cap);
    f.add(LowBid,p.Floor-q.Bid);
    f.add(Unprofitable,p.Margin-f.Profit);
    f.add(Cash,f.Required-b.Float);
    f.add(Overflow,q.Gross-(MaxMoney-larger(b.Float,larger(b.Turnover,b.Net))));
    return f;
}
struct Trial {
    int Code=Unsafe; // failure of the proposed operation, not the freight quote
    Facts After;
    int N=0,Returned=0,Departed=0,Stopped=0;
};
inline Trial tryOrder(State x,Book b,int op,int amount,int wallet){
    Trial t;
    Terms p=b.Plan;
    if(op==Reassign)p.Units=amount;
    const int before=b.Float;
    int delta=0;
    t.Code=propose(b,x,op,p,op==Deposit?amount:0,b.Own!=0,wallet,delta);
    if(t.Code!=Clear)return t;
    t.After=inspect(x,b);
    t.N=amount;t.Stopped=b.Stop;t.Returned=b.Float-before;
    return t;
}
inline Trial smallerLoad(const State& x,const Book& b,int wallet){
    Trial answer;
    if(b.Mode||b.Pledged||b.Run>=b.Plan.Runs){answer.Code=Busy;return answer;}
    // A reduction is a new mandate. Never silently change a signed plan.
    for(int n=b.Plan.Units-1;n>0;--n){
        auto attempt=tryOrder(x,b,Reassign,n,wallet);
        if(attempt.Code!=Clear)return attempt;
        if(attempt.After.First==Clear)return attempt;
        if(!answer.N)answer=attempt;
    }
    return answer;
}
inline Trial waitOne(State x,Book b){
    Trial t;
    Activity activity;
    if(!b.Active||!valid(b,x)||b.Mode||b.Run>=b.Plan.Runs)return t;
    const int old=b.Run;
    // Same ordering as District::shift through the charter dispatch point.
    if(!advance(x,x.Shift+1,activity)||!step(x,activity,b))return t;
    t.Code=Clear;t.Departed=int(b.Mode==InTransit&&b.Run==old+1);
    t.After=inspect(x,b);t.Stopped=b.Stop;
    return t;
}
}
