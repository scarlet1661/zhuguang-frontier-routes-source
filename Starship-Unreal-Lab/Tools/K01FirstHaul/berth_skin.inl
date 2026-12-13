// The dimensions below are in centimetres in FreightHangar space (floor -163).
// All moving bindings follow the existing leaf, never a second copy of its clock.
#include "ProceduralMeshComponent.h"
#include "Components/SpotLightComponent.h"
#include "Components/BoxComponent.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "WayfarerEconomy.h"
namespace WFBerth {
using V2=FVector2D;
using V3=FVector;
enum Finish {Seal,HardSteel,Primer,Porcelain,Edge,Mark,Glass,Lamp,Frost,Count};
struct Batch{
    TArray<V3> Vertex,Normal;
    TArray<int32> Face;
    TArray<FVector2D> UV;
    TArray<FProcMeshTangent> Tangent;
    void quad(V3 A,V3 B,V3 C,V3 D,V3 Out){
        V3 N=((C-A)^(B-A)).GetSafeNormal();
        if(N.IsNearlyZero())return;
        if((N|Out)<0.){Swap(B,D);N*=-1.;}
        auto T=(B-A).GetSafeNormal(),U=T^N;
        int32 I=Vertex.Num();
        for(const auto& P:{A,B,C,D}){
            Vertex.Add(P);Normal.Add(N);UV.Emplace((P|T)/130.,(P|U)/130.);Tangent.Emplace(T,false);
        }
        Face.Append({I,I+1,I+2});
        if(!D.Equals(A,.0001))Face.Append({I,I+2,I+3});
    }
    void cap(const TArray<V3,TInlineAllocator<16>>& P,V3 Out,V3 T){
        const bool Flip=(((P[2]-P[0])^(P[1]-P[0]))|Out)<0.;
        int32 I=Vertex.Num();
        for(const auto& Pt:P){
            Vertex.Add(Pt);Normal.Add(Out);Tangent.Emplace(T,false);
            UV.Emplace((Pt|T)/130.,(Pt|(T^Out))/130.);
        }
        for(int k=2;k<P.Num();k++)Face.Append({I,I+(Flip?k:k-1),I+(Flip?k-1:k)});
    }
};
struct Metal{
    Batch Sections[Count];
    V3 Origin=V3::ZeroVector,U=V3::YAxisVector,V=V3::ZAxisVector,N=V3::XAxisVector;
    void place(V3 P,V3 Across,V3 Up,V3 Front){Origin=P;U=Across;V=Up;N=Front;}
    V3 pt(V2 A,double D)const{return Origin+U*A.X+V*A.Y+N*D;}
    // Extrusion with a real return, a mitred chamfer, and one uninterrupted face.
    void pad(int Mat,double x,double y,double Width,double Height,double Z0,double Top,
             double Cut=0,double Lip=0,double Tilt=0,int Rim=-1){
        const double W=Width*.5,H=Height*.5;
        Cut=FMath::Min(Cut,FMath::Min(W,H)*.90);
        Lip=FMath::Min(Lip,FMath::Min(W,H)*.40);
        const double Cos=FMath::Cos(Tilt),Sin=FMath::Sin(Tilt);
        using Loop=TArray<V3,TInlineAllocator<16>>;
        auto Outline=[&](double Inset,double HeightAt){
            Loop P;const double a=W-Inset,b=H-Inset;
            auto Push=[&](double m,double n){P.Add(pt(V2(x+Cos*m-Sin*n,y+Sin*m+Cos*n),HeightAt));};
            if(Cut>.01){
                const double c=FMath::Max(.01,Cut-Inset*(2.-1.4142135623730951));
                Push(-a+c,-b);Push(a-c,-b);Push(a,-b+c);Push(a,b-c);
                Push(a-c,b);Push(-a+c,b);Push(-a,b-c);Push(-a,-b+c);
            }else{Push(-a,-b);Push(a,-b);Push(a,b);Push(-a,b);}
            return P;
        };
        auto Connect=[&](const Loop& Lower,const Loop& Higher,int Index){
            auto Mid=pt(V2(x,y),Z0);
            for(int i=0;i<Lower.Num();i++){
                int j=(i+1)%Lower.Num();
                Sections[Index].quad(Lower[i],Lower[j],Higher[j],Higher[i],(Lower[i]+Lower[j])*.5-Mid);
            }
        };
        auto A=Outline(0,Z0),B=Outline(Lip,Top);
        int EdgeMat=Rim>=0?Rim:Mat;
        if(Lip>0.){
            double Corner=Top-FMath::Min(Lip,(Top-Z0)*.67);
            auto C=Outline(0,Corner);Connect(A,C,Mat);Connect(C,B,EdgeMat);
        }else Connect(A,B,EdgeMat);
        Sections[Mat].cap(B,N,U);
    }
    UProceduralMeshComponent* mount(AActor& Owner,USceneComponent* Parent,USceneComponent* Datum,UMaterialInterface** Palette,const TCHAR* TagName){
        auto Hull=NewObject<UProceduralMeshComponent>(&Owner);
        Owner.AddInstanceComponent(Hull);Hull->SetupAttachment(Parent);
        Hull->SetMobility(EComponentMobility::Movable);
        Hull->SetRelativeTransform(Datum->GetComponentTransform().GetRelativeTransform(Parent->GetComponentTransform()));
        Hull->SetCollisionEnabled(ECollisionEnabled::NoCollision);
        Hull->SetGenerateOverlapEvents(false);Hull->SetCanEverAffectNavigation(false);Hull->SetCastShadow(false);
        Hull->bUseAsOccluder=false;
        int32 Index=0;
        for(int i=0;i<Count;i++)if(Sections[i].Face.Num()){
            auto& S0=Sections[i];
            Hull->SetMaterial(Index,Palette[i]);
            Hull->CreateMeshSection(Index++,S0.Vertex,S0.Face,S0.Normal,S0.UV,TArray<FColor>(),S0.Tangent,false);
        }
        Hull->ComponentTags.Add(TagName);Hull->RegisterComponent();return Hull;
    }
};
static UWidgetComponent* plate(AWayfarerWorld& Owner,USceneComponent* Parent,USceneComponent* Root,UFont* Font,
                  const FString& Caption,V3 At,V3 Out,double W,double H,FLinearColor Ink){
    auto Screen=NewObject<UWidgetComponent>(&Owner);Owner.AddInstanceComponent(Screen);
    Screen->SetupAttachment(Parent);Screen->SetMobility(EComponentMobility::Movable);
    Screen->SetWidgetSpace(EWidgetSpace::World);Screen->SetManuallyRedraw(true);
    Screen->SetBlendMode(EWidgetBlendMode::Masked);Screen->SetTwoSided(false);
    Screen->SetPivot(V2(.5,.5));Screen->SetBackgroundColor(FLinearColor::Transparent);
    Screen->SetDrawSize(V2(1024,FMath::RoundToInt(1024.*H/W)));
    Screen->SetCollisionEnabled(ECollisionEnabled::NoCollision);Screen->SetGenerateOverlapEvents(false);
    Screen->SetCastShadow(false);Screen->SetCanEverAffectNavigation(false);Screen->SetWindowFocusable(false);
    auto Axis=FRotationMatrix::MakeFromXZ(Out,V3::UpVector).ToQuat();
    Screen->SetRelativeTransform(FTransform(Axis,At,V3(W/1024.))*
        Root->GetComponentTransform().GetRelativeTransform(Parent->GetComponentTransform()));
    Screen->ComponentTags.Add(TEXT("FreightDoorSign"));Screen->RegisterComponent();
    FSlateFontInfo Typeface(Font,168);Typeface.TypefaceFontName=TEXT("Medium");
    Screen->SetSlateWidget(SNew(SBorder).BorderImage(FCoreStyle::Get().GetBrush("WhiteBrush"))
        .BorderBackgroundColor(FLinearColor(.0072,.0152,.0186,1)).Padding(FMargin(35,20))
        [SNew(SScaleBox).Stretch(EStretch::ScaleToFit)
        [SNew(STextBlock).Font(Typeface).Text(FText::FromString(Caption)).ColorAndOpacity(Ink).Justification(ETextJustify::Center)]]);
    Screen->RequestRedraw();return Screen;
}
// Cross-section from the measured moving leaf towards the fixed guide. Leading face
// 4765; existing stamped trays 4761, edge marker 4755. The first fixed trim is 4730.
static void leaf(Metal& M,double Direction){
    // Stiffening trays and continuous edge lock. All adjoining reveals use the same gap.
    M.pad(HardSteel,714,630,1310,608,-.3,7,48,5);
    M.pad(Primer,714,630,1282,577,6.6,14,45,15);
    M.pad(Seal,701,640,1126,375,13.4,16.8,36,6);
    M.pad(HardSteel,701,640,1097,349,16.4,19.9,29,5);
    for(int k:{0,1}){
        double z=k?1130.:130.;
        M.pad(Primer,718,z,1272,286,3.3,10,26,12);
        M.pad(HardSteel,718,z,1217,226,9.8,13,22,4);
        for(int j=0;j<2;j++)M.pad(Edge,715,z-72+144*j,1160,24,12.7,20,11,6);
        for(int j=0;j<4;j++)M.pad(Primer,275+j*294,z,262,87,12.8,19,17,9);
    }
    for(int k=0;k<2;k++){
        M.pad(Edge,695,310+640*k,1314,19,-.6,16,6,3);
        M.pad(Mark,550,310+640*k,842,9,15.7,16.9,3);
    }
    for(double X:{86.,1316.}){
        M.pad(Edge,X,630,49,595,13.,18.,10,4.);
        M.pad(Seal,X,630,22,521,17.9,20.,7,2.);
        for(int j=0;j<3;j++)M.pad(Frost,X,460+j*170,9,76,19.8,21.,2);
    }
    for(int j=0;j<5;++j){
        double z=35+j*300.;
        M.pad(Edge,53,z,42,158,0.,16.,8.,5.);
        M.pad(Seal,53,z,21,118,15.5,18.,4.,1.);
        for(double H:{-34.,34.})M.pad(Mark,53,z+H,15,40,17.8,20.,2.,1.);
    }
    for(int j=0;j<2;j++){
        M.pad(Edge,1305,-75+1410*j,116,107,0,12,14,8);
        for(int k=0;k<2;++k)M.pad(Seal,1280+k*50,-75+1410*j,28,29,11.8,14,9,2);
    }
    if(Direction<0.){
        M.pad(Seal,688,640,728,269,19.8,21.8,21.,2.);
        for(int j:{0,1})for(int k:{0,1})
            M.pad(Edge,232+j*914,545+k*190,29,28,19.8,23,8,2);
    }else{
        // Twin diagonal guide bars repeated on the fixed jambs. No invented pad number.
        for(int k=0;k<3;k++){
            double x=515+198*k;
            M.pad(k==2?Edge:Mark,x,640,71,205,19.8,22.,10.,2.,-.41);
        }
        for(int k:{0,1}){
            M.pad(Seal,290+818*k,640,110,214,19.8,21.5,16.);
            for(int j=0;j<4;j++)M.pad(Edge,290+818*k,576+j*42,79,11,21.,27.,3,2);
        }
    }
}
static void frame(Metal& M,int Axis,int Side,bool Outer){
    const double Face=Axis*(Outer?4870.:4730.);
    const double Dir=Axis*(Outer?1.:-1.);
    M.place(V3(Face,0,0),V3(0,Side,0),V3::UpVector,V3(Dir,0,0));
    M.pad(HardSteel,1914,630,950,1565,-2,29,44,16);
    M.pad(Primer,1970,633,775,1499,28.,57,58,29);
    M.pad(Seal,1950,581,542,895,56,62,40,6);
    M.pad(HardSteel,1950,576,494,840,61,69,40,12);
    for(int j=0;j<5;j++){
        double z=969-83*j;
        M.pad(Seal,1950,z,432,77,68.,74,16,5);
        M.pad(Edge,1950,z+19,407,30,73.,108.,11,12);
    }
    M.pad(Primer,1945,362,412,309,68,93,32,12);
    for(int j=0;j<3;j++)M.pad(Mark,1845+j*102,366,55,177,92,97,5,2,-.41);
    for(int j:{0,1}){
        double z=26+1198*j;
        M.pad(Edge,1940,z,636,164,56,104,28,13);
        M.pad(HardSteel,1940,z,592,97,103,111,14,7);
        M.pad(Mark,1890,z,411,48,110,115,6,4);
        M.pad(Lamp,2138,z,42,50,110,116,6,4);
    }
    // Sleeved rails sit beside the original jamb light, outside the full clear aperture.
    M.pad(Seal,1509,638,125,1564,-1,67,17,10);
    M.pad(Edge,1514,638,83,1548,65,93,12,7);
    for(int j=0;j<6;j++){
        M.pad(HardSteel,1510,-30+262*j,98,211,92,108,14,10);
        M.pad(j==0||j==5||(Axis==1&&!Outer&&j==2)?Lamp:Mark,1510,-30+262*j,39,138,107,112,6,3);
    }
    M.pad(Porcelain,2320,638,102,1455,54,86,22,13);
    for(int j=0;j<4;++j){
        M.pad(Edge,2318,136+j*329,151,47,85.,102.,10,7);
        M.pad(Seal,2318,136+j*329,85,14,101,106,4,2);
    }
    if(!Outer)return;
    M.pad(HardSteel,1780,1752,1201,577,-1,66,69,29);
    M.pad(Primer,1780,1752,1121,501,65,106,50,28);
    M.pad(Seal,1770,1741,1002,302,105,112,34,8);
    for(int j=0;j<5;j++){
        M.pad(Glass,1390+190*j,1744,173,243,111,116,18,3);
        M.pad(Lamp,1390+190*j,1826,123,17,115.,125.,6.,4.);
    }
}
// Sectioned runner: inner reveal, travelling slot, fastened cap and an
// offset destination sign, clear of the pilot's top centre notification.
static void track(Metal& M,int End){
    M.place({End*4730.,0,0},V3::YAxisVector,V3::UpVector,V3(-End,0,0));
    M.pad(HardSteel,0,1537,4690,207,-2,15,24,7);
    M.pad(Seal,0,1482,4468,72,14,21,16,4);
    M.pad(Edge,0,1461,4427,21,20,33,5,6);
    M.pad(Edge,0,1513,4410,12,20,36,3,5);
    M.pad(Primer,End*1155,1603,564,165,12,28,28,10);
    M.pad(Seal,End*1155,1613,526,135,27,31,13,3);
    M.pad(Edge,0,1657,1417,112,0,25,20,7);
    M.pad(HardSteel,0,1657,1326,86,24,29,14,2);
    for(int k:{-1,1}){
        M.pad(Mark,754*k,1660,44,89,-1,18,4,2,-.42);
        M.pad(Mark,837*k,1660,44,89,-1,18,4,2,-.42);
        M.pad(Lamp,282*k,1657,518,19,28,30,7,2);
        M.pad(Edge,k*1910,1574,469,191,14,42,46,18);
        M.pad(Seal,k*1910,1574,386,119,41,49,25,5);
        for(int j=0;j<4;++j)
            M.pad(Edge,k*(1790+80*j),1574,48,83,48,62,7,6);
        // Angled edge of the receiving pocket. All fixed sweep faces stay
        // outside both sheets (the deepest moving seam is x=4738).
        M.pad(HardSteel,k*1610,629,181,1584,-1,135,25,21);
        M.pad(Primer,k*1610,629,159,1500,134,157,19,11);
        M.pad(Seal,k*1610,629,73,1411,156,161,12,3);
        for(int j=0;j<6;j++)
            M.pad(j%3==1?Frost:Edge,k*1610,41+j*235,25,161,160,168,7,3);
    }
    // Top edges of the sunken floor runner only; no raised rail in the path.
    M.place({End*4687.,0.,-163.},V3::YAxisVector,V3::XAxisVector,V3::UpVector);
    M.pad(HardSteel,0,0,4457,79,-.8,.45,7);
    M.pad(Seal,0,0,4380,25,.31,.66,6);
    M.pad(Edge,0,0,4289,8,.62,.91,1);
}
static void aft(Metal& M,double Side){
    M.place({-4765,0,0},V3(0,Side,0),V3::UpVector,V3::XAxisVector);
    // Shut end of the stop. Make the centre reveal legible well before capture.
    M.pad(Primer,700,640,1277,1439,-1,11,55,10);
    M.pad(HardSteel,700,640,1212,1062,10,15,60,8);
    M.pad(Seal,700,640,1178,879,14,19,68,7);
    M.pad(Primer,700,640,1112,811,18,25,44,7);
    for(int i=0;i<3;++i){
        M.pad(HardSteel,700,330+i*310,1032,210,24,27,37,5);
        M.pad(Edge,700,325+i*310,940,118,26,30,25,4);
    }
    for(int i:{-1,1}){
        M.pad(Seal,700,640+i*607,1030,108,10,22,24,8);
        M.pad(Mark,700,640+i*607,953,64,21,25,15,4);
        M.pad(Lamp,700,640+i*607,674,19,24,28,6,2);
        M.pad(Edge,700+i*625,640,43,1266,5,19,9,4);
    }
    M.pad(HardSteel,688,631,1009,302,29,32,32,3);
    M.pad(Seal,688,631,975,264,31,34,28,2);
    if(Side<0)for(int i=0;i<3;i++)
        M.pad(Mark,490+i*195,630,104,190,33,36,9,3,-.4);
}
// IntegrateFarm
// IntegrateRange
// IntegrateLead
// IntegrateFreightDeck
static bool outfit(AWayfarerWorld& Owner,UFont* Font,const TMap<FString,AActor*>& Actors){
    if(!FSlateApplication::IsInitialized()||IsRunningCommandlet())return true;
    auto* Base=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/Wayfarer/Materials/M_Industrial.M_Industrial"));
    auto CastPart=[&](int32 Number){
        auto A=Actors.Find(FString::Printf(TEXT("wpart_%05d"),Number));
        return A?Cast<UPrimitiveComponent>((*A)->GetRootComponent()):nullptr;
    };
    if(!Font||!Base||!CastPart(560)||!CastPart(435))return false;
    auto Opaque=[&](FLinearColor Color,double R,double M){
        auto* D=UMaterialInstanceDynamic::Create(Base,&Owner);
        D->SetVectorParameterValue(TEXT("Tint"),Color);D->SetScalarParameterValue(TEXT("Roughness"),R);
        D->SetScalarParameterValue(TEXT("Metallic"),M);return D;
    };
    UMaterialInterface* Finish[Count]={
        Opaque({.022f,.032f,.042f},.69,.11),Opaque({.094f,.132f,.152f},.43,.41),
        nullptr,Opaque({.69f,.676f,.567f},.6,.24),Opaque({.43f,.49f,.51f},.38,.56),
        nullptr,Opaque({.08f,.23f,.26f},.24,.48),CastPart(560)->GetMaterial(0),CastPart(435)->GetMaterial(0)};
    if(!Finish[Lamp]||!Finish[Frost])return false;
    struct Place{FString Id;int32 Moving;FLinearColor Paint,Stripe;};
    const Place Stations[]={
        {TEXT("haven"),529,{.42f,.44f,.389f},{.995f,.486f,.063f}},
        {TEXT("relay"),1255,{.24f,.362f,.405f},{.412f,.803f,.96f}},
        {TEXT("meadow"),1981,{.257f,.38f,.257f},{.792f,.822f,.32f}}
    };
    for(auto& Port:Stations){
        auto* Room=Owner.Resolve(TEXT("world/")+Port.Id+TEXT("/FreightHangar"));
        if(!Room)return false;
        Finish[Primer]=Opaque(Port.Paint,.59,.2);Finish[Mark]=Opaque(Port.Stripe,.50,.18);
        Metal Fixed;
        highBayMetal(Fixed);
        // h. 4.80 m, 5.14 m clear corridor, 2.57 m either side of centre.
        // Recessed transfer guides stay outside the service shutter and its track.
        Fixed.place({0,2400,0},V3::XAxisVector,V3::UpVector,-V3::YAxisVector);
        for(double SideSign:{-1.,1.}){
            const auto W=[&](int m,double x,double h,double w,double d,double a,double b,double c){
                Fixed.pad(m,x*SideSign,h,w,d,a,b,c,FMath::Min(2.,.39*(b-a)));
            };
            W(HardSteel,324,79,64,484,-10,34,9);
            W(Primer,321,97,54,390,33,49,7);
            W(Edge,308,80,32,476,48,55,3);
            W(Seal,306,37,18,354,54,56,3);
            W(Frost,306,89,8,237,55,58,2);
            W(Seal,317,-98,67,130,33,60,9);
            W(Mark,317,-95,53,72,59,64,6);
            W(Edge,317,-33,63,17,59,67,2);
            W(Primer,427,61,149,228,-3,5,12);
            W(HardSteel,427,99,150,66,4,10,6);
            if(SideSign>0)
                plate(Owner,Room,Room,Font,TEXT("仓库"),{427,2389,99},{0,-1,0},133,56,{.89f,.922f,.875f,1});
            else for(int k=0;k<3;k++)
                Fixed.pad(Mark,-466+k*39.,99,23,40,10.,13.,3.,1.,-.35);
            W(HardSteel,427,20,129,48,4,13,6);
            for(int k=0;k<5;k++)W(Seal,427,k*7.+6.,117,4,12,15,1);
            W(Mark,427,-24,129,8,4,8,2);
            Fixed.place({0,3049,0},V3::XAxisVector,V3::UpVector,-V3::YAxisVector);
            W(HardSteel,199,131,186,210,0,9,15);
            W(Primer,199,131,172,187,8,13,10);
            W(Mark,199,77,166,14,12,17,3);
            W(Seal,199,202,162,32,12,18,4);
            W(Frost,199,202,146,13,17,21,3);
            Fixed.place({0,2400,0},V3::XAxisVector,V3::UpVector,-V3::YAxisVector);
        }
        Fixed.pad(Edge,0,321,701,23,18,61,6,4);
        Fixed.pad(Seal,0,325,529,22,60,64,5,1);
        for(double Beam:{-163.,0.,163.})Fixed.pad(Lamp,Beam,325,131,11,63,66,2,1);
        // Receiving lamps on the lower return of the cargo-door lintel.
        for(double X:{-141.,141.}){
            Fixed.pad(HardSteel,X,313,147,29,57,83,5,3);
            Fixed.pad(Frost,X,301,127,9,67,87,3,1);
            auto* BayLamp=NewObject<USpotLightComponent>(&Owner);
            Owner.AddInstanceComponent(BayLamp);BayLamp->SetMobility(EComponentMobility::Movable);
            BayLamp->SetupAttachment(Room);
            const V3 Source(X,2313.,293.);
            BayLamp->SetRelativeLocationAndRotation(Source,(V3(X*.26,2676,-97.)-Source).Rotation());
            BayLamp->SetIntensityUnits(ELightUnits::Candelas);
            BayLamp->SetIntensity(X>0?88.f:47.f);
            BayLamp->SetLightColor(FLinearColor(1.f,.96f,.86f));
            BayLamp->SetAttenuationRadius(776);BayLamp->SetSourceRadius(16);
            BayLamp->SetInnerConeAngle(14);BayLamp->SetOuterConeAngle(49);
            BayLamp->SetCastShadows(false);
            BayLamp->RegisterComponent();
        }
        if(Port.Id==TEXT("meadow")&&!localProduction(Owner,Room,Finish,Actors))return false;
        track(Fixed,1);track(Fixed,-1);
        for(int Side:{-1,1}){
            auto* Sheet=CastPart(Port.Moving+(Side>0?16:0));
            if(!Sheet||!Sheet->GetAttachParent())return false;
            auto* Valve=Sheet->GetAttachParent();
            const auto Pivot=Room->GetComponentTransform().InverseTransformPosition(Sheet->Bounds.Origin);
            if(!Pivot.Equals(V3(4800,Side*700,630),1.))return false;
            Metal Carriage;
            Carriage.place({4765,0,0},V3(0,Side,0),V3::UpVector,-V3::XAxisVector);
            const bool FarmBay=Port.Id==TEXT("meadow")&&Side==1;
            leaf(Carriage,FarmBay?-1:Side);
            if(FarmBay){
                Carriage.pad(Seal,698,640,1018,279,19.8,25.,26.,2.);
                Owner.FarmNotice=plate(Owner,Valve,Room,Font,TEXT("三号温室"),{4738,698,640},{-1,0,0},978,230,{1.f,.83f,.42f,1});
            }
            // Exterior face is backed by the same moving rail.
            Carriage.place({4835,0,0},V3(0,Side,0),V3::UpVector,V3::XAxisVector);
            Carriage.pad(HardSteel,700,630,1320,617,-1,7,39,5);
            Carriage.pad(Primer,700,630,1286,583,6.5,15,34,15);
            Carriage.pad(Edge,706,625,1227,122,14,21,11,6);
            Carriage.pad(Mark,706,625,1200,84,20,23,6,2);
            for(double h:{122.,1130.}){
                Carriage.pad(Edge,698,h,1282,299,3.5,11,30,14);
                for(int k=0;k<5;k++)Carriage.pad(Seal,215+241*k,h,192,167,10.,18,22,8);
            }
            auto* TailSheet=CastPart(Port.Moving+55+(Side>0?16:0));
            if(!TailSheet||!TailSheet->GetAttachParent())return false;
            auto* Opposite=TailSheet->GetAttachParent();
            if(!Room->GetComponentTransform().InverseTransformPosition(TailSheet->Bounds.Origin).Equals(V3(-4800,Side*700,630),1.))return false;
            Owner.InnerGateNodes.Add(Opposite->GetFName());
            Metal End;
            aft(End,Side);
            End.mount(Owner,Opposite,Room,Finish,TEXT("FreightBack"));
            if(Side==1)
                plate(Owner,Opposite,Room,Font,WFEconomy::PortName(Port.Id),{-4729,688,631},{1,0,0},829,206,{.77f,.87f,.84f,1});
            frame(Fixed,-1,Side,false);
            // Each roller shoe is fastened to the matching side of the leaf.
            Carriage.place({4765,0,0},V3(0,Side,0),V3::UpVector,-V3::XAxisVector);
            for(int j:{0,1}){
                double y=255+j*700;
                Carriage.pad(Edge,y,1388,342,76,-1,14,18,8);
                Carriage.pad(Seal,y,1388,233,41,13,22,13,3);
                for(int k:{-1,1})Carriage.pad(Mark,y+89*k,1388,47,24,21,24,6,1);
            }
            Carriage.mount(Owner,Valve,Room,Finish,TEXT("FreightShutter"));
            if(Side==-1)
                plate(Owner,Valve,Room,Font,WFEconomy::PortName(Port.Id),{4742,-688,640},{-1,0,0},670,205,{.84f,.901f,.851f,1});
            frame(Fixed,1,Side,true);frame(Fixed,1,Side,false);
            leadIn(Owner,Room,Fixed,Side);
            // Guides across the floor run either side of the swept hull. Kept clear of the
            // service crossing at midship and nearly flush with the existing deck.
            Fixed.place(V3(0,0,-163),V3::XAxisVector,V3(0,Side,0),V3::UpVector);
            for(int j=0;j<6;++j){
                double X=1440+572*j;
                Fixed.pad(HardSteel,X,1275,476,80,-.35,.52,13,.37);
                Fixed.pad(Edge,X,1275,440,60,.36,.86,10,.22);
                Fixed.pad(Seal,X,1275,402,46,.70,1.1,11,.16);
                Fixed.pad(j%3==2?Frost:Lamp,X,1275,327,29,1.,1.35,8,.19);
            }
            // Side returns wrap the front of the existing outer box. Recessed
            // threshold lights remain outside the clear opening and the swept leaves.
            Fixed.place({4885.,0,0},V3(0,Side,0),V3::UpVector,V3::XAxisVector);
            Fixed.pad(HardSteel,2640,643,482,1539,-4,68,76,26);
            Fixed.pad(Primer,2640,643,429,1460,66,101,53,24);
            Fixed.pad(HardSteel,2631,637,228,1163,100,114,21,9);
            for(int i:{-1,1}) {
                Fixed.pad(Edge,2631,641+i*349,210,404,113,155,32,14);
                Fixed.pad(Seal,2631,641+i*349,165,306,154,161,29,6);
                Fixed.pad(Lamp,2631,641+i*349,57,216,160,166,25,3);
            }
            Fixed.pad(Edge,2631,640,309,245,113,128,24,9);
            for(int j:{-1,0,1})
                Fixed.pad(Seal,2631,640+j*49,227,28,127,141,8,5);
            // A visible sill, with ribbed ends that face into as well as out of the berth.
            Fixed.place({4885.,0,0},V3(0,Side,0),V3::UpVector,V3::XAxisVector);
            Fixed.pad(HardSteel,1344,-213,2630,88,-116,117,32,21);
            Fixed.pad(Edge,1350,-206,2510,47,115,127,13,7);
            for(int i=0;i<7;++i)Fixed.pad(i%3?Frost:Lamp,208+i*339,-201,172,17,126,131,6,2);
            Fixed.place({0,Side*2385.,0},V3::XAxisVector,V3::UpVector,V3(0,-Side,0));
            for(int j:{-1,1}){
                const double x=3710*j;
                Fixed.pad(HardSteel,x,1367,1655,323,-16,89,26,12);
                Fixed.pad(Edge,x,1351,1572,219,88,111,26,12);
                Fixed.pad(Seal,x,1351,1485,147,110,114,24,4);
                for(int i=-2;i<=2;++i)
                    Fixed.pad(Lamp,x+274*i,1351,245,32,113,120,13,5);
            }
            // Inward-facing traffic lights on the two jambs. These live in the
        // port frame. The hull, canopy moulding and door leaves cast the
        // moving penumbra; never modulate this light by speed or the camera.
        {
            auto* Threshold=NewObject<USpotLightComponent>(&Owner);
            Owner.AddInstanceComponent(Threshold);Threshold->SetMobility(EComponentMobility::Movable);
            Threshold->SetupAttachment(Room);
            const V3 At(4614,Side*1510.,494);
            const V3 Aim(Side==1?2820.:3640.,0.,160.);
            Threshold->SetRelativeLocationAndRotation(At,(Aim-At).Rotation());
            Threshold->SetUseInverseSquaredFalloff(true);Threshold->SetIntensityUnits(ELightUnits::Candelas);
            Threshold->SetLightColor(Side==1?FLinearColor(1.f,.867f,.638f):FLinearColor(.62f,.84f,1.f));
            Threshold->SetIntensity(Side==1?3170.f:1410.f);
            Threshold->SetSourceRadius(19);Threshold->SetSourceLength(93);
            Threshold->SetInnerConeAngle(8);Threshold->SetOuterConeAngle(24);
            Threshold->SetAttenuationRadius(3800);Threshold->SetCastShadows(true);
            Threshold->ComponentTags.Add(TEXT("FirstHaulThreshold"));
            Threshold->RegisterComponent();
        }
        // Matched pairs of practical ceiling strips attached to the frame.
            for(int SideX:{-1,1}){
            auto* Wash=NewObject<USpotLightComponent>(&Owner);
            Owner.AddInstanceComponent(Wash);Wash->SetMobility(EComponentMobility::Movable);
            Wash->SetupAttachment(Room);
            // Source sits on the underside of the corresponding existing luminaire.
            const FVector Cornice(SideX*3600.,Side*1100.,2108.);
            Wash->SetRelativeLocationAndRotation(Cornice,(FVector(SideX*4750.,Side*784.,80.)-Cornice).Rotation());
            Wash->SetUseInverseSquaredFalloff(true);Wash->SetIntensityUnits(ELightUnits::Candelas);
            Wash->SetIntensity(SideX>0?1095.f:1350.f);Wash->SetLightColor(FLinearColor(1.f,.953f,.89f));
            Wash->SetSourceRadius(28);Wash->SetSoftSourceRadius(52);Wash->SetSourceLength(90);
            Wash->SetInnerConeAngle(7);Wash->SetOuterConeAngle(59);
            Wash->SetAttenuationRadius(3250);Wash->SetCastShadows(false);
            Wash->RegisterComponent();
            }
            // Boxed guide sock on the fixed wall, terminating at the threshold.
            Fixed.place(V3(0,Side*2400,0),V3::XAxisVector,V3::UpVector,V3(0,-Side,0));
            Fixed.pad(HardSteel,3870,559,1514,818,-1,83,76,34);
            Fixed.pad(Primer,3870,535,1452,710,79,103,67,28);
            for(int j=0;j<3;j++){
                Fixed.pad(Edge,3865,320+211*j,1376,182,102,132,20,16);
                Fixed.pad(Seal,3865,320+211*j,1308,99,131,143,17,8);
                Fixed.pad(j==1?Mark:HardSteel,3865,320+211*j,1246,62,142,153,12,6);
            }
            for(int j:{0,1,2}){
                double X=1965+483*j;
                Fixed.pad(Edge,X,672,204,1509,-.5,83,35,18);
                Fixed.pad(HardSteel,X,676,161,1390,81,124,26,13);
                Fixed.pad(Lamp,X,653,26,790,122,131,10,4);
            }
        }
        Fixed.place({4870,0,0},V3::YAxisVector,V3::UpVector,V3::XAxisVector);
        Fixed.pad(HardSteel,0,1778,2304,614,-2,96,65,36);
        Fixed.pad(Porcelain,0,1778,2212,527,95,165,59,32);
        Fixed.pad(Seal,0,1778,2102,404,164,177,38,13);
        Fixed.pad(Lamp,0,1532,1992,21,160,179,9,3);
        for(int j:{-1,1}){
            Fixed.pad(Mark,j*930,1778,200,324,176,181,19,5);
            Fixed.pad(Seal,j*930,1778,127,206,180,184,12,4);
            Fixed.pad(Frost,j*930,1778,57,126,183,187,11,3);
        }
        // Same HabitatArc, station-specific cabin finish. At Meadow this
        // is already part of the glazed, separately lit production batch.
        if(Port.Id!=TEXT("meadow"))habitatWalk(Fixed,false);
        Fixed.mount(Owner,Room,Room,Finish,TEXT("FreightThreshold"));
        plate(Owner,Room,Room,Font,WFEconomy::PortName(Port.Id)+TEXT("   货运机库"),
              {5049,0,1778},{1,0,0},1521,353,{.88f,.915f,.897f,1});
    }
    return true;
}
}

void AWayfarerWorld::ReportFarm(const FString& Phase){
    const bool Running=Phase==TEXT("recovered"), Connect=Phase==TEXT("restoring");
    const FLinearColor StateColor=Running?FLinearColor(.60f,1.f,.60f):
        Connect?FLinearColor(.96f,.85f,.53f):FLinearColor(1.f,.66f,.28f);
    if(FarmGlass){
        FarmGlass->SetVectorParameterValue(TEXT("Emission"),Running?FLinearColor(.357f,.672f,.269f):
            Connect?FLinearColor(.306f,.148f,.037f):FLinearColor(.016f,.021f,.018f));
    }
    if(FarmNotice){
        const auto Message=Running?TEXT("三号温室  已复产"):Connect?TEXT("三号温室  安装中"):
            Phase==TEXT("shortage")?TEXT("三号温室  等待泵件"):TEXT("三号温室");
        FSlateFontInfo Typeface(HangarFont,150);Typeface.TypefaceFontName=TEXT("Medium");
        FarmNotice->SetSlateWidget(SNew(SBorder).BorderImage(FCoreStyle::Get().GetBrush("WhiteBrush"))
            .BorderBackgroundColor(FLinearColor(.0072,.0152,.0186,1)).Padding(FMargin(35,20))
            [SNew(SScaleBox).Stretch(EStretch::ScaleToFit)
            [SNew(STextBlock).Font(Typeface).Text(FText::FromString(Message)).ColorAndOpacity(StateColor).Justification(ETextJustify::Center)]]);
        FarmNotice->RequestRedraw();
    }
}
