// Supplemental skins only. Port basis in centimetres: +X faces arriving
// traffic. Drums 1 and 2 are independent of the local three-house pump logic.
// Existing W02 working dimensions: 15m spindle / 30m & 44m radii, 7 lights.
// Luminous races are set behind mitred framing, in front of the opaque bulkhead.
static UMaterialInstanceDynamic* facing(AActor& Owner,FLinearColor Paint,FLinearColor Light,
                                       float Rough=.49f,float Metalness=.2f,float Filter=1.f){
    auto Base=LoadObject<UMaterialInterface>(nullptr,Filter<1.f?
        TEXT("/Game/World269Ready/Materials/M_W02_Glass.M_W02_Glass"):
        TEXT("/Game/World269Ready/Materials/M_W02_Opaque.M_W02_Opaque"));
    if(!Base)return nullptr;
    auto Material=UMaterialInstanceDynamic::Create(Base,&Owner);
    Material->SetVectorParameterValue(TEXT("Tint"),Paint);
    Material->SetVectorParameterValue(TEXT("Emission"),Light);
    Material->SetScalarParameterValue(TEXT("Roughness"),Rough);
    Material->SetScalarParameterValue(TEXT("Metallic"),Metalness);
    if(Filter<1.f)Material->SetScalarParameterValue(TEXT("Opacity"),Filter);
    return Material;
}
static void drum(Metal& M,V3 Centre,double R,double Span,int Facing){
    const V3 X=V3::XAxisVector*Facing;
    const V3 Front=Centre+X*(Span+300.);
    auto point=[&](double A,double radius,double Face){
        return Front+V3(0,FMath::Cos(A)*radius,FMath::Sin(A)*radius)+X*Face;
    };
    auto arc=[&](int mat,double a,double b,double r0,double r1,double start,double finish,int k){
        for(int j=0;j<k;j++){
            const double u=FMath::Lerp(a,b,double(j)/k),v=FMath::Lerp(a,b,double(j+1)/k);
            M.Sections[mat].quad(point(u,r0,start),point(v,r0,start),
                                   point(v,r1,finish),point(u,r1,finish),X);
        }
    };
    auto ring=[&](int mat,double r0,double r1,double start,double finish){
        arc(mat,0.,2.*UE_PI,r0,r1,start,finish,96);
    };
    // Flush axial access band, annular glazing, return folded back into the hoop.
    ring(Seal,1203,1450,68,62);
    ring(Edge,1201,1223,70,99);
    ring(HardSteel,1223,1395,99,95);
    ring(Edge,1395,1478,95,47);
    ring(Seal,1478,R-195,2,2);
    ring(Edge,R-188,R-104,28,108);
    ring(HardSteel,R-107,R+35,108,84);
    ring(Edge,R+35,R+56,84,63);
    ring(Primer,R+56,R+124,63,58);
    ring(Edge,R+124,R+152,58,-6);
    const int N=R>4000?24:18;
    const double opening=2.*UE_PI/N;
    const int rows=R>4000?4:3;
    for(int i=0;i<N;i++){
        const double a=i*opening,b=a+opening;
        const auto tangent=V3(0,-FMath::Sin(a),FMath::Cos(a));
        const auto radial=V3(0,FMath::Cos(a),FMath::Sin(a));
        M.place(Front,radial,tangent,X);
        // Heads of structural ribs meet skin ring, service land and hub rim.
        M.pad(Primer,(1412+R-74)*.5,0,R-1486,89,.8,120,18,17);
        M.pad(Edge,(1412+R-74)*.5,0,R-1470,31,119,130,6,6);
        M.pad(HardSteel,R-130,0,203,154,88,147,19,11);
        M.pad(Edge,1450,0,134,162,91,137,19,12);
        if(!(i%3))M.pad(Lamp,R-121,0,121,80,146,149,8,1);
        const bool access=(i+1)%6==0;
        // Each glazed slice has a setback floor, intermittent grow strips and
        // dark pressure joints. Colours vary by deck, never by the pilot's view.
        for(int j=0;j<rows;j++){
            const double r=FMath::Lerp(1506.,R-213.,double(j)/rows);
            const double upper=FMath::Lerp(1506.,R-213.,double(j+1)/rows);
            const double trim=36./r;
            arc(HardSteel,a+trim,b-trim,r,upper,9,9,5);
            arc(access?Edge:((i+2*j)%7<2?Primer:Mark),a+trim,b-trim,r+44,upper-94,21,17,5);
            arc(access?Primer:Frost,a+trim+.005,b-trim-.005,upper-92,upper-52,25,27,5);
            arc(Edge,a+trim,b-trim,upper-34,upper,72,70,5);
        }
        arc(Glass,a+.012,b-.012,1462,R-205,56,26,6);
        if(!access){
            const double bend=(a+b)*.5;
            M.place(Front,V3(0,FMath::Cos(bend),FMath::Sin(bend)),V3(0,-FMath::Sin(bend),FMath::Cos(bend)),X);
            M.pad(HardSteel,(1480+R-136)*.5,0,R-1544,22,46,82,6,4);
        }
    }
    // Match the 12 m drum plug's 9 m machined face, 8 m ahead of the
    // collector flange. The same throat carries the mirror stays.
    ring(HardSteel,1207.,1207.,70.,723.);
    ring(Edge,1207.,909.,723.,819.);
    ring(Primer,910.,686.,819.,821.);
    ring(Seal,687.,617.,821.,810.);
    ring(Edge,617.,571.,810.,838.);
    ring(Primer,571.,183.,838.,837.);
    ring(Seal,183.,28.,837.,831.);
    M.place(Front,V3::YAxisVector,V3::UpVector,X);
    M.pad(HardSteel,0,0,722,602,811,866,96,29);
    M.pad(Edge,0,0,632,525,865,887,81,15);
    M.pad(Seal,0,0,520,399,884,897,51,8);
    for(int j=-1;j<=1;++j)M.pad(Primer,0,117*j,438,77,895,930,11,6);
    for(int j=0;j<12;j++){
        const double th=UE_PI*j/6.;
        const auto radial=V3(0,FMath::Cos(th),FMath::Sin(th));
        M.place(Front,radial,(V3::XAxisVector^radial),X);
        M.pad(HardSteel,1043.,0,319,99,614,825,12,12);
        M.pad(Edge,843.,0,185,105,815,863,23,15);
        if(j%3==0)M.pad(Frost,843.,0,93,58,861,869,9,3);
    }

    // The mirror's rear used to read as featureless black cutting through
    // the drum. Attach the back plates to the old ribs on the tilted plane.
    const auto Z=V3::UpVector,Y=V3::YAxisVector;
    const auto V=(X*.55+Z).GetSafeNormal();
    const auto Normal=(X-Z*.55).GetSafeNormal();
    const auto Hinge=Centre+X*(Span+1900.)+Z*(R+400.);
    const double Half=R+800.;
    M.place(Hinge,Y,V,Normal);
    for(int k=-2;k<=2;k+=4)
        M.pad(Edge,0,k*1300.,2.*Half+134.,117.,-53.,75.,18.,14.);
    for(int k=-2;k<=2;k++){
        M.pad(HardSteel,k*Half/2.,0,114.,5200.,17.,140.,33.,18.);
        M.pad(Edge,k*Half/2.,0,53.,5106.,137.,157.,13.,5.);
    }
    for(int k=0;k<4;k++){
        const double y=Half*((k-1.5)/2.);
        for(int j=-1;j<=1;j++){
            M.pad(Seal,y,j*1690.,Half*.50-98.,1631.,17.,49.,66.,20.);
            M.pad(Primer,y,j*1690.,Half*.50-202.,1505.,48.,72.,54.,7.);
            M.pad(HardSteel,y,j*1690.-341.,Half*.5-209.,635.,69.,78.,20.,5.);
            M.pad(Edge,y,j*1690.-31.,Half*.50-204.,62.,77.,96.,12.,6.);
        }
    }
    for(int s:{-1,1}){
        auto root=Centre+X*(Span+700.)+Y*(s*600.)+Z*950.;
        auto socket=Hinge+Y*(s*Half*.5)-V*1400.+Normal*100.;
        M.place(Hinge,Y,V,Normal);
        M.pad(HardSteel,s*Half*.5,-1400,566.,573.,-197.,203.,92.,16.);
        M.pad(Edge,s*Half*.5,-1400,351.,268.,199.,255.,47.,16.);
        auto U=(socket-root).GetSafeNormal(),B=(U^X).GetSafeNormal();
        M.place((socket+root)*.5,U,B,U^B);
        const double Length=FVector::Distance(root,socket);
        M.pad(Primer,0,0,Length,193,-96.,94.,13.,8.);
        M.pad(Edge,0,0,Length,171,93.,125.,14.,10.);
        M.pad(HardSteel,.35*Length,0,476,329,-139.,153.,38.,23.);
    }
    // Curved bands over the canonical seven glazing recesses. Build each
    // longitudinal bay once. A recessed rib catches the edges of both panes.
    if(Facing<0)return;
    const int panels=24;
    const double gap=2.*UE_PI/panels;
    for(int j=0;j<panels;j++){
        const double a=(j+.5)*gap,b=a+gap;
        auto at=[&](double T,double U,double radius){
            return Centre+V3(T,radius*FMath::Cos(U),radius*FMath::Sin(U));
        };
        const V3 Out=V3(0,FMath::Cos((a+b)*.5),FMath::Sin((a+b)*.5));
        auto pane=[&](int mat,double t1,double t2,double angle0,double angle1,double radius){
            for(int h=0;h<4;h++){
                const double u=FMath::Lerp(angle0,angle1,h/4.),v=FMath::Lerp(angle0,angle1,(h+1)/4.);
                M.Sections[mat].quad(at(t1,u,radius),at(t2,u,radius),
                                     at(t2,v,radius),at(t1,v,radius),Out);
            }
        };
        for(int k=-3;k<=3;k++){
            const double mid=Span*k/3.6,half=Span/13.-69.;
            const double l=a+.010,r=b-.010;
            const bool walkway=(j%6)==1;
            pane(walkway?HardSteel:(j%4==0?Primer:Mark),mid-half,mid+half,l,r,R+22.);
            pane(walkway?Edge:Frost,mid-half,mid+half,r-.020,r,R+27.);
            for(int h=-1;h<=1;h++)pane(Seal,mid+h*half*.52-13.,mid+h*half*.52+13.,l,r,R+26.);
            pane(Glass,mid-half,mid+half,l,r,R+37.);
        }
        pane(Edge,300.-Span,Span-300.,a-.005,a+.005,R+83.);
    }
}
// Called with the same streaming lifetime and parent as P1. Never let an
// illuminated endcap appear a frame before (or survive) its pressure vessel.
UPrimitiveComponent* plant(AWayfarerWorld& Owner,USceneComponent* Base,int First){
    UMaterialInterface* Fin[Count]={
        facing(Owner,{.016f,.021f,.021f},{.003f,.005f,.003f}),
        facing(Owner,{.052f,.077f,.075f},{.007f,.012f,.009f}),
        facing(Owner,{.225f,.355f,.205f},{.044f,.081f,.04f}),
        nullptr,
        facing(Owner,{.52f,.52f,.455f},{.087f,.091f,.074f},.33f,.51f),
        facing(Owner,{.073f,.143f,.051f},{.092f,.174f,.059f},.61f,.02f),
        facing(Owner,{.117f,.221f,.153f},{.01f,.025f,.013f},.16f,.19f,.26f),
        facing(Owner,{.81f,.71f,.41f},{2.6f,1.36f,.51f}),
        facing(Owner,{.87f,.83f,.59f},{1.31f,1.385f,.89f})
    };
    Fin[Porcelain]=Fin[Edge];
    for(auto I:Fin)if(!I)return nullptr;
    Metal Frame;
    for(int side:{-1,1}){
        if(!First)drum(Frame,{1500,26500,10000},4400.,10000.,side);
        else drum(Frame,{1500,24500,-5500},3000.,6600.,side);
    }
    auto C=Frame.mount(Owner,Base,Base,Fin,TEXT("CollectorLouvre"));
    C->SetRelativeLocation(AWayfarerWorld::Port(TEXT("meadow")));
    C->SetHiddenInGame(true);C->SetVisibility(false);
    return C;
}

// The 13 m wide outer face of HabitatArc (mesh_1248) is visible long
// before the end wall. Re-use its 30.8/39.2 m section and existing hoops at
// -12, 4, ... 100 degrees. The two pressure drums have independent lighting.
static void habitatWalk(Metal& M,bool transmitsLight){
    const V3 Centre(2400.,8700.,600.);
    const V3 I(-.3428978,.9393727,0.),J(.851357,.310765,.4226183),K(.397001,.144916,-.9063078);
    auto radial=[&](double deg){const double t=deg*(UE_PI/180.);return I*FMath::Cos(t)+J*FMath::Sin(t);};
    auto at=[&](double angle,double R,double z){return Centre+radial(angle)*R+K*z;};
    auto ribbon=[&](int finish,double l,double r,double z0,double z1,double R0,double R1){
        const int pieces=FMath::Max(1,FMath::CeilToInt((r-l)/2.));
        for(int h=0;h<pieces;++h){
            const double a=FMath::Lerp(l,r,double(h)/pieces),b=FMath::Lerp(l,r,(h+1.)/pieces);
            V3 normal=radial((a+b)*.5)*(z1-z0)-K*(R1-R0);
            M.Sections[finish].quad(at(a,R0,z0),at(b,R0,z0),at(b,R1,z1),at(a,R1,z1),normal);
        }
    };
    // Fold the jambs into the barrel at either end. Existing narrow hoop
    // heads break up the wall on the inner side of the arc.
    constexpr double Stop[]={-18.,-12.,4.,20.,36.,52.,68.,84.,100.,112.};
    for(int i=0;i<9;++i){
        const double a=Stop[i],b=Stop[i+1];
        const double l=a+.38,r=b-.38;
        ribbon(HardSteel,a,b,-652,652,3935,3935);
        ribbon(Edge,a,b,-663,-622,3904,3964);
        ribbon(Primer,a,b,-622,-449,3964,3964);
        ribbon(Edge,a,b,-449,-406,3964,3941);
        ribbon(Edge,a,b,544,625,3935,3972);
        ribbon(Primer,a,b,625,668,3972,3911);
        ribbon(Primer,l,r,184,544,3952,3952);
        ribbon(Edge,l,r,136,184,3937,3952);
        ribbon(Seal,l,r,-399,136,3938,3938);
        const int count=i==0?1:(i==8?2:3);
        for(int j=0;j<count;++j){
            const double step=(r-l)/count,u=l+j*step+.19,v=l+(j+1)*step-.19;
            ribbon(Edge,u,v,-343,82,3945,3945);
            ribbon(Seal,u+.22,v-.22,-318,56,3949,3949);
            ribbon(transmitsLight?HardSteel:Glass,u+.37,v-.37,-284,19,3955,3955);
            const int strip=(i+j)%4?(transmitsLight?Mark:Frost):Edge;
            ribbon(strip,u+.42,v-.42,-247,-204,3959,3959);
            if(transmitsLight)ribbon(Glass,u+.34,v-.34,-291,26,3964,3964);
        }
        ribbon(Edge,l+.42,r-.42,278,339,3956,3956);
        ribbon(HardSteel,l+.47,r-.47,294,326,3959,3959);
        const double theta=b*(UE_PI/180.);
        V3 along=J*FMath::Cos(theta)-I*FMath::Sin(theta);
        M.place(at(b,3921,0),along,K,radial(b));
        M.pad(Edge,0,0,51,1327,-16,67,12,9);
        M.pad(Primer,0,-154,68,690,54,72,17,6);
    }
}

// A continuous trough silhouette seen through the existing glazing.
// Unlit during downtime as well. Only the real lamp and backing change colour.
static void cropRun(Metal& M,double u,double z,double span,double depth,int seed){
    const int n=FMath::Max(3,FMath::RoundToInt(span/105.));
    auto profile=[&](int j,double h){
        const double t=double(j)/(n*4);
        const double offset=(j&&j<n*4)?4.5*FMath::Sin(seed+.78*j):0.;
        return M.pt(V2(u+span*(t-.5)+offset,z+h),depth);
    };
    auto top=[&](int j){
        const double h=FMath::Sin(1.152*seed+.632*j)+FMath::Cos(.71*seed+1.76*j);
        constexpr double height[4]={27.,44.,50.,40.};
        return profile(j,height[j%4]+13.*h);
    };
    for(int j=0;j<n*4;++j){
        M.Sections[HardSteel].quad(profile(j,-4.),profile(j+1,-4.),top(j+1),top(j),M.N);
    }
}

// Three small production houses, atop the original freight core. The affected
// one is the inboard house (2281..84), not either pressure drum.
static bool localProduction(AWayfarerWorld& Owner,USceneComponent* Room,UMaterialInterface** Shared,
                            const TMap<FString,AActor*>& Actors){
    auto Working=facing(Owner,{.165f,.248f,.15f},{.27f,.49f,.19f},.23f,.11f);
    auto Third=facing(Owner,{.145f,.217f,.149f},{.016f,.021f,.018f},.23f,.11f);
    auto Glow=facing(Owner,{.114f,.124f,.125f},{.72f,1.23f,.51f});
    auto Glaze=facing(Owner,{.15f,.21f,.22f},{.04f,.115f,.081f},.19f,.1f,.36f);
    if(!Working||!Third||!Glow||!Glaze)return false;
    Owner.FarmGlass=Third;
    for(int i=0;i<3;i++)for(int j=0;j<4;j++){
        auto Found=Actors.Find(FString::Printf(TEXT("wpart_%05d"),2193+i*44+j));
        auto P=Found?Cast<UStaticMeshComponent>((*Found)->GetRootComponent()):nullptr;
        if(!P)return false;
        P->SetMaterial(0,i==2?Third:Working);
    }
    UMaterialInterface* Exterior[Count]={Shared[Seal],Shared[HardSteel],Shared[Primer],Shared[Porcelain],
        Shared[Edge],Working,Glaze,Glow,Third};
    Metal M;
    habitatWalk(M,true);
    // Shorter arc across the inboard wall: split the existing 36m barrel into
    // 3 service lengths without altering its outer profile. Keep terminal caps.
    for(int i=0;i<3;i++){
        const double center=2500.-900*i;
        for(int side:{1,-1}){
            const V3 A(center+side*3.,5700,2794.),B(center+side*234.,5700,2794.),C(center+side*402.,5700,2559.);
            auto roof=[&](V3 P,V3 Q){
                const auto U=(Q-P).GetSafeNormal(),V=V3::YAxisVector;
                const double width=FVector::Distance(P,Q);
                M.place(P,U,V,(U^V)*side);
                M.pad(Glass,width*.5,1500,width-14,2996,4.,19.);
                for(int k=0;k<=9;k++){
                    M.pad(k%3==0?Edge:HardSteel,width*.5,k*(3000./9.),width+9,k%3==0?33:14,-12.,36.,3.,3.);
                }
                M.pad(Edge,7.,1500,23,3014,0,43,4,6);
            };
            roof(A,B);roof(B,C);
        }
        // The wall shares the roof's nine bays. The crop shadow sits between
        // the real backsheet and the glazing, never on the outside of a mullion.
        const int source=i==2?Frost:Mark;
        M.place(V3(center+400.,5700.,0.),V3::YAxisVector,V3::UpVector,V3::XAxisVector);
        M.pad(HardSteel,1500,2340,3580,426,-16,14,46,7);
        M.pad(Seal,1500,2386,3049,325,6,24,22,6);
        M.pad(source,1500,2389,2985,274,18,33,18,4);
        M.pad(Edge,1500,2535,3040,44,11,71,9,9);
        M.pad(Primer,1500,2220,3546,96,7,69,21,12);
        M.pad(Edge,1500,2254,3454,29,66,79,7,5);
        for(int k=0;k<9;++k){
            const double u=(k+.5)*(3000./9.);
            M.pad(Glass,u,2387,323,253,48,58,18,3);
            M.pad(HardSteel,u,2478,327,24,33,64,4,3);
            M.pad(Seal,u,2292,327,35,28,45,4,4);
            cropRun(M,u,2308,300,37,7*k+11*i);
        }
        for(int k=0;k<=9;++k){
            M.pad(k%3?HardSteel:Edge,k*(3000./9.),2386,k%3?17:43,339,12,68,4,5);
        }
        // Turn the eaves around the end cap. Keep the old chamfers and
        // leave the service door opaque, as the glass is over the beds only.
        M.place(V3(center,5400.,0.),V3::XAxisVector,V3::UpVector,-V3::YAxisVector);
        M.pad(Edge,0,2234,793,64,-15,39,14,9);
        M.pad(HardSteel,0,2400,718,308,-9,37,47,4);
        for(double x:{-184.,184.}){
            M.pad(Seal,x,2415,318,222,32,48,37,6);
            M.pad(source,x,2415,268,167,43,53,22,2);
            M.pad(Glass,x,2415,286,179,57,68,26,3);
        }
        M.pad(Primer,0,2546,768,67,0,61,16,12);
        M.pad(Edge,0,2430,59,326,39,77,10,7);
        M.pad(HardSteel,0,2664,451,147,-8,37,28,8);
        for(int j=-1;j<=1;++j)M.pad(Edge,0,2662+j*40,409,13,30,58,3,2);
    }
    // Three independent distribution bays set between the upper windows and
    // the continuous coaming. Weather seals, recessed trays and a supply plenum.
    const V3 Origin(2800,5100,0),End(3500,8800,0);
    const V3 Run=(End-Origin).GetSafeNormal(); const double Step=(End-Origin).Length()/3.;
    M.place(Origin,Run,V3::UpVector,Run^V3::UpVector);
    M.pad(Seal,1.5*Step,1475,Step*3.+7.,983,-16.,66.,77,19);
    for(double z:{1047.,1922.}){
        M.pad(Primer,Step*1.5,z,Step*3.,123,43,179,47,21);
        M.pad(Edge,Step*1.5,z+16,Step*3.-76,48,167,201,12,8);
    }
    for(int k=0;k<3;k++){
        const double y=Step*(k+.5);
        M.pad(Primer,y,1490,Step-43.,794,55,130,67,17);
        M.pad(Seal,y,1490,Step-128.,703,127,171,50,17);
        M.pad(k==0?Frost:Mark,y,1490,Step-192.,644,164,184,41,5);
        for(int j=0;j<3;j++){
            const double z=1294+j*199.;
            M.pad(HardSteel,y,z-77,Step-163.,69,178.,213.,11.,9.);
            M.pad(Edge,y,z-60,Step-199.,29,201.,225.,8.,5.);
            cropRun(M,y,z-49,Step-232.,190.,3*k+j);
            M.pad(k==0?Frost:Lamp,y,z+53,Step-221.,34,182.,196.,6.,3.);
        }
        M.pad(Glass,y,1493,Step-174.,662,201,226,29,4);
        for(int c=-1;c<=1;c++)M.pad(HardSteel,y+c*259,1496,36.,683,182.,243.,3.,5.);
        if(k)M.pad(Edge,k*Step,1490,51,827,23.,255.,8.,9.);
    }
    // Existing wpart_01711: inclined serviceway between the arc and the
    // delivery wall. The slopes are taken from the local matrix of mesh_1311.
    const V3 P0(4470.9473,8033.0566,1757.264);
    const V3 Axis(.9180891,.35697466,.17228313);
    const V3 Out(.36239338,-.93202525,0.);
    const V3 Top(-.16057222,-.06243426,.98504746);
    M.place(P0,Axis,Top,Out);
    M.pad(HardSteel,0,0,2985,991,489,547,82,14);
    for(double h:{-433.,433.}){
        M.pad(Edge,0,h,2852,126,541,591,21,13);
        M.pad(Seal,0,h-14,2741,64,589,598,16,2);
    }
    for(int j=-2;j<=2;j++){
        const double u=548*j;
        M.pad(Primer,u,4,534,709,545,562,75,9);
        M.pad(Seal,u,56,472,381,561,583,72,5);
        M.pad(HardSteel,u,54,438,344,582,594,45,3);
        M.pad(Edge,u,64,405,257,593,606,33,4);
        M.pad(Seal,u,80,391,197,605,612,28,2);
        M.pad(Glass,u,80,357,173,610,627,27,3);
        M.pad(Mark,u,-256,347,50,561,574,12,3);
        if(!j||FMath::Abs(j)==2)M.pad(Lamp,u,-271,210,21,572,579,6,2);
    }
    for(double end:{-1.,1.}){
        M.pad(Primer,1462*end,0,225,1055,350,639,39,14);
        M.pad(Edge,1462*end,10,156,883,633,672,22,10);
        M.pad(Seal,1462*end,30,80,619,670,684,23,6);
    }
    M.place(P0,Axis,Out,Top);
    M.pad(Primer,0,0,2966,1004,494,514,53,7);
    for(int j=-2;j<=2;++j)M.pad(Edge,j*548,12,492,913,513,536,43,6);

    // Match the two 22 m ribs and the 30-degree sectors of ApproachCrown.
    // Ventilation daylight penetrates through the shallow barrel overhead;
    // retain the hollow centre and keep its existing footprint.
    const V3 Spine(3975,0,3050),X=V3::XAxisVector;
    auto edge=[&](double theta,double rad,double dx){
        return Spine+V3(dx,rad*FMath::Cos(theta),rad*FMath::Sin(theta));
    };
    for(int k=0;k<18;k++){
        const double a=UE_PI*k/18.,b=UE_PI*(k+1)/18.;
        const V3 U=(edge(b,2200,0)-edge(a,2200,0)).GetSafeNormal();
        const V3 Radial(0,FMath::Cos((a+b)*.5),FMath::Sin((a+b)*.5));
        auto rim=[&](int mat,double low,double hi,double x){
            M.Sections[mat].quad(edge(a,low,x),edge(b,low,x),edge(b,hi,x),edge(a,hi,x),X);};
        rim(Edge,2142.,2249.,193.);
        rim(HardSteel,2041.,2142.,187.);
        rim(Primer,1914.,2041.,147.);
        rim(Edge,1861.,1914.,169.);
        rim(Seal,1815.,1861.,163.);
        auto wall=[&](int mat,double rad,V3 N,double back,double front){
            M.Sections[mat].quad(edge(a,rad,back),edge(b,rad,back),edge(b,rad,front),edge(a,rad,front),N);};
        wall(Edge,2249.,Radial,-175.,193.);
        wall(HardSteel,1815.,-Radial,-175.,163.);
        M.place((edge(a,1986,0)+edge(b,1986,0))*.5,U,Radial,X);
        M.pad(Seal,0,0,292,99,145.,166.,13.,4.);
        M.pad(k%3==1?Lamp:Mark,0,0,263,66,164.,181.,9.,5.);
        M.place(Spine,U,Radial,X);
        M.pad(HardSteel,0,2088,38,404,144.,219.,6.,5.);
    }
    for(int j=0;j<=6;j++){
        const double a=j*UE_PI/6.;
        V3 N(0,FMath::Cos(a),FMath::Sin(a));
        M.place(Spine,X^N,N,X);
        M.pad(Primer,0,2036,137,490,-195,225,22,14);
        M.pad(Edge,0,2017,89,295,224,261,12,6);
    }
    for(double sign:{-1.,1.}){
        M.place(Spine,V3::YAxisVector,V3::UpVector,X);
        M.pad(Primer,2059*sign,-108,589,256,-176,204,51,14);
        M.pad(Edge,2059*sign,-116,475,147,202,229,30,8);
        // Match the existing tapered feet; trim runs down onto the hangar.
        V3 Start=Spine+V3(0,2192*sign,-163);
        V3 End0=Spine+V3(0,1498*sign,-943);
        const V3 V=(End0-Start).GetSafeNormal();
        M.place((Start+End0)*.5,V,X^V,X);
        M.pad(HardSteel,0.,0.,(End0-Start).Size()+120,198,-87,162,18,11);
        M.pad(Primer,0.,0.,(End0-Start).Size(),138,161,177,17,7);
        M.pad(Mark,0.,0.,(End0-Start).Size()-128,50,176,191,16,5);
    }
    M.mount(Owner,Room,Room,Exterior,TEXT("MeadowExchange"));
    return true;
}
