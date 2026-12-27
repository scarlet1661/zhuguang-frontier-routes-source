const bool K01Post=RobotBody&&!CabinConfigured&&
        (WantedStation==TEXT("engineering")||WantedStation==TEXT("cargo"));
    if(K01Post){
        // Only a real mechanical fault requires the tool. Counting cargo
        // and relaying traffic use the optical mast, never a phantom lever.
        const bool Count=WantedStation==TEXT("cargo");
        const bool Mechanical=!Count&&WFCold::Broken(G.Session.Data());
        bool Arrived=false;
        if(Count){
            FVector Panel;
            if(!Runtime->Cabin||!Runtime->Cabin->ScreenPoint(WantedStation,Panel)){FreezePresentation();return;}
            const FVector Stand(-310,0,0);
            Arrived=AdvanceAtService(Dt,Stand,Panel,(Panel-Stand).Rotation().Yaw,false,false,TEXT("cargo"));
        }else{
            Arrived=AdvanceToDriveConsole(Dt,Bench.Work>0.&&!Mechanical,Mechanical);
        }
        const bool Deployed=Mechanical?Bench.Work>=.999999:Bench.Observe>=.999999;
        Attendance={WantedStation,Arrived&&Deployed&&!Bench.Releasing&&!Yielding&&!Blocked,Blocked||Yielding};
    }else if(PumpPose){