// ZG-FRONTIER-HARBOUR-67. What one pier signal shows. Plain C++, no engine
// type, so the same text runs in the game and in the offline bench.
//
// A signal never invents a permission. The cool arrow, the only aspect that
// invites a pilot through a gate, needs all of: this is the pilot's own
// door, the caller says this client is cleared, and the caller reports a
// direction. Everything else is amber or dark.
struct Aspect67{
    enum Lens{Numeral,Mine,In,Out,Hold,Lenses};
    // Seconds without a refresh before the lamps go out, and the pulse of an
    // arrow while its leaves are still travelling.
    static constexpr double Stale=2.;
    static constexpr double PulseHz=.8;
    static constexpr int Steps=6;

    int Flow=0;            // 0 idle, 1 inbound, 2 outbound
    bool Own=false;        // the door this pilot was given
    bool Cleared=false;    // this client may move through its own door now
    float Motion=0.f;      // leaf travel 0..1 of that gate
    bool Seen=false;       // hardware on show at all
    double Age=1.e9;       // seconds since the last refresh
    double Beat=0.;        // phase clock of this door only

    float Level[Lenses]={};
    bool Warm[Lenses]={};

    void refresh(int flow,bool own,bool cleared,float motion,bool seen,double dt){
        flow=flow==1||flow==2?flow:0;
        // Each door keeps its own phase from the moment its traffic began:
        // three gates never blink in step.
        if(flow!=Flow||own!=Own||cleared!=Cleared)Beat=0.;else if(dt>0.)Beat+=dt<.25?dt:.25;
        Flow=flow;Own=own;Cleared=cleared;
        Motion=motion<0.f?0.f:motion>1.f?1.f:motion;
        Seen=seen;Age=0.;
        solve();
    }
    bool live()const{return Seen&&Age<=Stale;}
    bool invites()const{return live()&&Own&&Cleared&&Flow!=0;}
    void solve(){
        for(int k=0;k<Lenses;++k){Level[k]=0.f;Warm[k]=false;}
        if(!live())return;
        const bool moving=Motion>.02f&&Motion<.98f;
        float arrow=1.f;
        if(moving){
            double p=Beat*PulseHz;p-=double(long long(p));
            const double wave=p<.5?p*2.:2.-p*2.;
            const int step=int(wave*Steps+.5);
            arrow=.5f+.5f*float(step)/float(Steps);
        }
        Level[Numeral]=Own?.85f:.16f;
        Level[Mine]=Own?.9f:0.f;
        const bool mine=Own&&Cleared;
        if(Flow==1){Level[In]=arrow;Warm[In]=!mine;}
        if(Flow==2){Level[Out]=arrow;Warm[Out]=!mine;}
        if(Own&&!Cleared){Level[Hold]=1.f;Warm[Hold]=true;}
    }
};
// The marker on the pier between two gates. Amber while a ship other than
// this pilot's own cleared movement uses either neighbouring gate: the free
// side is the one whose marker stays cool.
struct Divider67{
    float Level=0.f;bool Warm=false;
    void solve(const Aspect67& A,const Aspect67& B){
        const bool live=A.live()||B.live();
        const bool hot=(A.live()&&A.Flow!=0&&!A.invites())||(B.live()&&B.Flow!=0&&!B.invites());
        Level=!live?0.f:hot?.8f:.12f;Warm=live&&hot;
    }
};
// Pilot-local Y of the slip datum of a physical door. Door is the painted
// number 1..3, Home the 0-based door this pilot was given.
inline double doorY67(int Door,int Home){return 8800.*double(Home-(Door-1));}
