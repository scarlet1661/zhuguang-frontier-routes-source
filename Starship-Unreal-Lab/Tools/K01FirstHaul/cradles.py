"""One carrier per physical load, mechanically driven pawls and crew spaces."""
from pathlib import Path
import hashlib
ART=Path(__file__).resolve().parents[3]/'Starship-Interior/artifacts/gameplay-art/ART-SHIP-K01-interior-detail-v1'
def author(folder,leaf,sha):
    data=(ART/('candidate-firsthaul-'+folder)/leaf).read_bytes()
    if hashlib.sha256(data).hexdigest()!=sha:raise ValueError('Asset changed since intake: '+leaf)
    return data.decode('utf-8-sig')
def apply(read,write,unit,patch,version):
    def file(key):return 'Wayfarer'+key+('' if '.' in key else '.cpp')
    def emit(k,text):write(file(k),text)
    def get(k):return read(file(k))
    def cut(s,a,b,value):
        i=s.index(a)
        return s[:i]+value+s[s.index(b,i):]

    s=get('Cargo.h')
    s=patch(s,'    int BayUnitsOnBoard(int Slot) const;', '''    int BayUnitsOnBoard(int Slot) const;
    // 0 = jaw parked at rail. 1 = runner under compression.
    float Pawl(int Slot) const;
    bool TakingUp() const;
    int ClampedMask() const;''')
    emit('Cargo.h',s)
    s=get('Cargo')
    s=patch(s,'int FWayfarerCargo::BayUnitsOnBoard(int Slot) const','''float FWayfarerCargo::Pawl(int Slot) const{
    if(CustomRig||!Visible.IsValidIndex(Slot)||!BayVisible.IsValidIndex(Slot)||!BayVisible[Slot]||Visible[Slot].Units<=0)return 0;
    if(!Busy()||Jobs[0].Slot!=Slot)return 1;
    if(Outbound){
        // Tines move under the pallet first; open jaws before pickup.
        if(Gripping)return 1.f-FMath::SmoothStep(.154f,.592f,ReturnClock);
        return 1.f;
    }
    // No new timer. Once seated, closing travel overlaps fork withdrawal.
    return Returning?FMath::SmoothStep(.025f,.502f,ReturnClock):1.f;
}
bool FWayfarerCargo::TakingUp() const{
    return !CustomRig&&Busy()&&Returning&&!Outbound&&Pawl(Jobs[0].Slot)<1.f;
}
int FWayfarerCargo::ClampedMask() const{
    int Mask=0;
    for(int k=0;k<Visible.Num()&&k<5;++k)if(Pawl(k)>=1.f)Mask|=(1<<k);
    return Mask;
}
int FWayfarerCargo::BayUnitsOnBoard(int Slot) const''')
    emit('Cargo',s)

    s=get('CargoPresentation')
    s=cut(s,'    for(int J=0;J<Model.Visible.Num();J++){auto K=Key','    // Stock on the dispatch',unit('pallet.inl'))
    s=patch(s,'    if(Model.HasCarrier()&&!Staged){auto K=Key','''    // Do not instantiate an invisible fork load on the outward approach.
    const bool WaitingForGrip=Standard&&Model.TransferOutbound()&&!Model.CarrierVisible;
    if(Model.HasCarrier()&&!Staged&&!WaitingForGrip){auto K=Key''')
    s=patch(s,'}else{Erase(Carrier);Carrier=nullptr;CarrierKey.Empty();}', '''}else if(!(Standard&&Carrier&&Received.Num()<Model.Received.Num())){
        Erase(Carrier);Carrier=nullptr;CarrierKey.Empty();
    }''')
    s=patch(s,'auto C=Visual(Item.Bay,true);C->SetRelativeLocation(Unity(Item.Position));','''auto* C=Standard&&Carrier&&CarrierKey==Key(Item.Bay,true)?Carrier.Get():Visual(Item.Bay,true);
        if(C==Carrier.Get()){Carrier=nullptr;CarrierKey.Empty();}
        C->SetRelativeLocationAndRotation(Unity(Item.Position),FRotator::ZeroRotator);
        Active(C,true);''')
    emit('CargoPresentation',s)
    s=get('CabinPresentation.h')
    s=patch(s,'    TArray<FCargoMountBinding> CargoMountBindings;', '''    TArray<FCargoMountBinding> CargoMountBindings;
    TArray<TWeakObjectPtr<USceneComponent>> TrackStops;''')
    emit('CabinPresentation.h',s)
    s=get('KestrelHelm')
    s=patch(s,'namespace K01WalkOff {','''namespace WFBerth {void FitTrackTools(AActor&,USceneComponent*,TArray<TWeakObjectPtr<USceneComponent>>&);}
namespace K01WalkOff {''')
    # The C02 pack stays immutable/reversible; hide all legacy whole ties.
    s=patch(s,'                    CargoMountBindings.Add({C,CargoSlot,CargoRule,false});','''                    CargoMountBindings.Add({C,CargoSlot,CargoRule,false});
                    if(!TrackStops.Num())WFBerth::FitTrackTools(*this,Rack,TrackStops);''')
    emit('KestrelHelm',s)

    s=get('CabinPresentation')
    s=cut(s,'Moving[J]=Game.Cargo.BayMoving(J);bool TradeOnly','    // Local illumination follows','''Moving[J]=Game.Cargo.BayMoving(J)||
            (Units[J]>0 && Game.Cargo.Pawl(J)<1.f);
        Locked[J]=Installed[J]&&Game.Cargo.Pawl(J)>=1.f;
    }
    for(int j=0;j<TrackStops.Num();++j){
        auto* Cam=TrackStops[j].Get();if(!Cam)continue;
        const int Slot=j/3;
        if(Cam->IsVisible()!=Installed[Slot])Cam->SetVisibility(Installed[Slot],false);
        if(j%3 && Installed[Slot]){
            const double travel=Game.Cargo.Pawl(Slot);
            const double open=1.-travel;
            const FVector pos((j%3==1?-1.:1.)*3.25*open,0.,.56*open);
            if(!Cam->GetRelativeLocation().Equals(pos,.0001))Cam->SetRelativeLocation(pos);
        }
    }
''')
    s=cut(s,'    for(auto& Bind:CargoMountBindings){','    if(auto* Lid=ServiceToolsLid.Get())','')
    emit('CabinPresentation',s)

    s=get('HangarSigns')
    s=patch(s,'Hull->SetCastShadow(!FCString::Strcmp(TagName,TEXT("FreightShutter"))','''Hull->SetCastShadow(!FCString::Strcmp(TagName,TEXT("KestrelHold")) ||
                          !FCString::Strcmp(TagName,TEXT("FreightRunner")) ||
                          !FCString::Strcmp(TagName,TEXT("FreightCam")) ||
                          !FCString::Strcmp(TagName,TEXT("FreightShutter"))''')
    s=patch(s,'struct Shipyard {',author('home-12','home.inl','8e23fdb321dd527be56b9fc2bc599ad0493ce2e83891c96705f488b4fde8a43d')+'\n'+unit('cleats.inl')+'\nstruct Shipyard {')
    emit('HangarSigns',s)
    s=get('GameRuntime')
    s=patch(s,'bool Armed=false,Home=false,Moving=false,Carrying=false,Cart=false,Sit=false,Outer=false;','''int PawlMask=0;
    bool Armed=false,Home=false,Moving=false,Carrying=false,Cart=false,Sit=false,Outer=false;''')
    s=patch(s,'if(Bearing&&!Carrying)One|=Latch;', '''if(Bearing&&!Carrying)One|=Latch;
            if(Busy&&Cart&&C.ClampedMask()!=PawlMask)One|=Latch;''')
    s=patch(s,'Units=Pending;Foot=G.Feet;','PawlMask=C.ClampedMask();Units=Pending;Foot=G.Feet;')
    emit('GameRuntime',s)

    s=get('Workbench298.inl')
    s=patch(s,'    if(C.FinalReturn()){','''    if(C.TakingUp())return TEXT("锁紧托盘");
    if(C.FinalReturn()){''')
    s=patch(s,'case Trip::Grip:return TEXT("正在固定货物");','case Trip::Grip:return TEXT("货叉接手，松开托盘锁");')
    emit('Workbench298.inl',s)
