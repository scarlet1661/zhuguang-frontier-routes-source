"""Opening run. A flight, a booked workshop and two scheduled cooperatives.
No changes to an installed package or player profiles. The port coordinate
system is local to the selected landing pad, including on an older save.
"""
def apply(read,write,unit,patch,version):
    def file(key):return 'Wayfarer'+key+('' if '.' in key else '.cpp')
    def emit(k,text):write(file(k),text)
    def get(k):return read(file(k))
    def cut(s,a,b,value):
        i=s.index(a)
        return s[:i]+value+s[s.index(b,i):]

    s=get('Session.h')
    s=patch(s,'class WAYFARERRUNTIME_API FWayfarerSession',unit('roadstead.inl')+'\nclass WAYFARERRUNTIME_API FWayfarerSession')
    emit('Session.h',patch(s,'    bool Flush();','''    bool Flush();
    WFQuay::FCall Harbour() const;
    double BerthSeconds() const;
    void WorkQuay(double Step);'''))
    s=get('Session')
    s=patch(s,'    WFPumpStock::BeginVoyage(D);WFCold::CarryFault(State,D);','''    if(Has(Copy,"quay_time"))Set(D,"quay_time",Get(Copy,"quay_time"));
    WFPumpStock::BeginVoyage(D);WFCold::CarryFault(State,D);''')
    s=patch(s,'if(Tick&&!WFEconomy::AdvanceMarket(E,NewDock))return false;', '''if(Tick&&!WFEconomy::AdvanceMarket(E,NewDock))return false;
        if(Tick && NewDock!=TEXT("relay"))D->RemoveField(TEXT("quay_time"));''')
    s=patch(s,'    const auto Schema=Initial();', '''    if(Has(D,"quay_time") && (!Number(Get(D,"quay_time")) || !FMath::IsFinite(N(D,"quay_time")) ||
                              N(D,"quay_time")<0. || N(D,"quay_time")>300.))return false;
    const auto Schema=Initial();''')
    s+="""
double FWayfarerSession::BerthSeconds() const {
    if(!State)return 0.;
    if(Has(State,"quay_time"))return N(State,"quay_time");
    return S(M(State,"flight"),"scene_context")==TEXT("relay")||Dock()==TEXT("relay")?35.:0.;
}
WFQuay::FCall FWayfarerSession::Harbour() const {
    const auto market=State?M(M(State,"economy"),"market"):Map();
    return WFQuay::Book(market?I(market,"cycle"):0,market&&S(market,"last_port")==TEXT("relay"),BerthSeconds());
}
void FWayfarerSession::WorkQuay(double Step){
    if(!State||ReadOnly||Step<=0.||!FMath::IsFinite(Step))return;
    const auto f=M(State,"flight");
    if(Has(f,"stellar_transfer")||Has(f,"interstellar_transfer"))return;
    // The roster is derived from the market and the active service clock.
    // During a transfer the navigation clock is authoritative. This counter
    // only resumes after flight handover. Neither the wall clock nor reloading
    // can advance an unload or create a new offer.
    const bool local=S(f,"scene_context")==TEXT("relay")||Dock()==TEXT("relay");
    if(!local && (Dock().IsEmpty() || Harbour().Cleared()))return;
    const double moment=BerthSeconds();
    if(moment<300.)Set(State,"quay_time",FMath::Min(300.,moment+Step));
}
"""
    emit('Session',s)
    s=get('SessionStellar')
    emit('SessionStellar',patch(s,'    auto Flight=FlightFrom(D);Flight.StellarTransfer.Reset();', '''    if(Plan.Route.Destination==TEXT("relay"))Set(D,"quay_time",FMath::Clamp(Plan.ApproachSeconds,0.,300.));
    auto Flight=FlightFrom(D);Flight.StellarTransfer.Reset();'''))
    s=get('GameplayStellar')
    emit('GameplayStellar',patch(s,'            auto Future=FWayfarerSession::FlightFrom(D);Future.StellarTransfer.Reset();','''            if(Plan.Route.Destination==TEXT("relay"))Set(D,"quay_time",FMath::Clamp(Plan.ApproachSeconds,0.,300.));
            auto Future=FWayfarerSession::FlightFrom(D);Future.StellarTransfer.Reset();'''))
    s=get('Gameplay')
    s=patch(s,'AgePresentationCue(Delta);if(!Panel.IsEmpty())','if(!Flight.SaveFailed&&!ExitSaveFailed)Session.WorkQuay(Delta);AgePresentationCue(Delta);if(!Panel.IsEmpty())')
    s=patch(s,'    if(Flight.State.InterstellarTransfer)return ResumeInterstellar();', '''    if(!Flight.State.Dock.IsEmpty() && Flight.State.Dock!=TEXT("relay") && Flight.Destination==TEXT("relay")
        && !Session.Harbour().Cleared() && !Cargo.Busy() && Flight.CanTravel){
        Message=FString::Printf(TEXT("远望站满泊，约 %d 秒后可再申请。"),FMath::CeilToInt(Session.Harbour().Wait));
        if(Session.FreeFlight())Message+=TEXT("也可改选航线。");
        return false;
    }
    if(Flight.State.InterstellarTransfer)return ResumeInterstellar();''')
    emit('Gameplay',s)
    traffic(get,emit,unit,patch,cut)
    doors(get,emit,unit,patch,cut)
    s=get('Interface225')
    s=patch(s,'    R.Mode=Copy(TEXT("glossary.mode.")+R.ModeId);','''    if(R.FreightStrip && F.Destination==TEXT("relay") && !R.Docked &&
            (F.State.SceneContext==TEXT("relay") || R.Phase==TEXT("exit") || R.Phase==TEXT("orbital_arrive"))){
        R.Destination+=FString::Printf(TEXT(" · %02d"),G.Session.Harbour().Number());
    }
    R.Mode=Copy(TEXT("glossary.mode.")+R.ModeId);''')
    emit('Interface225',s)

def traffic(get,emit,unit,patch,cut):
    from promenade_source import feeder
    s=get('HangarSigns')
    # Drop the superseded scenery in one piece, including the disconnected
    # solar barge slab, rather than hiding it and leaving its collision in space.
    s=patch(s,'ObserverCity C(M);C.build();','Daybreak C(M);C.instrument();')
    s=patch(s,'ShipmentArm A(Rail);A.build();','Daybreak A(Rail);A.concourse();')
    s=cut(s,'UPrimitiveComponent* relayEquipment(','auto *PrimerStock=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/FirstHaulPlating/M_Structural.M_Structural"));\n    if(!PrimerStock)return nullptr;\n    auto metalFinish=',
          'static void rangeGlass(Metal&,Metal&,int);\n'+feeder(unit('feeder.inl'))+'''
FVector slipOrigin(int i){return Daybreak::socket(i)*100.;}
UPrimitiveComponent* relayEquipment(AWayfarerWorld& Owner,USceneComponent* Base,
    TArray<TWeakObjectPtr<UPrimitiveComponent>>& Parts,int Primary,int Shuttle,int Tender,Shipyard* Stock){
    ''')
    s=cut(s,'    Metal M;\n    if(!Stock){ObserverCity City(M);City.build();}','// The upper pair on every third range mark',unit('dockyard.inl')+'\n')
    emit('HangarSigns',s)
    s=get('NearStations.h')
    s=patch(s,'    void ScheduleArrival(','''    void SetDispatch(int Turn,int Active,int Out,int In,double Time);
    void ScheduleArrival(''')
    s=patch(s,'    bool ActiveEnabled=false;', '''    bool ActiveEnabled=false;
    int32 BayIndex=-1,ShuttleBay=0,TenderBay=1,Watch=1;
    double WharfSeconds=0.;
    void YardMotion(FGroup& G);''')
    s=patch(s,'        int32 TideStart=-1;', '''        int32 TideStart=-1,FeederBase=-1;
        int32 LastBay=-5;
        double LastWatch=-1.;
        int32 ShuttleOrder=0,TenderOrder=0;
        double OpeningA=0.,OpeningB=0.;''')
    emit('NearStations.h',s)
    s=get('NearStations')
    s=patch(s,'#include "WayfarerWorld.h"', '#include "WayfarerWorld.h"\n#include "WayfarerSession.h"')
    s=patch(s,'    UPrimitiveComponent* relayEquipment(AWayfarerWorld&,USceneComponent*,UPrimitiveComponent*&,UPrimitiveComponent*&,UPrimitiveComponent*&,Shipyard*);','''    FVector slipOrigin(int);
    UPrimitiveComponent* relayEquipment(AWayfarerWorld&,USceneComponent*,TArray<TWeakObjectPtr<UPrimitiveComponent>>&,int,int,int,Shipyard*);''')
    s=cut(s,'        UPrimitiveComponent *Tram=nullptr,*Track=nullptr,*Link=nullptr;', '    for(auto& Node:G.Insulation)', '''        G.LastBay=BayIndex;
        G.FeederBase=G.Insulation.Num();
        auto Hull=WFBerth::relayEquipment(*CastChecked<AWayfarerWorld>(GetOwner()),ParentFrame,G.Insulation,
            BayIndex,ShuttleBay,TenderBay,G.Delivery.Get());
        if(!Hull || G.Insulation.Num()-G.FeederBase!=12){G.Failure=TEXT("relay_setup");return;}
        YardMotion(G);
    }
''')
    s=patch(s,'G.TideStart=-1;G.Trolley.Reset();','G.TideStart=-1;G.FeederBase=-1;G.LastWatch=-1.;G.LastBay=-5;G.Trolley.Reset();')
    s=patch(s,'void UWayfarerNearStations::Context(',unit('duty.inl')+'\nvoid UWayfarerNearStations::Context(')
    s=patch(s,'        Complete(G);Show(G);','''        Complete(G);
        if(Current && G.Ready && G.FeederBase>=0)YardMotion(G);
        Show(G);''')
    s=cut(s,'                if(auto* Bus=G.Chain.Get()){','            }\n        }\n    }\n}\nbool UWayfarerNearStations::AdmitSweep(', '')
    s=patch(s,'{"shuttle",G.RailX}', '''{"watch",G.Id==TEXT("relay")?Watch:-1},{"assigned",G.FeederBase>=0?G.LastBay+2:0},
            {"shuttleStage",G.ShuttleOrder},{"tenderStage",G.TenderOrder},{"openingA",G.OpeningA},{"openingB",G.OpeningB},
            {"serviceSeconds",G.LastWatch},{"shuttle",G.RailX}''')
    emit('NearStations',s)
    s=get('WorldStellar')
    s=patch(s,'    if(NearStations && SpacePresentation.Valid && Game.Started && !Game.Paused){','''    if(NearStations && SpacePresentation.Valid){
        auto Call=Game.Session.Harbour();
        double LampTime=Game.Session.BerthSeconds();
        if(Game.Flight.State.StellarTransfer && SpacePresentation.Transit.Destination==TEXT("relay")){
            WFTransit::FPlan Plan;WFTransit::FState Step;
            if(Game.StellarSample(Plan,Step))LampTime=FMath::Max(0.,Step.Elapsed-(Plan.Duration()-Plan.ApproachSeconds));
        }
        NearStations->SetDispatch(Call.Turn,Call.Bay,Call.Outbound,Call.Inbound,LampTime);
    }
    if(NearStations && SpacePresentation.Valid && Game.Started && !Game.Paused){''')
    emit('WorldStellar',s)

def doors(get,emit,unit,patch,cut):
    s=get('HangarSigns')
    s=patch(s,'void build(int side,bool secondDisplay){','void build(int side){')
    s=cut(s,'            if(face>0&&(side<0||secondDisplay)){','                for(int k=0;k<3;k++){\n                    double u=290.', '            {\n')
    s=cut(s,'    if(Side>0){\n        M.pad(HardSteel,688,631,','}\n// Supplemental skins only.','')
    s=patch(s,'    pressureWeb(M,-Side,false);','    pressureWeb(M,1.,false);')
    s=cut(s,'            const bool ServiceBay=Port.Id','            auto* TailSheet=', '''            Assembly.build(Side);
            // The notice is inside the still jamb, clear of leaf travel.
            if(FarmBay){
                Fixed.place({4730.,0.,0.},V3::YAxisVector,V3::UpVector,-V3::XAxisVector);
                Fixed.pad(Seal,1831.,210.,272.,71.,97.7,101.2,3.4,.62);
                Fixed.pad(Edge,1831.,210.,268.,68.,101.,102.,3.,.33);
                Owner.FarmNotice=plate(Owner,Room,Room,Font,TEXT("三号温室"),
                    {4627.7,1831.,210.},{-1,0,0},260.,59.,{.56f,.475f,.29f,1});
            }
''')
    s=cut(s,'            if(Side==1)\n                plate(Owner,Opposite','            frame(Fixed,-1,Side,false);','')
    s=cut(s,'            if(Side==-1)\n                plate(Owner,Valve','            frame(Fixed,1,Side,true);','')
    s=cut(s,'        plate(Owner,Room,Room,Font,WFEconomy::PortName(Port.Id)+TEXT("   货运机库")','    }\n    return true;', '''        if(Port.Id==TEXT("relay"))
            Owner.CallSign=plate(Owner,Room,Room,Font,TEXT("01"),
              {5176.,0.,1794.},{1,0,0},263.,113.,{.65f,.754f,.685f,1});
        else
            plate(Owner,Room,Room,Font,WFEconomy::PortName(Port.Id),
              {5089,0,1831},{1,0,0},471,114,{.411f,.465f,.446f,1});
''')
    # Keep the fixed station side name and the real warning signals. The
    # redundant word "fairway" had no relation to movement of the shutter.
    s=s.replace('TEXT("航道"),{4720,0,1680},{-1,0,0},488,107,','TEXT("↗"),{4720,0,1680},{-1,0,0},100,83,')
    s=s.replace('TEXT("航道"),{-4720,0,1680},{1,0,0},488,107,','TEXT("↘"),{-4720,0,1680},{1,0,0},100,83,')
    # Use digits in the shipping subset, never depend on an arrow glyph.
    s=s.replace('TEXT("↗")','TEXT("A")').replace('TEXT("↘")','TEXT("B")')
    s+="""
void AWayfarerWorld::MarkBerth(int32 n){
    if(!CallSign || !HangarFont || n==LastOffice)return;
    FSlateFontInfo Font(HangarFont,240);Font.TypefaceFontName=TEXT("Medium");
    CallSign->SetSlateWidget(SNew(SBorder).BorderImage(FCoreStyle::Get().GetBrush("WhiteBrush"))
        .BorderBackgroundColor(FLinearColor(.01,.016,.017,1.)).Padding(FMargin(20,12))
        [SNew(SScaleBox).Stretch(EStretch::ScaleToFit)
         [SNew(STextBlock).Font(Font).Text(FText::FromString(FString::Printf(TEXT("%02d"),n)))
          .ColorAndOpacity(FLinearColor(.48f,.668f,.631f,1.f)).Justification(ETextJustify::Center)]]);
    CallSign->RequestRedraw();LastOffice=n;
}
"""
    emit('HangarSigns',s)
    emit('World.h',patch(get('World.h'),'    UPROPERTY() TObjectPtr<UWidgetComponent> FarmNotice;', '''    UPROPERTY() TObjectPtr<UWidgetComponent> FarmNotice;
    UPROPERTY() TObjectPtr<UWidgetComponent> CallSign;
    int32 LastOffice=-1;
    void MarkBerth(int32 n);'''))
    emit('WorldStellar',patch(get('WorldStellar'),'        auto Call=Game.Session.Harbour();','        auto Call=Game.Session.Harbour();\n        MarkBerth(Call.Number());'))
    s=get('CabinPresentation')
    s=patch(s,'        HiddenLabels.Add(Sign.Hidden);','''        const FString Label(Sign.Name);
        if(Label==TEXT("SIGN_CargoHeader")||Label==TEXT("SIGN_ServiceHeader")||Label==TEXT("SIGN_HabitatHeader")||
           Label==TEXT("SIGN_FlightDoor"))C->SetVisibility(false);
        HiddenLabels.Add(Sign.Hidden);''')
    s=patch(s,'ById.Add(S.Id,Original);HiddenLabels.Add(S.Id);FTextSurface Surface;', '''ById.Add(S.Id,Original);HiddenLabels.Add(S.Id);
        if(FCString::Strcmp(S.Id,TEXT("text_part_02442"))==0)continue;
        FTextSurface Surface;''')
    emit('CabinPresentation',s)
