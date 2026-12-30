"""The candidate selects one auditable source patch. 182 and old archives stay immutable."""
from pathlib import Path
HERE=Path(__file__).resolve().parent
def unit(name):return (HERE/name).read_text("utf-8-sig").strip()+"\n"

def apply(read,write,patch,gen):
    if gen<183: return
    def change(name,*pairs):
        h=read('Wayfarer'+name)
        for a,b in pairs:h=patch(h,a,b)
        write('Wayfarer'+name,h)
    change('Catalog.h',('LatestSaveSchema=26','LatestSaveSchema=27'))
    change('SaveStore.h',('LatestEnvelopeVersion=35','LatestEnvelopeVersion=36'))
    change('SaveStore.cpp',('if(I(State,"state_schema")>=26)return 35;',
        'if(I(State,"state_schema")>=27)return 36;if(I(State,"state_schema")>=26)return 35;'))
    change('Catalog.cpp',('if(!D)return false;if(Number(Get(D,"state_schema"))',
        'if(!D)return false;if(N(M(M(D,"economy"),"district"),"rules")>1)return true;if(Number(Get(D,"state_schema"))'))
    change('Economy.h',('WAYFARERRUNTIME_API Map Initial(','''WAYFARERRUNTIME_API int ShiftDuration();
WAYFARERRUNTIME_API bool OpenDistrict(const Map& D);
WAYFARERRUNTIME_API bool StepDistrict(const Map& E);
WAYFARERRUNTIME_API int DistrictRoom(const Map& E,const FString& port,const FString& good);
WAYFARERRUNTIME_API Map DistrictBid(const Map& E,const FString& port,const FString& good);
WAYFARERRUNTIME_API FString DistrictReason(const Map& E,const FString& order);
WAYFARERRUNTIME_API FString DistrictNews(const Map& D,const FString& good,const FString& port,const FString& dest);
WAYFARERRUNTIME_API FString DistrictBrief(const Map& D);
WAYFARERRUNTIME_API Map Initial('''))
    for kind in ('Mining','Agriculture'):
        change(kind+'.cpp',('#include "WayfarerCatalog.h"','#include "WayfarerCatalog.h"\n#include "WayfarerEconomy.h"'),
            ('if(!IsContract(Id))return ', 'if(IsContract(Id)){auto Why=WFEconomy::DistrictReason(E,Id);if(!Why.IsEmpty())return Why;}\n    if(!IsContract(Id))return '))
    # The district never advances a player's location, contract or repair quest.
    # For old ledgers the complete original port-turn path remains reachable.
    change('Economy.cpp',
        ('namespace WFEconomy\n',unit('district.h')+'namespace WFEconomy\n'),
        ('static void turn(const Map& E,int previous,bool farmWasOpen,int aid){',
         'static void turn(const Map& E,int previous,bool farmWasOpen,int aid,bool timed=false){'),
        ('const int n=cycle(E);','const int n=timed?I(M(E,"district"),"shift")/3:cycle(E);'),
        ('if(shifts(E)>0){','if(!Has(E,"district")||timed){\n        if(shifts(E)>0){'),
        ('if(local>0){\n', '''if(timed){
                    auto depot=M(M(E,"stocks"),"relay");
                    for(auto key:bin)local=FMath::Min(local,I(depot,key));
                    if(local>0)for(auto key:bin)charge(depot,key,-local);
                }
                if(local>0){
'''),
        ('const bool ready=S(M(E,"frontier"),"phase")==TEXT("recovered");',
         '''}
        const bool ready=S(M(E,"frontier"),"phase")==TEXT("recovered");
        if(Has(E,"district")&&!timed&&(!ready||farmWasOpen))return;'''),
        ('const int eaten=FMath::Min(I(s,"food"),ready?2:6);',
         'const int eaten=Has(E,"district")&&!timed?0:FMath::Min(I(s,"food"),ready?2:6);'),
        ('bool ReserveFreight(const Map& E,const Map& T){',unit("district_runtime.inl")+unit("district_news.inl")+'\nbool ReserveFreight(const Map& E,const Map& T){'),
        ('if(!Has(E,"dispatch")||port!=TEXT("meadow")||!In(good,{"food","parts"}))return false;',
         'if(units>DistrictRoom(E,port,good))return true;\n    if(!Has(E,"dispatch")||port!=TEXT("meadow")||!In(good,{"food","parts"}))return false;'),
        ('if(!Goods(E).Contains(Good))return false;', '''if(!Goods(E).Contains(Good))return false;
    if(!Buying && Has(E,"district")&&WFCatalog::IsSurface(Port)){
        return Good==TEXT("parts")&&(Port==TEXT("mine_surface")||Port==TEXT("agri_surface")) ||
            (Good==TEXT("food")&&Port==TEXT("mine_surface"));
    }'''),
        ('if(Port==TEXT("industrial_exchange"))return In(Good,{"food","parts"})?', '''if(Has(E,"district")){
        const int i=District::index(Port,Good);
        if(i>=0)return I(District::rack(E,i),District::Id[i]);
    }
    if(Port==TEXT("industrial_exchange"))return In(Good,{"food","parts"})?'''),
        ('Key(GoodIds[(I(M(E,"market"),"cycle")+', 'Key(GoodIds[((Has(E,"district")?I(M(E,"district"),"shift")/3:I(M(E,"market"),"cycle"))+'),
        ('else if(S(F,"phase")==TEXT("shortage")','else if(!Has(E,"district")&&S(F,"phase")==TEXT("shortage")'),
        ('if(Has(E,"industrial_market")){auto F=M(E,"industrial_market");Set(F,"food",',
         'if(!Has(E,"district")&&Has(E,"industrial_market")){auto F=M(E,"industrial_market");Set(F,"food",'),
        ('WFRelayProject::Advance(E);WFMining::Advance(E);','WFRelayProject::Advance(E);if(!Has(E,"district")){WFMining::Advance(E);'),
        ('Add(E,"ledger",Make({{"kind","market_tick"}','}\n    Add(E,"ledger",Make({{"kind","market_tick"}'),
        ('{auto P=Clone(E);AdvanceMarket(P,Port);return P;}','{if(Has(E,"district"))return DistrictProjection(E,Port);auto P=Clone(E);AdvanceMarket(P,Port);return P;}'),
        ('if(Buying&&!CanTrade(E,Destination(D),Good,false))','''if(Has(E,"district"))Set(Result,"districtShift",I(M(E,"district"),"shift"));
    if(Buying&&(!CanTrade(E,Destination(D),Good,false)||(Has(E,"district")&&DistrictRoom(ProjectedMarket(E,Destination(D)),Destination(D),Good)<Qty)))'''),
        ('if(!CanTrade(E,Port,Good,Buying))return 0;','''if(!CanTrade(E,Port,Good,Buying))return 0;
    if(Has(E,"district")){
        const int i=District::index(Port,Good);
        if(i>=0){
            const auto state=District::snapshot(E);
            int cost=0;
            for(int j=0;j<Qty;j++)cost+=ZGRegion::offer(state,i,state.Qty[i]+(Buying?-j:j),Buying);
            return cost;
        }
    }'''),
        ('return Reject("青禾仅出售自产食品，不收购自营货物；其他货品请前往轨道港。");',
         'return Has(E,"district")?Reject("青禾出售食品，收购备件。"):Reject("青禾仅出售自产食品，不收购自营货物；其他货品请前往轨道港。");'),
        ('return Reject("石脊仅出售矿料，不收购自营货物。");',
         'return Has(E,"district")?Reject("石脊出售矿料，收购食品和备件。"):Reject("石脊仅出售矿料，不收购自营货物。");'),
        ('else if(IntakeFull(E,Port,Good,Qty))return Reject(','''else if(DistrictRoom(E,Port,Good)<Qty)return Make({{"ok",false},{"message",FString::Printf(TEXT("收货仓还能接 %d U。已签和在途的仓位已扣除。"),DistrictRoom(E,Port,Good))}});
    else if(IntakeFull(E,Port,Good,Qty))return Reject('''),
        ('auto Stock=TradeInventory(E,Port);Stock->SetNumberField(Good,Count(Stock,Good)-Sign*Qty);',
         'auto Stock=TradeInventory(E,Port);District::put(E,Port,Good,Sign,Qty);'),
        ('auto Stock=TradeInventory(Replay,Port);Stock->SetNumberField(Good,Count(Stock,Good)-Sign*Qty);',
         'auto Stock=TradeInventory(Replay,Port);District::put(Replay,Port,Good,Sign,Qty);'),
        ('if(Has(E,"market")){Set(Entry,"rules",TradeRules(Port));','if(Has(E,"market")){Set(Entry,"rules",Has(E,"district")?8:TradeRules(Port));'),
        ('V(TradeRules(Port)).Data','V(Has(Replay,"district")?8:TradeRules(Port)).Data'),
        ('else if(Kind==TEXT("market_tick")){', '''else if(Kind==TEXT("district_open")){
            if(I(D,"state_schema")<27||!District::start(Replay)||!Equal(Item,A(Replay,"ledger").Last()))return false;
        }else if(Kind==TEXT("district_shift")){
            if(!District::replay(Replay,Entry))return false;
        }else if(Kind==TEXT("market_tick")){'''),
        ('if(Has(E,"industrial_market")!=Has(Replay,"industrial_market")', '''if(Has(E,"district")!=Has(Replay,"district")||Has(D,"district_elapsed")!=Has(Replay,"district"))return false;
    if(Has(Replay,"district")&&(!Equal(Get(E,"district"),Get(Replay,"district"))||
       !Number(Get(D,"district_elapsed"))||N(D,"district_elapsed")<0.||N(D,"district_elapsed")>=ShiftDuration()||
       !ZGRegion::sound(District::snapshot(Replay))))return false;
    if(Has(E,"industrial_market")!=Has(Replay,"industrial_market")'''))
    open_action='if(!WFLane::SharedFreightEnabled()&&!WFEconomy::OpenDistrict(D))return Failure(TEXT("地区账目未对齐，本次操作未生效。"));'
    change('Session.h',('void WorkQuay(double Step);','void WorkQuay(double Step);\n    void WorkDistrict(double Step);'),
           ('Map State;','Map State;\n    double DistrictRetry=0.;'))
    change('Session.cpp',
        ('for(auto K:{"revision","port","total","cost","profit"})','''if(Has(Current,"districtShift")&&(!Has(Q,"districtShift")||!Equal(Get(Current,"districtShift"),Get(Q,"districtShift"))))
        return Failure(TEXT("市场已换班，请重新报价。"));
    for(auto K:{"revision","port","total","cost","profit"})'''),
        ('if(Has(Copy,"quay_time"))','if(Has(Copy,"district_elapsed"))Set(D,"district_elapsed",Get(Copy,"district_elapsed"));\n    if(Has(Copy,"quay_time"))'),
        ('return Commit(D,TEXT("航线：")',open_action+'return Commit(D,TEXT("航线：")'),
        ('return Commit(D,TEXT("已选择「")',open_action+'return Commit(D,TEXT("已选择「")'),
        ('if(Action==TEXT("accept")){','if(Action==TEXT("accept")){\n        '+open_action),
        ('if(!Has(State,"quay_time"))return Json(State);','if(!Has(State,"quay_time")&&!Has(State,"district_elapsed"))return Json(State);'),
        ('Snapshot->RemoveField(TEXT("quay_time"));','Snapshot->RemoveField(TEXT("quay_time"));\n    Snapshot->RemoveField(TEXT("district_elapsed"));'),
        ('void FWayfarerSession::WorkQuay(double Step){','''void FWayfarerSession::WorkDistrict(double Step){
    if(!State||ReadOnly||Step<=0.||!FMath::IsFinite(Step)||WFLane::SharedFreightEnabled()||Has(State,"lane_pending"))return;
    if(!Has(State,"district_elapsed")){
        // A fresh local game can study the market before committing to an order.
        // Never upgrade an archived voyage, paid ledger or a shared profile on display.
        if(I(State,"serial")!=1||I(State,"credits")||I(State,"state_schema")||Stage()!=TEXT("available")||
           Dock()!=TEXT("haven")||A(M(State,"economy"),"ledger").Num()!=2||B(M(State,"voyage"),"legacy")||
           !Equal(Get(State,"economy"),Get(Initial(),"economy")))return;
        auto opened=Clone(State);
        if(!WFEconomy::OpenDistrict(opened)||!Has(opened,"district_elapsed")||!Valid(opened))return;
        State=opened;
        NotifyChanged();
    }
    if(DistrictRetry>0.){DistrictRetry-=Step;return;}
    const double period=double(WFEconomy::ShiftDuration());
    const double elapsed=N(State,"district_elapsed")+Step;
    if(elapsed<period){Set(State,"district_elapsed",elapsed);return;}
    // Only active simulation time advances. Commit all crossed boundaries together.
    if(elapsed>period*61.)return;
    auto next=Clone(State);
    Set(next,"district_elapsed",FMath::Fmod(elapsed,period));
    bool ok=true;
    for(int ticks=FMath::FloorToInt(elapsed/period);ticks>0&&ok;--ticks)ok=WFEconomy::StepDistrict(M(next,"economy"));
    if(!ok||!Valid(next)||!Persist||!Persist(next)){
        DistrictRetry=4.;
        NotifyChanged(TEXT("system"),TEXT("district_deferred"),TEXT("保存未完成，地区行情暂缓刷新。"));return;
    }
    State=next;
    NotifyChanged();
}
void FWayfarerSession::WorkQuay(double Step){
    WorkDistrict(Step);'''))
    change('Gameplay.cpp',('if(!Flight.SaveFailed&&!ExitSaveFailed)Session.WorkQuay(Delta);',
         'if(Started&&!Flight.SaveFailed&&!ExitSaveFailed)Session.WorkQuay(Delta);'))
    change('ClientHUD.cpp',('Key+=TEXT("|counter:")+G.StationService;', '''if(Has(M(D,"economy"),"district"))
            Key+=TEXT("|market:")+FString::FromInt(I(M(M(D,"economy"),"district"),"shift"));
        Key+=TEXT("|counter:")+G.StationService;'''))
    from .intake import install as physical_intake
    physical_intake(change)
    from .interface import install
    install(change,read,write,patch)
    if gen>=185:
        from .exchange import install as dock_transfers
        dock_transfers(change,read,unit)
    if gen>=186:
        from .longplay import install as longplay
        longplay(change,read,unit)
        from .prospect import install as assay
        assay(change,read,unit)
    if gen>=188:
        from .outfit import install as outfit
        outfit(change,read,unit)
    if gen>=189:
        from .watch import install as watch
        watch(change,read,unit)
        from .bank_model import source as controllers
        if gen>=202:
            from .lab_route import geometry
            rack=geometry(controllers,unit)
        else:rack=controllers()
        change("KestrelHelm.cpp",('void AWayfarerCabinPresentation::InstallKestrelInteriorPacks(',
            rack+'\nvoid AWayfarerCabinPresentation::InstallKestrelInteriorPacks('),
            ('// Baked labels went away with the fascia.','ZGCartridge::mount(*this,Rack,BenchFinishes);\n            // Baked labels went away with the fascia.'))
        change("CabinPresentation.cpp",('void AWayfarerCabinPresentation::Apply(const FWayfarerGameplay& Game,',
                'namespace ZGCartridge {void Sync(AActor&,const WFData::Map&);}\nvoid AWayfarerCabinPresentation::Apply(const FWayfarerGameplay& Game,'),
            ('if(!Ready)return;\n    if(VesselInstruments){','if(!Ready)return;\n    ZGCartridge::Sync(*this,M(Game.Session.Data(),"economy"));\n    if(VesselInstruments){'))
    if gen>=192:
        from .touch import install as physical
        physical(change,read,unit)
    if gen>=193:
        from .aisle import install as aisle
        aisle(change,read,unit)
    if gen>=194:
        from .charter import install as company
        company(change,read,unit)
    if gen>=197:
        from .research import install as field
        field(change,read,unit)
    if gen>=198:
        from .folio import install as folio
        folio(change,read,unit)
    if gen>=199:
        from .readability import install as clarity
        clarity(change,read,unit)
    if gen>=200:
        from .terms import install as terms
        terms(change,read,unit)
    if gen>=191:
        change('Runtime.cpp',('namespace WFEntry\n{',unit("deck_cook.inl")+'\nnamespace WFEntry\n{'),
            ('WFEditorCompatibility::Install(); WFEntry::Install();','WFEditorCompatibility::Install(); WFDeckCook::Install(); WFEntry::Install();'),
            ('WFEntry::Shutdown(); WFEditorCompatibility::Remove();','WFEntry::Shutdown(); WFDeckCook::Remove(); WFEditorCompatibility::Remove();'))
        change('Workbench298.inl',('const int task=I(b,"assignment"),paired=I(w,"paired");',
            '''if(!Runtime->EngineerSpawnFailure.IsEmpty()&&!Runtime->Engineer){
        Line(box,TEXT("轮机员无法出勤，请接手或撤回任务。"),19);
        if(I(b,"assignment"))WatchKey298(box,5,TEXT("撤回任务"),true);
        return;
    }
    const int task=I(b,"assignment"),paired=I(w,"paired");'''))
    if gen>=201:
        from .brevity import install as trim
        trim(change,read,unit)
    if gen>=202:
        from .outcomes import install as visibility
        visibility(change,read,unit)
        from .lab_route import install as reader
        reader(change,read,unit)
    if gen>=203:
        from .heritage import install as station_index
        station_index(change,read,unit)
    if gen>=204:
        from .second_plate import install as restore_plate
        restore_plate(change,read,unit)
        from .survey_lens import install as panel_reading
        panel_reading(change,read,unit)
    if gen>=205:
        from .cooperative import install as joint
        joint(change,read,unit)
    if gen>=206:
        from .sightline import install as board206
        board206(change,read,unit)
    if gen>=207:
        from .joint_seat import install as shift207
        shift207(change,read,unit)
        from .port_language import install as language207
        language207(change,read,unit)
    if gen>=208:
        from .transfer_notice import install as wheel208
        wheel208(change,read,unit)
        from .works import install as works208
        works208(change,read,unit)
    if gen>=209:
        from .ship_desk import install as desk209
        desk209(change,read,unit)
        from .active_racks import install as rack209
        rack209(change,read,unit)
    if gen>=210:
        from .focus import install as focus210
        focus210(change,read,unit)
    if gen>=211:
        from .focus import scope
        scope(change)
        from .frost import install as frost
        if gen>=216:
            from . import nest, short_glass
            frost(change,read,unit,nest)
        elif gen>=215:
            from . import short_glass
            frost(change,read,unit,short_glass)
        elif gen>=212:
            from . import watch_glass
            frost(change,read,unit,watch_glass)
        else:
            frost(change,read,unit)

    if gen>=213:
        # Available is the session's authoritative, unsigned state. A free
        # cargo hold can equally well mean that a signed load is still en route.
        change("Interface225.h",("    bool EncounterOwnsHelm=false;",
               "    bool Unbooked=false;\n    bool EncounterOwnsHelm=false;"))
        change("Interface225.cpp",('R.Docked=!F.State.Dock.IsEmpty();',
              'R.Docked=!F.State.Dock.IsEmpty();R.Unbooked=R.Docked&&G.Session.Stage()==TEXT("available");'))
        change("Instrument225.h",(unit("frost_panel.inl"),unit("owl_watch.inl")),
               ('Key+=V.ContractDestination+', 'if(V.Unbooked)Key+=TEXT("|unbooked");\n            Key+=V.ContractDestination+'))
        # In the external camera, in flight and during handovers the glass
        # is not the authoritative visible prompt. Keep actions and warnings.
        change("Workbench298.inl",(
            'const bool AtGlass=UI.Docked&&G.Seated&&!G.External&&\n                    (!Runtime->VesselBinding||!Runtime->VesselBinding->IsC03());',
            '''const bool AtGlass=UI.Docked&&G.Seated&&!G.External&&
                    (!Runtime->VesselBinding||!Runtime->VesselBinding->IsC03()||
                     (UI.Alert.IsEmpty()&&(UI.ModeId==TEXT("docked")||UI.ModeId==TEXT("landed"))&&
                      UI.ContractDestination.IsEmpty()&&!G.Cargo.Busy()));'''))
        # Use the two fitted hooded lamps to graze the paths off the mat,
        # rather than pointing both sources at the same patch underfoot.
        change("VesselInterior.cpp",
            ('foot->SetIntensity(12.f);','foot->SetIntensity(2.6f);'),
            ('foot->SetAttenuationRadius(255.f);','foot->SetAttenuationRadius(390.f);'),
            ('foot->SetInnerConeAngle(22.f);','foot->SetInnerConeAngle(16.f);'),
            ('foot->SetOuterConeAngle(53.f);','foot->SetOuterConeAngle(63.f);'),
            ('FVector(-74.,-42.*s,-16.)','FVector(-137.,65.*s,-9.)'),
            ('foot->SetSpecularScale(.18f);','foot->SetSpecularScale(.05f);'),
            ('FVector(-144.,-s*39.,-74.)','FVector(-335.,s*32.,-100.)'),
            ('light->SetIntensity(4.5f);light->SetAttenuationRadius(312.f);',
             'light->SetIntensity(11.f);light->SetAttenuationRadius(650.f);'))
    if gen>=214:
        from .warehouse import install as warehouse
        warehouse(change)
    if gen>=215:
        short_glass.install(change,unit)
    if gen>=216:
        nest.install(change,unit)
        from . import decisions
        decisions.install(change,read,unit)
    if gen>=217:
        from . import decision_prices
        decision_prices.install(change,read,unit)
    if gen>=218:
        from . import priorities
        priorities.install(change,read,unit)
    if gen>=219:
        from . import lot_compare
        lot_compare.install(change,read,unit)
    if gen>=220:
        from . import vessel_receipts
        vessel_receipts.install(change,read,unit)
    if gen>=221:
        from . import readout
        readout.install(change,read,unit)
    if gen>=222:
        from . import two_ports
        two_ports.install(change,read,unit)
    if gen>=223:
        from . import handover_ui
        handover_ui.install(change,read,unit)
    if gen>=224:
        from . import short_forms
        short_forms.install(change,read,unit)
    if gen>=225:
        from . import one_choice
        one_choice.install(change,read,unit)
    if gen>=226:
        from . import mixed
        mixed.install(change,read,unit)
    if gen>=227:
        from . import shared_booking
        shared_booking.install(change,read,unit)
    if gen>=228:
        from . import pier_receipt
        pier_receipt.install(change,read,unit)
    if gen>=229:
        from . import manifest_readout
        manifest_readout.install(change,read,unit)
    if gen>=230:
        from . import pier_silhouette
        pier_silhouette.install(change,read,unit)
    if gen>=231:
        from . import apron_joint
        apron_joint.install(change,read,unit)
    if gen>=232:
        from . import apron_skin
        apron_skin.install(change,read,unit)
    if gen>=233:
        from . import cargo_glance
        cargo_glance.install(change,read,unit)
    if gen>=234:
        from . import fixed_rows
        fixed_rows.install(change,read,unit)
    if gen>=235:
        from . import handling_view
        handling_view.install(change,read,unit)
    if gen>=237:
        from . import crew_return
        crew_return.install(change,read,unit)
    if gen>=238:
        from . import two_ledgers
        two_ledgers.install(change,read,unit)
    if gen>=239:
        from . import own_space
        own_space.install(change,read,unit)
    if gen>=240:
        from . import buyer_room
        buyer_room.install(change,read,unit)
    if gen>=241:
        from . import resale
        resale.install(change,read,unit)
    if gen>=242:
        from . import offer_choice,watch_flight
        offer_choice.install(change,read,unit)
        watch_flight.install(change,read,unit)
    if gen>=243:
        from . import duty_terms
        duty_terms.install(change,read,unit)
        from . import supply_desk
        supply_desk.install(change,read,unit)
    if gen>=244:
        from . import packing
        packing.install(change,read,unit)
    if gen>=245:
        from . import glass
        glass.install(change,read,unit)
    if gen>=246:
        from . import prism
        prism.install(change,read,unit)
    if gen>=247:
        from . import dockyard
        dockyard.install(change,read,unit)
    if gen>=248:
        from . import shuttle
        shuttle.install(change,read,unit)
    if gen>=249:
        from . import portside
        portside.install(change,read,unit)
    if gen>=250:
        from . import meridian
        meridian.install(change,read,unit)
    if gen>=251:
        from . import landfall
        landfall.install(change,read,unit)
    if gen>=252:
        from . import deckscan
        deckscan.install(change,read,unit)
    if gen>=253:
        from . import section
        section.install(change,read,unit)
    if gen>=254:
        from . import aperture
        aperture.install(change,read,unit)
    if gen>=255:
        from . import liftoff
        liftoff.install(change,read,unit)
    if gen>=256:
        from . import counter
        counter.install(change,read,unit)
    if gen>=257:
        from . import sunward
        sunward.install(change,read,unit)
    if gen>=258:
        from . import orbital
        orbital.install(change,read,unit)
    if gen>=259:
        from . import sungraze
        sungraze.install(change,read,unit)
    if gen>=260:
        from . import lantern
        lantern.install(change,read,unit)
    if gen>=261:
        from . import projector
        projector.install(change,read,unit)
    if gen>=262:
        from . import handling
        handling.install(change,read,unit)
    if gen>=263:
        from . import rejoin
        rejoin.install(change,read,unit)
    if gen>=264:
        from . import manifest_hold
        manifest_hold.install(change,read,unit)
    if gen>=265:
        from . import relay_last_hold
        relay_last_hold.install(change,read,unit)
    if gen>=266:
        from . import manifest_receipt
        manifest_receipt.install(change,read,unit)
    if gen>=267:
        from . import settled_watch
        settled_watch.install(change,read,unit)
    if gen>=268:
        from . import branch_line
        branch_line.install(change,read,unit)
    if gen>=269:
        from . import dues,deck_duty
        dues.install(change,read,unit)
        deck_duty.install(change,read,unit)
    if gen>=270:
        from . import threshold
        threshold.install(change,read,unit)
    if gen>=271:
        from . import factory_scene
        factory_scene.install(change,read,unit)
        from . import arrival_gate
        arrival_gate.install(change,read,unit)
        from . import exchange_floor
        exchange_floor.install(change,read,unit)
        from . import district_desk
        district_desk.install(change,read,unit)
    if gen>=272:
        from . import passage
        passage.install(change,read,unit)
    if gen>=273:
        from . import traffic
        traffic.install(change,read,unit)
    if gen>=274:
        from . import touchdown
        touchdown.install(change,read,unit)
    if gen>=275:
        from . import depot_clarity,shifts
        depot_clarity.install(change,read,unit)
        shifts.install(change,read,unit)
    if gen>=277:
        from . import shipment_readout
        shipment_readout.install(change,read,unit)
        from . import line_clarity
        line_clarity.install(change,read,unit)
    if gen>=278:
        from . import flight_feel
        flight_feel.install(change,read,unit)
    if gen>=279:
        from . import crown
        crown.install(change,read,unit)
        from . import yard_link
        yard_link.install(change,read,unit)
    if gen>=280:
        from . import airspace,channel
        airspace.install(change,read,unit)
        channel.install(change,read,unit)
    if gen>=281:
        from . import homecoming
        homecoming.install(change,read,unit)
    if gen>=282:
        from . import port_return
        port_return.install(change,read,unit)
    if gen>=283:
        from . import filing, berth_readout
        filing.install(change,read,unit)
        berth_readout.install(change,read,unit)
    if gen>=284:
        from . import give_way
        give_way.install(change,read,unit)
        from . import docks_clear
        docks_clear.install(change,read,unit)
    if gen>=285:
        from . import service_head, mill_feed
        service_head.install(change,read,unit)
        mill_feed.install(change,read,unit)
    if gen>=286:
        from . import mill_finish
        mill_finish.install(change,read,unit)
    if gen>=287:
        from . import traffic_clarity
        traffic_clarity.install(change,read,unit)
    if gen>=288:
        from . import traffic_range
        traffic_range.install(change,read,unit)
    if gen>=289:
        from . import stock_ticket
        stock_ticket.install(change,read,unit)
    if gen>=290:
        from . import project_quote
        project_quote.install(change,read,unit)
        from . import flight_signal
        flight_signal.install(change,read,unit)
        from . import gallery
        gallery.install(change,read,unit)
        from . import peer_traffic
        peer_traffic.install(change,read,unit)
    if gen>=291:
        from . import salute
        salute.install(change,read,unit)
    if gen>=292:
        from . import lamp_life
        lamp_life.install(change,read,unit)
    if gen>=293:
        from . import stern_guide,aft_marker
        stern_guide.install(change,read,unit)
        aft_marker.install(change,read,unit)
        from . import lobby
        lobby.install(change,read,unit)
    if gen>=294:
        from . import arrival_readback,depot_stock
        arrival_readback.install(change,read,unit)
        depot_stock.install(change,read,unit,vertex_paint=gen>=296)
    if gen>=295:
        from . import stern_repeat,courtesy
        stern_repeat.install(change,read,unit)
        courtesy.install(change,read,unit,visible_range=gen>=296,painted=gen>=297)
    if gen>=297:
        from . import pier_client
        pier_client.install(change,read,unit,gen)
    if gen>=299:
        from . import incoming,service_walk
        incoming.install(change,read,unit)
        service_walk.install(change,read,unit)
    if gen>=300:
        from . import pier_link
        pier_link.install(change,read,unit)
    if gen>=301:
        edge='static bool Ready(FKit& Kit){'
        change('GameRuntime.cpp',
               (edge,unit('traffic_falloff.inl')+edge),
               ('    const int32 Level=FBand::Skin(Kit.Level,Metres);',
                '''    const int32 Wanted301=FBand::Skin(Kit.Level,Metres);
    const bool Fine301=FBand::Detail(Kit.FineOn,Metres);
    const bool Leaving301=Kit.Level>=0&&Wanted301>=Kit.Level&&
        (Wanted301>Kit.Level||(Kit.FineOn&&!Fine301));
    const bool Hold301=Leaving301&&!Retire301.Take();
    const int32 Level=Hold301?Kit.Level:Wanted301;'''),
               ('    const bool Near=FBand::Detail(Kit.FineOn,Metres);',
                '    const bool Near=Fine301||(Hold301&&Kit.FineOn);'))

    if gen>=302:
        from . import look302
        look302.install(change,read,unit)
    if gen>=303:
        # The stock Slate black track multiplies the supplied colour. Use a
        # neutral brush so the dark cabin still shows a full, legible range.
        from . import look302
        look302.presentation(change)
    if gen>=304:
        from . import bench304
        bench304.install(change,read,unit)
    if gen>=305:
        from . import dock305
        dock305.install(change)
    if gen>=306:
        from . import addresses306
        addresses306.install(change,read,unit)
    if gen>=307:
        # Only use the FBX reader's built-in corner stream for pressings
        # absent from the cooked CPU set. Use the normal section cutter.
        from .case_clip307 import stream
        src=unit('case_section307.inl').replace('__PRESS_ORIGINALS__',stream())
        header='static bool Carve(UStaticMeshComponent* src,const FBoxCut& cut,const FTransform& pose,'
        change('ClientHUD.cpp',
               ('#include "StaticMeshResources.h"\nnamespace WFLiftOff {',
                '#include "StaticMeshResources.h"\n#include "Misc/Base64.h"\n#include "Misc/Compression.h"\nnamespace WFLiftOff {'),
               (header,src+'\n'+header),
               ('    if(!shape||!shape->bAllowCPUAccess||!shape->GetRenderData()||',
                '    if(shape&&!shape->bAllowCPUAccess)return Pressing307(src,cut,pose,target);\n'
                '    if(!shape||!shape->GetRenderData()||'),
               ('!v.PositionVertexBuffer.GetAllowCPUAccess())return false;\n    const auto indices=lod.IndexBuffer.GetArrayView();',
                '!v.PositionVertexBuffer.GetAllowCPUAccess())return Pressing307(src,cut,pose,target);\n    const auto indices=lod.IndexBuffer.GetArrayView();'))
    if gen>=308:
        rack=read('WayfarerCargo.cpp')
        begin=rack.index('        auto Entry=V->AsObject();auto Kind=S(Entry,"kind");',rack.index('TArray<FString> TradeCells('))
        end=rack.index('        for(int32 J=Count;J<Slots.Num();J++)',begin)
        effect=rack[begin:end]
        if effect.count('IndexOfByKey')!=1 or effect.count('assay_work')!=1 or len(effect)>800:
            raise ValueError('trade receipt format changed')
        change('Cargo.cpp',(effect,'        '+unit('stock_flow308.inl')))
    if gen>=309:
        # Keep the old case/pallet serialization, contract packing and other rigs.
        change('Cargo.cpp',
            ('    for(int32 J=0;J<Packed.Num();){auto Item=Packed[J];',
             unit('skid309.inl')+'    for(int32 J=0;J<Packed.Num();){auto Item=Packed[J];'),
            ('Row=SingleLayer?J/2:J/4;FWayfarerCase Case;',
             'Row=SingleLayer?J/2:J/4;\n'
             '        if(Skid.Num()){const int32 Place=Skid[J];Col=Place%2;Level=Place/4;Row=(Place/2)%2;}\n'
             '        FWayfarerCase Case;'),
            ('for(auto Cell:Full.Contents)if(Cell->Values.Num())',unit('manifest309.inl')+'        for(auto Cell:Full.Contents)if(Cell->Values.Num())'))
    if gen>=310:
        # A full hold opens on the physical inventory, without a sell request.
        change('Workbench298.inl',
            ('const bool trial=!busy&&!good.IsEmpty()&&requested>0&&',
             'const bool trial=!busy&&!good.IsEmpty()&&requested>0&&(!selling||TradePanel.Quote)&&'))
        # Keep the first case outboard; the second can reach the same row
        # from the aisle without crossing the existing case.
        change('Cargo.cpp',
            ('Col=Place%2;Level=Place/4;Row=(Place/2)%2;',
             'Col=(Place%2)^((Index==1||Index==4)?1:0);Level=Place/4;Row=(Place/2)%2;'),
            ('if(!Outbound&&FVector3f::Distance(NextAt,Homes[Job.Slot])<1.3f&&BayVisible[Job.Slot])',
             'if(CustomRig&&!Outbound&&FVector3f::Distance(NextAt,Homes[Job.Slot])<1.3f&&BayVisible[Job.Slot])'),
            ('ReturnClock=0;BayVisible[Job.Slot]=false;CarrierVisible=true;',
             'ReturnClock=0;if(!CustomRig&&Job.After.Units>0)SetBay(Job.Slot,Job.After);'
             'else BayVisible[Job.Slot]=false;CarrierVisible=true;'))
        # Cache identity includes physical seat as well as each good.
        change('CargoPresentation.cpp',
            ('C.ContentName+FString::FromInt(C.Units);return R;',
             'C.ContentName+FString::FromInt(C.Units)+TEXT("@")+C.Position.ToString();return R;'),
            ('auto Root=Node(RootComponent);float High=.18f;',
             'auto Root=Node(RootComponent);auto Slide310=Root;\n'
             '    if(Ship&&!Model.UsesCustomRig()){Slide310=Node(Root);Slide310->ComponentTags.Add(TEXT("PalletSlide310"));}\n'
             '    float High=.18f;'),
            ('AddMesh(D,Root,FTransform(Vector(A(D,"origin"))));',
             'AddMesh(D,Slide310,FTransform(Vector(A(D,"origin"))));'),
            ('Box->SetupAttachment(Root);Box->SetBoxExtent(FVector(55,60,',
             'Box->SetupAttachment(Slide310);Box->SetBoxExtent(FVector(55,60,'),
            ('AddMesh(D,Root,FTransform(FQuat::Identity,(Min+Max)*.5-Scale*',
             'AddMesh(D,FCString::Strcmp(Id,TEXT("cpart_00002"))==0?Slide310:Root,FTransform(FQuat::Identity,(Min+Max)*.5-Scale*'),
            ('AddMesh(Rim,Root,Seat(Rim,FVector(Side>0?',
             'AddMesh(Rim,Slide310,Seat(Rim,FVector(Side>0?'),
            ('AddMesh(Rim,Root,Seat(Rim,FVector(-RailX,',
             'AddMesh(Rim,Slide310,Seat(Rim,FVector(-RailX,'),
            ('Active(Carrier,Model.CarrierVisible);}else if(!(Standard',
             'Active(Carrier,Model.CarrierVisible);\n        '+unit('slide310.inl')+'    }else if(!(Standard'))
    # Human-study builds. Keep their signed fixtures reproducible without adding them to a delivery.
    if 311<=gen<=313:
        from . import berth101
        if gen>=312:
            from . import berth_gate312
            berth101.install(change,read,berth_gate312.tune(unit,patch),paired=True)
        else:
            berth101.install(change,read,unit)
    if gen==313:
        from . import core_marks313
        core_marks313.install(change,unit)
    if gen>=314:
        from . import fit314
        fit314.install(change,read,unit)
    if gen>=315:
        from . import pact315
        pact315.install(change,read,unit)
    if gen>=316:
        from . import prep316
        prep316.install(change,read,unit)
    if gen>=317:
        glass=unit('dock_glass317.inl' if gen==317 else 'dock_glass318.inl')
        draw='    DrawMonitor317(Feed,Cut);' if gen==317 else '    DrawMonitor318(Feed);'
        includes='#include "Slate/SceneViewport.h"\n#include "RHICommandList.h"\n#include <atomic>'
        if gen>=318:includes+='\n#include "GameFramework/PlayerController.h"'
        change('ClientHUD.cpp',('#include "Engine/GameViewportClient.h"','#include "Engine/GameViewportClient.h"\n'+includes),
            ('TWeakObjectPtr<USceneCaptureComponent2D> BayEye;',glass+'TWeakObjectPtr<USceneCaptureComponent2D> BayEye;'),
            ('        Feed->bAlwaysPersistRenderingState=true;\n',''),
            ('    Feed->bCameraCutThisFrame=Cut;\n    Feed->CaptureSceneDeferred();',draw))
    if gen==319:
        from . import pair319
        pair319.install(change,unit)
    if gen>=320:
        from . import pair320
        pair320.install(change,unit)
    if gen>=321:
        # The initial offscreen view prepares the quay conveyor. The first
        # operator page looks the opposite way, inside the hull. Draw that
        # second angle just once while the title still covers the world.
        warm="""const bool Cabin321=!Pane&&!CabinTried321&&BayPixels&&Now-LastBayImage>.5&&
    TitleSurface.IsValid()&&WFEntry::IsCovering()&&Runtime.IsValid()&&Runtime->Game&&
    !Runtime->Game->Flight.State.Dock.IsEmpty()&&!Runtime->Game->Cargo.Busy()&&FApp::CanEverRender();
"""
        change('ClientHUD.cpp',
            ('double LastBayImage=-1.;','bool CabinTried321=false;\ndouble LastBayImage=-1.;'),
            ('if((!Pane&&!Prime) || !Runtime.IsValid()',warm+'if((!Pane&&!Prime&&!Cabin321) || !Runtime.IsValid()'),
            ('(Runtime->Game->Paused&&!Prime))return;','(Runtime->Game->Paused&&!Prime&&!Cabin321))return;'),
            ('ImageReady=Pane.IsValid();','if(Cabin321)CabinTried321=true;\n    ImageReady=Pane.IsValid();'))
    if gen>=322:
        from . import zones102
        zones102.install(change,read,unit)
    if gen>=323:
        from . import fit323
        fit323.install(change,read,unit)
    if gen>=324:
        from . import fit324
        fit324.install(change,read,unit)
    if gen>=325:
        from . import safes325
        safes325.install(change,read,unit)
    if gen>=330:
        from . import keys329
        keys329.install(change,read,unit)
    if gen>=333:
        from . import slots333
        slots333.install(change,read,unit)
    if gen>=334:
        from . import deal334
        deal334.install(change,read,unit)
    if gen>=342:
        from . import yield342
        yield342.install(change,read,unit)
    if gen>=343:
        from . import release343
        release343.install(change,read,unit)
    if gen>=344:
        from . import claim344
        claim344.install(change,read,unit)
    if gen>=345:
        from . import reap345
        reap345.install(change,read,unit)
    if gen>=346:
        from . import onramp346
        onramp346.install(change,read,unit)
    if gen>=347:
        from . import comparable347
        comparable347.install(change,read,unit)
    if gen>=348:
        from . import cut_plan348
        cut_plan348.install(change,read,unit)
    if gen>=349:
        from . import mill349
        mill349.install(change,read,unit)
    if gen>=350:
        from . import foundry350
        foundry350.install(change,read,unit)
    if gen>=354:
        from . import shipfit351
        shipfit351.install(change,read,unit)
    if gen>=355:
        from . import chill355
        chill355.install(change,read,unit)
    if gen>=356:
        from . import crew356
        crew356.install(change,read,unit)
    if gen>=357:
        from . import reader357
        reader357.install(change,read,unit)
    if gen>=358:
        from . import bearing358
        bearing358.install(change,read,unit)
    if gen>=359:
        from . import aisle359
        aisle359.install(change,read,unit)
    if gen>=360:
        from . import pay360
        pay360.install(change,read,unit)
    if gen>=361:
        from . import return361
        return361.install(change,read,unit)
    if gen>=362:
        from . import limits362
        limits362.install(change,read,unit)
    if gen>=363:
        from . import history363
        history363.install(change,read,unit)
    if gen>=364:
        from . import lease364
        lease364.install(change,read,unit)
    if gen>=365:
        from . import exit365
        exit365.install(change,read,unit)
    if gen>=366:
        from . import capacity366
        capacity366.install(change,read,unit)
    if gen>=367:
        from . import return367
        return367.install(change,read,unit)
    if gen>=368:
        from . import capital368
        capital368.install(change,read,unit)
    if gen>=369:
        from . import handover104
        handover104.install(change,read,unit)
    if gen>=370:
        from . import helm_notice370
        helm_notice370.install(change,read,unit)
    if gen>=371:
        from . import sample_plan371
        sample_plan371.install(change,read,unit)
    if gen>=372:
        from . import slides372
        slides372.install(change,read,unit)
    if gen>=373:
        from . import busy373
        busy373.install(change,read,unit)
    if gen>=374:
        from . import pier374
        pier374.install(change,read,unit)
    if gen>=376:
        from . import wants105
        wants105.install(change,read,unit)
    if gen>=377:
        change("GameplayStellar.cpp",('const bool Steady=!Boundary && !Preview.Blocked',
            '// The district clock mutates the saved map on every simulation tick.\n        // A staged basis would be obsolete before confirmation. Commit those\n        // legs from current state, without starving the five-second guard.\n        const bool Steady=!Has(D,"district_elapsed") && !Boundary && !Preview.Blocked'))
    if gen>=383:
        from . import berth107
        berth107.install(change,read,unit)
    if gen>=384:
        # One receipt, two visual weights. Leave the ledger and quotes alone.
        # In the work page the remaining obstruction belongs at the launch key.
        change('Workbench298.inl',
            ('else AccountTotal(Right,TEXT("运费已入账"),I(LastReceipt,"net"),true);',
             'else Row298(Right,TEXT("运费已入账"),FString::Printf(TEXT("%+d CR"),I(LastReceipt,"net")),WFBenchColor::Good,true);'),
            ('''        Words->SetColorAndOpacity(TAttribute<FSlateColor>::CreateLambda([this](){
            return FSlateColor(Refused107()?FLinearColor(1,.55,.125):FLinearColor(.75,.839,.859));''',
             '''        const bool AtWork=Bench==EBench::Work&&!OverScene;
        Words->SetColorAndOpacity(TAttribute<FSlateColor>::CreateLambda([this,AtWork](){
            return FSlateColor(Refused107()?FLinearColor(1,.55,.125):AtWork?WFBenchColor::Amber:FLinearColor(.75,.839,.859));'''))
    if gen>=385:
        # Readability under backlight, with the shared traffic kit and seated glass only.
        change('KestrelHelm.cpp',('        Lamp->SpecularScale=0.f;\n        Lamp->RegisterComponent();',
            '        Lamp->SpecularScale=0.f;\n        '+unit('light385.inl')+'        Lamp->RegisterComponent();'))
        change('GameRuntime.cpp',
            ('TWeakObjectPtr<UPointLightComponent> Spill295[2];',
             'TWeakObjectPtr<UPointLightComponent> Spill295[2],Bow385;'),
            ('static void Dark(FGlow& G){',unit('fore385.inl')+'static void Dark(FGlow& G){\n    BowReturn385(G,nullptr,0.f);'),
            ('    const float Signal293=Fresh&&LampsOn?Pulse293(Peer):0.f;',
             '''    const float Signal293=Fresh&&LampsOn?Pulse293(Peer):0.f;
    const float Near385=FMath::Clamp(float((260.-Metres)/65.),0.f,1.f);
    BowReturn385(Kit.Glow,&Body,Fresh&&LampsOn?Near385:0.f);'''))
        change('Workbench298.inl',
            ('    auto PortActions374=SNew(SVerticalBox);',
             '    '+unit('glance385.inl')+'    auto PortActions374=SNew(SVerticalBox);'),
            ('[BenchButton(TEXT("travel"),UI.TravelCaption+TEXT("   C"),[this](){Depart298();})];',
             '[SNew(SBorder).BorderImage(&KeyShade385).Padding(0)[BenchButton(TEXT("travel"),UI.TravelCaption+TEXT("   C"),[this](){Depart298();})]];'))
    if gen>=386:
        change('KestrelHelm.cpp',
            ('        '+unit('light385.inl')+'        Lamp->RegisterComponent();',
             '        Lamp->RegisterComponent();'),
            ('        auto* Lamp=NewObject<URectLightComponent>(this);\n        AddInstanceComponent(Lamp);',
             '        '+unit('light386.inl')+'        auto* Lamp=NewObject<URectLightComponent>(this);\n        AddInstanceComponent(Lamp);'))
    if gen>=387:
        change('Workbench298.inl',
            ('        auto Rate385=Dynamic([this]()->FString{\n            const double V=UI.Speed;',
             '        '+unit('visor387.inl').rstrip()),
            ('''        auto Cue385=Dynamic([this,Glance385]()->FString{
            const bool Valid385=UI.DynamicVisible&&UI.Guide.Valid&&UI.Guide.Distance>=.5
                &&FMath::IsFinite(UI.Guide.RightDegrees)&&FMath::IsFinite(UI.Guide.UpDegrees);
            const double Angle385=FRotator::NormalizeAxis((Valid385?UI.Guide.RightDegrees:0.)-Glance385().Yaw);
            const TCHAR* Name385=!Valid385?TEXT("船首"):UI.HasBerthPlot?TEXT("泊位"):TEXT("引导点");''',
             '''        auto Cue385=Dynamic([Read387,Glance385]()->FString{
            const auto& Frame387=Read387();
            const double Angle385=FRotator::NormalizeAxis(Frame387.Right-Glance385().Yaw);
            const TCHAR* Name385=!Frame387.Valid?TEXT("船首"):Frame387.Berth?TEXT("泊位"):TEXT("引导点");'''))
    if gen>=388:
        response=unit('passage388.inl')
        anchor='using namespace WFData;'
        change('WorldReference.cpp',
            (anchor,response+anchor),
            ('const FLinearColor Field(QualityScale*Wave.Coupling,Wave.Distance,Wave.Rate,1.f);',
             '''const auto Optics388=WFPassage388::Read(S.Transit,true);
        const FLinearColor Field(QualityScale*Optics388.Pressure,Optics388.Travel,Optics388.Slip,1.f);'''))
        change('FlightVisuals.cpp',
            (anchor,response+anchor),
            ('const auto& Passage=S0.Transit.Passage;','const auto Passage=WFPassage388::Read(S0.Transit,true);'),
            ('2.f*Gain*Passage.Coupling:0.f;', '2.f*Gain*Passage.Pressure:0.f;'),
            ('FMath::Clamp(Passage.Distance,0.f,1.f)*128.f','FMath::Clamp(Passage.Travel,0.f,1.f)*128.f'),
            ('387.f*Passage.Rate','387.f*Passage.Slip'))
        change('GameRuntime.cpp',
            ('namespace WFInteriorSound {',response+'namespace WFInteriorSound {'),
            ('float Brake=0, Load=0, Dawn=0, QPos=0,','''float Stress388=0, Slip388=0, Return388=0, Ear388=0;
    float Brake=0, Load=0, Dawn=0, QPos=0,'''),
            ('Voice Phase[24]; Filter F[14];','Voice Phase[28]; Filter F[14];'),
            ('slip(Cur.QPos,To.QPos,.00031f);','''slip(Cur.QPos,To.QPos,.00031f);
            slip(Cur.Stress388,To.Stress388,.00083f);slip(Cur.Slip388,To.Slip388,.00060f);
            slip(Cur.Return388,To.Return388,.00036f);slip(Cur.Ear388,To.Ear388,.00058f);'''),
            ('const float Engine=(.015f*Fan+',unit('shaft388.inl')+'            const float Engine=(.015f*Fan+'),
            ('const float OutL=Body+','const float OutL=Body+Drive388*(1.f-Cur.Ear388)+'),
            ('const float OutR=Body+','const float OutR=Body+Drive388*(1.f+Cur.Ear388)+'),
            ('X.QPos=Motion.Passage.Distance;','''X.QPos=Motion.Passage.Distance;
            const auto Propulsion388=WFPassage388::Read(Motion,false);
            X.Stress388=Propulsion388.Pressure;
            X.Slip388=Propulsion388.Slip;
            X.Return388=Propulsion388.ReturnLoad;
            X.Ear388=-.29f*float(FRotationMatrix(Look).GetUnitAxis(EAxis::Y).X);'''))
    if gen>=389:
        # A v1 assignment keeps its locked duration. A new receipt records when
        # a pre-watch paid leg must be brought forward for the current hire.
        hand='namespace Duty {\nenum Action { Call=1,Tally,SendWire,SendCargo,Recall,Attend,CloseBook,ShowMarket,ShowMine,Hide,Study };'
        change('Economy.cpp',
            (hand,unit('service389.inl')+hand),
            ('''static int duration(const Map& E,int role){
    const int skill=I(book(E),role==1?"comms":"stow");
    const int familiarity=I(book(E),"paired");
    return 5-FMath::Min(2,skill)-int(familiarity>=3);
}
''',''),
            ('static bool post(const Map& E,const Map& c,int op,int old,int credits,Map& rec){',
             'static bool post(const Map& E,const Map& c,int op,int old,int credits,Map& rec,int Carried389){'),
            ('Set(b,"need",duration(E,job));','''if(Carried389>=0){
                if(Carried389<=I(w,"paired"))return false;
                Set(w,"paired",Carried389);
            }
            Set(b,"need",DutySeconds389(E,job,I(w,"paired")));'''),
            ('''    Add(E,"ledger",rec);return true;
}
static bool replay(const Map& E,const Map& entry,int cash){
    Map r;int id=I(entry,"id");
    return id>0&&post(E,M(E,"engineer_replay"),I(entry,"op"),id-1,cash,r)&&Equal(V(r).Data,V(entry).Data);
}''',
             '''    if(Carried389>=0){
        if(!handoff)return false;
        Set(rec,"rules",2);Set(rec,"shared_legs",Carried389);Set(rec,"seconds",I(b,"need"));
    }
    Add(E,"ledger",rec);return true;
}
static bool replay(const Map& E,const Map& entry,int cash,int Paid389){
    Map r;int id=I(entry,"id");
    const int Carried389=I(entry,"rules")==2?Paid389:-1;
    return id>0&&post(E,M(E,"engineer_replay"),I(entry,"op"),id-1,cash,r,Carried389)&&Equal(V(r).Data,V(entry).Data);
}'''),
            ('if(!Duty::post(E,M(D,"engineer"),op,revision,I(D,"credits"),receipt))return false;',
             '''int Carried389=-1;
    if(op==Duty::SendWire||op==Duty::SendCargo){
        const int Paid389=PaidLegs389(E,I(M(D,"engineer"),"employment"));
        if(Paid389>I(M(E,"watch"),"paired"))Carried389=Paid389;
    }
    if(!Duty::post(E,M(D,"engineer"),op,revision,I(D,"credits"),receipt,Carried389))return false;'''),
            ('    for(int row=First;row<Rows.Num();++row)','''    // The memo may resume half way through this employment. Only count its verified prefix.
    int Paid389=First?PaidBefore389(Rows,First,I(M(Replay,"engineer_replay"),"employment")):0;
    for(int row=First;row<Rows.Num();++row)'''),
            ('!Duty::replay(Replay,Entry,int(Balance))','!Duty::replay(Replay,Entry,int(Balance),Paid389)'),
            ('''if(Kind==TEXT("crew_paid"))Duty::paid(Replay,departure,S(Entry,"port"));
            if(Kind==TEXT("crew_hire"))NewHire(Replay);''',
             '''if(Kind==TEXT("crew_paid")){
                const auto Port389=S(Entry,"port");
                Duty::paid(Replay,departure,Port389);
                if(!departure.IsEmpty()&&!Port389.IsEmpty()&&departure!=Port389)Paid389=FMath::Min(Paid389+1,9999);
            }
            if(Kind==TEXT("crew_hire")){Paid389=0;NewHire(Replay);}'''))
        declare='namespace WFEconomy {WFData::Map DistrictWord('
        change('ClientHUD.cpp',(declare,'''namespace WFEconomy {
    int PaidLegs389(const WFData::Map&,int);
    int DutySeconds389(const WFData::Map&,int,int);
}
'''+declare))
        start389='    }else{\n        auto seconds=[&](const char* k){return 5-FMath::Min(2,I(w,k))-int(paired>=3);};'
        board389='FString WatchBoard298(const Map& e,int selection) const{'
        roster389='void DutyRoster298(TSharedRef<SVerticalBox> box){'
        previous389=read('WayfarerWorkbench298.inl')
        assert previous389.count(start389)==previous389.count(board389)==1
        change('Workbench298.inl',
            (roster389,unit('roster389.inl')+roster389),
            ('const int task=I(b,"assignment"),paired=I(w,"paired");',
             'const int task=I(b,"assignment"),paired=WFEconomy::PaidLegs389(e,I(M(d,"engineer"),"employment"));'),
            (previous389[previous389.index(start389):previous389.index(board389)],unit('offer389.inl').replace('}else{','    }else{',1)))
    if gen>=390:
        # Current ship state can have outlived the previous employee.
        change('Workbench298.inl',
            ('struct FDone389 {int Task,Seconds,Shift;};',
             '''struct FDone389 {int Task,Seconds,Shift;bool Here;};
    const FString Hull390=WFFleet::Active(Econ389);'''),
            ('FDone389{Job389,Worked389,I(Row389,"shift")}','FDone389{Job389,Worked389,I(Row389,"shift"),Where389==Hull390}'),
            ('return S(Log389,Field389)==TEXT("pilot")?TEXT("本人"):TEXT("轮机员");',
             '''if(S(Log389,Field389)==TEXT("pilot"))return TEXT("本人");
            const bool ThisHire390=Finished389.ContainsByPredicate([Job389](const FDone389& Item390){
                return Item390.Here&&Item390.Task==Job389;
            });
            return ThisHire390?TEXT("现任"):TEXT("前任");'''),
            ('TEXT("到岗 %d 秒"),Done389.Seconds','TEXT("实做 %d 秒"),Done389.Seconds'))
    if gen>=391:
        old391=read('WayfarerWorkbench298.inl')
        offer391=old391[old391.index('// No default sale. A route only sets navigation.'):old391.index('const int bid=FS::price(b,false);')]
        change('Workbench298.inl',
            ('void FieldDesk298(TSharedRef<SVerticalBox> mid,TSharedRef<SVerticalBox> right){',
             unit('quote391.inl')+'void FieldDesk298(TSharedRef<SVerticalBox> mid,TSharedRef<SVerticalBox> right){'),
            ('if(b.Result)Kicker(mid,TEXT("回收线满仓顺延"));',
             '''if(b.Result){
                Row298(mid,TEXT("石脊回收线 · 投资"),CR298(FS::Cost));
                Kicker(mid,TEXT("增收 1 U × 4 班 · 停工或满仓顺延"));
            }'''),
            ('if(Folio==TEXT("offer")){\n            if(b.Result){','if(Folio==TEXT("offer")&&(!n||b.Result)){\n            if(b.Result){'),
            (offer391,unit('terms391.inl')+'        '),
            ('const int bid=FS::price(b,false);','const int bid=Public391.Cash;'),
            ('''        }else if(n&&bid)LeadAmount(mid,TEXT("北辰公开收样"),GroupCR(bid),TEXT("CR"),WFBenchColor::Good,45);
        else if(n)Kicker(mid,TEXT("缺另一岩体"),WFBenchColor::Amber);
        FoldKey(mid,TEXT("offer"),TEXT("计价明细"));''',
             '''            FoldKey(mid,TEXT("offer"),TEXT("计价明细"));
        }else if(!n){
            FoldKey(mid,TEXT("offer"),TEXT("计价明细"));
        }else if(!b.Ready){
            if(bid){
                LeadAmount(mid,TEXT("北辰地质组  ·  只交样"),GroupCR(bid),TEXT("CR"),WFBenchColor::Good,37);
                Kicker(mid,TEXT("无报告 · 不增回收资格"));
            }else Kicker(mid,Refusal391(Public391.Reason),WFBenchColor::Amber);
            Row298(mid,TEXT("留在船上"),n==1?TEXT("可补对照样"):lab?TEXT("可读片"):TEXT("读片需分析仪"));
        }'''),
            ('if(b.Support){\n            Kicker(right,FString::Printf(TEXT("余 %d 班"),b.Support));',
             'if(b.Support){\n            Kicker(right,FString::Printf(TEXT("余 %d 班 · 停工或满仓顺延"),b.Support));'),
            ('Row298(right,TEXT("矿港产量"),TEXT("+1 U × 4 班"));',
             'Row298(right,TEXT("增收"),TEXT("1 U × 4 班"));\n            Kicker(right,TEXT("停工或满仓顺延"));'))
    if gen>=392:
        # Bind a public pair in issue order, only during the existing verified replay.
        link392='bool Statement363(const WFData::Map& project,ZGHistory363::Archive& archive);\n}'
        common392=(('namespace ZGHistory363 {',unit('reclaim392.h')+'namespace ZGHistory363 {'),
            ('struct Archive {','struct Archive {\n    ZGReclaim392::Run Recovery392;\n    TArray<ZGReclaim392::Paper> Papers392;'),
            (link392,link392+'\n'+unit('reclaim392_msg.inl')))
        check392='if(I(D,"state_schema")<33||!Fieldwork::replay(Replay,Entry,int(Balance)))return false;'
        pre392='if(!ZGRegion::advance(x,requested,a))return false;'
        brief392='    return title;\n}\nFString DistrictNews('
        change('Economy.cpp',*common392,
            (check392,check392+'\n            '+unit('reclaim392_bind.inl').strip()),
            (pre392,'''const bool box392=trail363&&Has(E,"strata")&&I(M(E,"strata"),"support")>0;
    const int cause392=box392?ZGReclaim392::inlet(x):0;
    '''+pre392),
            ('Fieldwork::shift(E,x,a);',unit('reclaim392_log.inl').strip()),
            (brief392,'''    if(Has(E,"strata")){
        const auto notes392=Logbook(E);
        if(notes392.Made||notes392.Support){
            ZGHistory363::Archive view392;
            if(Statement363(D,view392)){
                const FString paper392=ZGReclaim392::notice(view392,notes392);
                if(!paper392.IsEmpty())title+=TEXT("\\n")+paper392;
            }
        }
    }
'''+brief392))
        change('ClientHUD.cpp',*common392)
        wb392=read('WayfarerWorkbench298.inl')
        previous392=wb392[wb392.index('if(b.Support||b.Made)LeadAmount('):wb392.index('if(b.Public&&!b.Index){',wb392.index('if(b.Support||b.Made)LeadAmount('))]
        watch392='if(!radio)WatchKey298(mid,1,task==1?TEXT("接手收报"):TEXT("收报"),true);'
        station392='const auto now366=Cap366::beforeStep(x362,b).Line[station366];'
        change('Workbench298.inl',(previous392,unit('reclaim392_ui.inl')+'        '),
            (watch392,'''if(Has(e,"strata")){
        const auto notes392=WFEconomy::Logbook(e);
        if((notes392.Support||notes392.Made)&&WFEconomy::Statement363(d,StatementBook363)){
            const auto note392=ZGReclaim392::notice(StatementBook363,notes392);
            if(!note392.IsEmpty())Kicker(mid,note392);
        }
    }
    '''+watch392),
            (station392,'''if(station366==2){
                const auto note392=ZGReclaim392::notice(history366,WFEconomy::Logbook(e));
                if(!note392.IsEmpty())Kicker(Mid,note392);
            }
            '''+station392))
    if gen>=393:
        # T0082: a port reply is authoritative before the local ledger is writable.
        # Only a confirmed reply can be held. A first failed journal write did not send anything.
        change('Session.cpp',('''    if(!Valid(Candidate)||!Persist||!Persist(Candidate)){
        if(ReportRepair)RepairEvents.Failed(Actor,Action,Command,Command.IsEmpty()?TEXT("action_commit"):TEXT("crew_command"));
        if(Shipping&&Operation==TEXT("deliver")&&WFLane::ConfirmedOrder){
            WFLane::PendingPayment();
            return Failure(TEXT("回单待保存 · 自动重试"));
        }''','''    const bool Valid393=Valid(Candidate);
    if(!Valid393||!Persist||!Persist(Candidate)){
        if(Shipping&&WFLane::ConfirmedOrder){
            if(!Valid393)return Failure(TEXT("港务回单待核对"));
            WFLane::PendingPayment();
            return Failure(TEXT("回单待保存 · 自动重试"));
        }
        if(ReportRepair)RepairEvents.Failed(Actor,Action,Command,Command.IsEmpty()?TEXT("action_commit"):TEXT("crew_command"));'''))
        change('GameRuntime.cpp',
            ('static void ApplyOrder(const Map Reply){','''bool HeldReceipt393(const Map& D){
    const Map P=M(D,"lane_pending");
    return Link&&Link->Payment&&P&&S(P,"order")==S(Link->Payment,"order")&&
        S(P,"operation")==S(Link->Payment,"operation")&&S(P,"route")==S(Link->Payment,"route");
}
static void ApplyOrder(const Map Reply){'''),
            ('''if(Operation==TEXT("deliver")&&S(Pending,"order")==S(Link->Payment,"order")&&
           S(Pending,"route")==S(Link->Payment,"route")){''',
             '''if(HeldReceipt393(R.Game->Session.Data())){'''))
        change('ClientHUD.cpp',
            ('namespace WFLane{\nint32 ExitTicket287();','namespace WFLane{\nbool HeldReceipt393(const WFData::Map&);\nint32 ExitTicket287();'),
            ('if(Has(D,"lane_pending"))Key+=TEXT("|pending:")+S(M(D,"lane_pending"),"operation");',
             'if(Has(D,"lane_pending"))Key+=TEXT("|pending:")+S(M(D,"lane_pending"),"operation")+(WFLane::HeldReceipt393(D)?TEXT(":disk"):TEXT(":port"));'),
            ('(G.Message==TEXT("正在等候港务回单。")&&Has(G.Session.Data(),"lane_pending"))',
             '''(G.Message==TEXT("正在等候港务回单。")&&Has(G.Session.Data(),"lane_pending"))||
                 (G.Message==TEXT("回单待保存 · 自动重试")&&WFLane::HeldReceipt393(G.Session.Data()))'''))
        change('Workbench298.inl',
            ('if(Has(D,"lane_pending"))return TEXT("待港务回单");',
             'if(Has(D,"lane_pending"))return WFLane::HeldReceipt393(D)?TEXT("回单待保存 · 自动重试"):TEXT("待港务回单");'),
            ('==Action)return TEXT("待港务回执");','==Action)return WFLane::HeldReceipt393(Runtime->Game->Session.Data())?TEXT("回单待保存"):TEXT("待港务回执");'))
        change('Gameplay.cpp',
            ('Flight.Notice=TEXT("确认进港航路");return;','Flight.Notice=TEXT("等待石脊分配进港航路");FlightNotice();return;'),
            ('Flight.Notice=WFLane::HomeHold283();return;','Flight.Notice=WFLane::HomeHold283();FlightNotice();return;'))
    if gen>=394:
        # T0075: compare the destination hold forecast with the posted allocation.
        marker394='void Open60(const FString& site){'
        change('Workbench298.inl',
            (marker394,unit("statements394.inl")+marker394),
            ('LeadAmount(side,TEXT("预计分得 · ")+made,FString::FromInt(n/need),TEXT("U"),ink,43);',
             'Offer394(side,M(relief,"haulEstimate"),n/need,made);'),
            ('''        const int fits=FMath::Max(0,I(stock,"pilot_hold_free")+n);
        if(assign)Ruling(side,11);
        LeadAmount(side,TEXT("预计分得 · ")+made,FString::FromInt(yield),TEXT("U"),ink,43);
        if(yield>fits)Row298(side,TEXT("其中放不下，港口收购"),TEXT("约 ")+Units60(yield-fits),amber);''',
             '''        Map plan394;
        for(const auto& v394:A(relief,"stockEstimates"))if(I(v394->AsObject(),"units")==n)plan394=v394->AsObject();
        if(assign)Ruling(side,11);
        Offer394(side,plan394,yield,made);'''),
            ('if(I(lot,"sold"))Row298(side,TEXT("港口收购 ")+Units60(I(lot,"sold")),TEXT("+")+CR298(I(lot,"paid")),mint);',
             '''if(I(lot,"sold"))Row298(side,TEXT("满仓代售 ")+Units60(I(lot,"sold")),TEXT("+")+CR298(I(lot,"paid")),mint);'''),
            ('''            },true,QuaySheet==5,false,false,EBenchControl::Tab)];''',
             '''            },true,QuaySheet==5,false,false,EBenchControl::Tab)];
        if(B(M(Board,"depot"),"online")){
            Tabs->AddSlot().FillWidth(1.f).Padding(0,0,8,0)[
                BenchButton(TEXT("joint:papers"),TEXT("分货单"),[this](){
                    DepotOrder290.Reset();WatchReturn.Reset();Paper394=0;QuaySheet=6;Rebuild();
                },true,QuaySheet==6,false,false,EBenchControl::Tab)];
        }else if(QuaySheet==6)QuaySheet=5;'''),
            ('if((QuaySheet==4&&!matched)||(QuaySheet==5&&!world))QuaySheet=0;',
             'if((QuaySheet==4&&!matched)||(QuaySheet>=5&&!world))QuaySheet=0;'),
            ('if(QuaySheet!=5||!Has(M(Board,"relief"),"release"))Give284=0;',
             '''if(QuaySheet!=5||!Has(M(Board,"relief"),"release"))Give284=0;
    if(QuaySheet==6){Papers394(sheet,side,Board);return;}'''))
    if gen>=395:
        # Missing map fields return a valid empty object. Check the original
        # fields so a fresh statement never invents a zero-valued legacy sale.
        change('Workbench298.inl',
            ('if(legacy){\n        Kicker(sheet,TEXT("旧账', 'if(Has(bill,"legacy")){\n        Kicker(sheet,TEXT("旧账'),
            ('if(plan){\n        Ruling(side,12);', 'if(Has(bill,"estimate")){\n        Ruling(side,12);'),
            ('FillWidth(1.f).Padding(0,0,8,0)[\n            BenchButton(TEXT("joint:depot")',
             'FillWidth(.76f).Padding(0,0,4,0)[\n            BenchButton(TEXT("joint:depot")'),
            ('FillWidth(1.f).Padding(0,0,8,0)[\n                BenchButton(TEXT("joint:papers")',
             'FillWidth(.97f).Padding(0,0,4,0)[\n                BenchButton(TEXT("joint:papers")'),
            ('FillWidth(1).Padding(0,0,9,0)[BenchButton(i==4?TEXT("joint:supply")',
             'FillWidth(i==3?.76f:i==2?.97f:1.2f).Padding(0,0,4,0)[BenchButton(i==4?TEXT("joint:supply")'))
    if gen>=396:
        anchor396="// The pilot's latest load, from promise to what came of it."
        change('Workbench298.inl',
            (anchor396,unit("standby396.inl")+anchor396),
            ('Deadline60(side,TEXT("留位剩余"),I(lot,"left"));','Deadline60(side,Held396(M(WFLane::QuayBoard(),"relief")),I(lot,"left"));'),
            ('Deadline60(Detail,TEXT("留位剩余"),I(mine287,"left"));','Deadline60(Detail,Held396(relief287),I(mine287,"left"));'),
            ('if(Has(shift,"job")&&S(shift,"job")==G.Session.ContractId()){',
             '''if(!Freight396(Detail,relief287)&&Has(shift,"job")&&S(shift,"job")==G.Session.ContractId()){'''),
            ('if(!Has(last,"port"))return;',
             'if(Freight396(side,relief)||!Has(last,"port"))return;'),
            ('Deadline60(panel,TEXT("最早一班剩余"),I(call,"fades"));',
             '''Deadline60(panel,Has(relief,"lossTurns")?
            FString::Printf(TEXT("缺料保留 %d 班  ·  最早到期"),I(relief,"lossTurns")):FString(TEXT("最早一班剩余")),I(call,"fades"));'''),
            ('Row298(side,TEXT("这趟货"),item+TEXT(" ")+Units60(I(haul,"load")));',
             '''Row298(side,TEXT("这趟货"),item+TEXT(" ")+Units60(I(haul,"load")));
        if(Has(relief,"holdTurns"))Row298(side,TEXT("本班后留位"),FString::Printf(TEXT("%d 班"),I(relief,"holdTurns")));'''),
            ('[this,req](){WFLane::QuaySubmit(req);Rebuild();},edit,true);\n    }\n    if(give){',
             '''[this,req](){
            const auto live=WFLane::QuayBoard(),open=M(M(live,"relief"),"haul");
            if(live&&!WFLane::QuayBusy()&&S(live,"port")==S(req,"port")&&S(open,"job")==S(req,"job")&&
               I(open,"units")==I(req,"units")&&I(open,"batch")==I(req,"batch")&&
               Runtime->Game->Session.ContractId()==S(req,"job"))WFLane::QuaySubmit(req);
            Rebuild();
        },edit,true);
    }
    if(give){'''),
            ('if(Has(mine,"phase")&&here60)Lot60(side,mine,',
             '''const bool ordinary396=Freight396(side,relief,site);
    if(!ordinary396&&Has(mine,"phase")&&here60)Lot60(side,mine,'''),
            ('}else if(here60&&phase==TEXT("released")&&dock==source&&pilot.Session.Stage()==TEXT("loading")){',
             '}else if((ordinary396||(here60&&phase==TEXT("released")))&&dock==source&&pilot.Session.Stage()==TEXT("loading")){'),
            ('else if(dock==source)carry(TEXT("shift:order"),good,true);',
             '''else if(dock==source){
                if(gap<load)Kicker(side,TEXT("最多补 ")+Units60(gap)+TEXT("，其余照常交货"),amber);
                carry(TEXT("shift:order"),good,true);
            }'''))
    if gen>=397:
        change('GameRuntime.cpp',
            ('    Map Clearance;\n    int32 SentSerial', '''    Map Clearance;
    // Never call the join or an old clearance a successful recovery.
    FString LostFlight397,LostPad397;
    double PositionAck397=-1.;
    int32 SentSerial'''),
            ('    if(place==1)return TEXT("石脊候位 · 下一艘");','''    if(Link&&Link->Sector&&FreshQuay()&&S(Link->Clearance,"phase")==TEXT("approach")){
        const auto Prior=S(Link->Clearance,"lostPad");
        if(Prior==TEXT("01")||Prior==TEXT("02")){
            const TCHAR* Why=B(Link->Clearance,"taken")?TEXT("占用"):TEXT("已过期");
            if(place>1)return FString::Printf(TEXT("石脊候位 · %s %s · 前方 %d 艘"),*Prior,Why,place-1);
            return FString::Printf(TEXT("石脊候位 · %s %s%s"),*Prior,Why,place==1?TEXT(" · 下一艘"):TEXT(""));
        }
    }
    if(place==1)return TEXT("石脊候位 · 下一艘");'''),
            ('            Link->Exit.Grant.Empty();Link->Exit.ValidTo=-10.;\n            if(Link->Stopped','''            const auto Pad397=S(Link->Clearance,"berth");
            if(!Link->Stopped&&Link->SawSession&&(Pad397==TEXT("01")||Pad397==TEXT("02"))){
                Link->LostFlight397=S(Link->Clearance,"voyage");
                Link->LostPad397=Pad397;
                Link->PositionAck397=-1.;
            }
            Link->Exit.Grant.Empty();Link->Exit.ValidTo=-10.;
            if(Link->Stopped'''),
            ('    const auto Old=Link->Clearance;\n    Link->Clearance=M(Data,"clearance");','''    if(!Link->Session.IsEmpty()&&(I(Data,"seq")!=Link->Sequence||!Type(Data,"peers",EJson::Array)))return;
    const auto Old=Link->Clearance;
    Link->Clearance=M(Data,"clearance");'''),
            ('    if(I(Data,"seq")!=Link->Sequence||!Type(Data,"peers",EJson::Array))return;\n    ReadLamp291(Data);','''    ReadLamp291(Data);'''),
            ('        const auto Pull=M(Data,"apronView");','''        if(!Link->LostFlight397.IsEmpty()&&Link->PositionAck397<0.)
            Link->PositionAck397=Link->LastReply;
        const auto Pull=M(Data,"apronView");'''),
            ('    auto& G=*R.Game;const double Now=FPlatformTime::Seconds();\n    const auto Scene=WFFlightSpace::Read(G);',
             '''    auto& G=*R.Game;const double Now=FPlatformTime::Seconds();
    if(Link->PositionAck397>=0.&&Now-Link->PositionAck397>=.26&&FreshQuay()){
        const auto Phase=S(Link->Clearance,"phase"),Pad=S(Link->Clearance,"berth");
        if(Now-Link->PositionAck397<=3.&&Link->LostFlight397==S(Link->Clearance,"voyage")&&
           (Pad==TEXT("01")||Pad==TEXT("02"))&&!G.Flight.SaveFailed&&!G.Session.ReadOnly&&
           (Phase==TEXT("docked")||Phase==TEXT("assigned"))){
            G.Message=FString::Printf(TEXT("已重连 · 石脊 %s %s"),*Pad,Link->LostPad397!=Pad?
                TEXT("重新分配"):Phase==TEXT("docked")?TEXT("原位停靠"):
                B(Link->Clearance,"locked")||B(Link->Clearance,"descent")?TEXT("落坪受保护"):TEXT("原位进近"));
        }
        Link->LostFlight397.Empty();Link->LostPad397.Empty();Link->PositionAck397=-1.;
    }
    const auto Scene=WFFlightSpace::Read(G);'''))
    if gen>=398:
        change("Flight.cpp",
            ('FString(Departing?TEXT("等待石脊重连"):TEXT("重连石脊 · 悬停中"))',
             'FString(Departing?TEXT("等待石脊重连"):Speed>0.f?TEXT("重连石脊 · 减速中"):TEXT("重连石脊 · 悬停中"))'),
            ('Notice=SurfacePhase==TEXT("radio_hold")?TEXT("重连石脊 · 悬停中"):TEXT("确认降落 · 悬停中");',
             '''Notice=SurfacePhase==TEXT("radio_hold")?
                (Speed>0.f?TEXT("重连石脊 · 减速中"):TEXT("重连石脊 · 悬停中")):
                (Speed>0.f?TEXT("确认降落 · 减速中"):TEXT("确认降落 · 悬停中"));'''),
            ('||Notice==TEXT("重连石脊 · 悬停中")||Notice==TEXT("确认降落 · 悬停中"))',
             '''||Notice==TEXT("重连石脊 · 悬停中")||Notice==TEXT("确认降落 · 悬停中")||
           Notice==TEXT("重连石脊 · 减速中")||Notice==TEXT("确认降落 · 减速中"))'''))
        change("Interface225.cpp",('||R.ModeId==TEXT("slot_hold"))?FString(TEXT("悬停")):',
              '||R.ModeId==TEXT("slot_hold"))?FString(F.Speed>0.f?TEXT("减速"):TEXT("悬停")):'))
    if gen>=399:
        from . import layout109
        layout109.install(change,read,unit)
    if gen>=400:
        # Small status readouts must survive the shipped CJK font subset.
        change('Workbench298.inl',
               ('if(UI.Fault)return TEXT("⚠");','if(UI.Fault)return TEXT("故障");'),
               ('if(C.Waiting)return TEXT("Ⅱ");','if(C.Waiting)return TEXT("受阻");'),
               ('if(C.FinalReturn())return TEXT("↩");','if(C.FinalReturn())return TEXT("回位");'),
               ('return C.Busy()?TEXT("◔"):FString();','return C.Busy()?TEXT("装卸中"):FString();'))
    if gen>=401:
        # The LCD is embedded into CabinPresentation at selection time. Leave
        # its old reference header and other instruments untouched.
        screen='class SWayfarerInstrument225 : public SLeafWidget {'
        utils='#include "EngineUtils.h"'
        start='        if(Flightdeck && Index==2 && !S.Cold && Stern.GetResourceObject()){'
        end='        if(Flightdeck && (Index==1 || Index==3 || Index==2 && !S.Cold'
        src401=read('WayfarerCabinPresentation.cpp')
        before401=src401[src401.index(start):src401.index(end)]
        change("CabinPresentation.cpp",
            (screen,unit('gauge401.inl').replace('/* profile */',unit('support401.inl'))+screen),
            ('    FSlateBrush Stern;',unit('lcd401.inl')+'    FSlateBrush Stern;'),
            (before401,'        '+unit('paint401.inl')),
            (utils,utils+'\n'+unit('reader401.inl')),
            ('S.BerthDelta.Z<0 && S.Guide.Distance<165. &&\n        FMath::Abs(S.Guide.RightDegrees)>107. && FMath::Abs(S.Guide.UpDegrees)<57.;',
             '''S.BerthDelta.Z<=0 && S.Guide.Distance<165. &&
        ((FMath::Abs(S.Guide.RightDegrees)>107. && FMath::Abs(S.Guide.UpDegrees)<57.) ||
         (FMath::Abs(S.BerthDelta.Z)<14. && FMath::Abs(FRotator::NormalizeAxis(S.Heading))<50.));'''),
            ('''    // A held simulation retains its last valid image. No capture in the
    // menu, during a save failure or if a different deck has taken over.
    if(!S.DynamicVisible || Game.Paused || Delta<=0)return;''',
            '''    if(!S.DynamicVisible || Game.Paused || Delta<=0){SternPhase=0;SternAge=0;return;}'''),
            ('    if(SternPhase==1 && GFrameCounter>FirstSternFrame){','    '+unit('signal401.inl').rstrip()),
            ('        SternView->CaptureSceneDeferred();','        FirstSternFrame=GFrameCounter;\n        SternView->CaptureSceneDeferred();'),
            ('    SampleStern(Game,Projection,Delta);','''    SampleStern(Game,Projection,Delta);
    const auto Measurement401=SternPhase!=0?WFBacking401::Read(GetWorld(),Game.Flight.Destination):WFBacking401::Gauge{};'''),
            ('''        const auto Value=HelmModuleCount>0?SWayfarerInstrument225::KestrelReadout(Projection,J):WFUI225::Semantic(Projection,J);Surface.Visible=true;
        if(Value!=Surface.Text){Surface.Text=Value;TextWrites++;}''',
            '''        auto Value=HelmModuleCount>0?SWayfarerInstrument225::KestrelReadout(Projection,J):WFUI225::Semantic(Projection,J);Surface.Visible=true;'''),
            ('            const bool Video=J==2 && Surface.Instrument->Aft(',
            '''            if(J==2){
                auto& LCD401=*Surface.Instrument;
                LCD401.Berth401=Measurement401;
                LCD401.Motion401.Sample(Measurement401,Delta);
                LCD401.Camera401=SternPhase;
                if(SternPhase!=0)Value=LCD401.Detail401();
            }
            const bool Video=J==2 && Surface.Instrument->Aft('''),
            ('''            if(Surface.Instrument->Update(Projection,Value)||Video)W->RequestRedraw();
        }''',
            '''            if(Surface.Instrument->Update(Projection,Value)||Video)W->RequestRedraw();
        }
        if(Value!=Surface.Text){Surface.Text=Value;TextWrites++;}'''))
    if gen>=402:
        change("CabinPresentation.cpp",
            ('};\n}\nclass SWayfarerInstrument225 : public SLeafWidget {',
             '};\n'+unit('clock402.inl')+'}\nclass SWayfarerInstrument225 : public SLeafWidget {'),
            ('WFBacking401::Motion Motion401;','WFBacking401::Navigation402 Motion401;'),
            ('LCD401.Motion401.Sample(Measurement401,Delta);',
             '''const auto& Trace402=Game.ApproachHistory.Samples;
                LCD401.Motion401.At(Measurement401,Trace402.IsEmpty()?-1.:Trace402.Last().Time,Delta);'''))
    if gen>=403:
        from . import walk110
        walk110.install(change,read,unit)
    if gen>=404:
        # Close() unbinds the lane before PrepareExit serialises the character.
        # Keep the validated origin on join and on approved return diversions.
        change('GameRuntime.cpp',
            ('Link->Home297=NewBay;', 'Link->Home297=NewBay;Last110=NewBay;'),
            ('Link->Home297=Pier-1;', 'Link->Home297=Pier-1;Last110=Pier-1;'))
        before404='        if(Kind==0){'
        change('OuterPorts.cpp',
            (before404,unit('apron404.inl')+before404),
            ('    int Contacts=0;bool Ok=Root&&','''    const bool Remote404=Id==TEXT("belt_mine")||Id==TEXT("silent_relay");
    int Extra404=0,Art404=0;
    int Contacts=0;bool Ok=Root&&'''),
            ('    for(auto P:Parts)if(auto C=Cast<UBoxComponent>(P)){++Contacts;','''    for(auto P:Parts)if(P->ComponentHasTag(TEXT("Apron404"))){
        if(auto* Step404=Cast<UBoxComponent>(P)){
            ++Extra404;Ok&=Step404->GetCollisionResponseToChannel(ECC_Pawn)==ECR_Block;
        }else if(auto* Piece404=Cast<UStaticMeshComponent>(P)){
            ++Art404;Ok&=Piece404->GetStaticMesh()!=nullptr;
        }else Ok=false;
    }
    Ok&=Extra404==(Remote404?5:0)&&Art404==(Remote404?3:0);
    for(auto P:Parts)if(auto C=Cast<UBoxComponent>(P)){if(C->ComponentHasTag(TEXT("Apron404")))continue;++Contacts;'''),
            ('{"contacts",Contacts},{"prototype",true}','{"contacts",Contacts},{"apronContacts",Extra404},{"prototype",true}'))
        change('SurfacePort.cpp',('    const auto Entry=SurfaceRoots.Find(Id);auto SurfaceRoot=Entry?Entry->Get():nullptr;\n    if(!SurfaceRoot)return false;Point=', '''    const auto Entry=SurfaceRoots.Find(Id);auto SurfaceRoot=Entry?Entry->Get():nullptr;
    if(Id==TEXT("belt_mine")||Id==TEXT("silent_relay")){
        if(DockedPort!=Id||(ContextsEnabled&&ActiveContext!=Id))return false;
        SurfaceRoot=Resolve(TEXT("world/")+Id);
        if(!SurfaceRoot)return false;
        const auto& Pose404=SurfaceRoot->GetComponentTransform();
        Point=Pose404.TransformPosition(FVector(483,1200,-9));
        Normal=Pose404.TransformVectorNoScale(FVector(-1,0,0));
        return true;
    }
    if(!SurfaceRoot)return false;Point='''))
        pred404='WFCatalog::IsSurface(Game->Flight.State.Dock)'
        service404='('+pred404+'||Game->Flight.State.Dock==TEXT("belt_mine")||Game->Flight.State.Dock==TEXT("silent_relay"))'
        consider404='if('+pred404+')Consider(TEXT("surface_service"));'
        change('Interaction.cpp',
            (pred404+'&&Stations->SurfaceServicePoint',service404+'&&Stations->SurfaceServicePoint'),
            ('        '+consider404,'        if('+service404+')Consider(TEXT("surface_service"));'),
            ('\n    '+consider404,'\n    if('+service404+')Consider(TEXT("surface_service"));'))
    if gen>=405:
        # Stand at the actual freight kiosk. Use the same dock page and
        # continuous reach check as an indoor counter. No cabin camera or seat.
        change('GameRuntime.cpp',
            ('Id==TEXT("station_supply")){Game->StationService=Id;', 'Id==TEXT("station_supply")||Id==TEXT("surface_service")){Game->StationService=Id;'),
            ('else if(Id==TEXT("surface_service")){Player->SetExternal(true);Game->External=true;}', ''))
        change('StationInterior.cpp',
            ('    const bool Industrial=DockedPort==TEXT("industrial_exchange");', '''    if(Id==TEXT("surface_service")){
        if(DockedPort.IsEmpty()||(ContextsEnabled&&ActiveContext!=DockedPort))return false;
        return SurfaceServicePoint(DockedPort,Point,Normal);
    }
    const bool Industrial=DockedPort==TEXT("industrial_exchange");'''))
        change('ClientHUD.cpp',
            ('            return TEXT("返回舷梯");', '''            const auto Kiosk405=Runtime->InteractionTarget();
            if(Kiosk405==TEXT("surface_service")||Kiosk405==TEXT("station_trade")||Kiosk405==TEXT("station_supply"))return {};
            return TEXT("返回舷梯");'''))
    if gen>=406:
        from . import transfer406
        transfer406.install(change,read,unit)
    if gen>=407:
        from . import rescue407
        rescue407.install(change,read,unit)
    if gen>=408:
        old='static Map DistrictProjection(const Map& E,const FString& port){'
        change("Economy.cpp",
            (old,unit("receiving408.inl")+old),
            ('    Set(book,"estimate",true);','    if(Has(book,"rescue"))Set(book,"wire",ReceivingWire408(p,book));\n    Set(book,"estimate",true);'),
            ('auto b=M(E,"district"), wire=M(b,"wire");','auto b=M(E,"district"), wire=ReceivingWire408(E,b);'),
            ('    auto wire=M(book,"wire");\n    auto note=', '    auto wire=ReceivingWire408(E,book);\n    auto note='),
            ('    const auto wire=M(book,"wire");\n    const int i=District::index(port,good);',
             '    const auto wire=ReceivingWire408(E,book);\n    const int i=District::index(port,good);'))
    if gen>=409:
        from . import ridge409
        ridge409.install(change,read,unit)
    if gen>=410:
        from . import traffic_pace410
        traffic_pace410.install(change,read,unit)
    if gen>=411:
        from . import brake112
        brake112.install(change,read,unit)
        change('Workbench298.inl',('TEXT("提高手飞加速")','TEXT("增强加速与制动")'))
    if gen>=412:
        # On approach the heavy ship's braking cue falls BEFORE LocalBerth takes
        # over. At a steady speed the advice can change with no speed change.
        change("CabinPresentation.cpp",
            ('            if(LocalBerth(V))Key+=FString::Printf(',
             '            if(Flightdeck && V.Approach.Valid)Key+=TEXT("|cue:")+V.Approach.AdviceId;\n            if(LocalBerth(V))Key+=FString::Printf('),
            ('    if(Near){\n        // Closing range and braking',
             '''    // The moving flight director has 530 px free to the right of
    // the mode. Keep both the range and the action until the berth plot
    // replaces it. The normal Text path resolves the player's brake key.
    if(Flightdeck && Index==0 && !Local && !Running && !S.Auto && S.DynamicVisible &&
       S.Approach.Valid && S.Alert.IsEmpty() && !S.EncounterOwnsHelm && !S.Quantum &&
       S.ModeId!=TEXT("rejoin") && !Hold268 && S.Approach.ForwardSpeed>1.){
        const bool Act412=S.Approach.BrakeAdvised()&&S.ModeId!=TEXT("braking");
        const auto Tint412=Act412?Warn:Main;
        if(Act412){
            Line(486,13,486,41,Warn,4);
            Text(504,27,TEXT("X  减速"),34,Warn,188);
        }
        Text(991,27,TEXT("制动  ")+WFUI225::Metres(S.Approach.BrakeMetres),34,Tint412,278,true);
        return;
    }
    if(Near){
        // Closing range and braking'''))
    if gen>=413:
        # Numeric local edition is independent of a later installer version.
        import hashlib
        old413=read('WayfarerBugReports.cpp')
        if hashlib.sha256(old413.encode()).hexdigest()!='6c2531cb9dd25280dec19a637cee9d617f65f3018442978e653f61d429f1a062':
            raise ValueError("review base changed for local reports")
        change('BugReports.cpp',(old413,unit('report413.inl').replace('@BUILD@',str(gen))))
        execute='void AWayfarerGameRuntime::Execute(const FString& Command)\n{\n    if(!Game)return;'
        change('GameRuntime.cpp',
               (execute,'namespace WFField413 { void Record(AWayfarerGameRuntime*,const FString&); }\n'+execute+
                '\n    if(!Game->ReportOpen)WFField413::Record(this,Command);'),
               ('CloseBugReport();Game->Message=TEXT("对比图及视角已请求保存：")+ReportDirectory;',
                'ReportSaved=true;CloseBugReport();Game->Message=TEXT("已请求保存对比图  ")+ReportId;'))
        oldUI413,=[z for z in read('WayfarerClientHUD.cpp').splitlines()
                    if z.strip().startswith('if(G.ReportOpen&&!Runtime->ReportCapturePending){if(LastReportId')]
        key413='        if(EditKeys329(Event))return FReply::Handled();'
        hdr413='#include "WayfarerGameRuntime.h"'
        change('ClientHUD.cpp',
               (hdr413,hdr413+'\n#include "HAL/PlatformProcess.h"\n#include "HAL/FileManager.h"\nnamespace WFField413 { FString Badge(); void Select(const FString&,FIntRect,bool); }'),
               ('    FString ReportDraft,LastReportId;',unit('report_panel413.inl')),
               (key413,'''        if(Runtime.IsValid()&&Runtime->Game&&Runtime->Game->ReportOpen){
            if(Event.GetKey()==EKeys::Escape){if(!Event.IsRepeat())Command(TEXT("report_close"));return FReply::Handled();}
            return SCompoundWidget::OnPreviewKeyDown(Geometry,Event);
        }
'''+key413),
               (oldUI413,'''        if(G.ReportOpen&&!Runtime->ReportCapturePending){Feedback413();return;}
        if(!G.ReportOpen&&!LastReportId.IsEmpty())DropFrame413();'''))
    if gen>=414:
        # NearbyStation is an interaction target, not necessarily the port.
        change('BugReports.cpp',
               ("static FString Sector(const FString& Id){\n    const FString K=Port(Id);\n    return K.IsEmpty()||K==TEXT(\"other\")?FString(TEXT(\"航行中\")):WFView::Station(K);\n}",unit('report_place414.inl').strip()),
               ('WFField413::Sector(Game->NearbyStation())','(Game->Started?WFField413::Sector(Nav413.Dock):FString(TEXT("开始界面")))'))
        view414='class SWayfarerClient : public SCompoundWidget'
        change('ClientHUD.cpp',
               ('namespace WFField413 { FString Badge();','namespace WFField413 { FString Details(AWayfarerGameRuntime*); FString Badge();'),
               (view414,unit('report_cut414.inl')+view414),
               (unit('report_panel413.inl'),unit('report_panel414.inl')))
        hot414='    if(!Action329.IsValid())return;'
        include414='#include "WayfarerGameRuntime.h"'
        change('Character.cpp',
               (include414,include414+'\nnamespace WFField413{void Record(AWayfarerGameRuntime*,const FString&);}'),
               (hot414,hot414+'''
    if(Runtime&&Runtime->Game&&!Runtime->Game->ReportOpen){
        const TCHAR* Kind414=Action329==EKeys::E?TEXT("interact"):Action329==EKeys::F?TEXT("flashlight"):
            Action329==EKeys::M?TEXT("guide"):Action329==EKeys::J?TEXT("log"):nullptr;
        if(Kind414)WFField413::Record(Runtime,Kind414);
    }'''))
    if gen>=415:
        # A failed JSON replace after a successful image crop must not pin
        # the last selection or let a second save re-crop the cropped file.
        old415=unit('report413.inl')
        pic415=old415[old415.index('static FString LastSaved;'):old415.index('\n}\nusing namespace WFData;')+1]
        begin415=old415.index('    if(!WFField413::SavePicture(')
        write415=old415[begin415:old415.index('    return ReportSaved;',begin415)]
        close415='void AWayfarerGameRuntime::CloseBugReport(){'
        change('BugReports.cpp',
               ('    for(auto& Op:Ops)Labels.Add(Action(Op));','''    for(int32 J415=0;J415<Ops.Num();){
        int32 End415=J415+1;
        while(End415<Ops.Num()&&Ops[End415]==Ops[J415])++End415;
        FString Caption415=Action(Ops[J415]);
        if(End415>J415+1)Caption415+=FString::Printf(TEXT(" ×%d"),End415-J415);
        Labels.Add(Caption415);
        J415=End415;
    }'''),
               (pic415,unit('report_retry415.inl')),
               (write415,'''    auto Pending415=MakeShared<FJsonObject>();
    Pending415->Values=ReportData->Values;
    if(!WFField413::SavePicture(ReportDirectory,ReportId,Pending415)){
        ReportError=TEXT("图片未保存，请检查磁盘或改用纯文字");return false;
    }
    Set(Pending415,"description",Description.TrimStartAndEnd());
    ReportSaved=Write(ReportDirectory,Pending415);
    if(ReportSaved){
        ReportData=Pending415;WFField413::ReleaseCapture(ReportId);ReportError.Empty();
    }else ReportError=TEXT("报告保存失败，请重试。");
'''),
               (close415,close415+'\n    WFField413::ReleaseCapture(ReportId);'))
    if gen>=417:
        from . import yard113
        yard113.install(change,read,unit)
    if gen>=418:
        from . import pair418
        pair418.install(change,read,unit)
    if gen>=419:
        pair418.verdict419(change)
    if gen>=420:
        from . import seat420
        seat420.install(change,read,unit)
    if gen>=421:
        seat420.refine421(change)
    if gen>=422:
        seat420.fresh_input422(change)
    if gen>=423:
        seat420.view423(change)
    if gen>=424:
        from . import clock114
        clock114.install(change,read,unit)
    if gen>=425:
        clock114.finish425(change)
    if gen>=426:
        from . import sight426
        sight426.install(change,read,unit)
    if gen>=427:
        sight426.align427(change)
    if gen>=428:
        sight426.align428(change,unit)
    if gen>=429:
        from . import spot115
        spot115.install(change,read,unit)
    if gen>=430:
        from . import sound117
        sound117.install(change,read,unit)
    if gen>=431:
        from . import fittings431
        fittings431.install(change,read,unit)
    if gen>=432:
        from . import quotes116
        quotes116.install(change,read,unit)
    if gen>=433:
        # Recompute the component transform when switching frames. A flag-only
        # change leaves the old world eye as an offset on the walking capsule.
        change('KestrelHelm.cpp',
            ('Pilot->Camera->SetUsingAbsoluteLocation(true);',
             'Pilot->Camera->SetAbsolute(true, Pilot->Camera->IsUsingAbsoluteRotation(), Pilot->Camera->IsUsingAbsoluteScale());'),
            ('Guest->Camera->SetUsingAbsoluteLocation(false);',
             'Guest->Camera->SetAbsolute(false, Guest->Camera->IsUsingAbsoluteRotation(), Guest->Camera->IsUsingAbsoluteScale());'))
    if gen>=434:
        from . import supply434
        supply434.install(change,read,unit)
    if gen>=435:
        from . import baton118
        baton118.install(change,read,unit)
    if gen>=436:
        # A pair of landed rails can require two different workers.
        change('Workbench298.inl',
            ('const int32 n=FMath::Max(2,Make118/2*2),pace=', 'const int32 n=bench==1?1:FMath::Max(2,Make118/2*2),pace='),
            ('WatchLabel(FString::Printf(TEXT("制件   %d / %d U"),n,bench),23,ink)', 'WatchLabel(bench==1?FString(TEXT("合制   1 U")):FString::Printf(TEXT("制件   %d / %d U"),n,bench),23,ink)'))
    if gen>=437:
        # Align the public meter with the amount the mill can actually take.
        change('Workbench298.inl',
            ("    Stage118(sheet,work,\"mill\",TEXT(\"制件\"),running,hauled,TEXT(\"等矿料\"));","    // A raw half is visible in the hopper. It must not light a claimable cell.\n    const int32 paired118=hauled-hauled%2;\n    const bool waitPair118=paired118<hauled&&paired118==milled+running;\n    Stage118(sheet,work,\"mill\",TEXT(\"制件\"),running,paired118,waitPair118?TEXT(\"还差 1 U\"):TEXT(\"等矿料\"));"),
            ("if(bench<FMath::Min(12,stock))Row298(side,TEXT(\"个人份额\")","if(bench<FMath::Min(12,paired118-milled-running))Row298(side,TEXT(\"个人份额\")"),
            ("}else if(!load)Topic(side,running>0?TEXT(\"工位已认领完\"):TEXT(\"等矿料到港\"),29);","}else if(!load)Topic(side,waitPair118?TEXT(\"再到 1 U 可开工\"):running>0?TEXT(\"工位已认领完\"):TEXT(\"等矿料到港\"),29);"))
    if gen>=438:
        from . import relay438
        relay438.install(change,read,unit)
    if gen>=439:
        from . import watch439
        watch439.install(change,read,unit)
    if gen>=441:
        from . import hold_label441
        hold_label441.install(change,read,unit)
    if gen>=442:
        from . import backhaul442
        backhaul442.install(change,read,unit)
    if gen>=443:
        from . import backhaul443
        backhaul443.install(change,read)
    if gen>=444:
        from . import orders121,assay444
        orders121.install(change,read,unit)
        assay444.install(change,read,unit)
    if gen>=445:
        from . import survey445
        survey445.install(change,read,unit)
    if gen>=446:
        from . import contacts446
        contacts446.install(change,read,unit)
    if gen>=448:
        from . import landmark122
        landmark122.install(change,read,unit)
    if gen>=450:
        from . import leave450
        leave450.install(change,read,unit)
    if gen>=451:
        from . import fleet123
        fleet123.install(change,read,unit)
    if gen>=457:
        from . import guard452
        guard452.install(change,read,unit)
    if gen>=458:
        from . import berth_menu458
        berth_menu458.install(change,read,unit)
        if gen>=459:berth_menu458.instruments459(change)
    if gen>=460:
        from . import notice_row460
        notice_row460.install(change,read)
    if gen>=461:
        from . import haven_compute461
        haven_compute461.install(change)
    if gen>=462:
        from . import assay_replay462
        assay_replay462.install(change)
    if gen>=463:
        from . import fleet_reboard463
        fleet_reboard463.install(change)
    if gen>=464:
        from . import haven_contact464
        haven_contact464.install(change)
    if gen>=465:
        from . import hull_pages465
        hull_pages465.install(change)
        if gen>=466:
            hull_pages465.omit_exterior_lift(change)
    if gen>=467:
        from . import return127
        return127.install(change,read,unit)
        if gen>=468:
            return127.reuse_envelope(change)
    if gen>=469:
        from . import panel_budget469
        panel_budget469.install(change)
    if gen>=470:
        from . import outer_ground470
        outer_ground470.install(change,gen)
    if gen>=473:
        from . import berth_view128
        berth_view128.install(change,gen)
    if gen>=475:
        from . import flight_save129
        flight_save129.install(change)
