// On the existing 6 m x 6.5 m store, not the aperture or vertical shutter.
// wpart_00646/649 side faces X±300. Rear 00652 Y3050. Original rack
// outlines reach X257.5 and Y3027.5. Keep these coordinates clear.
static void serviceWalls(Metal& M){
    const auto X=V3::XAxisVector,Y=V3::YAxisVector,Z=V3::ZAxisVector;
    M.place({0,3050,0},X,Z,-Y);
    // Lower return, two corner chases, fixed splash panels continuing from
    // the existing supplies overhead. The docking buffer stands proud of them.
    M.pad(HardSteel,0,-141,598,45,-.15,7.2,2,.8);
    M.pad(Seal,0,-144,592,19,7.,12.,2.,1.3);
    for(double side:{-1.,1.}){
        M.pad(HardSteel,side*198,-48,184,145,-.15,4.,7,1.8);
        M.pad(Primer,side*198,-36,173,113,3.8,6.,6,1.4);
        for(int j:{-1,1}){
            M.pad(Seal,side*198,-36+j*29,150,46,5.8,7.,4,.4);
            M.pad(HardSteel,side*198,-37+j*29,145,40,6.8,7.9,3,.45);
            M.pad(Edge,side*198,-17+j*29,138,2.6,7.6,9.3,.7,.6);
        }
        for(double x:{100.,289.}){
            M.pad(HardSteel,x*side,12,16,340,-.3,12.,2.5,1.2);
            M.pad(Edge,x*side,24,7.5,235,11.,14.,1.5,.8);
            M.pad(Seal,x*side,-102,14,106,11.,16.,2.,1.);
        }
        M.pad(Seal,side*198,-111,180,26,3.5,14.,4.,2.);
        M.pad(Mark,side*198,-109,106,5.,13.8,14.8,.7,.3);
    }
    // Recessed maintenance doors are backed, not a false opening in the store.
    M.pad(Seal,0,-17,188,241,-.2,4.1,6,1.5);
    for(double side:{-1.,1.}){
        M.pad(Primer,45*side,-20,88,217,3.8,6.4,4.,1.);
        M.pad(HardSteel,45*side,13,72,112,6.1,7.8,4,.65);
        for(int j=0;j<6;++j)M.pad(Seal,45*side,56-8*j,56.,3.6,7.6,8.4,1,.3);
        M.pad(Edge,15*side,-25,8.8,26.,7.6,9.9,2.,.8);
        M.pad(Seal,15*side,-25,4.9,20.,9.7,10.3,1.,.25);
        M.pad(HardSteel,45*side,-92,71.,37.,6.,9.,3.,1.);
    }
    M.pad(HardSteel,0,77,189,16.,4,14,2.,1.2);
    M.pad(Seal,0,76,166,10.,13,15.,1.,.4);
    M.pad(Lamp,0,76,148,4.,14.8,16.,.8,.4);
    // Forty cm service strips behind each row. Wall stays outside the
    // storage area. Each backstop bears against a wall rib, not the shutter.
    for(double side:{-1.,1.}){
        M.place({300.*side,0,0},Y,Z,-X*side);
        M.pad(HardSteel,2747,-143,590,40,-.2,9,3,1.4);
        M.pad(HardSteel,2747,72,590,42,-.2,7,3,1.4);
        for(double y:{2650.,2850.}){
            M.pad(Primer,y,-21,29,280,0,14.,4.,1.8);
            M.pad(Edge,y,-15,15,201,13,18.,1.,1.);
            M.pad(Seal,y,-93,27,112,13.,21.,2.,1.);
            M.pad(Mark,y,-47,24,9,20.7,21.6,1.,.4);
        }
        for(int j=0;j<3;j++){
            const double y=2550.+200.*j;
            M.pad(Primer,y,-34,165,191,-.15,4.,5.,1.);
            M.pad(HardSteel,y,-25,149,154,3.,6.5,5.,1.);
            M.pad(Seal,y,6,138,71,6.,7.8,5.,.6);
            M.pad(Primer,y,7,129,62,7.5,8.8,4.,.5);
            M.pad(HardSteel,y,65,157,18,5.,22.,3.,1.);
            M.pad(Seal,y,64,140,12,21.,23,1.,.6);
            M.pad(Frost,y,63,124,6,22.7,24.,1.,.5);
            for(double s:{-1.,1.}){
                M.pad(HardSteel,y+50*s,-98,23,112,4.,22.,4.,1.2);
                M.pad(Edge,y+50*s,-94,18,67,20.,24,3.,1.);
            }
            M.pad(Seal,y,-98,129,26.,21.,28.,5.,2.);
            M.pad(Mark,y,-93,98.,4.5,27.8,28.6,1.,.3);
        }
    }
}

// Existing CARRIAGE-02 fork envelope, model space cm. Replace no moving
// parts. Each end crosshead gets a folded elastomer bumper and matching
// pickup marks. The two wheel wells have separate flush inspection caps.
void FitServiceCar(AActor& Owner,USceneComponent* Chassis){
    auto base=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/Wayfarer/Materials/M_Industrial.M_Industrial"));
    if(!base||!Chassis)return;
    auto make=[&](FLinearColor color,float gloss,float metal){
        auto value=UMaterialInstanceDynamic::Create(base,&Owner);
        value->SetVectorParameterValue(TEXT("Tint"),color);
        value->SetScalarParameterValue(TEXT("Roughness"),gloss);
        value->SetScalarParameterValue(TEXT("Metallic"),metal);
        return value;
    };
    UMaterialInterface* P[Count]={
        make({.032f,.040f,.047f},.78f,.035f),make({.092f,.126f,.152f},.45f,.37f),
        make({.216f,.284f,.301f},.42f,.25f),nullptr,make({.49f,.57f,.60f},.39f,.54f),
        make({1.f,.527f,.092f},.47f,.17f),nullptr,nullptr,nullptr};
    Metal B;
    const auto X=V3::XAxisVector,Y=V3::YAxisVector,Z=V3::ZAxisVector;
    for(double side:{-1.,1.}){
        B.place(V3::ZeroVector,Y,Z,X*side);
        for(double s:{-1.,1.}){
            B.pad(HardSteel,s*33,18.8,50,10.4,58.73,59.85,1.6,.33);
            B.pad(Seal,s*32,18.6,45.,7.8,59.75,61.2,1.2,.47);
            B.pad(Edge,s*49,18.55,7.3,5.3,61.1,61.7,.9,.29);
            B.pad(Mark,s*18,18.75,12.,2.9,61.14,61.47,.55,.14);
        }
        B.place(V3::ZeroVector,Y,X*side,Z);
        B.pad(HardSteel,0,57,117,3.2,25.,25.5,.8,.22);
        for(double s:{-1.,1.})B.pad(Mark,s*46.,57.,17.,2.9,25.48,25.71,.6,.11);
        B.place(V3::ZeroVector,X,Y*side,Z);
        B.pad(Seal,0,66.6,39.,11.9,27.48,27.97,1.6,.24);
        B.pad(Primer,0,66.6,36.,10.6,27.86,28.51,1.1,.26);
        for(int j=-2;j<=2;++j)B.pad(Seal,j*4.,66.6,1.9,7.,28.46,28.72,.37,.1);
        for(double s:{-1.,1.}){
            B.pad(HardSteel,s*40.35,66.6,12.6,12.4,27.5,28.15,2.,.23);
            B.pad(Mark,s*40.35,66.6,10.3,8.9,28.1,28.39,1.1,.12);
        }
    }
    B.mount(Owner,Chassis,Chassis,P,TEXT("K01RoverCaps"));
}
