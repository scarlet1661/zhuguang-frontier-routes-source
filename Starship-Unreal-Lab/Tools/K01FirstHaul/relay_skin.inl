// Relay P1 outer faces, in the same centimetre frame as the P1 solids.
// Use the surveyed radiator, service module and comms gantry, not billboards.
static void radiator(Metal& M){
    const V3 Z=V3::UpVector;
    for(int n=0;n!=8;++n){
        const double A=.2+UE_PI*.25*n;
        // Author frame (east,north,Z) maps to (north,east,Z).
        const V3 Span(FMath::Sin(A),FMath::Cos(A),0.),T(FMath::Cos(A),-FMath::Sin(A),0.);
        const double H=7200.+1000.*(n%2);
        const V3 C=V3(1500,17000,H)+3800.*Span;
        for(double Face:{1.,-1.}){
            M.place(C,Span,Z,T*Face);
            // Pair the return and supply headers on the mast, seat the
            // thin panels between their rails. Original panel depth 25 cm,
            // folded lip 42 cm, separate thermal areas across four courses.
            for(int row=0;row<4;row++){
                const double v=1200.*row-1800.;
                for(int plate=0;plate<5;plate++){
                    const double x=(plate-2)*1122.+48.;
                    auto Colour=(plate==0||(plate==4&&row%2==0))?Porcelain:row%2?Edge:Glass;
                    M.pad(Colour,x,v,1090,1092,24.,32.,57.,7.);
                    M.pad(HardSteel,x-511.,v,29.,907.,31.,38.);
                    // Inset the capillary returns into one large face. The
                    // uneven outer bus and weld lines remain visible edge-on.
                    for(int i:{-1,1})
                        M.pad(Primer,x+10.,v+293*i,901.,39.,31.6,37.,11.,3.);
                }
                for(int col=0;col<6;col++)
                    M.pad(HardSteel,48.+1122.*(col-2.5),v,36.,1158.,24.,40.);
            }
            M.pad(HardSteel,-2813,0,304,4715,24.,40.);
            for(double Root:{-2899.,-2721.})
                M.pad(Edge,Root,0,72.,4691.,39.,43.,14.,3.);
            for(int n0=-2;n0<=2;n0++){
                M.pad(HardSteel,-2813,1166*n0,285,69,40.,50.,4.,5.);
                M.pad(Mark,-2813,1166*n0,148,40,49.,54.,5.,2.);
            }
            M.pad(HardSteel,2901,0,88,4738,24.,39.);
            for(int s:{-1,1}){
                M.pad(Seal,0,s*2354,5892,63,24.,41.);
                M.pad(Edge,70,s*2342,5472,26,40.,47.);
            }
        }
    }
}
static void receivingBridge(Metal& M){
    const V3 X=V3::XAxisVector,Y=V3::YAxisVector,Z=V3::UpVector;
    // The two plinths are directly above the canopy beams at z=23.10 m.
    // Rails clear the entire cargo aperture; we keep the open sky between.
    for(const double d:{-1.,1.}){
        const V3 Lateral=Y*d;
        M.place(V3(3975,0,0),Lateral,Z,X);
        M.pad(HardSteel,1604,2344,392,80,-164,188,18,11);
        M.pad(Primer,1613,2397,264,82,-150,178,16,11);
        M.pad(HardSteel,1994,2627,1100,143,-154,156,26,11,.641,Edge);
        M.pad(Primer,1996,2624,1038,104,149,181,13,9,.641);
        M.pad(Mark,1998,2625,785,32,178,191,6,3,.641);
        M.pad(Primer,2395,2967,231,239,-148,176,36,13);
        M.pad(Seal,2395,2967,159,90,174,193,11,3);
        M.pad(Glass,2395,2967,129,55,192,197,6,2);
        M.pad(HardSteel,2400,3675,118,1270,112,172,18,8);
        for(int k=0;k<3;++k){
            M.pad(Primer,2399,3252+k*400,157,333,146,184,18,9);
            M.pad(Seal,2399,3252+k*400,91,263,183,191,11,3);
            M.pad(Edge,2399,3252+k*400,52,211,190,200,6,3);
        }
        M.pad(HardSteel,2395,4410,211,493,-135,171,18,9);
        M.pad(Primer,2376,4450,208,287,165,193,21,11);
    }
    M.place(V3(3975,0,0),Y,Z,X);
    for(int s:{-1,1}){
        M.pad(Edge,0,4500+s*149,4689,68,144.,177,9,6);
        M.pad(Seal,0,4500+s*162,4552,33,176,189,8,5);
    }
    for(int bay=-4;bay<4;++bay){
        M.pad(Primer,bay*600+300,4500,591,72,138,179,9,4,FMath::Atan2(3.,6.));
        M.pad(Edge,bay*600+300,4500,243,32,178,182,6,2,FMath::Atan2(3.,6.));
    }
    // Three receivers with separate azimuth drives and tripod feeds.
    // Diameter, focal axis and face taper follow the authored paraboloids.
    for(double a:{-1400.,0.,1400.}){
        M.place({3975,a,4650},Y,Z,X);
        M.pad(Seal,0,85,456,172,-140,163,31,10);
        M.pad(Primer,0,213,196,254,-140,118,27,14);
        M.pad(Edge,0,69,360,50,162,173,8,4);
        const V3 D=V3(1.,0.,.35).GetSafeNormal(),B=D^Y;
        const V3 Centre=V3(3995,a,5050)-D*110.;
        auto Ring=[&](double r,double t,double h){return Centre+D*h+(FMath::Cos(t)*Y+FMath::Sin(t)*B)*r;};
        for(int j=0;j<32;j++){
            const double u=j*UE_PI/16.,v=u+UE_PI/16.;
            M.Sections[HardSteel].quad(Ring(288,u,111),Ring(330,u,123),Ring(330,v,123),Ring(288,v,111),D);
            M.Sections[Edge].quad(Ring(330,u,123),Ring(330,u,65),Ring(330,v,65),Ring(330,v,123),
                                     Ring(1,(u+v)*.5,0)-Centre);
            M.Sections[Edge].quad(Ring(278,u,104),Ring(292,u,115),Ring(292,v,115),Ring(278,v,104),D);
        }
        const V3 focus=Centre+D*248.;
        for(int j=0;j<3;j++){
            V3 A=Ring(178.,j*2.*UE_PI/3.+.18,24.);
            const V3 axis=(focus-A).GetSafeNormal(),across=(axis^D).GetSafeNormal();
            const double len=(focus-A).Size();
            for(double s:{1.,-1.}){
                M.place((A+focus)*.5,axis,across,(axis^across)*s);
                M.pad(Seal,0.,0.,len+5.,24.,-1.,11.,3.,2.);
            }
        }
        M.place(focus,Y,B,D);M.pad(HardSteel,0,0,103,99,-34,31,32,7);M.pad(Glass,0,0,72,71,30,41,26,4);
    }
}
static void relayCabin(Metal& M){
    const V3 X=V3::XAxisVector,Y=V3::YAxisVector,Z=V3::UpVector;
    // ServiceModule including the exposed operating side and upper return.
    M.place({-8100,12000,4000},Y,Z,X);
    for(double a:{-1840.,1840.}){
        M.pad(Seal,a,0,362,1791,-43,29,61,15);
        M.pad(HardSteel,a,0,277,1711,24,94,63,28,0,Edge);
        for(int k=0;k<3;k++)
            M.pad(Edge,a,656*(k-1),282,132,90,133,32,11);
    }
    for(double a:{-766.,766.}){
        M.pad(Seal,a,0.,1463,1480,-1.,27.,133,11);
        M.pad(Primer,a,-40.,1366,1270,26,47,118,18);
        for(int n=0;n<2;n++){
            M.pad(HardSteel,a,19+467*n,1279,355,45,81,55,18);
            for(int k=-2;k<3;k++)
                M.pad((k+n*3)%4==0?Lamp:Glass,a+235*k,23+467*n,189,221,79,92,36,6);
        }
        M.pad(HardSteel,a,-485,1178,201,44,72,31,9);
        for(int k=-2;k<=2;k++)M.pad(Edge,a,-493+k*30,1033,16,71,102,4,3);
    }
    M.pad(HardSteel,0,1345,3003,617,-254,25,67,8);
    for(int j=-3;j<=3;j++){
        M.pad(Edge,j*402.,1344,362,498,23,63,42,16);
        M.pad(HardSteel,j*402.,1348,277,308,59,84,26,8);
    }
    // Device trunk on mesh_1371. Use its real inclined basis and keep
    // the lower bearing exposed within the opening, not a floating panel.
    const V3 P(4470.9473,8033.0566,1757.264);
    const V3 Span(.9180891,.35697466,.17228313);
    const V3 Out(.36239338,-.93202525,0.);
    const V3 Top(-.16057222,-.06243426,.98504746);
    M.place(P,Span,Top,Out);
    M.pad(HardSteel,0,0,2985,991,489,547,82,14);
    for(double v:{-402.,420.})M.pad(Edge,0,v,2874,153,537,584,20,15);
    for(int j=-2;j<3;j++){
        const double u=550.*j;
        M.pad(Seal,u,-7.,536,661,543,582,52,10);
        M.pad(Primer,u,-34.,466,583,579,605,48,12);
        M.pad(HardSteel,u,51.,427,343,604,628,42,9);
        for(int k=-1;k<=1;k++)M.pad(Edge,u,69.+93*k,358,47,625,669,10,5);
        M.pad(j==2?Lamp:Mark,u,-210.,235,34,604,619,6,4);
    }
    const V3 Foot(2800,5100,0),Base(3500,8800,0);
    const V3 Run=(Base-Foot).GetSafeNormal();
    M.place(Foot,Run,Z,Run^Z);
    const double Pitch=(Base-Foot).Length()/6.;
    M.pad(Seal,Pitch*3.,1495,6.*Pitch,1002,-24,58,97,9);
    for(int j=0;j<6;j++){
        const double u=(j+.5)*Pitch;
        M.pad(Edge,u,1495,Pitch-21.,859,55,101,48,29);
        M.pad(Primer,u,1499,Pitch-61.,776,100,130,39,11);
        M.pad(Seal,u,1632,Pitch-129.,372,129,149,32,11);
        for(int k=-1;k<=1;k++)
            M.pad((j==1&&k!=1)||j==4?Frost:Glass,u+155*k,1631,131,284,148,157,22,4);
        M.pad(HardSteel,u,1288,Pitch-158.,112,126,165,27,18);
    }
}
UPrimitiveComponent* relayEquipment(AWayfarerWorld& Owner,USceneComponent* Base){
    UMaterialInterface* Paint[Count]={
        facing(Owner,{.013f,.024f,.037f},{.006f,.008f,.013f}),
        facing(Owner,{.048f,.084f,.111f},{.01f,.019f,.031f},.47,.46),
        facing(Owner,{.139f,.234f,.278f},{.023f,.039f,.049f},.51,.34),
        facing(Owner,{.421f,.433f,.411f},{.075f,.078f,.07f},.65,.23),
        facing(Owner,{.26f,.305f,.318f},{.046f,.059f,.067f},.46,.42),
        facing(Owner,{.727f,.298f,.117f},{.18f,.062f,.02f},.42,.26),
        facing(Owner,{.059f,.136f,.174f},{.026f,.065f,.096f},.24,.3),
        facing(Owner,{.719f,.531f,.281f},{1.87f,1.25f,.55f}),
        facing(Owner,{.443f,.67f,.696f},{.729f,1.02f,1.11f})
    };
    for(auto I:Paint)if(!I)return nullptr;
    Metal M;
    radiator(M);receivingBridge(M);relayCabin(M);
    auto* Piece=M.mount(Owner,Base,Base,Paint,TEXT("RelayEquipment"));
    Piece->SetRelativeLocation(AWayfarerWorld::Port(TEXT("relay")));
    Piece->SetHiddenInGame(true);Piece->SetVisibility(false);
    return Piece;
}
