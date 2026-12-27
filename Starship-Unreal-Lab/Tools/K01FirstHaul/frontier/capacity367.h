// Four extra windows and the ordinary production displaced by them.
// The two runs share the same initial commitments. Each evolves independently,
// including the one-unit ore recovery from active research contracts.
namespace ZGCapacity367 {
using namespace ZGCapacity366;
struct Projection {
    Run First;
    int Total=0,Overtime=0;
    bool Valid=false;
};
template<class Survey>
inline Projection predict(State x,Book b,int station,bool invest,Survey support){
    if(station<0||station>=Ports||!valid(b,x))return {};
    if(invest){
        int delta=0;
        if(origin(b.Plan.Lane)!=station||propose(b,x,Expand,b.Plan,0,b.Own!=0,0,delta)!=Clear)return {};
    }
    Projection p;
    for(int offset=1;offset<=16;++offset){
        Activity a;
        if(!advance(x,x.Shift+1,a))return {};
        const bool first=!p.First.At&&x.Shift%4==0;
        if(first)p.First=beforeStep(x,b).Line[station];
        const int base=a.Made[station];
        if(!step(x,a,b))return {};
        if(first)p.First.Made=a.Made[station]-base;
        p.Overtime+=a.Made[station]-base;
        support(x,a);
        p.Total+=a.Made[station];
    }
    p.Valid=true;return p;
}
}