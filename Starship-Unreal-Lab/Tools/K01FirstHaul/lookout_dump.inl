// Native dimensioned space. Serialize the actual Metal sections, the quay
// operator's animation and assigned slips rather than approximating in JS.
static FILE* rows;
static void block(const void* p,size_t n){
    if(fwrite(p,1,n,rows)!=n)std::abort();
}
static void number(int v){block(&v,4);}
static void vec(V3 p){block(&p,24);}
static void wire(const char* name,const Metal& m){
    int count=0;
    for(int k=0;k<Count;k++)count+=m.Sections[k].Face.Num()/3;
    if(!count)return;
    number((int)strlen(name));block(name,strlen(name));
    for(int k=0;k<Count;k++){
        const auto& a=m.Sections[k];
        auto nv=a.Vertex.Num(),nf=a.Face.Num();
        if(nv!=a.Normal.Num()||nf%3||nv!=a.UV.Num())std::abort();
        number(nv);number(nf);
        for(int i=0;i<nv;i++){
            const auto p=a.Vertex[i]*.01;
            const auto n=a.Normal[i];
            // UE X bow / Y starboard / Z up -> glTF -Z / X / Y.
            const float v[]={float(p.Y),float(p.Z),-float(p.X),
              float(n.Y),float(n.Z),-float(n.X),float(a.UV[i].X),float(a.UV[i].Y)};
            block(v,sizeof(v));
        }
        for(int i:a.Face)number(i);
    }
}
static void build(){
#define INSTRUMENT(Group,Func) {Metal T;Daybreak D(T);D.Func;wire(Group,T);}
    INSTRUMENT("arc",bow())
    INSTRUMENT("axial",mainLine())
    INSTRUMENT("shadeFrame",lightDecks())
    INSTRUMENT("primary",headwork())
    INSTRUMENT("spine",spine())
    INSTRUMENT("transfer",transfer())
    INSTRUMENT("terminal",terminal())
    for(int i=-1;i<=1;++i){
        INSTRUMENT(i<0?"portA":(i>0?"portC":"portB"),slip(i))
        INSTRUMENT(i<0?"storeA":(i>0?"storeC":"storeB"),warehouse(i))
    }
#undef INSTRUMENT
#define SERVICE(Group,Func) {Metal T;Basin D(T);D.Func;wire(Group,T);}
    SERVICE("beacon",runway())
    {Metal F;
     track(F,1);track(F,-1);
     for(int s:{-1,1}){
        frame(F,1,s,true);frame(F,1,s,false);frame(F,-1,s,false);
        rangeGlass(F,F,s);
        Metal A;TerminalLight L(A);L.build(s);
        wire(s<0?"entryL":"entryR",A);
        Metal B;aft(B,s);wire(s<0?"exitL":"exitR",B);
     }
     wire("machining",F);
    }
    {Metal S;ScaleHouse D(S);D.depot();wire("balance",S);}
    {Metal S;Arcade D(S);D.build();wire("hall",S);}
    {Metal S;Arcade D(S);D.floorFinish();wire("floorFinish",S);}
    {Metal S;Arcade D(S);D.guardLites();wire("railGlass",S);}
    {Metal S;Arcade D(S);D.grate();wire("fence",S);}
    {Metal S;seathouse(S,true);wire("island",S);}
    {Metal S;seathouse(S,false);wire("rest",S);}
    for(int k=0;k<2;k++){Metal S;railTruck(S,k);wire(k?"tanker":"wagon",S);}
    for(int k=0;k<3;k++){Metal S;portHoist(S,k);wire(k==0?"gantry":k==1?"yoke":"straps",S);}
    for(double k:{-1.,1.}){Metal S;Arcade D(S);D.leaf(k);wire(k<0?"lockL":"lockR",S);}
    // Audit dimensions of existing wpart slabs. This is a scale reference
    // for the actor in the cooked map, never a second in-game floor.
    {Metal S;ScaleHouse D(S);D.top(HardSteel,0.,0.,0.,96.,48.,1.2);
     D.top(HardSteel,0.,27.26,0.,5.9,6.52,.52);
     wire("boundsDeck",S);}
    {Metal S;SlipHouse D(S,1.,1);D.build();wire("lockside",S);}
    {Metal S;SlipHouse D(S,1.,1);D.shutter();wire("splitDoor",S);}
    SERVICE("shuttle",vessel(0))
    SERVICE("tender",vessel(1))
    SERVICE("hoist",hoist())
#undef SERVICE
}
int main(){
    if(fopen_s(&rows,"scan.bin","wb")!=0)return 1;
    build();
    for(int u=0;u<=8;u++){
        Metal S;ScaleHouse Read(S);Read.display(u);
        char label[]="load0";label[4]=char('0'+u);wire(label,S);
    }
    number(0);
    const double travel=WFQuay::LeafStrokeCM*.01;block(&travel,8);
    for(int n=-1;n<=1;n++)vec(Daybreak::socket(n));
    vec(ScaleHouse::dial(1.));vec(ScaleHouse::dial(-1.));
    {Metal T;Daybreak S(T);
     vec(S.O);vec(S.N);number(Daybreak::Districts);
     for(int k=0;k<Daybreak::Districts;k++){
         auto pose=S.district(k);vec(pose.centre);vec(pose.n);vec(pose.t);vec(pose.h);
     }
    }
    number(Daybreak::Steps);
    for(int i=0;i<Daybreak::Steps;++i){
        double px=Daybreak::stepAt(i);
        vec(V3(px,Daybreak::WalkY,Daybreak::stepTop(i)));
    }
    vec(V3(Daybreak::stepAt(Daybreak::Steps),Daybreak::WalkY,Daybreak::WalkFloor));
    Arcade::lighting([](V3 a,V3 b,double cd,double r,bool warm){vec(a);vec(b);vec({cd,r,double(warm)});});
    vec({});vec({});vec({});
    for(int k=0;k<2;k++)for(int p=0;p<8;p++)for(int i=0;i<=5120;++i){
        double scale=1.;V3 a=Arcade::truckAnchor(k,p,Arcade::work(k,i*.05),scale);
        vec(a);block(&scale,8);
    }
    const auto call=WFQuay::Book(1,true,0.);
    for(int k=0;k<2;++k)for(int j=0;j<=900;j++){
        const auto f=WFQuay::Ferry(call,k,j*.1);
        const double q[]={f.D,f.Y,f.Z,f.Open,f.Crane};
        block(q,sizeof(q));
    }
    return fclose(rows);
}
