const auto after363=Partner::read(Replay);
                if(I(Entry,"op")==ZGCharter::Expand){
                    const int station366=ZGCharter::origin(after363.Plan.Lane);
                    if(trail363->First366[station366]!=-1)return false;
                    trail363->First366[station366]=I(Entry,"at");
                }