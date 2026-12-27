// The maintenance reticle and both UI cameras register against this face.
// The editor never receives a reference it can use to change a live cartridge.
constexpr double FasciaX351=-940.41;
constexpr double FasciaZ351=68.;
bool View351(AActor& owner,Mesh** rails,FTransform& frame,FVector* face,int* installed){
    for(auto& bank:Racks){
        if(bank.Cabin.Get()!=&owner)continue;
        auto* root=bank.Rail[0].Get();
        auto* base=root?root->GetAttachParent():nullptr;
        if(!base)return false;
        frame=base->GetComponentTransform();
        for(int j=0;j<3;++j){
            auto* part=bank.Rail[j].Get();
            if(!part||part->GetAttachParent()!=base||bank.Installed[j]<0)return false;
            rails[j]=part;
            installed[j]=bank.Installed[j];
            face[j]=FVector(FasciaX351,CentreY[j],FasciaZ351);
        }
        return true;
    }
    return false;
}
bool Proof351(AActor& owner,Mesh& copy,int type){
    if(!copy.GetWorld()||owner.GetWorld()==copy.GetWorld()||type<0||(type>=ZGBus::Total&&(type<13||type>16)))return false;
    for(auto& bank:Racks)if(bank.Cabin.Get()==&owner)return bank.draw(copy,type);
    return false;
}
// Sample cups, lid and display are spawned after the first purchase.
// Report the instance for each current place, never a cached attachment list.
int Instruments351(AActor& owner,Mesh** actual,int* code){
    for(auto& bank:Racks)if(bank.Cabin.Get()==&owner){
        for(int i=0;i<17;++i){
            actual[i]=bank.Kit[i].Piece.Get();
            code[i]=actual[i]&&actual[i]->IsVisible()?bank.Kit[i].Part:-1;
        }
        return bank.Hardware;
    }
    return -1;
}
