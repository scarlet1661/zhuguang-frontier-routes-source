"""ZG-DESK-123. Every idle ship gets a plan of its own: price limits, money, crew, goods, pause. Until now one plan had to end before the next
ship could be sent. Shelves and berths stay shared: whoever lined up first loads first, and the others see whom they wait for.
Five sources and one rule header. No asset, no change to WayfarerEconomy.h. A save changes only when a second plan is opened beside a running one:
its company account then says rules 2, which older builds take for a newer save. Every ledger with one plan replays to the same numbers."""


def rules(change, unit, name):
    """The rule header and the two forecasts that both sources carry."""
    change(name,
        ('// Explicit sale only. Preserve the old full-lot order and its exact receipt.\n',
         unit('fleet123.h') + '// Explicit sale only. Preserve the old full-lot order and its exact receipt.\n'),
        ('inline Window estimate(State x,Book b){\n', 'inline Window estimate(State x,ZGFleet123::Fleet f){\n    auto& b=f.me();\n'),
        ('!step(x,a,b))return {};\n        const int room=opening(x,b);', '!step(x,a,f))return {};\n        const int room=opening(x,b);'),
        ('''inline Window beforeStep(State x,const Book& b){
    // Landing of a signed consignment precedes the bonus production phase.
''', '''inline Window beforeStep(State x,const ZGFleet123::Fleet& f){
    // Landing of the signed consignments precedes the bonus production phase.
'''),
        ('''    if(b.Active&&b.Mode==InTransit&&b.Until==x.Shift){
        const int bin=Roads[b.Plan.Lane].To;
''', '''    for(int i=0;i<f.Count;++i){
        const auto& b=f.Ship[i];
        if(!b.Active||b.Mode!=InTransit||b.Until!=x.Shift)continue;
        const int bin=Roads[b.Plan.Lane].To;
'''),
        ('Activity probe;Book trial=b;trial.Built=7;trial.Extra=0;', 'Activity probe;Book trial;trial.Built=7;'),
        ('inline Run forecast(State x,Book b,int station,bool preview){\n',
         'inline Run forecast(State x,ZGFleet123::Fleet f,int station,bool preview){\n    auto& b=f.me();\n'),
        ('''    if(preview){
        int delta=0;
        if(origin(b.Plan.Lane)!=station||propose(''', '''    if(preview){
        int delta=0;
        if(origin(b.Plan.Lane)!=station||ZGFleet123::taken(x,f,Expand)||propose('''),
        ('''            auto w=beforeStep(x,b);
            const Activity prior=a;
            const int previous=b.Extra;
            if(!step(x,a,b)||!finish(w,prior,a,b,previous))return {};
''', '''            auto w=beforeStep(x,f);
            const Activity prior=a;
            const int previous=whole(f).Extra;
            if(!step(x,a,f)||!finish(w,prior,a,whole(f),previous))return {};
'''),
        ('''            return w.Line[station];
        }
        if(!step(x,a,b))return {};
''', '''            return w.Line[station];
        }
        if(!step(x,a,f))return {};
'''))


def books(change, unit):
    """Accounts, orders, shifts and the replay."""
    change('Economy.cpp',
        # one journal per ship
        ('''static ZGCharter::Book read(const Map& E){
    ZGCharter::Book b;
    if(!Has(E,"charter"))return b;
    const auto q=M(M(E,"charter"),"state");
''', '''static ZGCharter::Book book(const Map& journal){
    ZGCharter::Book b;
    if(!Has(journal,"state"))return b;
    const auto q=M(journal,"state");
'''),
        ('''static bool tick(const Map& E,ZGRegion::State& x,ZGRegion::Activity& a){
    if(!Has(E,"charter"))return true;
    const auto journal=M(E,"charter");
    auto b=read(E);
    if(!ZGCharter::legible(b.Plan)||!ZGCharter::step(x,a,b))return false;
    if(b.Delivered==x.Shift){
        auto paid=A(journal,"paid");
        if(paid.Num()>=16)paid.RemoveAt(0);
        paid.Add(V(Make({{"target",Get(journal,"target")},{"model",Get(journal,"model")},
            {"off",b.Depart},{"at",x.Shift},{"lane",b.Source},{"units",b.Freight},{"cost",b.Bought},
            {"take",b.Sold},{"wage",b.Wages},{"net",b.Last},{"crew",b.Plan.Crew},
            {"from_bin",Get(journal,"issued")},{"pact",Get(journal,"rate")}})).Data);
        Set(journal,"paid",paid);
    }
    if(b.Depart==x.Shift){
        const auto prior=M(journal,"state");
        Set(journal,"issued",I(prior,"Stored")-b.Stored);
        Set(journal,"rate",I(prior,"Pledged")>0?b.Rate:0);
    }
    Set(journal,"state",write(b));
    return true;
}
''', unit('fleet123_books.inl')),
        ('''    auto journal=M(E,"charter");
    return !id.IsEmpty()&&S(journal,"target")==id&&I(M(journal,"state"),"Own")==1;
''', '''    if(!id.IsEmpty())for(const auto& journal:Partner::journals(E))
        if(S(journal,"target")==id&&I(M(journal,"state"),"Own")==1)return true;
    return false;
'''),
        ('''    if(Has(E,"charter")){
        const auto b=Partner::read(E);
        if(ZGCharter::legible(b.Plan))x.Held[ZGRegion::Roads[b.Plan.Lane].To]+=ZGCharter::reserved(b);
    }
''', '''    for(const auto& journal:Partner::journals(E)){
        const auto b=Partner::book(journal);
        if(ZGCharter::legible(b.Plan))x.Held[ZGFleet123::dock(b)]+=ZGCharter::reserved(b);
    }
'''),
        # the shift, with its notes for the statement
        ('''    const auto landed434=x;
    if(logging434&&Has(E,"charter"))trail363->Intake.Partners.miss(Partner::read(E),requested);
    if(trail363&&requested%4==0){
        const ZGCharter::Book before366=Has(E,"charter")?Partner::read(E):ZGCharter::Book{};
        const auto base366=a;
''', '''    auto landed434=x;
    const auto before366=trail363?Partner::fleet(E):ZGFleet123::Fleet{};
    if(logging434)for(int i=0;i<before366.Count;++i)trail363->Intake.Partners.miss(before366.Ship[i],requested);
    if(trail363&&requested%4==0){
        const auto base366=a;
'''),
        ('''        const ZGCharter::Book after366=Has(E,"charter")?Partner::read(E):ZGCharter::Book{};
        if(!ZGCapacity366::finish(sample366,base366,a,after366,before366.Extra))return false;
''', '''        const auto after366=ZGFleet123::whole(Partner::fleet(E));
        if(!ZGCapacity366::finish(sample366,base366,a,after366,ZGFleet123::whole(before366).Extra))return false;
'''),
        ('''    if(trail363&&Has(E,"charter")){
        const auto book363=Partner::read(E);
        if(logging434&&book363.Active&&book363.Delivered==requested&&book363.Freight>0){
            const int slot434=ZGRegion::Roads[book363.Source].To;
            trail363->Intake.Partners.company(slot434,book363.Freight,requested,line363,I(M(E,"charter"),"rate")>0);
            arrival434(trail363->Intake,ZGIntake434::Company,slot434,FString::Printf(TEXT("Q%d"),book363.Depart),
                       requested,line363,landed434.Qty[slot434],book363.Freight);
        }
        const auto journal363=M(E,"charter");
        const int why363=book363.Active&&!book363.Mode&&!book363.Stop&&book363.Run<book363.Plan.Runs
            ?int(ZGCharter::quote(x,book363).ReasonCode):0;
        trail363->shift(S(journal363,"target"),book363,requested,line363,I(journal363,"issued"),I(journal363,"rate"),why363);
    }
''', '''    if(trail363){
        const auto journals363=Partner::journals(E);
        const auto fleet363=Partner::fleet(journals363);
        for(int i=0;i<fleet363.Count;++i){
            const auto& journal363=journals363[i];const auto& book363=fleet363.Ship[i];
            if(logging434&&book363.Active&&book363.Delivered==requested&&book363.Freight>0){
                const int slot434=ZGRegion::Roads[book363.Source].To;
                trail363->Intake.Partners.company(slot434,book363.Freight,requested,line363,I(journal363,"rate")>0);
                arrival434(trail363->Intake,ZGIntake434::Company,slot434,
                           FString::Printf(TEXT("Q%d"),book363.Depart)+(i?FString::Printf(TEXT("-%d"),i+1):FString()),
                           requested,line363,landed434.Qty[slot434],book363.Freight);
                // A second ship at this berth in the same shift finds a fuller shelf.
                landed434.Qty[slot434]+=book363.Freight;
            }
            const int why363=ZGFleet123::ready(book363)?ZGFleet123::why(x,fleet363,i):0;
            trail363->shift(S(journal363,"target"),book363,requested,line363,I(journal363,"issued"),I(journal363,"rate"),why363);
        }
    }
'''),
        # what a port is told about ships under way
        ('''        if(Has(E,"charter")){
            // The pilot's own chartered ship moves after the others.
            auto own=Partner::read(E);
            if(own.Source<0||own.Source>=Lanes||!ZGCharter::legible(own.Plan))return false;
            const auto leg=Roads[own.Source];
            if(own.Delivered==now.Shift)x.Qty[leg.To]+=own.Freight;
            ZGCharter::output(x,own,a);
            if(own.Depart==now.Shift)x.Qty[leg.From]-=own.Freight-I(M(E,"charter"),"issued");
        }
''', '''        // The pilot's own chartered ships move after the others: all of them land, the plants run, then they load.
        const auto journals=Partner::journals(E);
        auto own=Partner::fleet(journals);
        for(int i=0;i<own.Count;++i){
            const auto& b=own.Ship[i];
            if(b.Source<0||b.Source>=Lanes||!ZGCharter::legible(b.Plan))return false;
            if(b.Delivered==now.Shift)x.Qty[Roads[b.Source].To]+=b.Freight;
        }
        for(int i=0;i<own.Count;++i)ZGCharter::output(x,own.Ship[i],a);
        for(int i=0;i<own.Count;++i){
            const auto& b=own.Ship[i];
            if(b.Depart==now.Shift)x.Qty[Roads[b.Source].From]-=b.Freight-I(journals[i],"issued");
        }
'''),
        ('''// Whole shifts without a gap, with what is on its way. A chartered ship unloads after the meal.
static int lasts(const State& x,int bin,const ZGCharter::Book& own){
''', '''static bool chartered(const ZGFleet123::Fleet& own,int bin){
    for(int i=0;i<own.Count;++i)if(chartered(own.Ship[i],bin))return true;
    return false;
}
// Whole shifts without a gap, with what is on its way. A chartered ship unloads after the meal.
static int lasts(const State& x,int bin,const ZGFleet123::Fleet& own){
'''),
        ('        if(chartered(own,bin)&&own.Until==shift)have+=own.Plan.Units;\n',
         '        for(int i=0;i<own.Count;++i)if(chartered(own.Ship[i],bin)&&own.Ship[i].Until==shift)have+=own.Ship[i].Plan.Units;\n'),
        ('''    const auto own=Partner::read(E);
    const int coming=inbound(x,bin)''', '''    const auto own=Partner::fleet(E);
    const int coming=inbound(x,bin)'''),
        # orders
        ('''    auto journal=M(E,"charter");
    Book b=read(E);
    const bool own=target!=TEXT("leased_shuttle");
''', '''    const auto all=journals(E);
    const int at=slot(all,target);
    if(at==ZGFleet123::Most)return reject(Busy);
    const auto journal=at<all.Num()?all[at]:Make();
    auto f=fleet(E,target);
    Book b=f.me();
    const bool own=target!=TEXT("leased_shuttle");
'''),
        ('''    auto x=District::snapshot(E);
    if(!ZGCharter::legible(p))return reject(Unsafe);
    int delta=0;
    const int err=ZGLease364::commit(b,x,op,p,amount,own,cash,delta);
    if(err!=Clear)return reject(err);
''', '''    auto x=District::snapshot(E);
    if(!ZGCharter::legible(p))return reject(Unsafe);
    int delta=0;
    const int err=ZGLease364::commit(b,x,op,p,amount,own,cash,delta);
    if(err!=Clear)return reject(err);
    f=ZGFleet123::with(f,b,op==Reassign);
    if(const int other=ZGFleet123::taken(x,f,op))return reject(other);
'''),
        ('''        Set(journal,"rules",1);Set(journal,"target",target);Set(journal,"model",model);
        Set(journal,"state",write(b));Set(E,"charter",journal);
''', '''        if(!at)Set(journal,"rules",f.Count>1?2:1);
        Set(journal,"target",target);Set(journal,"model",model);
        Set(journal,"state",write(b));
        if(!at)Set(E,"charter",journal);
        else if(at==all.Num()){Set(all[0],"rules",2);Add(all[0],"others",journal);}
        if(f.Count>1)for(int i=0;i<f.Count;++i)Set(i<all.Num()?all[i]:journal,"place",f.Place[i]);
'''),
        # for the pages
        ('ZGCharter::Book Company(const Map& E){return Partner::read(E);}\n', '''ZGCharter::Book Company(const Map& E){return Partner::book(M(E,"charter"));}
TArray<Map> Mandates123(const Map& E){return Partner::journals(E);}
ZGFleet123::Fleet Fleet123(const Map& E,const FString& ship){return Partner::fleet(E,ship);}
// The orders in this ship's journal. They change hands by the same rule as the journal itself.
TArray<Map> MandateRows123(const Map& E,const FString& ship){
    TArray<Map> books;TArray<TArray<Map>> rows;
    for(const auto& item:A(E,"ledger")){
        const auto row=item->AsObject();
        if(S(row,"kind")!=TEXT("charter_order"))continue;
        const int i=Partner::slot(books,S(row,"target")),op=I(row,"op");
        if(i==books.Num()){books.Add(Make({{"state",Make()}}));rows.AddDefaulted();}
        Set(books[i],"target",S(row,"target"));
        if(op==ZGCharter::Commission||op==ZGCharter::Release)Set(M(books[i],"state"),"Active",int(op==ZGCharter::Commission));
        rows[i].Add(row);
    }
    const int at=Partner::slot(books,ship);
    return at<rows.Num()?rows[at]:TArray<Map>();
}
'''),
        ('''    auto b=Partner::read(E);
    if(!b.Active){b.Run=0;b.Stop=0;}
    if(p.Lane!=b.Plan.Lane){b.Stored=b.Basis=b.Pledged=0;}
    b.Plan=p;b.Own=own;
    return ZGCharter::quote(District::snapshot(E),b);
''', '''    return ZGFleet123::offered(District::snapshot(E),Company(E),p,own);
'''),
        # how far a remote price can move: every ship of the company counts
        ('''        const auto own=Partner::read(E);
        const bool hired=Has(E,"charter")&&own.Active&&ZGCharter::legible(own.Plan);
''', '''        const auto own=Partner::fleet(E);
        const int plants=ZGFleet123::whole(own).Built;
        const auto hired=[&](const ZGCharter::Book& b){return b.Active&&ZGCharter::legible(b.Plan);};
'''),
        ('due+held+4*(shifts+(own.Built&1))', 'due+held+4*(shifts+(plants&1))'),
        ('''        if(hired&&Roads[own.Plan.Lane].To==bin&&!own.Stop&&!own.Pledged&&own.Run<own.Plan.Runs)top+=own.Plan.Units;
''', '''        for(int i=0;i<own.Count;++i){
            const auto& b=own.Ship[i];
            if(hired(b)&&Roads[b.Plan.Lane].To==bin&&!b.Stop&&!b.Pledged&&b.Run<b.Plan.Runs)top+=b.Plan.Units;
        }
'''),
        ('        if(own.Built&(1<<Wants105::place(bin)))', '        if(plants&(1<<Wants105::place(bin)))'),
        ('        if(hired&&Roads[own.Plan.Lane].From==bin)bottom-=2*own.Plan.Units;\n',
         '        for(int i=0;i<own.Count;++i)if(hired(own.Ship[i])&&Roads[own.Ship[i].Plan.Lane].From==bin)bottom-=2*own.Ship[i].Plan.Units;\n'),
        # replay and statement
        ('const int prior363=trail363?Partner::read(Replay).Net:0;', 'const int prior363=trail363?ZGFleet123::whole(Partner::fleet(Replay)).Net:0;'),
        ('                const auto after363=Partner::read(Replay);\n',
         '                const auto fleet363=Partner::fleet(Replay,S(Entry,"target"));\n                const auto& after363=fleet363.me();\n'),
        ('                    after363.Net-prior363,I(Entry,"at"),row+1);', '                    ZGFleet123::whole(fleet363).Net-prior363,I(Entry,"at"),row+1);'),
        ('!fresh363.reconciled(Partner::read(e))', '!fresh363.reconciled(ZGFleet123::whole(Partner::fleet(e)))'))
    change('Catalog.cpp', ('N(M(M(D,"economy"),"charter"),"rules")>1', 'N(M(M(D,"economy"),"charter"),"rules")>2'))


def forecasts(change):
    """What the company page works out in advance. Everything goes through the same step as the shift itself."""
    change('ClientHUD.cpp',
        # an empty store
        ('''inline Preview quoteExit(const State& market,const Book& owner,int wallet){
    Preview p;
''', '''inline Preview quoteExit(const State& market,const ZGFleet123::Fleet& company,int wallet){
    Preview p;
    const auto& owner=company.me();
'''),
        ('    Book lease=owner;State x=market;\n', '    auto rest=company;auto& lease=rest.me();State x=market;\n'),
        ('''        p.Block=propose(lease,x,BuyLot,owner.Plan,n,owner.Own!=0,wallet,delta);
        if(p.Block==Clear)break;
''', '''        auto lot=rest;auto shelf=x;
        p.Block=propose(lot.me(),shelf,BuyLot,owner.Plan,n,owner.Own!=0,wallet,delta);
        if(p.Block==Clear)p.Block=ZGFleet123::taken(shelf,lot,BuyLot);
        if(p.Block==Clear){rest=lot;x=shelf;break;}
'''),
        ('!step(x,a,lease))return {};', '!step(x,a,rest))return {};'),
        ('ZGLease364::estimate(x,lease)', 'ZGLease364::estimate(x,rest)'),
        # a plant
        ('inline Projection predict(State x,Book b,int station,bool invest,Survey support){\n',
         'inline Projection predict(State x,ZGFleet123::Fleet f,int station,bool invest,Survey support){\n    auto& b=f.me();\n'),
        ('''    if(invest){
        int delta=0;
        if(origin(b.Plan.Lane)!=station||propose(''', '''    if(invest){
        int delta=0;
        if(origin(b.Plan.Lane)!=station||ZGFleet123::taken(x,f,Expand)||propose('''),
        ('const int prior368=b.Shipped;', 'const int prior368=whole(f).Shipped;'),
        ('p.First=beforeStep(x,b).Line[station];', 'p.First=beforeStep(x,f).Line[station];'),
        ('''        const int base=a.Made[station];
        if(!step(x,a,b))return {};
''', '''        const int base=a.Made[station];
        if(!step(x,a,f))return {};
'''),
        ('p.Delivered=b.Shipped-prior368;', 'p.Delivered=whole(f).Shipped-prior368;'),
        # the pages read the company through these
        ('namespace WFEconomy { ZGRegion::State MandateView362(const WFData::Map& market362); }\n', '''namespace WFEconomy {
ZGRegion::State MandateView362(const WFData::Map& market362);
TArray<WFData::Map> Mandates123(const WFData::Map& E);
TArray<WFData::Map> MandateRows123(const WFData::Map& E,const FString& ship);
ZGFleet123::Fleet Fleet123(const WFData::Map& E,const FString& ship);
}
'''),
        # the gaps before a departure
        ('''inline Facts inspect(const State& x,const Book& b){
    Facts f;
''', '''inline Facts inspect(const State& x,const ZGFleet123::Fleet& company){
    Facts f;
    const auto& b=company.me();
'''),
        ('struct Facts {\n    int First=0,', 'struct Facts {\n    int Front=-1;     // the company ship that sails before this one\n    int First=0,'),
        ('    f.First=q.ReasonCode;\n', '    f.First=ZGFleet123::turn(x,company,company.Me,f.Front);\n'),
        ('    if(!b.Pledged)f.add(Filled,p.Units-space(x,Roads[p.Lane].To));\n', '    f.add(Filled,ZGFleet123::berths(x,company,company.Me));\n'),
        ('''inline Trial tryOrder(State x,Book b,int op,int amount,int wallet){
    Trial t;
''', '''inline Trial tryOrder(State x,ZGFleet123::Fleet f,int op,int amount,int wallet){
    Trial t;
    auto& b=f.me();
'''),
        ('''    if(t.Code!=Clear)return t;
    t.After=inspect(x,b);
''', '''    if(t.Code!=Clear)return t;
    f=ZGFleet123::with(f,b,op==Reassign);
    t.After=inspect(x,f);
'''),
        ('''inline Trial smallerLoad(const State& x,const Book& b,int wallet){
    Trial answer;
''', '''inline Trial smallerLoad(const State& x,const ZGFleet123::Fleet& f,int wallet){
    Trial answer;
    const auto& b=f.me();
'''),
        ('tryOrder(x,b,Reassign,n,wallet)', 'tryOrder(x,f,Reassign,n,wallet)'),
        ('''inline Trial waitOne(State x,Book b){
    Trial t;
''', '''inline Trial waitOne(State x,ZGFleet123::Fleet f){
    Trial t;
    auto& b=f.me();
'''),
        ('!step(x,activity,b))return t;', '!step(x,activity,f))return t;'),
        ('    t.After=inspect(x,b);t.Stopped=b.Stop;\n', '    t.After=inspect(x,f);t.Stopped=b.Stop;\n'),
        # the clock names the first agreement that would not leave by itself
        ('''            const auto Own=WFEconomy::Company(E);
            const double Last=double(WFEconomy::ShiftDuration())*(Own.Expiry-I(M(E,"district"),"shift"))-N(D,"district_elapsed");
            // Only a run that would not leave by itself. The rest of the agreement needs nobody.
            if(Own.Pledged>0&&Last>0.&&Last<=Near114){
                const int32 Why=WFEconomy::FreightOffer(E,Own.Plan,Own.Own!=0).ReasonCode;
                if(Why!=ZGCharter::Clear&&Why!=ZGCharter::Busy)Out.Left=FMath::CeilToInt(Last);
            }
''', '''            const auto Own=WFEconomy::Fleet123(E,S(M(E,"charter"),"target"));
            for(int32 K=0;K<Own.Count;++K){
                const auto& Ship=Own.Ship[K];
                const double Last=double(WFEconomy::ShiftDuration())*(Ship.Expiry-I(M(E,"district"),"shift"))-N(D,"district_elapsed");
                // Only a run that would not leave by itself. The rest of the agreement needs nobody.
                if(Ship.Pledged<=0||Last<=0.||Last>Near114||(Out.Left&&Last>=Out.Left))continue;
                int32 Front=-1;
                const int32 Why=ZGFleet123::turn(WFEconomy::MandateView362(E),Own,K,Front);
                if(Why!=ZGCharter::Clear&&Why!=ZGCharter::Busy)Out.Left=FMath::CeilToInt(Last);
            }
'''))


def page(change, unit):
    change('Workbench298.inl',
        ('''    if(Id!=DockSection){FoldDesk();FieldReply.Empty();CharterReply.Empty();
        if(Id==TEXT("charter")){auto boat=WFEconomy::Company(M(Runtime->Game->Session.Data(),"economy"));
            CharterPage=boat.Active&&boat.Run>=boat.Plan.Runs&&!boat.Mode?2:0;CharterRow=0;}
    }
''', '''    if(Id!=DockSection){FoldDesk();FieldReply.Empty();CharterReply.Empty();
        if(Id==TEXT("charter"))Open123();
    }
'''),
        ('TEXT("计划不可用"),TEXT("需完好闲船")};\n', 'TEXT("计划不可用"),TEXT("需完好闲船"),TEXT("前船先发")};\n'),
        ('FString CharterShip,CharterReply;\n', '''FString CharterShip,CharterReply;
struct FDraft123 {ZGCharter::Terms Plan;int Rev=-1;};
TMap<FString,FDraft123> Drafts123;
FString DraftShip123;
'''),
        # gaps
        ('''void Gaps362(TSharedRef<SVerticalBox> box,const ZGRegion::State& x,const ZGCharter::Book& b,
             const ZGLimits362::Facts& f,int wallet,bool options){
''', '''void Gaps362(TSharedRef<SVerticalBox> box,const ZGRegion::State& x,const ZGFleet123::Fleet& company,
             const ZGLimits362::Facts& f,int wallet,bool options){
    const auto& b=company.me();
'''),
        ('''        Row298(box,GapName362(g.Code),Missing362(g),WFBenchColor::Amber);
    }
''', '''        Row298(box,GapName362(g.Code),Missing362(g),WFBenchColor::Amber);
        const int mine=g.Code==Ch::Filled?ZGFleet123::spared(x,company,company.Me):0;
        if(mine)Row298(box,TEXT("留给你的航次"),FString::Printf(TEXT("%d U"),mine),WFBenchColor::Secondary);
    }
'''),
        ('Lim::tryOrder(x,b,Ch::Resume,0,wallet)', 'Lim::tryOrder(x,company,Ch::Resume,0,wallet)'),
        ('Lim::tryOrder(x,b,Ch::Deposit,funding,wallet)', 'Lim::tryOrder(x,company,Ch::Deposit,funding,wallet)'),
        ('Lim::smallerLoad(x,b,wallet)', 'Lim::smallerLoad(x,company,wallet)'),
        ('cleared.After=Lim::inspect(depot364,stock364);', 'cleared.After=Lim::inspect(depot364,ZGFleet123::with(company,stock364));'),
        ('Lim::waitOne(x,b)', 'Lim::waitOne(x,company)'),
        # the account of one ship
        ('''void StatementPage363(TSharedRef<SVerticalBox> mid363,TSharedRef<SVerticalBox> side363,const Map& data363,
                       const ZGCharter::Book& current363,const Map& journal363){
''', '''void StatementPage363(TSharedRef<SVerticalBox> mid363,TSharedRef<SVerticalBox> side363,const Map& data363){
'''),
        ('''    const auto& vessel363=ships363[Vessel363];
''', '''    const auto& vessel363=ships363[Vessel363];
    const auto current363=WFEconomy::Fleet123(M(data363,"economy"),vessel363.Id).me();
'''),
        ('    if(current363.Active&&S(journal363,"target")==vessel363.Id){\n', '    if(current363.Active){\n'),
        # head: one ship is in question, all of them stand in the strip
        ('void Company298(TSharedRef<SVerticalBox> Mid,TSharedRef<SVerticalBox> Right){\n',
         unit('fleet123_page.inl') + 'void Company298(TSharedRef<SVerticalBox> Mid,TSharedRef<SVerticalBox> Right){\n'),
        ('''    const auto d=game.Session.Data(),e=M(d,"economy"),journal=M(e,"charter");
    const int at=I(M(e,"district"),"shift");
    const auto b=WFEconomy::Company(e);
    if(CharterRev!=b.Serial){
        CharterDraft=b.Plan;
        if(!b.Active&&!b.Serial){CharterDraft.Lane=4;CharterDraft.Floor=65;}CharterRev=b.Serial;
        CharterShip=b.Active?S(journal,"target"):FString();
        CharterRow=0;
    }
    if(!b.Active&&CharterPage==1)CharterPage=0;
    if(!b.Active){
        // A pilot may have changed hull since the page was last visited.
        const auto available=WFFleet::Book(e);
        const auto ships=M(available,"ships");
        auto mine=WFFleet::Active(e);
        if(CharterShip==mine||!ships->HasField(CharterShip)){
            if(CharterShip!=TEXT("leased_shuttle"))CharterShip.Empty();
        }
        if(CharterShip.IsEmpty()){
            auto prev=S(journal,"target");
            if(!prev.IsEmpty()&&prev!=mine&&ships->HasField(prev))CharterShip=prev;
            else if(S(M(d,"flight"),"dock")==TEXT("haven")){
                TArray<FString> ids;
                for(const auto& item:ships->Values)if(FString(item.Key)!=mine)ids.Add(FString(item.Key));
                ids.Sort();
                for(const auto& id:ids){
                    const auto row=WFEconomy::CharterQuote(d,Ch::Commission,CharterDraft,CharterCash,id);
                    if(!Has(row,"reason")){CharterShip=id;break;}
                }
            }
            if(CharterShip.IsEmpty())CharterShip=TEXT("leased_shuttle");
        }
    }
''', '''    const auto d=game.Session.Data(),e=M(d,"economy");
    const int at=I(M(e,"district"),"shift");
    auto ships123=Hulls123(e);
    Ship123(d,e,ships123);
    const auto plans123=WFEconomy::Mandates123(e);
    const auto fleet123=WFEconomy::Fleet123(e,CharterShip);
    const auto journal=fleet123.Me<plans123.Num()?plans123[fleet123.Me]:Make();
    const auto& b=fleet123.me();
    Draft123(fleet123);
    if(!b.Active&&CharterPage==1)CharterPage=0;
'''),
        ('for(int k=0;k<(b.Serial?5:3);++k){', 'for(int k=0;k<(plans123.Num()?5:3);++k){'),
        ('''    if(CharterPage==3&&b.Serial){StatementPage363(Mid,Right,d,b,journal);return;}
''', '''    if(CharterPage==3&&plans123.Num()){StatementPage363(Mid,Right,d);return;}
    // Every ship where a plan is set, elsewhere those with an account.
    if(CharterPage)ships123.RemoveAll([&](const FString& id){
        return id!=CharterShip&&!plans123.ContainsByPredicate([&](const Map& plan){return S(plan,"target")==id;});});
    if(ships123.Num()>1||(!CharterPage&&!b.Active))Strip123(Mid,ships123,e,at);
    const auto reason123=[&](const ZGLimits362::Facts& facts){
        if(facts.Front<0)return FString(MandateWhy298(facts.First));
        const auto name=FreightShip298(S(plans123[facts.Front],"target"));
        return TEXT("等")+name+(FChar::IsDigit(name[name.Len()-1])?TEXT(" 先发船"):TEXT("先发船"));
    };
'''),
        ('''    const auto q=WFEconomy::FreightOffer(e,terms,own);
    const int wallet362=I(d,"credits");
    const auto x362=WFEconomy::MandateView362(e);
    if(CharterPage==4&&b.Serial){
''', '''    const int wallet362=I(d,"credits");
    const auto x362=WFEconomy::MandateView362(e);
    const auto q=ZGFleet123::offered(x362,b,terms,own);
    if(CharterPage==4&&plans123.Num()){
'''),
        # plants belong to the company
        ('!StatementBook363.balanced366(b)', '!StatementBook363.balanced366(ZGFleet123::whole(fleet123))'),
        ('Cap366::beforeStep(x362,b)', 'Cap366::beforeStep(x362,fleet123)'),
        ('ZGCapacity367::predict(x362,b,station366,!own366,recover367)', 'ZGCapacity367::predict(x362,fleet123,station366,!own366,recover367)'),
        ('ZGCapacity367::predict(x362,b,station366,false,recover367)', 'ZGCapacity367::predict(x362,fleet123,station366,false,recover367)'),
        ('                        if(!b.Stop||b.Mode==Ch::InTransit)\n', '                        if(!b.Stop||base368)\n'),
        # drafts
        ('const auto live362=ZGLimits362::inspect(x362,b);', 'const auto live362=ZGLimits362::inspect(x362,fleet123);'),
        ('    const auto view362=ZGLimits362::inspect(x362,copy362);\n',
         '    const auto trial123=ZGFleet123::with(fleet123,copy362,true);\n    const auto view362=ZGLimits362::inspect(x362,trial123);\n'),
        ('''        if(!b.Active){
            TArray<FString> list{TEXT("leased_shuttle")};
            const auto fleet=M(WFFleet::Book(e),"ships");
            for(const auto& pair:fleet->Values)if(FString(pair.Key)!=WFFleet::Active(e))list.Add(FString(pair.Key));
            if(!list.Contains(CharterShip))CharterShip=list[0];
            auto carriers=SNew(SHorizontalBox);
            for(int i=0;i<list.Num();++i){
                FString ship=list[i];
                carriers->AddSlot().FillWidth(1).Padding(2,2)[BenchButton(FString::Printf(TEXT("co:hull:%d"),i),
                    FreightShip298(ship),[this,ship](){CharterShip=ship;Rebuild();},true,CharterShip==ship,false,false,EBenchControl::Tab)];
            }
            Mid->AddSlot().AutoHeight()[carriers];
        }
''', ''),
        # store
        ('ZGLease365::quoteExit(x362,b,I(d,"credits"))', 'ZGLease365::quoteExit(x362,fleet123,I(d,"credits"))'),
        ('Lease364::estimate(x362,b)', 'Lease364::estimate(x362,fleet123)'),
        ('''        if(b.Expiry>0){
            const auto led315=A(e,"ledger");
            for(int k=led315.Num()-1;k>=0;--k){
                const auto row315=led315[k]->AsObject();
                if(S(row315,"kind")!=TEXT("charter_order"))continue;
                const int last315=Signed315(-1,I(row315,"op"));
                if(last315>=0){signed315=last315;break;}
            }
        }
''', '''        if(b.Expiry>0)for(const auto& row315:WFEconomy::MandateRows123(e,CharterShip))signed315=Signed315(signed315,I(row315,"op"));
'''),
        ('        const bool built=(b.Built&(1<<plant))!=0;\n', '        const bool built=(ZGFleet123::whole(fleet123).Built&(1<<plant))!=0;\n'),
        # money
        ('''    for(const auto& v:A(e,"ledger")){
        auto item=v->AsObject();
        if(S(item,"kind")!=TEXT("charter_order"))continue;
        funding-=I(item,"delta");
''', '''    for(const auto& item:WFEconomy::MandateRows123(e,CharterShip)){
        funding-=I(item,"delta");
'''),
        # state
        ('''            live362.Count>1?FString::Printf(TEXT("%d 项未满足"),live362.Count):FString(MandateWhy298(live362.First));
''', '''            live362.Count>1&&live362.First!=ZGFleet123::InLine?FString::Printf(TEXT("%d 项未满足"),live362.Count):reason123(live362);
'''),
        ('                    if(view362.Count)Gaps362(Right,x362,copy362,view362,wallet362,false);\n                    else Row298(Right,TEXT("现价"),MandateWhy298(view362.First));\n',
         '                    if(view362.Count)Gaps362(Right,x362,trial123,view362,wallet362,false);\n                    else Row298(Right,TEXT("现价"),reason123(view362));\n'),
        ('Gaps362(Right,x362,b,live362,wallet362,true);', 'Gaps362(Right,x362,fleet123,live362,wallet362,true);'),
        ('''            const int reason=error362?error362:view362.First;
            Kicker(Right,MandateWhy298(reason),reason?WFBenchColor::Amber:WFBenchColor::Good);
''', '''            Kicker(Right,error362?FString(MandateWhy298(error362)):reason123(view362),
                error362||view362.First?WFBenchColor::Amber:WFBenchColor::Good);
'''),
        ('            Gaps362(Right,x362,copy362,view362,wallet362,false);\n            if(b.Net)', '            Gaps362(Right,x362,trial123,view362,wallet362,false);\n            if(b.Net)'),
        ('            Topic(Right,TEXT("暂无代管船"),25);\n', '            if(!Working123(fleet123))Topic(Right,TEXT("暂无代管船"),25);\n'))
    # the yard shows the plan of the ship that is selected there
    change('Shipyard463.inl',
        ('const auto branch=WFEconomy::Company(E);', 'const auto branch=WFEconomy::Fleet123(E,FleetSelection463).me();'),
        ('BenchAction(TEXT("fleet:co"),TEXT("经营与收船"),[this](){DockPage(TEXT("charter"));},true);',
         'BenchAction(TEXT("fleet:co"),TEXT("经营与收船"),[this,Ship=FleetSelection463](){CharterShip=Ship;DockPage(TEXT("charter"));},true);'))


def install(change, read, unit):
    rules(change, unit, 'Economy.cpp')
    rules(change, unit, 'ClientHUD.cpp')
    books(change, unit)
    forecasts(change)
    page(change, unit)
