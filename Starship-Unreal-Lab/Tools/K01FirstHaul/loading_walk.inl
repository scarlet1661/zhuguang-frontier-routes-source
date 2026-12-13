// Same kinked shear wall as the cargo transfer trunk. Measurements from
// the existing wpart_00737 outline (X 34,42,32 at Y 38,78,103 m).
static void serviceDeck(Metal& M,V3 A,V3 B,int bays,int phase){
    const auto W=(B-A).Size();
    const auto U=(B-A)/W,V=V3::UpVector,D=U^V;
    Machined F(M);
    M.place(A,U,V,D);
    auto p=[&](double u,double h,double z){return M.pt({u,h},z);};
    auto lay=[&](int mat,double h0,double h1,double z0,double z1,int n){
        for(int j=0;j<n;j++){
            const double x=W*j/n,y=W*(j+1)/n;
            V3 outward=D*(h1-h0)-V*(z1-z0);
            M.Sections[mat].quad(p(x,h0,z0),p(y,h0,z0),p(y,h1,z1),p(x,h1,z1),outward);
        }
    };
    // One cut-away section between two decks makes room for thermal condensers.
    lay(HardSteel,-1140.,-947.,-229.,148.,1);
    lay(Edge,-947.,-894.,148.,159.,1);
    lay(HardSteel,-894.,-162.,159.,72.,1);
    lay(Primer,-162.,-102.,72.,117.,1);
    lay(HardSteel,-102.,698.,117.,117.,1);
    lay(Primer,698.,948.,117.,83.,1);
    lay(Edge,948.,1007.,83.,-243.,1);
    for(int k:{0,1,2}){
        double z=-649.+124.*k;
        F.rod(k==0?HardSteel:Edge,p(-8.,z,202.),p(W+8.,z,202.),k==2?27.:39.,14);
    }
    // A bridge level and a shift room level above it.
    for(int k:{0,1}){
        double z=k==1?487.:143.;
        M.pad(Seal,W*.5,z,W,236.,109.,121.,4.,1.);
        int n=bays*6;
        for(int i=0;i<n;i++){
            double w=W/n,x=w*(i+.5);
            int frame=(i+phase+k*5)%18;
            M.pad(frame>=11&&frame<=15?Primer:Glass,x,z,w-9.,201.,119.,131.,3.,1.);
            if(frame<11){
                double h=(frame%5==4)?60.:23.;
                M.pad(frame%4==0?Frost:Edge,x,z+74.,w-24.,h*.22,128.,132.,1.,.82);
                if(frame%4==1)M.pad(HardSteel,x,z-13.,w-8.,13.,128.,167.,.8,.41);
            }
            if(i)M.pad(Edge,w*i,z,8.,209.,116.,149.,1.,.4);
        }
        M.pad(Primer,W*.5,z-145.,W+2.,54.,91.,193.,7.,3.);
        M.pad(Edge,W*.5,z-118.,W+3.,9.,128.,199.,2.,1.);
        M.pad(HardSteel,W*.5,z+121.,W+4.,43.,98.,223.,3.,2.);
        M.pad(Edge,W*.5,z+136.,W+4.,14.,161.,224.,2.,.73);
    }
    for(int i=0;i<2*bays+1;i++){
        auto x=W*i/(2*bays);
        auto w=(i%2==0)?84.:38.;
        M.pad(HardSteel,x,-481.,w,899.,87.,269.,13.,6.);
        M.pad(Primer,x,-581.,w-9.,638.,256.,282.,11.,3.);
        M.pad(Edge,x,324.,w*.36,783.,106.,229.,4.,2.);
        for(int k=0;k<=5;k++){
            double v=-825.+k*91.;
            F.rod(Edge,p(x,v,276.),p(x,v,291.),7.4,8);
        }
        if(i<2*bays){
            const double b=W/(2*bays);
            M.pad(Primer,x+b*.5,825.,b-3.,277.,53.,117.,9.,4.);
            M.pad(HardSteel,x+b*.5,728.,b-21.,51.,93.,126.,2.,1.);
            if(i==phase)M.pad(Mark,x+b*.5,883.,b-66.,21.,111.,122.,3.,2.);
        }
    }
    for(int end:{0,1}){
        double x=W*end;
        for(int k=0;k<3;k++){
            double h=-649.+124.*k;
            F.rod(Primer,p(x-35.,h,202.),p(x+35.,h,202.),51.,12);
        }
        M.pad(Primer,x,5.,51.,1826.,-121.,181.,18.,6.);
    }
}
static void highBayMetal(Metal& M){
    cradle(M);
    DockJacket J(M);
    J.hall();
    serviceDeck(M,{3400,3800,0},{4200,7800,0},4,0);
    serviceDeck(M,{4200,7800,0},{3200,10300,0},3,2);
    serviceDeck(M,{3200,10300,0},{1900,11900,0},2,1);
}
