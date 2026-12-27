// The market and charter remain the only inventory writers. Observe the
// actual bonus phase between scheduled arrival and the next departure.
namespace ZGCapacity366 {
using namespace ZGCharter;
struct Run {
    int At=0,Required=0,Primary=0,Meals=0,Space=0,Shortage=0,Potential=0,Made=0;
    int lack()const{return larger(0,Required-Primary);}
};
struct Window {Run Line[3];};
inline int lot(int station){return station==Mine?6:4;}
inline Window beforeStep(State x,const Book& b){
    // Landing of a signed consignment precedes the bonus production phase.
    // None of the destination bins is an output bin. Its quantity can,
    // however, be exactly the missing input.
    if(b.Active&&b.Mode==InTransit&&b.Until==x.Shift){
        const int bin=Roads[b.Plan.Lane].To;
        x.Held[bin]-=b.Plan.Units;
        x.Qty[bin]+=b.Plan.Units;
    }
    Window w;
    for(int i=0;i<Ports;++i){
        auto& line=w.Line[i];line.At=x.Shift;
        line.Space=space(x,outputBin(i));
        line.Required=i==Hub?4:i==Farm?1:2;
        line.Primary=x.Qty[i==Hub?HubOre:i==Farm?FarmParts:MineParts];
        if(i==Mine)line.Meals=x.Qty[MineFood];
        if(i==Hub)line.Shortage=x.Short[Hub];
    }
    // A hypothetical plant is tested on this shift only. It never feeds
    // resources into later rows of a historical projection.
    Activity probe;Book trial=b;trial.Built=7;trial.Extra=0;
    output(x,trial,probe);
    for(int i=0;i<Ports;++i)w.Line[i].Potential=probe.Made[i];
    return w;
}
inline bool finish(Window& w,const Activity& base,const Activity& after,const Book& b,int prior){
    int extra=0;
    for(int i=0;i<Ports;++i){
        auto& line=w.Line[i];line.Made=after.Made[i]-base.Made[i];
        if(line.Made!=((b.Built&(1<<i))?line.Potential:0))return false;
        extra+=line.Made;
    }
    return b.Extra-prior==extra;
}
inline Run forecast(State x,Book b,int station,bool preview){
    if(station<0||station>=Ports||!valid(b,x))return {};
    if(preview){
        int delta=0;
        if(origin(b.Plan.Lane)!=station||propose(b,x,Expand,b.Plan,0,b.Own!=0,0,delta)!=Clear)return {};
    }
    for(int n=0;n<4;++n){
        Activity a;
        if(!advance(x,x.Shift+1,a))return {};
        if(x.Shift%4==0){
            auto w=beforeStep(x,b);
            const Activity prior=a;
            const int previous=b.Extra;
            if(!step(x,a,b)||!finish(w,prior,a,b,previous))return {};
            return w.Line[station];
        }
        if(!step(x,a,b))return {};
    }
    return {};
}
}