// The ships that can take a plan: the hired shuttle, then every hull of one's own except the one being flown.
static TArray<FString> Hulls123(const Map& e){
    TArray<FString> ids;
    const auto mine=WFFleet::Active(e);
    const auto ships123=M(WFFleet::Book(e),"ships");
    for(const auto& pair:ships123->Values)if(FString(pair.Key)!=mine)ids.Add(FString(pair.Key));
    ids.Sort();
    ids.Insert(TEXT("leased_shuttle"),0);
    return ids;
}
static bool Working123(const ZGFleet123::Fleet& f){
    for(int i=0;i<f.Count;++i)if(f.Ship[i].Active)return true;
    return false;
}
// The page stays with a ship at work. Otherwise it opens on one whose plan has ended, for its account.
void Open123(){
    const auto e=M(Runtime->Game->Session.Data(),"economy");
    const auto plans=WFEconomy::Mandates123(e);
    const auto f=WFEconomy::Fleet123(e,CharterShip);
    const auto ended=[&](int i){const auto& b=f.Ship[i];return b.Active&&b.Run>=b.Plan.Runs&&!b.Mode;};
    int at=f.me().Active?f.Me:-1;
    for(int i=0;i<plans.Num()&&at<0;++i)if(ended(i))at=i;
    CharterShip=at<0?FString():S(plans[at],"target");
    CharterPage=at>=0&&ended(at)?2:0;CharterRow=0;
}
// The pilot may have changed hull since the last visit. Then a ship at work comes first, the last own one next.
void Ship123(const Map& d,const Map& e,const TArray<FString>& hulls){
    if(hulls.Contains(CharterShip))return;
    const auto plans=WFEconomy::Mandates123(e);
    for(const auto& plan:plans)if(I(M(plan,"state"),"Active")){CharterShip=S(plan,"target");return;}
    CharterShip=plans.Num()?S(plans.Last(),"target"):FString();
    if(CharterShip!=hulls[0]&&hulls.Contains(CharterShip))return;
    CharterShip=hulls[0];
    if(S(M(d,"flight"),"dock")==TEXT("haven"))for(int i=1;i<hulls.Num();++i)
        if(!Has(WFEconomy::CharterQuote(d,ZGCharter::Commission,CharterDraft,CharterCash,hulls[i]),"reason")){CharterShip=hulls[i];return;}
}
// An unsigned draft stays with a ship at work while the page shows another one. The ships at rest share theirs, to compare them.
void Draft123(const ZGFleet123::Fleet& f){
    const auto& b=f.me();
    const FString owner=b.Active?CharterShip:FString();
    int rev=b.Active?b.Serial:0;
    if(!b.Active)for(int i=0;i<f.Count;++i)rev+=f.Ship[i].Active?1000001:f.Ship[i].Serial;
    if(owner!=DraftShip123){
        Drafts123.Add(DraftShip123,{CharterDraft,CharterRev});
        const auto kept=Drafts123.FindRef(owner);
        CharterDraft=kept.Plan;CharterRev=kept.Rev;DraftShip123=owner;
    }
    if(CharterRev==rev)return;
    CharterDraft=b.Plan;
    if(!b.Serial){CharterDraft.Lane=4;CharterDraft.Floor=65;}
    CharterRev=rev;CharterRow=0;
}
// One key per ship. As soon as one is at work, the others say behind their names what they do. The ship in question says it on the right.
void Strip123(TSharedRef<SVerticalBox> box,const TArray<FString>& ships,const Map& e,int at){
    auto strip=SNew(SHorizontalBox);
    const bool work=Working123(WFEconomy::Fleet123(e,CharterShip));
    for(int i=0;i<ships.Num();++i){
        const FString ship=ships[i],name=FreightShip298(ship),key=FString::Printf(TEXT("co:hull:%d"),i);
        const bool here=ship==CharterShip;
        TSharedPtr<SWidget> face;
        if(work&&!here){
            const auto b=WFEconomy::Fleet123(e,ship).me();
            face=SNew(SHorizontalBox)
                +SHorizontalBox::Slot().AutoWidth()[DeskButtonFace(key,name,EBenchControl::Tab,false,false,19,WFBenchColor::Secondary)]
                +SHorizontalBox::Slot().FillWidth(1).VAlign(VAlign_Center)
                    [WatchLabel(b.Active?BoatState298(b,at):FString(TEXT("未委托")),16,WFBenchColor::Secondary)];
        }
        strip->AddSlot().FillWidth(1).Padding(2,2)[BenchButton(key,name,
            [this,ship](){if(CharterShip==ship)return;CharterShip=ship;CharterRow=0;CharterReply.Empty();Rebuild();},
            true,here,false,false,EBenchControl::Tab,19,true,face)];
    }
    box->AddSlot().AutoHeight()[strip];
}
