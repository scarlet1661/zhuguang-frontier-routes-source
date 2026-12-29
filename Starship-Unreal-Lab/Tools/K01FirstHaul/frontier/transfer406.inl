// Qiming public press. The six removable pans share a shuttle bed, not a
// treadmill. The two guillotine shields nest below the guide rail in three leaves.
struct Transfer406:Mill63{
    explicit Transfer406(Metal& m):Mill63(m){}
    static constexpr double Stroke=5.24,Rise=3.16,Surface=2.13;
    void bed(){
        // Tie the cantilever back to the sliding shoes. Neither the stock cage
        // nor the original 6 dies carries the hanging transfer load.
        for(int i=0;i<=5;i++){
            const double x=FMath::Min(23.818+2.14*i,34.50);
            box(HardSteel,x-.080,x+.080,2.75,4.41,1.31,1.46);
            bar(Edge,at(x,2.73,.99),at(x,4.10,1.32),.11);
            for(double y:{3.58,4.})post(Edge,x,y,1.45,1.80,.14,.12);
        }
        for(double y:{3.58,4.}){
            box(HardSteel,23.74,34.60,y-.10,y+.10,1.79,1.91);
            box(Edge,23.74,34.60,y-.052,y+.052,1.91,1.95);
        }
        for(double x:{Left-.18,Right+.18}){
            // Mast channels stay behind the shuttle sweep.
            cover(HardSteel,x-.10,x+.10,2.97,3.25,1.45,6.78,.048);
            box(Edge,x-.04,x+.04,3.25,3.315,2.,6.58);
            for(double z:{1.54,4.44,6.54})box(Edge,x-.067,x+.067,2.24,2.98,z-.07,z+.07);
            spun(HardSteel,at(x,3.12,6.58),at(x,3.55,6.58),.16,.16,16);
            spun(Mark,at(x,3.55,6.58),at(x,3.59,6.58),.085,.085,16);
        }
        cover(Edge,Left-.31,Right+.31,3.02,3.43,6.65,6.85,.04);
        box(HardSteel,23.753,34.59,4.286,4.392,1.215,1.31);
        // The task light is hung from the masts, outside the lift envelope.
        for(double x:{Left-.15,Right+.15}){
            box(Edge,x-.063,x+.063,3.22,5.54,6.836,6.932);
            bar(HardSteel,at(x,3.50,6.90),at(x,4.19,7.19),.066);
            bar(HardSteel,at(x,4.19,7.19),at(x,5.36,6.90),.066);
        }
        cover(HardSteel,Left-.23,Right+.23,5.23,5.57,6.722,6.85,.056);
        box(Lamp,Left+.13,Right-.13,5.26,5.49,6.691,6.722);
        for(double off:{0.,-Stroke}){
            const double l=Left+off,r=Right+off;
            for(double x:{l-.115,r+.115}){
                post(HardSteel,x,4.36,1.21,4.09,.16,.32);
                cover(Edge,x-.09,x+.09,4.49,4.55,1.19,4.11,.035);
                box(Mark,x-.085,x+.085,4.55,4.57,3.81,4.05);
                box(HardSteel,x-.12,x+.12,4.23,4.52,1.04,1.35);
            }
            box(Seal,l-.06,r+.06,4.12,4.48,.91,1.11);
            cover(HardSteel,l-.03,r+.03,4.36,4.57,1.08,1.65,.09);
            box(Edge,l,r,4.57,4.59,1.55,1.63);
            for(double x:{l+.18,r-.18}){
                box(Edge,x-.08,x+.08,3.98,4.41,1.23,1.38);
                spun(Edge,at(x,4.57,1.32),at(x,4.62,1.32),.074,.074,12);
            }
        }
        // Receiving slot under the finished shelf. The upper two tiers are
        // still readable from the gallery. The press light faces the bed.
        for(double x:{Left-Stroke,Right-Stroke})bar(Edge,at(x,2.38,3.5),at(x,3.31,3.60),.10);
        cover(Porcelain,Left-Stroke-.15,Right-Stroke+.14,2.58,3.42,3.51,3.72);
        box(Lamp,Left-Stroke+.1,Right-Stroke-.1,3.15,3.38,3.45,3.51);
    }
    // Forks sit between the two rails. They support the pallet during the
    // descent, then remain at rail height while its underframe runs sideways.
    void forks(){
        box(HardSteel,Left-.239,Right+.239,3.316,3.346,1.801,1.948);
        for(double x:{Left-.18,Right+.18}){
            box(Edge,x-.077,x+.077,3.315,3.331,1.8,2.22);
            spun(Mark,at(x,3.331,2.064),at(x,3.346,2.064),.066,.066,12);
        }
        for(int k=0;k<Benches;k+=2){
            const double x=bench(k)+.37;
            box(Edge,x-.112,x+.112,3.34,3.511,1.915,1.95);
        }
    }
    void pallet(){
        box(HardSteel,Left+.03,Right-.03,3.355,4.06,1.95,Surface);
        box(Edge,Left+.03,Right-.03,4.06,4.10,1.95,Surface);
        for(int k=0;k<Benches;k++){
            const double x=bench(k);
            box(Seal,x-.324,x+.324,3.43,4.05,Surface,Surface+.037);
            for(double s:{-.314,.314})
                box(Edge,x+s-.017,x+s+.017,3.42,4.08,Surface,Surface+.129);
        }
    }
    // A full pan holds two units of ore. A single unit never starts a die.
    void feed(int n){
        const double z=Surface+.037;
        for(int k=0;k<Benches&&k*2<n;k++){
            double x=bench(k);
            box(HardSteel,x-.278,x+.278,3.45,4.01,z,z+.40);
            cover(Primer,x-.279,x+.279,4.008,4.064,z+.027,z+.36,.045);
            box(Edge,x-.29,x+.29,3.43,4.077,z+.36,z+.432);
            for(int j=0;j<2&&2*k+j<n;j++)
                for(int i=0;i<2;i++){
                    const auto lower=at(x+(j?1.:-1.)*.132,3.59+.26*i,z+.431);
                    const auto upper=lower+V3(.012*(i-j),.022*(1-i),.118+.028*((k+2*i+j)%4));
                    hull(Frost,lower,upper,X,.237,.253,.19,.193,.21);
                    hull((i+j+k)%3?Frost:Edge,upper,upper+V3(.023,-.017,.048),X,.19,.193,.111,.132,.24);
                }
        }
    }
    // Three packs per die, each with a separate pull-out end and binding.
    void orders(int made,int privateCount){
        for(int i=0;i<made;i++){
            const double x=bench(i/3),z=Surface+.037+.329*(i%3);
            cover(i<privateCount?Porcelain:Mark,x-.29,x+.29,3.44,4.054,z,z+.329,.043);
            box(Seal,x-.144,x+.144,4.054,4.072,z+.114,z+.202);
            for(double s:{-.196,.196})
                box(Edge,x+s-.024,x+s+.024,4.054,4.077,z+.019,z+.310);
        }
    }
    void shutter(int j){
        // Nested leaves move in separate channels. At full extension the
        // overlaps stop the player seeing the change of tooling inside.
        const double y=4.135+j*.078;
        cover(j==2?Primer:Edge,Left-.028,Right+.028,y,y+.061,1.055,1.877,.056);
        box(HardSteel,Left,Right,y+.061,y+.071,1.762,1.829);
        if(j==2){
            box(Mark,Left+.086,Right-.086,y+.062,y+.073,1.640,1.717);
            for(int i=0;i<Benches;i++)box(Seal,bench(i)-.27,bench(i)+.27,y+.061,y+.069,1.39,1.508);
        }
    }
};
// Only a new, contiguous, already-settled shift starts a transfer. A first
// sighting, re-entry or stale answer paints inventory; none can start a truck.
struct Cycle406 {
    int Turn=-1,Feed=0,Made=0,Kept=0,Played=0;
    bool Armed=false;
    double Age=0.;
    static double slide(double t,double a,double b){
        const double x=t<=a?0.:t>=b?1.:(t-a)/(b-a);
        return x*x*(3.-2.*x);
    }
    void stop(){Feed=Made=Kept=0;Age=0.;}
    void see(const Line63& f,bool valid){
        if(!valid||!f.Online||f.Shift<0){Armed=false;stop();return;}
        if(!Armed||f.Shift!=Turn){
            const bool New=Armed&&f.Shift>Turn&&f.Shift-1==Turn;
            stop();
            Turn=f.Shift;Armed=true;
            if(New&&!f.Blocked&&f.Fed>=2&&f.Fed<=12&&f.Fed%2==0&&
               f.Made==f.Fed/2*3&&f.Kept>=0&&f.Kept<=f.Made){
                Feed=f.Fed;Made=f.Made;Kept=f.Kept;Played++;
            }
        }
        if(f.Blocked)stop();
    }
    bool on()const{return Feed>0;}
    bool outgoing()const{return on()&&Age>=3.92&&Age<10.99;}
    bool atRack()const{return !on()||Age>=10.99;}
    int waiting()const{return on()&&Age<3.92?Feed:0;}
    int heldBack()const{return atRack()?0:Made-Kept;}
    double z()const{return Transfer406::Rise*(1.-slide(Age,.2,2.7)+slide(Age,14.94,17.38));}
    double x()const{return -Transfer406::Stroke*(slide(Age,5.76,9.39)-slide(Age,12.06,14.68));}
    double stroke()const{return slide(Age,2.49,5.15);}
    double front(bool full)const{return full?1.:slide(Age,2.35,3.38)-slide(Age,4.53,5.53);}
    double rear(bool full)const{return full?1.:slide(Age,9.38,10.51)-slide(Age,11.28,12.06);}
    void tick(double dt){if(on()){Age+=dt;if(Age>=17.41)stop();}}
};
