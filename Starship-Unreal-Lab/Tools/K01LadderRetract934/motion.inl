// Stow the foot flight first. The cassette then enters the shallow recess and the skin closes.
    const double C=Ease(Ladder,.40,.62), Tilt=9.*Ease(Ladder,.62,.77);
    const FQuat L=Rot(-Tilt);
    Put(TEXT("Cover"),FVector(-83.*Ease(Ladder,.09,.38),1.25*Ease(Ladder,0,.09),0));
    const FVector Origin(365,FMath::Lerp(-342.3,-376.,C),200.);
    double Length=0.;
    for(int i=0;i<4;++i){
        if(i)Length+=89.446*Ease(Ladder,.69+.08*(i-1),.84+.08*(i-1));
        const FString Id=FString::Printf(TEXT("Flight%d"),i);
        Put(*Id,Origin+L.RotateVector(FVector(0,-i*FMath::Lerp(2.85,3.9,C),-Length)),L);
        Nodes[RoofAccess::Key(*Id)]->SetRelativeScale3D(FVector(1.,.64,1.));
    }
    auto Strut=[&](FString Id,FVector Seat,FVector Pin,double Width){
        const FVector D=Pin-Seat;
        Put(*Id,Seat,FQuat::FindBetweenNormals(FVector::ForwardVector,D.GetSafeNormal()));
        Nodes[RoofAccess::Key(*Id)]->SetRelativeScale3D(FVector(D.Size(),Width,Width));
    };
    for(int i=0;i<4;++i){
        const double X=i%2?394.:336.,Z=i<2?196.:107.;
        Strut(FString::Printf(TEXT("Standoff%d"),i),FVector(X,-340.7,Z),
            Origin+L.RotateVector(FVector(X-365,0,Z-200)),.82);
    }
    const double OpenY[]={-358.588,-358.392,-358.195,-341.829};
    const double ParkY[]={-344.0,-345.2,-343.5,-329.};
    const double MountY[]={-340.7,-340.7,-336.9,-321.7};
    const double Height[]={220.,247.,274.,300.};
    for(int i=0;i<4;++i){
        const double Y=FMath::Lerp(ParkY[i],OpenY[i],C), Z=Height[i]+(i==0?2.5*(1.-C):0.);
        const double Fold=i==3?41.:i==0?15.:0.;
        Put(*FString::Printf(TEXT("Step%d"),i),FVector(365,Y,Z),Rot(-FMath::Lerp(Fold,91.,Ease(Ladder,.62,.82))));
        for(int j=0;j<2;++j){
            const double X=j?391.:339.;
            Strut(FString::Printf(TEXT("StepPin%d"),2*i+j),FVector(X,MountY[i],Height[i]),FVector(X,Y,Z),.58);
        }
    }
    const double GripTravel=73.*Ease(Ladder,.49,.84);
    for(int i=0;i<2;++i){
        const double X=i?401.:329., RootZ=i?305.37:306.6;
        Put(i?TEXT("HandR"):TEXT("HandL"),FVector(X,-309,RootZ+GripTravel));
        for(int j=0;j<2;++j){
            const double Y=j?-266.:-309., Z=RootZ+(j?6.9:0.);
            Strut(FString::Printf(TEXT("GripStem%d"),2*i+j),FVector(X,Y,Z-3.1),FVector(X,Y,Z+3.25+GripTravel),1.08);
        }
    }
