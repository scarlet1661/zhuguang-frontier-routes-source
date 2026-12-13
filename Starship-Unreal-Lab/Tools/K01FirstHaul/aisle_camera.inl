// Both lenses are fixed. Pan from the original loading lane across
    // the fork axis. Keep the contact patch visible during the rack turn.
    const double Row=double(Model.RoverPosition.X)*100.;
    const double Cross=Model.Carrier.Index%2==0?1.:-1.;
    const double Extension=double(Model.ToolTarget.Z)*100.*FMath::Clamp((Model.Retract-.25f)/.75f,0.f,1.f);
    const FVector Arm=Receiving?FVector(-237.*Cross,2437.,173.):FVector(-736,1332,137.);
    const double AtLift=FMath::Clamp((920.-Row)/270.,0.,1.);
    const double InRack=FMath::Clamp((Row-2240.)/320.,0.,1.);
    const double CentreX=InRack*(33.*Cross+Extension*.33);
    const double CentreZ=-89.;
    const FVector CartSpot=Receiving?FVector(CentreX,FMath::Clamp(Row,2010.,2950.),CentreZ):
        FVector(0,FMath::Clamp(Row,514.,2120.),51.+Model.LiftHeight*95.);
    Feed->FOVAngle=Receiving?76.f:(Side?float(43.+13.*AtLift):106.f);
