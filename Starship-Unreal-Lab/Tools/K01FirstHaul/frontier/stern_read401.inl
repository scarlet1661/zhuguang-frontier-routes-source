    if(Op==TEXT("state") && Arg==TEXT("stern401") && Runtime->Cabin && Runtime->Stations){
        auto Report401=Make();
        Report401->SetStringField(TEXT("lcd"),Runtime->Cabin->Text(TEXT("instrument2")));
        Report401->SetStringField(TEXT("main"),Runtime->Cabin->Text(TEXT("instrument0")));
        Report401->SetBoolField(TEXT("seated"),G.Seated&&!G.External);
        Report401->SetBoolField(TEXT("manual"),!F.Cruise&&!F.Docking);
        if(auto* Lens401=Runtime->Cabin->FindComponentByClass<USceneCaptureComponent2D>())
            Report401->SetBoolField(TEXT("lens"),Lens401->IsVisible()&&Lens401->TextureTarget!=nullptr);
        if(auto* Room401=Runtime->Stations->Resolve(TEXT("world/haven/FreightHangar"))){
            const auto& Space401=Room401->GetComponentTransform();
            const auto Local401=Space401.InverseTransformPosition(FVector::ZeroVector)*.01;
            Report401->SetNumberField(TEXT("stop"),Local401.X);
            Report401->SetNumberField(TEXT("y"),Local401.Y);
            Report401->SetNumberField(TEXT("z"),Local401.Z);
            Report401->SetNumberField(TEXT("yaw"),Space401.InverseTransformVectorNoScale(FVector::ForwardVector).Rotation().Yaw);
            Report401->SetNumberField(TEXT("leaf"),Runtime->Stations->FrontGate(TEXT("haven")));
        }
        Packet->SetObjectField(TEXT("stern401"),Report401);
    }
