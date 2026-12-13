// Assemble the actual destination only, during cruise. The cold-load and
// manual approach paths run exactly the same model through direct submission.
struct Shipyard {
    FlatPack City,Track;
    TAtomic<bool> Done{false};
};
using Yard=TSharedPtr<Shipyard,ESPMode::ThreadSafe>;
static void ashore(const FString& Id,Shipyard& Pieces){
    if(Id==TEXT("relay")){
        {Metal M;ObserverCity C(M);C.build();M.form(TEXT("RelayEquipment"),&Pieces.City,nullptr,nullptr);}
        {Metal Rail;ShipmentArm A(Rail);A.build();Rail.form(TEXT("Mooring"),&Pieces.Track,nullptr,nullptr);}
    }else if(Id==TEXT("meadow")){
        Metal M;WFCultivationArc B(M);B.build();M.form(TEXT("SunHouse"),&Pieces.City,nullptr,nullptr);
    }else if(Id==TEXT("haven")){
        {Metal M;Crown H(M);H.customs();H.station();H.commonDecks();M.form(TEXT("HavenDistrict"),&Pieces.City,nullptr,nullptr);}
        {Metal M;Crown H(M);H.berthHouse();H.headstock(false);M.form(TEXT("HavenPiers"),&Pieces.Track,nullptr,nullptr);}
    }else Pieces.City.Valid=false;
}
void shipAhead(Yard& Out,const FString& Id){
    if(Out)return;
    Out=MakeShared<Shipyard,ESPMode::ThreadSafe>();
    // Cancel by dropping our own reference. No completion callback can attach
    // to another station or touch an owner after world teardown.
    AsyncTask(ENamedThreads::AnyBackgroundThreadNormalTask,[Batch=Out,Id](){
        ashore(Id,*Batch);
        Batch->Done.Store(true);
    });
}
bool underway(const Yard& Build){return Build&&!Build->Done.Load();}
bool usable(const Yard& Build){
    return !Build || (Build->Done.Load()&&Build->City.Valid&&Build->City.Mapped&&Build->Track.Valid);
}
