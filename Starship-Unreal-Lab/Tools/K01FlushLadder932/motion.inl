// First unseat and slide the skin aft, then bring the folded flights through the bay.
    // The reverse path nests everything before the skin crosses the opening.
    const double Slide=Ease(Ladder,.09,.38),Inset=Ease(Ladder,0,.09);
    const double Cassette=Ease(Ladder,.40,.62),Tilt=9.*Ease(Ladder,.62,.77);
    const FQuat L=Rot(-Tilt);const double Stride=Ease(Ladder,.69,1.)*89.446;
    Put(TEXT("Cover"),FVector(-83.*Slide,7.*Inset,0));
    const FVector Origin(365,FMath::Lerp(-328.,-376.,Cassette),200.);
    for(int i=0;i<4;++i){
        Put(*FString::Printf(TEXT("Flight%d"),i),Origin+L.RotateVector(FVector(0,-i*3.9,-i*Stride)),L);
    }
    auto Strut=[&](FString Id,FVector Seat,FVector Pin,double Scale){
        const FVector Gap=Pin-Seat;
        Put(*Id,Seat,FQuat::FindBetweenNormals(FVector::ForwardVector,Gap.GetSafeNormal()));
        Nodes[RoofAccess::Key(*Id)]->SetRelativeScale3D(FVector(Gap.Size(),Scale,Scale));
    };
    const double BaseYs[]={-306.762,-304.804,-307.409,-305.453};
    for(int i=0;i<4;++i){
        const double XMount=i%2?394.:336.,ZMount=i<2?196.:107.;
        Strut(FString::Printf(TEXT("Standoff%d"),i),FVector(XMount,BaseYs[i],ZMount),
            Origin+L.RotateVector(FVector(XMount-365,0,ZMount-200)),.82);
    }
    const double PinYs[]={-358.588,-358.392,-358.195,-341.829};
    const double Heights[]={220.,247.,274.,300.};
    const double SeatYs[]={-306.486,-304.731,-306.291,-304.534,-306.094,-304.337,-289.728,-287.971};
    for(int i=0;i<4;++i){
        const double Y=PinYs[i]+30.*(1.-Cassette),Z=Heights[i];
        Put(*FString::Printf(TEXT("Step%d"),i),FVector(365,Y,Z),Rot(-91.*Ease(Ladder,.62,.82)));
        for(int side=0;side<2;++side){
            double XPin=side?391.:339.;
            Strut(FString::Printf(TEXT("StepPin%d"),2*i+side),FVector(XPin,SeatYs[2*i+side],Z),FVector(XPin,Y,Z),.58);
        }
    }
    const double Hand=Ease(Ladder,.49,.84);
    Put(TEXT("HandL"),FVector(329,-309,306.6+73.*Hand));Put(TEXT("HandR"),FVector(401,-309,305.37+73.*Hand));

