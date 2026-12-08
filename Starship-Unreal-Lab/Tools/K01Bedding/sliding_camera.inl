    if(FParse::Param(FCommandLine::Get(),TEXT("WayfarerDistribution725"))){
        static TWeakObjectPtr<AActor> Leaves[4];
        static FVector Base[4];
        static Map Nearby;
        static bool Ready=false;
        if(!ActionsDone){
            if(!Need(HUD->ClickAuditButton(TEXT("title:resume")),TEXT("normal saved entry")))return Result(false);
            if(Pilot.Seated)Pilot.ToggleSeat();
            Pilot.SetExternal(false);Pilot.SetActorTickEnabled(false);
            G.SetPresentationView(false,false);R.RefreshInput();Loaded=Clone(G.Session.Data());
            Layout(0);ActionsDone=true;Ready=false;return {};
        }
        R.Cabin->Apply(G,0,R.Ship->GetExtension());R.RefreshInput();
        const auto Ship=R.Ship->GetActorTransform();
        const TCHAR* Moving[]={TEXT("part_00151"),TEXT("part_01300"),TEXT("part_00149"),TEXT("part_01299")};
        const TCHAR* Retired[]={TEXT("part_00204"),TEXT("part_00205"),TEXT("part_01401"),TEXT("part_01402"),TEXT("part_01403"),TEXT("part_01404"),TEXT("part_01405"),TEXT("part_01406"),TEXT("part_01407"),TEXT("part_01408")};
        if(!Ready){
            for(auto& A:Leaves)A.Reset();
            Nearby=Make({});
            for(TActorIterator<AActor> It(R.GetWorld());It;++It){
                AActor* A=*It;
                for(auto Id:Retired)if(A->ActorHasTag(FName(Id)))A->SetActorHiddenInGame(true);
                for(int32 I=0;I<4;++I)if(A->ActorHasTag(FName(Moving[I]))){
                    Leaves[I]=A;Base[I]=Ship.InverseTransformPosition(A->GetActorLocation());
                    A->GetRootComponent()->SetMobility(EComponentMobility::Movable);
                }
                TInlineComponentArray<UPrimitiveComponent*> Cs(A);
                for(UPrimitiveComponent* C:Cs){
                    const FVector P=Ship.InverseTransformPosition(C->Bounds.Origin);
                    if(P.X<135||P.X>200||P.Y<-190||P.Y>-162||P.Z<37||P.Z>53)continue;
                    const FString Key=A->GetName()+TEXT("/")+C->GetName();
                    Nearby->SetStringField(Key,P.ToString());
                    auto* MC=Cast<UStaticMeshComponent>(C);
                    FString Description=Key;
                    if(MC&&MC->GetStaticMesh())Description+=MC->GetStaticMesh()->GetName();
                    if(Description.Contains(TEXT("Sign"))||Description.Contains(TEXT("Placard"))||Description.Contains(TEXT("Decal"))||Description.Contains(TEXT("Label"))||Description.Contains(TEXT("TextRender")))
                        C->SetVisibility(false,true);
                }
            }
            for(int32 I=0;I<4;++I)if(!Need(Leaves[I].IsValid(),TEXT("moving cabinet assembly present")))return Result(false);
            Ready=true;
        }
        const TCHAR* Names[]={TEXT("closed.png"),TEXT("left-mid.png"),TEXT("left-open.png"),TEXT("right-open.png"),TEXT("aisle.png"),TEXT("track.png")};
        const double L[]={0,42,98,0,0,67},H[]={0,0,0,-98,0,0};
        const int32 Prior=FMath::Max(0,Step-1);
        const double T=FMath::Clamp(double(Warm)/35.0,0.,1.);
        const double Q=T*T*(3.-2.*T);
        const double LX=FMath::Lerp(L[Prior],L[Step],Q);
        const double RX=FMath::Lerp(H[Prior],H[Step],Q);
        for(int32 I=0;I<4;++I){
            AActor* A=Leaves[I].Get();
            if(!Need(A!=nullptr,TEXT("moving door remains attached")))return Result(false);
            const FVector Goal=Base[I]+FVector(I<2?LX:RX,0,0);
            A->SetActorLocation(Ship.TransformPosition(Goal));
            if(!Need(Ship.InverseTransformPosition(A->GetActorLocation()).Equals(Goal,.05),TEXT("door and pull track displacement")))return Result(false);
        }
        const FVector Eye=Step==4?FVector(0,15,160):Step==5?FVector(311,-95,76):FVector(249,-16,119);
        const FVector Aim=Step==4?FVector(210,-234,98):Step==5?FVector(259,-187,34):FVector(228,-178,38);
        const FRotator Angle=(Aim-Eye).Rotation();
        Pilot.Camera->bUsePawnControlRotation=false;
        Pilot.Camera->SetWorldLocationAndRotation(Ship.TransformPosition(Eye),Ship.TransformRotation(Angle.Quaternion()));
        Pilot.Camera->SetFieldOfView(76);
        if(++Warm<72)return {};
        if(!Pending){
            Map Parts=Make({});
            const TCHAR* Ids[]={TEXT("part_00146"),TEXT("part_00150"),TEXT("part_00148"),TEXT("part_00151"),TEXT("part_01300"),TEXT("part_00149"),TEXT("part_01299")};
            for(TActorIterator<AActor> It(R.GetWorld());It;++It)for(auto Id:Ids)if(It->ActorHasTag(FName(Id))){
                auto* C=Cast<UStaticMeshComponent>(It->GetRootComponent());
                if(C&&C->IsVisible()&&!It->IsHidden()&&C->GetStaticMesh()&&C->GetStaticMesh()->GetRenderData())
                    Parts->SetNumberField(Id,C->GetStaticMesh()->GetRenderData()->LODResources[0].GetNumTriangles());
            }
            Name=Names[Step];
            Images.Add(V(Make({{"file",Name},{"cameraLocal",Eye.ToString()},{"rotation",Angle.ToString()},{"fov",76},{"leftCm",LX},{"rightCm",RX},{"parts",Parts},{"nearby",Nearby}})).Data);
            ShotPath=Directory/Name;FScreenshotRequest::RequestScreenshot(ShotPath,true,false);Pending=true;return {};
        }
        if(IFileManager::Get().FileSize(*ShotPath)<=1024)return {};
        if(++Step==UE_ARRAY_COUNT(Names)){auto Receipt=Result(true);Set(Receipt,"normalEntry",true);return Receipt;}
        Warm=0;Pending=false;return {};
    }
