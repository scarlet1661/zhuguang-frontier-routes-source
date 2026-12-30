// One buyer's notice for one face. The rock and the lease alone decide it, so it
// can be read before the first core and says the same however often it is read.
struct Want {
    int Port=0,Units=0,Grade=0,Pay=0,Until=0;
    bool Refined=false;
};
inline int freight(int port){return port==Foundry?24:port==North?16:0;}
inline int rawRate(int grade,int port){return 24+grade/60+freight(port);}
inline int refinedRate(int port){return 193+freight(port)+(port==Foundry?26:0);}
inline int sorted(const Body& b){return minv(9430,b.Grade+4*b.Waste/5);}
// Metal in a lot as it leaves the rock. Fewer units than the hole holds are the picked half.
inline int cut(const Body& b,int units){
    return units<b.Units?minv(b.Units*b.Grade,sorted(b)*units)/units:b.Grade;
}
inline Want want(int rock,int access){
    Body hole[8];
    for(int i=1;i<8;++i)hole[i]=face(rock,access,i);
    if(!hole[1].Units)return {};
    Want w;
    w.Port=Belt+(access+rock)%3;w.Refined=(access/3+rock)%3==0;w.Until=(access+1)*4*Period;
    const auto plain=[&](int i){return hole[i].Units*rawRate(hole[i].Grade,w.Port);};
    // A hole can answer a notice when no other is as thick and richer. The
    // brightest trace among the holes that are thick enough is always one.
    int front[7]={},count=0,top=0;
    for(int i=1;i<8;++i){
        bool beaten=false;
        for(int j=1;j<8;++j)beaten|=j!=i&&hole[j].Units>=hole[i].Units&&(hole[j].Grade>hole[i].Grade||
            (hole[j].Grade==hole[i].Grade&&(hole[j].Units>hole[i].Units||j<i)));
        if(beaten)continue;
        front[count++]=i;
        if(!top||plain(i)>plain(top))top=i;
    }
    // The plain price already gets the most valuable hole dug. A buyer pays
    // for another one, as long as that keeps 65% of the value.
    int other[7]={},choices=0;
    for(int k=0;k<count;++k)if(front[k]!=top&&plain(front[k])*100>=plain(top)*65)other[choices++]=front[k];
    unsigned draw=unsigned(access+1)*2246822519u+unsigned(rock+1)*3266489917u;
    draw^=draw>>15;
    const Body& b=hole[choices?other[draw%unsigned(choices)]:top];
    const int milled=b.Units*b.Grade*recovery(b.Waste,true)/10000*refinedRate(w.Port)/10000-12*b.Units;
    // Wet clay lifts a trace by up to 330 of grade. The line stays below that.
    w.Units=b.Units;w.Grade=(b.Grade-350)/100*100;
    w.Pay=(200+plain(top)-(w.Refined?milled:b.Units*rawRate(b.Grade,w.Port)))/10*10;
    return w;
}
inline bool meets(const Lot& l,const Want& w,int port,int stamp){
    return port==w.Port&&stamp<w.Until&&l.Units>=w.Units&&l.Phase==(w.Refined?Ingot:Ore)&&
        cut(face(l.Rock,l.Lease,l.Line),l.Units)>=w.Grade;
}
// Rules 1 had two shift peaks which nobody saw before landing. A sale booked
// under them keeps its price. Rules 2 put that money on the notices.
inline int net(const Lot& l,int port,int stamp,int rules=2){
    if(l.Units<1||l.Metal<1||port<Belt||port>Foundry)return 0;
    const int phase=rules==1?(turn(stamp)+port)%5:0;
    const int raw=rawRate(l.Metal/l.Units,port)+(phase==1?28:0);
    const int concentrate=refinedRate(port)+((phase==2||phase==3)?84:0);
    int gross=l.Phase==Ore?raw*l.Units:l.Metal*concentrate/10000;
    if(rules>1){
        const auto w=want(l.Rock,l.Lease);
        if(meets(l,w,port,stamp))gross+=w.Pay;
    }
    return int((static_cast<long long>(gross)*l.ShareBP)/10000);
}
