// Fixed return behind the outer enamel. H24 BoardingFrame81, cm.
// The original return is two triangles. The entire section here lies on the
// outer triangle with corners (-112,335,276),(112,367,262),(-112,417,257).
static void SeatOuterPlate(AActor& Owner,USceneComponent* Beam,UMaterialInterface* Enamel){
    TArray<FVector> V,N; TArray<int32> F;
    TArray<FVector2D> U; TArray<FProcMeshTangent> T;
    auto Tri=[&](FVector A,FVector B,FVector C,FVector Out,double Tone){
        FVector H=((C-A)^(B-A)).GetSafeNormal();
        if((H|Out)<0){Swap(B,C);H=-H;}
        auto X=FMath::Abs(H.X)>.7?FVector(0,1,0):FVector(1,0,0);
        X=(X-H*(X|H)).GetSafeNormal();
        for(auto P:{A,B,C}){
            F.Add(V.Add(P));N.Add(H);U.Add({Tone,.693});T.Emplace(X,false);
        }
    };
    constexpr int Arc=8,Span=2+2*(Arc+1);
    FVector Loop[4][Span];
    // Front lies exactly behind the 3 mm enamel. The back is a rolled return,
    // not part of the sliding leaves. Both corners clear the carrier channel.
    const double Y[4]={358.8,359.17,362.33,362.7};
    const auto Crown=[](double X,double D){return 276.-(X+112.)*(135./4592.)-(D-335.)*(19./82.);};
    for(int I=0;I<4;++I){
        const double In=(I==0||I==3)?.37:0.;
        double X=47.8-In;
        Loop[I][0]=FVector(-X,Y[I],Crown(-X,Y[I]));
        Loop[I][1]=FVector( X,Y[I],Crown( X,Y[I]));
        for(int K=0;K<=Arc;++K){
            const double A=(PI*.5)*K/Arc;
            const double U0=45.6+(2.2-In)*FMath::Cos(A);
            const double H=253.86-(2.2-In)*FMath::Sin(A);
            Loop[I][2+K]={U0,Y[I],H};
            Loop[I][Span-1-K]={-U0,Y[I],H};
        }
    }
    for(int K=0;K<Span;++K){
        int L=(K+1)%Span;
        Tri({0,Y[0],258.},Loop[0][K],Loop[0][L],{0,-1,0},.605);
        Tri({0,Y[3],258.},Loop[3][K],Loop[3][L],{0,1,0},.605);
        // The original single skin closes this surface. No coincident cap.
        if(K==0)continue;
        for(int I=0;I<3;++I){
            auto A=Loop[I][K],B=Loop[I][L],C=Loop[I+1][L],D=Loop[I+1][K];
            const auto Out=FVector(A.X+B.X,0,A.Z+B.Z-516.);
            double Tone=I==1?.602:.862;
            Tri(A,B,C,Out,Tone);Tri(A,C,D,Out,Tone);
        }
    }
    auto* Return=NewObject<UProceduralMeshComponent>(&Owner);
    Owner.AddInstanceComponent(Return);
    Return->SetMobility(EComponentMobility::Movable);Return->SetupAttachment(Beam);
    Return->SetCanEverAffectNavigation(false);Return->SetGenerateOverlapEvents(false);
    Return->SetCollisionEnabled(ECollisionEnabled::NoCollision);Return->SetCastShadow(true);
    Return->SetMaterial(0,Enamel);Return->CreateMeshSection(0,V,F,N,U,TArray<FColor>(),T,false);
    Return->RegisterComponent();
}
