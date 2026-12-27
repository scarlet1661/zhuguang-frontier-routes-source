if(!ZGRegion::advance(x,requested,a))return false;
    if(trail363&&requested%4==0){
        const ZGCharter::Book before366=Has(E,"charter")?Partner::read(E):ZGCharter::Book{};
        const auto base366=a;
        auto sample366=ZGCapacity366::beforeStep(x,before366);
        if(!Partner::tick(E,x,a))return false;
        const ZGCharter::Book after366=Has(E,"charter")?Partner::read(E):ZGCharter::Book{};
        if(!ZGCapacity366::finish(sample366,base366,a,after366,before366.Extra))return false;
        trail363->Windows366.Add(sample366);
    }else if(!Partner::tick(E,x,a))return false;