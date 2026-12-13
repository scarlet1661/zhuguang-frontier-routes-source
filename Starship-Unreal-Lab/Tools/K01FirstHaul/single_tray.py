"""One scene component tree per tray at stock / carrier transitions."""

def install(read,write,patch):
    unit='WayfarerCargoPresentation.cpp'
    src=read(unit)
    # LoadingHere excludes other hulls, loose cargo, custom motion tracks and
    # unsupported berths. Keep their carrier creation path intact.
    src=patch(src,'''                Erase(Staging[k]);Staging[k]=nullptr;PreparedKey[k].Empty();''',
'''                // When the fork takes the load the rack stops owning it, but
                // its label, tray, straps, collision and mesh tree can all travel.
                if(Model.LoadingHere() && Model.HasCarrier() && Model.CarrierVisible &&
                   !Carrier && Model.Carrier.Index==k && PreparedKey[k]==Key(Model.Carrier,true)){
                    Carrier=Staging[k];
                    CarrierKey=PreparedKey[k];
                }else Erase(Staging[k]);
                Staging[k]=nullptr;
                PreparedKey[k].Empty();''')
    src=patch(src,'''    if(Model.HasCarrier()){auto K=Key(Model.Carrier,true);''',
'''    // Jobs are booked before the driver turns to the rack. Do not build
    // a second, invisible load at the same address during that interval.
    const bool Staged=Ship && Model.LoadingHere() && !Model.CarrierVisible;
    if(Model.HasCarrier()&&!Staged){auto K=Key(Model.Carrier,true);''')
    write(unit,src)

def observe(hud,patch):
    # The isolated test reader sees IDs of actual collision roots, so a
    # visually identical new pallet cannot pass as a continuation.
    hud=patch(hud,'#include "RHIGPUReadback.h"','#include "RHIGPUReadback.h"\n#include "Components/BoxComponent.h"')
    return patch(hud, '        // Read, never author, the carrier layout.', '''        if(IsValid(Runtime->Cargo.Get())){
            WFData::List Trays;
            TArray<UBoxComponent*> Boxes;
            Runtime->Cargo->GetComponents(Boxes);
            for(auto* Box:Boxes){
                auto* Tray=Box->GetAttachParent();
                if(!Tray || !Box->ComponentHasTag(TEXT("CargoCollision")))continue;
                auto Info=Make({{"root",double(Tray->GetUniqueID())},{"collision",double(Box->GetUniqueID())},
                                {"at",Vector3(FVector3f(Tray->GetRelativeLocation()))},
                                {"active",Box->GetCollisionEnabled()!=ECollisionEnabled::NoCollision}});
                Trays.Add(MakeShared<FJsonValueObject>(Info));
            }
            Packet->SetArrayField(TEXT("palletRoots"),Trays);
        }
        // Read, never author, the carrier layout.''')
