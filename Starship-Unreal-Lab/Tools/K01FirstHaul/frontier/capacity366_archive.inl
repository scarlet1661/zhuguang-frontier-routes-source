    TArray<ZGCapacity366::Window> Windows366;
    int First366[3]={-1,-1,-1};
    bool balanced366(const ZGCharter::Book& b)const{
        int produced=0,paid=0;
        for(int station=0;station<3;++station){
            const bool built=First366[station]>=0;
            if(built!=((b.Built&(1<<station))!=0))return false;
            if(built)paid+=ZGCharter::Injection;
            for(const auto& w:Windows366)produced+=w.Line[station].Made;
        }
        return produced==b.Extra&&paid==All.Plant;
    }