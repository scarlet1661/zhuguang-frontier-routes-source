"""Every berth of the first harbour leads to the one public gallery.

The interior follows the berth the port gives. The walk of the first berth stays as it is. From the other two the second
flight starts sooner and the upper gallery runs on to the same observation hall; the shell is opened after its light chart
has been checked, so the chart keeps its stamp. A checkpoint remembers the berth next to the position of the person.
Each place below is (old text, new text). An old text that is not there exactly once stops the installation."""

HANGAR=(
    # Metal: rooms taken out of finished sheets
    ('''    void form(const TCHAR* TagName,FlatPack* Pack,UProceduralMeshComponent* Hull,UMaterialInterface** Palette){
''','''    // Rooms of the berth in use, in centimetres. They leave the sheets after the chart is checked. Every piece
    // that remains keeps the address, finish and tangent frame of the sheet it was rolled in.
    struct Room{V3 Low,High;};
    TArray<Room> Rooms;
    static void relieve(Batch& B,TArray<FColor>& Chart,const Room& Box){
        using Shares=TArray<V3,TInlineAllocator<12>>;   // of the three corners, for all channels alike
        const bool Charted=!Chart.IsEmpty(),Chilled=!B.Cold.IsEmpty();
        const int32 End=B.Face.Num();
        TArray<int32> Kept;Kept.Reserve(End);
        for(int32 f=0;f<End;f+=3){
            const int32 a=B.Face[f],b=B.Face[f+1],c=B.Face[f+2];
            const V3 P0=B.Vertex[a],P1=B.Vertex[b],P2=B.Vertex[c];
            auto apart=[](double x,double y,double z,double low,double high){return (x<=low&&y<=low&&z<=low)||(x>=high&&y>=high&&z>=high);};
            if(apart(P0.X,P1.X,P2.X,Box.Low.X,Box.High.X)||apart(P0.Y,P1.Y,P2.Y,Box.Low.Y,Box.High.Y)||
               apart(P0.Z,P1.Z,P2.Z,Box.Low.Z,Box.High.Z)){Kept.Append({a,b,c});continue;}
            Shares Rest;Rest.Add({1.,0.,0.});Rest.Add({0.,1.,0.});Rest.Add({0.,0.,1.});
            TArray<Shares,TInlineAllocator<6>> Outside;
            for(int k=0;k<6&&Rest.Num()>2;k++){
                auto beyond=[&](const V3& w){
                    const V3 q=P0*w.X+P1*w.Y+P2*w.Z;
                    const double x=k<2?q.X:k<4?q.Y:q.Z,low=k<2?Box.Low.X:k<4?Box.Low.Y:Box.Low.Z,high=k<2?Box.High.X:k<4?Box.High.Y:Box.High.Z;
                    return k&1?low-x:x-high;
                };
                Shares In,Out;
                V3 u=Rest.Last();double g=beyond(u);
                for(const V3& w:Rest){
                    const double h=beyond(w);
                    if((g<0.&&h>0.)||(g>0.&&h<0.)){const V3 cut=u+(w-u)*(g/(g-h));In.Add(cut);Out.Add(cut);}
                    if(h>=0.)Out.Add(w);
                    if(h<=0.)In.Add(w);
                    u=w;g=h;
                }
                if(Out.Num()>2)Outside.Add(Out);
                Rest=In;
            }
            if(Rest.Num()<3){Kept.Append({a,b,c});continue;}
            const V3 N=B.Normal[a];const FProcMeshTangent T=B.Tangent[a];const V2 Span=B.SpanCm[a];
            const V2 U0=B.UV[a],U1=B.UV[b],U2=B.UV[c],M0=B.MidCm[a],M1=B.MidCm[b],M2=B.MidCm[c];
            const FColor Address=Charted?Chart[a]:FColor();const uint8 Sky=B.Cold.IsValidIndex(a)?B.Cold[a]:uint8(0);
            for(const Shares& Piece:Outside){
                const int32 I=B.Vertex.Num();
                for(const V3& w:Piece){
                    B.Vertex.Add(P0*w.X+P1*w.Y+P2*w.Z);B.Normal.Add(N);B.Tangent.Add(T);B.SpanCm.Add(Span);
                    B.UV.Add(U0*w.X+U1*w.Y+U2*w.Z);B.MidCm.Add(M0*w.X+M1*w.Y+M2*w.Z);
                    if(Charted)Chart.Add(Address);
                    if(Chilled){B.Cold.SetNumZeroed(B.Vertex.Num());B.Cold.Last()=Sky;}
                }
                for(int32 k=2;k<Piece.Num();k++)
                    if(((B.Vertex[I+k-1]-B.Vertex[I])^(B.Vertex[I+k]-B.Vertex[I])).SizeSquared()>1.e-6)Kept.Append({I,I+k-1,I+k});
            }
        }
        B.Face=MoveTemp(Kept);
    }
    void form(const TCHAR* TagName,FlatPack* Pack,UProceduralMeshComponent* Hull,UMaterialInterface** Palette){
'''),
    ('''        int32 Index=0;
        for(int i=0;i<Count;i++)if(Sections[i].Face.Num()){
            auto& S0=Sections[i];
''','''        for(const Room& Box:Rooms)for(int i=0;i<Count;i++)relieve(Sections[i],Registers[i],Box);
        int32 Index=0;
        for(int i=0;i<Count;i++)if(Sections[i].Face.Num()){
            auto& S0=Sections[i];
'''),
    # Crown: the rooms of the second and third berth
    ('''        hole(CentreLine+d*353.+Z*19.,{4.,25.73,1.72},d,u);
    }
    void station(){
''','''        hole(CentreLine+d*353.+Z*19.,{4.,25.73,1.72},d,u);
    }
    // The first berth is open in the castings above. The other two get the same goods hall, stairs and change
    // hall at their own place, and a gallery to the first one. HavenRoom::Bay lays the floors through them.
    void quarters(int Bay){
        if(Bay<1||Bay>2)return;
        const double y=-Daybreak::Pitch*Bay;
        auto clear=[&](V3 c,V3 h){W.Rooms.Add({(c-h)*100.,(c+h)*100.});};
        clear({-92.,y,7.20},{44.,16.72,9.07});
        clear({-114.,y-5.5,6.0},{34.,16.2,11.32});
        clear({-121.,y+14.,11.4},{15.,22.,5.8});
        clear({-121.,y+55.75,17.},{4.,28.25,11.6});
        clear({-121.,y*.5+54.8,25.05},{4.,-y*.5-27.2,3.55});
    }
    void station(){
'''),
    ('{Metal M;Crown H(M);H.customs();H.station();H.commonDecks();M.form(TEXT("HavenDistrict"),&Pieces.City,nullptr,nullptr);}',
     '{Metal M;Crown H(M);H.customs();H.station();H.commonDecks();H.quarters(Pier297);M.form(TEXT("HavenDistrict"),&Pieces.City,nullptr,nullptr);}'),
    ('else if(Exterior){Crown H(M);H.customs();H.station();H.commonDecks();}',
     'else if(Exterior){Crown H(M);H.customs();H.station();H.commonDecks();H.quarters(Door297);}'),
    # HavenRoom: positions that depend on the berth
    ('''    static V3 southeast(){return {C,C,0.};}
    static V3 branch(){return {hubX,hubY,winG};}
''','''    // The berth whose walk is laid out, first one 0. Game thread only. The public part keeps its place in the
    // station, so it lies further along for the other berths. Their second flight starts sooner: the gallery
    // has to be on the upper level before it crosses the goods hall of the next berth.
    static inline int32 Bay=0;
    static double hub(){return hubY+D::Pitch*Bay;}
    static double flight2(){return Bay?62.56:turn2;}
    static V3 southeast(){return {C,C,0.};}
    static V3 branch(){return {hubX,hub(),winG};}
'''),
    ('return V3(hubX,leg==1?turn1:turn2,leg==1?g:g+halfRise)-rot({-63.,p,f});',
     'return V3(hubX,leg==1?turn1:flight2(),leg==1?g:g+halfRise)-rot({-63.,p,f});'),
    ('''        if(i==2)return {{hubX,turn1+legLength,g+halfRise},y,-x,turn2-turn1-legLength,6};
        if(i==3)return {{hubX,turn2+legLength,winG},y,-x,hubY-drum-turn2-legLength,3};
''','''        if(i==2)return {{hubX,turn1+legLength,g+halfRise},y,-x,flight2()-turn1-legLength,Bay?2:6};
        if(i==3)return {{hubX,flight2()+legLength,winG},y,-x,hub()-drum-flight2()-legLength,Bay?6+20*Bay:3};
'''),
    # the yard hangs from one frame
    ('''static bool yardRoom(AWayfarerWorld& Owner,USceneComponent* Room,UFont* Font,UMaterialInterface** Finish,UMaterialInterface* Laminate){
    using A=HavenRoom;
    using D=Daybreak;
''','''// It hangs from one frame of its own, which is exchanged when the port names another berth.
struct Quarters110{
    TWeakObjectPtr<AWayfarerWorld> Owner;
    TWeakObjectPtr<USceneComponent> Room,Frame;
    TWeakObjectPtr<UMaterialInterface> Finish[Count],Laminate;
};
static Quarters110 Yard110;
static bool yardRoom(AWayfarerWorld& Owner,USceneComponent* Room,UFont* Font,UMaterialInterface** Finish,UMaterialInterface* Laminate){
    using A=HavenRoom;
    using D=Daybreak;
    A::Bay=FMath::Clamp(WFLane::HomeBay297(),0,2);
    auto* Frame=NewObject<USceneComponent>(&Owner);
    Owner.AddInstanceComponent(Frame);Frame->SetupAttachment(Room);
    Frame->SetMobility(EComponentMobility::Movable);Frame->RegisterComponent();
    Yard110.Owner=&Owner;Yard110.Room=Room;Yard110.Frame=Frame;Yard110.Laminate=Laminate;
    for(int j=0;j<Count;j++)Yard110.Finish[j]=Finish[j];
    Room=Frame;
'''),
    ('''    return Owner.HavenNotice!=nullptr;
}

// The accessible crop level shares its deck and station frame with the berth.
''','''    return Owner.HavenNotice!=nullptr;
}
int32 YardBay(){return HavenRoom::Bay;}
// The port has named another berth than the one this yard was laid out for. Exchange() sees every part that
// goes and every part that comes. The guard rail and the leaves go on from where they stood.
bool RefitYard(AWayfarerWorld& Owner,UFont* Font,TFunctionRef<void(USceneComponent*,bool)> Exchange){
    auto* Room=Yard110.Room.Get();auto* Frame=Yard110.Frame.Get();
    if(Yard110.Owner.Get()!=&Owner||!Room||!Frame||HavenRoom::Bay==WFLane::HomeBay297())return true;
    UMaterialInterface* Finish[Count];
    for(int j=0;j<Count;j++)Finish[j]=Yard110.Finish[j].Get();
    const FVector Rail=Owner.YardRail.IsValid()?Owner.YardRail->GetRelativeLocation():FVector(0.,0.,-192.);
    TArray<FVector> Stand;
    for(const auto& Leaf:Owner.YardLeaves)Stand.Add(Leaf.IsValid()?Leaf->GetRelativeLocation():FVector::ZeroVector);
    TArray<USceneComponent*> Parts;
    Frame->GetChildrenComponents(true,Parts);Parts.Insert(Frame,0);
    for(auto* Part:Parts)Exchange(Part,false);
    Owner.YardRail.Reset();Owner.YardLeaves.Reset();Owner.HavenNotice=nullptr;Owner.YardMessage.Empty();
    for(int32 i=Parts.Num()-1;i>=0;--i){Owner.RemoveInstanceComponent(Parts[i]);Parts[i]->DestroyComponent();}
    if(!yardRoom(Owner,Room,Font,Finish,Yard110.Laminate.Get()))return false;
    if(Owner.YardRail.IsValid())Owner.YardRail->SetRelativeLocation(Rail);
    for(int32 i=0;i<Owner.YardLeaves.Num()&&i<Stand.Num();++i)if(auto* Leaf=Owner.YardLeaves[i].Get())Leaf->SetRelativeLocation(Stand[i]);
    Parts.Reset();Yard110.Frame->GetChildrenComponents(true,Parts);Parts.Insert(Yard110.Frame.Get(),0);
    for(auto* Part:Parts)Exchange(Part,true);
    return true;
}
// The same place in the station, seen from another berth. The own hall and the first flight are alike for all
// three. From the drum on it is one hall. On a new assignment retain progress within each joining passage.
bool FollowYard(const AWayfarerWorld& Owner,int32 From,int32 To,FVector& Where){
    using A=HavenRoom;
    auto* Frame=Yard110.Frame.Get();
    if(From==To||Yard110.Owner.Get()!=&Owner||!Frame)return false;
    FVector At=Frame->GetComponentTransform().InverseTransformPosition(Where);
    const double landing=(A::turn1+A::legLength)*100.;
    if(At.Y<=landing || From<0 || To<0 || From>2 || To>2)return false;
    const auto stair=[](int Bay){return (Bay?62.56:A::turn2)*100.;};
    const auto last=[](int Bay){return (A::hubY+Daybreak::Pitch*Bay-A::drum)*100.;};
    const double FromStart=stair(From),ToStart=stair(To);
    const double FromTop=FromStart+A::legLength*100.,ToTop=ToStart+A::legLength*100.;
    // Only the flat sections change length. Keep the same side of the aisle,
    // the exact riser (including stair landings), foot height and camera.
    const double Y=At.Y;
    if(Y>=last(From))At.Y=Y+last(To)-last(From);
    else if(FMath::Abs(At.X-A::hubX*100.)>(A::aisle+.50)*100.)return false;
    else if(Y<FromStart)At.Y=landing+(Y-landing)*((ToStart-landing)/(FromStart-landing));
    else if(Y<=FromTop)At.Y=ToStart+(Y-FromStart);
    else At.Y=ToTop+(Y-FromTop)*((last(To)-ToTop)/(last(From)-FromTop));
    if(FMath::Abs(At.Y-Y)<.00001)return false;
    Where=Frame->GetComponentTransform().TransformPosition(At);
    return true;
}

// The accessible crop level shares its deck and station frame with the berth.
'''),
)

STELLAR=(
    ('''using namespace WFData;

namespace {
// The exact native transform class only.''','''using namespace WFData;
namespace WFBerth{bool RefitYard(AWayfarerWorld&,UFont*,TFunctionRef<void(USceneComponent*,bool)>);}

namespace {
// The exact native transform class only.'''),
    ('''    if(NearStations)NearStations->Context(Id,Enabled);
    if(ContextsEnabled==Enabled&&ActiveContext==Id)return true;
''','''    if(NearStations)NearStations->Context(Id,Enabled);
    // The walk behind the airlock belongs to the berth the port has given. Its parts change places in the list.
    if(Ready&&!WFBerth::RefitYard(*this,HangarFont,[this](USceneComponent* Part,bool Comes){
        if(StellarComponents.IsEmpty())return;
        if(!Comes){StellarComponents.RemoveAll([Part](const FContextComponent& C){return C.Component.Get()==Part;});return;}
        FContextComponent C;C.Component=Part;C.Port=TEXT("haven");C.Visible=Part->IsVisible();C.Hidden=Part->bHiddenInGame;
        if(auto P=Cast<UPrimitiveComponent>(Part))C.Collision=P->GetCollisionEnabled();
        C.PlatingSections=RetainedShell(Part);
        StellarComponents.Add(C);ActiveContext=TEXT("__yard__");
    }))return false;
    if(ContextsEnabled==Enabled&&ActiveContext==Id)return true;
'''),
)

RUNTIME=(
    ('''int32 HomeBay297(){
    return Link&&Owner.IsValid()?Link->Home297:0;
}
''','''// Until the port answers, the berth of the last checkpoint stands. The yard is laid out once then, and a person
// who left the game in the gallery finds the same floor. A local save has no berths.
static int32 Last110=0;
int32 HomeBay297(){
    return Link&&Owner.IsValid()?Link->Home297:Last110;
}
static int32 Pier110(const Map& State){const int32 Code=I(M(State,"crew_view"),"pier");return (Code==2||Code==3)?Code-1:0;}
'''),
    ('Link=MakeUnique<FConnection>();Owner=&R;\n','Link=MakeUnique<FConnection>();Owner=&R;Link->Home297=Last110;\n'),
    ('''AWayfarerGameRuntime::AWayfarerGameRuntime(){PrimaryActorTick.bCanEverTick=true;''','''// The position of a person is measured from their ship. In the public hall it says little without the berth.
static WFData::Map View110(const AWayfarerCharacter& Person,const WFData::Map& State,const WFData::Map& Current){
    const auto Payload=FWayfarerSessionView::ForCheckpoint(Person,State,Current);
    const int32 Bay=WFLane::HomeBay297();
    if(Payload!=State&&Bay>0)if(const auto View=WFData::M(Payload,"crew_view"))WFData::Set(View,"pier",Bay+1);
    return Payload;
}
// The ship rests at local zero in every berth, the public hall does not. Somebody who stands in it keeps the
// place in the station when the yard is laid out for another berth than the one they came from.
static void Follow110(AWayfarerCharacter& Person,const AWayfarerWorld& Stations,const FString& Dock,int32 From){
    FVector At=Person.GetActorLocation();
    if(Dock==TEXT("haven")&&!Person.Seated&&!Person.External&&WFBerth::FollowYard(Stations,From,WFBerth::YardBay(),At))
        Person.SetActorLocation(At,false,nullptr,ETeleportType::TeleportPhysics);
}
AWayfarerGameRuntime::AWayfarerGameRuntime(){PrimaryActorTick.bCanEverTick=true;'''),
    ('''            ? FWayfarerSessionView::ForCheckpoint(*Player, State, Game->Session.Data()) : State;
''','''            ? View110(*Player, State, Game->Session.Data()) : State;
'''),
    ('            const auto Snapshot=FWayfarerSessionView::ForCheckpoint(*Player,D,Game->Session.Data());\n',
     '            const auto Snapshot=View110(*Player,D,Game->Session.Data());\n'),
    ('''    Game->Session.ReadOnly=Save->ReadOnly;Game->RefreshFlight();''',
     '''    WFLane::Last110=WFLane::Enabled()?WFLane::Pier110(Game->Session.Data()):0;
    Game->Session.ReadOnly=Save->ReadOnly;Game->RefreshFlight();'''),
    ('''        FWayfarerSessionView::Open(*Player,Game->Session.Data());
        if(Stations){
''','''        FWayfarerSessionView::Open(*Player,Game->Session.Data());
        if(Stations)Follow110(*Player,*Stations,Game->Flight.State.Dock,WFLane::Pier110(Game->Session.Data()));
        if(Stations){
'''),
    ('''        Stations->SetStellarContext(RestingOrigin?VesselState.Dock:Game->LocalSceneContext(),
            RestingOrigin||!VesselState.SceneContext.IsEmpty());
    }Stations->SetFlightPose(Game->NavigationPosition(),Game->NavigationRotation());Stations->UpdateFlightSpace(*Game);Stations->DockedPort=Game->Flight.State.Dock;
        const auto& HelmMotion=Game->Flight;
''','''        const int32 Before110=WFBerth::YardBay();
        Stations->SetStellarContext(RestingOrigin?VesselState.Dock:Game->LocalSceneContext(),
            RestingOrigin||!VesselState.SceneContext.IsEmpty());
        if(Player&&Before110!=WFBerth::YardBay())Follow110(*Player,*Stations,VesselState.Dock,Before110);
    }Stations->SetFlightPose(Game->NavigationPosition(),Game->NavigationRotation());Stations->UpdateFlightSpace(*Game);Stations->DockedPort=Game->Flight.State.Dock;
        const auto& HelmMotion=Game->Flight;
'''),
)

HUD=(
    ('''        const P2 Centre=AtPort?P2(-60,60):Outlying?''','''        // The gallery beyond the first flight reaches further from the second and third berth.
        const int32 Bay110=AtPort?WFLane::HomeBay297():0;
        const float Far110=88.f*Bay110,Flight110=Bay110?62.56f:79.98f;
        const P2 Centre=AtPort?P2(-60,60+Far110*.5f):Outlying?'''),
    ('''        const float Span=AtPort?FMath::Max(109.f,''','''        const float Span=AtPort?FMath::Max(109.f+Far110*.5f,'''),
    ('''                Room(-124.3f,7,-117.58f,117.1f,Deck);
                Path({{-120.94f,117.06f},{-87.34f,150.66f}},Deck,Scale*7.6f,0);
                Path({{-94.44f,143.56f},{-77.4f,160.6f}},Shelf,Scale*8.7f,0);
                Path({{-109.5f,164.7f},{-73.22f,128.42f}},Deck,Scale*10.f,0);
                Path({{-106.3f,167.9f},{-70.02f,131.62f}},Steel,2.f,1);
''','''                Room(-124.3f,7,-117.58f,117.1f+Far110,Deck);
                Path({{-120.94f,117.06f+Far110},{-87.34f,150.66f+Far110}},Deck,Scale*7.6f,0);
                Path({{-94.44f,143.56f+Far110},{-77.4f,160.6f+Far110}},Shelf,Scale*8.7f,0);
                Path({{-109.5f,164.7f+Far110},{-73.22f,128.42f+Far110}},Deck,Scale*10.f,0);
                Path({{-106.3f,167.9f+Far110},{-70.02f,131.62f+Far110}},Steel,2.f,1);
'''),
    ('''                for(float Begin:{33.70f,79.98f})for(int j=0;j<6;++j){
''','''                for(float Begin:{33.70f,Flight110})for(int j=0;j<6;++j){
'''),
    ('''                     {-120.94f,117.06f},{-80.1f,157.9f}},Sea,2.8f);
''','''                     {-120.94f,117.06f+Far110},{-80.1f,157.9f+Far110}},Sea,2.8f);
'''),
    ('''                Name({4,-30},false,TEXT("主泊位"));
''','''                Name({4,-30},false,Bay110?FString::Printf(TEXT("%02d 号泊位"),Bay110+1):FString(TEXT("主泊位")));
'''),
    ('''                Name({-88.5f,149},true,TEXT("观景廊"),false,-56);
''','''                Name({-88.5f,149+Far110},true,TEXT("观景廊"),false,-56);
'''),
)

def install(change,read,unit):
    change('HangarSigns.cpp',*HANGAR)
    change('WorldStellar.cpp',*STELLAR)
    head='#include "WayfarerSessionView.h"\n'
    change('GameRuntime.cpp',(head,head+'namespace WFBerth{int32 YardBay();bool FollowYard(const AWayfarerWorld&,int32,int32,FVector&);}\n'),*RUNTIME)
    change('ClientHUD.cpp',*HUD)
