"""Frame the load on the warehouse feed until it has actually checked in."""
def install(read,write,patch):
    f='WayfarerClientHUD.cpp'
    s=patch(read(f),'            return FString(Cart.FinalReturn()?TEXT("库内归位区")','''            if(Cart.FeedingRack()>0||Runtime->Game->UnpostedAtRack()>0)return FString(TEXT("收货架"));
            return FString(Cart.FinalReturn()?TEXT("库内归位区")''')
    s=patch(s,'    const bool Side=Prime || (Model.Busy()', '''    // The carriage can turn back four seconds before the first tray
    // is seated. Keep the existing crane camera on the moving pallet.
    const bool OnBelt=Model.Busy() && Model.TransferOutbound() && !Model.Received.IsEmpty()
        && (Model.FeedingRack()>0 || Runtime->Game->UnpostedAtRack()>0);
    const bool Side=Prime || OnBelt || (Model.Busy()''')
    s=patch(s,'const bool Receiving=Prime || (Side &&','const bool Receiving=Prime || OnBelt || (Side &&')
    s=patch(s,'''    const double Row=Prime?1750.:double(Model.RoverPosition.X)*100.;
    const double Cross=(Prime||Model.Carrier.Index%2==0)?1.:-1.;''','''    const double Row=OnBelt?100.*Model.InfeedRow(Model.Received.Num()-1):
        (Prime?1750.:double(Model.RoverPosition.X)*100.);
    const double Cross=OnBelt?(Model.Received.Last().Position.Z>0.f?1.:-1.):
        ((Prime||Model.Carrier.Index%2==0)?1.:-1.);
    const double Pan=OnBelt?FMath::Clamp((Row-1750.)/725.,0.,1.):0.;
    const double Follow=Pan*Pan*(3.-2.*Pan);''')
    s=patch(s,'    const double CentreX=InRack*(69.*Cross+Extension*.145);','''    const double InSlot=OnBelt?100.*Model.Received.Last().Position.Z:Extension;
    const double CentreX=FMath::Lerp(InRack*(69.*Cross+InSlot*.145),InSlot,Follow);''')
    s=patch(s,'FVector(CentreX,FMath::Clamp(Row,1530.,2475.),CentreZ)','FVector(CentreX,OnBelt?Row:FMath::Clamp(Row,1530.,2475.),CentreZ)')
    s=patch(s,'Feed->FOVAngle=Receiving?68.f:','Feed->FOVAngle=Receiving?float(68.-36.*Follow):')
    write(f,s)
    f='WayfarerHoldPlan298.h'
    write(f,patch(read(f),'else if(Offload)Message=Moving?TEXT("取货中"):TEXT("待卸");',
                'else if(Offload)Message=Moving&&Stage==Phase::LoadedTrip?TEXT("转运中"):TEXT("待卸");'))
    f='WayfarerWorkbench298.inl'
    k='            if(LiveCart.Waiting)return FString();'
    write(f,patch(read(f),k,'''            if(LiveCart.TransferOutbound()&&LiveCart.FeedingRack()>0)return FString(TEXT("货物上架中"));
'''+k))
