// A proposal is a reversible preview. Only the ordinary signed Switchboard quote
// can be committed. No assumed credit for removed gear: existing ownership persists.
namespace ZGFit314 {
using ZGBus::Assembly;
struct Plan {
    Assembly Rig{};
    int Changes=4,Touches=4,Lost=4;
};
struct Options {Plan Rows[2]{};int Count=0;};
inline int different(const Assembly& a,const Assembly& b){
    return (a.slot(0)!=b.slot(0))+(a.slot(1)!=b.slot(1))+(a.slot(2)!=b.slot(2));
}
inline bool ahead(const Plan& x,const Plan& y){
    if(x.Changes!=y.Changes)return x.Changes<y.Changes;
    if(x.Touches!=y.Touches)return x.Touches<y.Touches;
    if(x.Lost!=y.Lost)return x.Lost<y.Lost;
    if(x.Rig.Price!=y.Rig.Price)return x.Rig.Price<y.Rig.Price;
    if(x.Rig.Net!=y.Rig.Net)return x.Rig.Net>y.Rig.Net;
    return x.Rig.Hardware<y.Rig.Hardware;
}
template<class MayFit> Options suggest(int before,int draft,int keep,int hold,bool insulated,int owned,
                                       int occupied,int cash,MayFit mayFit){
    Options result;
    if(keep<0||keep>=3||cash<0)return result;
    const auto current=ZGBus::evaluate(before,hold,insulated,owned,occupied);
    const auto desired=ZGBus::evaluate(draft,hold,insulated,owned,occupied);
    if(current.Problem||desired.Problem==ZGBus::Unknown||draft==before)return result;
    if(!desired.Problem&&desired.Price<=cash&&mayFit(desired))return result;
    // The highlighted slot is locked. This visits every rack containing
    // the requested part there without considering permutations of the lock.
    for(int a=0;a<ZGBus::Total;++a)for(int b=0;b<ZGBus::Total;++b){
        const int rack=ZGBus::replace(ZGBus::replace(draft,(keep+1)%3,a),(keep+2)%3,b);
        if(rack==draft||rack==before)continue;
        const auto offer=ZGBus::evaluate(rack,hold,insulated,owned,occupied);
        if(offer.Problem||offer.Price>cash)continue;
        Plan p{offer,different(offer,desired),different(offer,current),0};
        if(result.Count&&(p.Changes>result.Rows[0].Changes||
            (p.Changes==result.Rows[0].Changes&&p.Touches>result.Rows[0].Touches)))continue;
        for(int i=1;i<ZGBus::Total;++i)if(desired.has(i)&&!offer.has(i))++p.Lost;
        if(!mayFit(offer))continue;
        if(result.Count&&(p.Changes<result.Rows[0].Changes||p.Touches<result.Rows[0].Touches))result.Count=0;
        int pos=0;
        while(pos<result.Count&&result.Rows[pos].Rig.Mask!=offer.Mask)++pos;
        if(pos<result.Count&&!ahead(p,result.Rows[pos]))continue;
        if(pos==2&&!ahead(p,result.Rows[1]))continue;
        if(pos==result.Count&&result.Count<2)++result.Count;
        result.Rows[pos==2?1:pos]=p;
        if(result.Count==2&&ahead(result.Rows[1],result.Rows[0])){
            auto swap=result.Rows[0];result.Rows[0]=result.Rows[1];result.Rows[1]=swap;
        }
    }
    return result;
}
}
