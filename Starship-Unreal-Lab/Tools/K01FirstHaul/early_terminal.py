"""Batch the whole terminal, including the two non-player working slips.

Keep game-thread-only creation / materials / curtain travel, the protection
checks at admission and the actual contact set. A preparation is specific to
the booked slip and the two scheduled flights; don't reuse it on reassignment.
"""
def apply(read,write,unit,patch,version):
    # Late additions (halls, turns, doors and cargo recesses) were absent
    # from the tag allowlist, so rebuilding them blocked viewport submission.
    # Only retain sheets whose entire original section mask is 'visible'.
    f="WayfarerWorldStellar.cpp"
    s=read(f)
    start=s.index('    if(!(Sheet->ComponentHasTag(TEXT("Slipside"))')
    end=s.index('    for(int32 j=0;j<Sheet->GetNumSections();++j)',start)
    s=s[:start]+'''    // Never touch the dynamic caption masks or explicit contacts.
    if(!Sheet->GetNumSections())return 0;
'''+s[end:]
    write(f,s)

    f="WayfarerHangarSigns.cpp"
    s=read(f)
    s=patch(s,'    FlatPack City,Track;','''    FlatPack City,Track;
    TArray<FlatPack> YardParts;''')
    s=patch(s,'    bool Mapped=false;', '''    bool MovingRoot=false;
    bool Mapped=false;''')
    # Several mechanical items can use one packet per material on the same
    # first frame. Keep only the first triangles to carry their motion, slots
    # and physical axes; the rest is delivered during cruise.
    s=patch(s,'if(Whole.ProcVertexBuffer.Num()<13500)return;',
              'if(Whole.ProcVertexBuffer.Num()<(MovingRoot?1350:3900))return;')
    s=patch(s,'const int maxVertices=Bin?46134:6400;',
              'const int maxVertices=Bin?27000:(MovingRoot?640:1600);')
    s=patch(s,'Skin->SetupAttachment(Origin->GetAttachParent());',
              'Skin->SetupAttachment(MovingRoot?Origin:Origin->GetAttachParent());')
    s=patch(s,'Skin->SetRelativeTransform(Origin->GetRelativeTransform());',
              'Skin->SetRelativeTransform(MovingRoot?FTransform::Identity:Origin->GetRelativeTransform());')
    # Otherwise equivalent to CreateMeshSection's missing UV3 argument.
    s=patch(s,'if(Pack)Pack->copy(S0,i,Returns,Registers[i]);',
              '''if(Pack){
                if(!Structural)Returns.Init(V2(0.,0.),S0.Vertex.Num());
                Pack->copy(S0,i,Returns,Registers[i]);
            }''')
    s=patch(s,'void shipAhead(Yard& Out,const FString& Id){','''static void readySlips(Shipyard&,int,int,int);
void shipAhead(Yard& Out,const FString& Id,int Primary,int Shuttle,int Tender){''')
    s=patch(s,'''[Batch=Out,Id](){
        ashore(Id,*Batch);''','''[Batch=Out,Id,Primary,Shuttle,Tender](){
        ashore(Id,*Batch);
        if(Id==TEXT("relay"))readySlips(*Batch,Primary,Shuttle,Tender);''')
    s=patch(s,'return Build&&(Build->City.step(Part)||Build->Track.step(Part));','''if(!Build)return false;
    if(Build->City.step(Part)||Build->Track.step(Part))return true;
    for(auto& Deck:Build->YardParts)if(Deck.step(Part))return true;
    return false;''')
    s=patch(s,'return !Build || (Build->Done.Load()&&Build->City.Valid&&Build->City.Mapped&&Build->Track.Valid);','''if(!Build)return true;
    if(!Build->Done.Load()||!Build->City.Valid||!Build->City.Mapped||!Build->Track.Valid)return false;
    for(auto& Deck:Build->YardParts)if(!Deck.Valid)return false;
    return true;''')
    # Reuse the original design functions. The same implementation serves
    # a cold load of a saved docked session and the asynchronous route.
    a=s.index('UPrimitiveComponent* relayEquipment(AWayfarerWorld& Owner,')
    b=s.index('    // Survey-standard sectors.',a)
    block=s[a:b]
    def take(i,j,repl=''):
        nonlocal block
        low=block.index(i);high=block.index(j,low)
        piece=block[low:high];block=block[:low]+repl+block[high:];return piece
    apron=take('    Metal Rooms;','    UMaterialInterface* Lamps[Count];')
    apron+=take('    // Only the assigned slip','    Fix(Rooms.mount')
    gates=take('        int32 First[Count];','        Metal Body;', '''        for(int j=0;j<2;++j){
            const int line=1+4*i+j;
            Fix(trim[line].mount(Owner,Base,Base,Doors,TEXT("FreightShutter"),baked(line)),home);
        }
''')
    gates=gates.replace('Metal Sheet;TerminalLight Leaf(Sheet);Leaf.build(side);',
                        'Metal& Sheet=trim[1+4*i+(side>0)];TerminalLight Leaf(Sheet);Leaf.build(side);')
    gates=patch(gates,'            Fix(Sheet.mount(Owner,Base,Base,Doors,TEXT("FreightShutter")),home);\n','')
    gates=patch(gates,'v[j]+=home-Origin;','v[j]+=slipOrigin(i?Tender:Shuttle);')
    hull=take('        Metal Body;', '        UMaterialInterface* PaintSet')
    beam=take('        Metal Beam;', '        Fix(Beam.mount')
    prepare='''
// No Actor, material lookup, mutable session object or component in this function.
// 0: spill halls, 1-4 and 5-8: leaves / vessel / hoist, 9: load-bearing jambs.
static void outfit(Metal* trim,int Primary,int Shuttle,int Tender){
'''+apron.replace('Metal Rooms;','Metal& Rooms=trim[0];')+'''    Metal& Jambs=trim[9];
    for(int i=0;i<2;i++){
'''+gates+hull.replace('Metal Body;','Metal& Body=trim[3+4*i];')+beam.replace('Metal Beam;','Metal& Beam=trim[4+4*i];')+'''    }
}
static void readySlips(Shipyard& Stock,int Primary,int Shuttle,int Tender){
    TArray<Metal> trim;
    trim.SetNum(10);
    outfit(trim.GetData(),Primary,Shuttle,Tender);
    Stock.YardParts.SetNum(10);
    for(int i=0;i<10;++i){
        FlatPack& Kit=Stock.YardParts[i];
        const TCHAR* const ID=i==0?TEXT("MooringDetail"):i==9?TEXT("FreightThreshold"):
            ((i-1)%4<2)?TEXT("FreightShutter"):TEXT("PortLighter");
        Kit.MovingRoot=true;
        trim[i].form(ID,&Kit,nullptr,nullptr);
    }
}
'''
    block=patch(block,'    Metal Jambs;\n','')
    block=patch(block,'    Metal Field,Rail;', '''    Metal Field,Rail;
    TArray<Metal> trim;
    trim.SetNum(10);
    Daybreak Port(trim[0]); // Rigid placement basis for the reserve chambers.
    if(Stock&&Stock->YardParts.Num()!=10)return nullptr;
    if(!Stock)outfit(trim.GetData(),Primary,Shuttle,Tender);
    auto baked=[&](int i)->FlatPack*{return Stock?&Stock->YardParts[i]:nullptr;};''')
    for x,key,tag in [('Rooms','0','MooringDetail'),('Body','3+4*i','PortLighter'),('Beam','4+4*i','PortLighter'),('Jambs','9','FreightThreshold')]:
        k='Fix('+x+'.mount('
        start=block.index(k)
        close=block.index(')),',start)
        assert tag in block[start:close]
        block=block[:start]+'Fix(trim['+key+'].mount('+block[start+len(k):close+1]+',baked('+key+')'+block[close+1:]
    write(f,s[:a]+prepare+block+s[b:])

    f="WayfarerNearStations.h"
    write(f,patch(read(f),'int32 TideStart=-1,','''uint64 LastParcel=MAX_uint64;
        int32 SlipPlan=-1;
        int32 TideStart=-1,'''))
    f="WayfarerNearStations.cpp"
    s=patch(read(f),'void shipAhead(Yard&,const FString&);','void shipAhead(Yard&,const FString&,int,int,int);')
    s=patch(s,'    if(G->Handle&&!G->Ready&&!G->Delivery)WFBerth::shipAhead(G->Delivery,Id);','''    if(G->Handle&&!G->Ready&&!G->Delivery){
        G->SlipPlan=(BayIndex+1)*9+(ShuttleBay+1)*3+TenderBay+1;
        WFBerth::shipAhead(G->Delivery,Id,BayIndex,ShuttleBay,TenderBay);
    }''')
    s=patch(s,'    if(G.TideStart>=0){','''    if(G.TideStart>=0){
        if(G.LastParcel==GFrameCounter)return;
        G.LastParcel=GFrameCounter;''')
    s=patch(s,'G.Delivery.Reset();G.Stowed=false;', 'G.Delivery.Reset();G.SlipPlan=-1;G.LastParcel=MAX_uint64;G.Stowed=false;')
    s=patch(s,'''    if(Active!=BayIndex){
        if(auto* R=Groups.Find(TEXT("relay"));R && R->FeederBase>=0 && R->LastBay!=Active)Release(*R);
    }''','''    if(Active!=BayIndex||Out!=ShuttleBay||In!=TenderBay){
        const int Key=(Active+1)*9+(Out+1)*3+In+1;
        if(auto* R=Groups.Find(TEXT("relay")); R &&
           ((R->SlipPlan>=0&&R->SlipPlan!=Key)||
            (R->FeederBase>=0&&R->SlipPlan<0)))Release(*R);
    }''')
    write(f,s)
