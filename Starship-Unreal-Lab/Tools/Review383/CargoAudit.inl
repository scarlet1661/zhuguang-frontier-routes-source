// MAIN382 fixed acceptance of production assets; synthetic observer/cargo layout, no saved mutation.
Map Assets382(AWayfarerGameRuntime& R, AWayfarerCharacter& Pilot)
{
    auto& G=*R.Game;auto* PC=Cast<APlayerController>(Pilot.Controller);auto* HUD=PC?Cast<AWayfarerClientHUD>(PC->GetHUD()):nullptr;if(!HUD)return {};
    static int Step=0,Warm=0;static bool Applied=false,Pending=false;static List Images,Metrics;static Map Loaded;static FString Name;static UStaticMeshComponent* Strut=nullptr;
    const bool CPU=FParse::Param(FCommandLine::Get(),TEXT("WayfarerCargo380CPU"));
    auto Need=[&](bool OK,const TCHAR* Why){return Check(Why,OK);};
    auto Result=[&](bool Pass){return Make({{"passed",Pass},{"samples",Images},{"finalState",Clone(G.Session.Data())},{"phase",Phase},{"checks382",Metrics},{"testOnly",true},{"syntheticCargoLayout",true},{"normalSessionUnchanged",Loaded.IsValid()&&Equal(V(Loaded).Data,V(G.Session.Data()).Data)}});};
    auto Count=[&](){int N=0;TArray<UStaticMeshComponent*> Cs;R.Cargo->GetComponents(Cs);for(auto* C:Cs)N+=C->ComponentHasTag(TEXT("CargoLabelGraphic"));return N;};
    auto Inspect=[&](){List Rows;TArray<UStaticMeshComponent*> Cs;R.Cargo->GetComponents(Cs);bool OK=true;
        for(auto* C:Cs)if(C->ComponentHasTag(TEXT("CargoLabelGraphic"))){
            auto* P=C->GetAttachParent();const auto& Data=C->GetCustomPrimitiveData().Data;
            OK&=P&&P->GetAttachParent()&&C->GetCollisionEnabled()==ECollisionEnabled::NoCollision&&!C->CastShadow&&Data.Num()>=4&&C->GetNumMaterials()==1&&C->GetMaterial(0)&&C->GetMaterial(0)->GetName()==TEXT("MI_CargoLabel_Graphic");
            if(P)OK&=C->GetComponentTransform().Equals(C->GetRelativeTransform()*P->GetComponentTransform(),.001);
            Rows.Add(V(Make({{"cell",C->ComponentTags[1].ToString()},{"face",C->ComponentTags[2].ToString()},{"world",C->GetComponentLocation().ToString()},{"relative",C->GetRelativeLocation().ToString()},{"visible",C->IsVisible()},{"asset",C->GetStaticMesh()->GetPathName()},{"uvCount",Data.Num()}})).Data);
        }return Make({{"passed",OK},{"count",Rows.Num()},{"labels",Rows}});
    };
    auto Layout=[&](int Pair){
        R.Cargo->Model.Finish(Loaded);R.Cargo->Apply();
        for(int J=0;J<5;++J){TArray<Map> Cells;
            for(int K=0;K<FWayfarerCargo::BayCapacity[J];++K){
                FString Good;
                if(J==3)Good=Pair==0?(K%4==1?TEXT("ore"):K%4==3?TEXT("parts"):TEXT("food")):(K%4==1?TEXT("water"):TEXT("food"));
                else Good=J==1?TEXT("parts"):J==2?(K%2?TEXT("food"):TEXT("water")):J==4?TEXT("medicine"):TEXT("");
                Cells.Add(Make({{"kind",J==1?"equipment":"supplies"},{"role","contract"},{"label_good",Good},{"label_name",Good.IsEmpty()?TEXT("货物"):WFEconomy::GoodName(Good)}}));
            }
            R.Cargo->Model.Visible[J]=FWayfarerCargo::Profile(Cells,J);R.Cargo->Model.BayVisible[J]=true;
        }
        R.Cargo->Apply();
    };
    auto Strap=[&](bool Candidate){
        TArray<UStaticMeshComponent*> Cs;R.Cargo->GetComponents(Cs);TSet<FString> Ids;int Changed=0;
        TMap<UStaticMeshComponent*,UMaterialInterface*> Other;TMap<UStaticMeshComponent*,FTransform> Poses;
        UMaterialInterface* Original=nullptr;UMaterialInstanceDynamic* Private=nullptr;
        for(auto* C:Cs){UStaticMesh* Mesh=C->GetStaticMesh();if(!Mesh)continue;const FString N=Mesh->GetName();bool Target=false;
            for(int Id=470;Id<=475;++Id)Target|=N.EndsWith(FString::Printf(TEXT("_cpart_%05d"),Id));
            if(!Target){Other.Add(C,C->GetMaterial(0));continue;}
            if(Mesh->GetStaticMaterials().Num()!=1||Mesh->GetMaterial(0)->GetName()!=TEXT("MI_cmat_0004"))return false;
            if(!Original)Original=Mesh->GetMaterial(0);if(Original!=Mesh->GetMaterial(0))return false;
            C->SetMaterial(0,Original);Poses.Add(C,C->GetComponentTransform());Ids.Add(N);Changed++;
        }
        if(Ids.Num()!=6||!Original)return false;
        float OldBroad=0;FLinearColor OldTint;
        if(!Original->GetScalarParameterValue(FMaterialParameterInfo(TEXT("Broad")),OldBroad)||!Original->GetVectorParameterValue(FMaterialParameterInfo(TEXT("Tint")),OldTint))return false;
        if(Candidate){Private=UMaterialInstanceDynamic::Create(Original,&R,TEXT("MI_cmat_0004_S1SecuredStrap_Test383"));if(!Private)return false;
            Private->SetVectorParameterValue(TEXT("Tint"),FLinearColor(.60f,.42f,.14f,1));Private->SetScalarParameterValue(TEXT("Broad"),.12f);
            for(auto& Pair:Poses)Pair.Key->SetMaterial(0,Private);
            for(auto Param:{TEXT("Family"),TEXT("Metallic"),TEXT("Roughness"),TEXT("Stain"),TEXT("Variation"),TEXT("Patterned")}){
                float A=0,B0=0;if(!Original->GetScalarParameterValue(FMaterialParameterInfo(Param),A)||!Private->GetScalarParameterValue(FMaterialParameterInfo(Param),B0)||A!=B0)return false;}
            for(auto Param:{TEXT("Detail"),TEXT("Fabric"),TEXT("Pattern")}){UTexture *A=nullptr,*B0=nullptr;
                if(!Original->GetTextureParameterValue(FMaterialParameterInfo(Param),A)||!Private->GetTextureParameterValue(FMaterialParameterInfo(Param),B0)||A!=B0)return false;}
        }
        for(auto& Pair:Other)if(Pair.Key->GetMaterial(0)!=Pair.Value)return false;
        for(auto& Pair:Poses)if(!Pair.Key->GetComponentTransform().Equals(Pair.Value,.00001)||Pair.Key->GetCollisionEnabled()!=ECollisionEnabled::NoCollision)return false;
        float NowBroad=0;FLinearColor NowTint;Original->GetScalarParameterValue(FMaterialParameterInfo(TEXT("Broad")),NowBroad);Original->GetVectorParameterValue(FMaterialParameterInfo(TEXT("Tint")),NowTint);
        if(OldBroad!=NowBroad||OldTint!=NowTint)return false;
        Metrics.Add(V(Make({{"step",Step},{"candidate",Candidate},{"uniqueStrapAssets",Ids.Num()},{"strapComponents",Changed},{"untouchedOtherComponents",Other.Num()},{"sharedMaterialUnchanged",true},{"unchangedScalarsAndTextures",true},{"originalTint",OldTint.ToString()},{"originalBroad",OldBroad}})).Data);return true;
    };
    if(!ActionsDone){
        if(!Need(Phase==110&&I(G.Session.Data(),"credits")==919,TEXT("review383 isolated six straps")))return Result(false);
        if(!Need(HUD->ClickAuditButton(TEXT("title:resume")),TEXT("review382 real title resume")))return Result(false);
        auto* LabelMat=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/Wayfarer/Runtime/CargoLabels/MI_CargoLabel_Graphic.MI_CargoLabel_Graphic"));
        auto* LabelP2=LoadObject<UStaticMesh>(nullptr,TEXT("/Game/Wayfarer/Runtime/CargoLabels/SM_CargoLabel_P2.SM_CargoLabel_P2"));
        auto* LabelP3=LoadObject<UStaticMesh>(nullptr,TEXT("/Game/Wayfarer/Runtime/CargoLabels/SM_CargoLabel_P3.SM_CargoLabel_P3"));
        Metrics.Add(V(Make({{"materialLoaded",LabelMat!=nullptr},{"p2Loaded",LabelP2!=nullptr},{"p3Loaded",LabelP3!=nullptr}})).Data);
        if(!Need(LabelMat&&LabelP2&&LabelP3,TEXT("review382 cooked label assets available")))return Result(false);
        if(Pilot.Seated)Pilot.ToggleSeat();Pilot.SetExternal(false);Pilot.SetActorTickEnabled(false);G.SetPresentationView(false,false);R.RefreshInput();Loaded=Clone(G.Session.Data());
        // Same public transfer model and adapter used by real loading/unloading; synthetic maps only.
        auto Empty=Clone(Loaded);Set(Empty,"stage","available");Set(Empty,"loaded",0);auto E=M(Empty,"economy");Set(E,"ledger",List{});
        for(const auto& Good:WFEconomy::Goods(E)){Set(M(E,"hold")->GetObjectField(Good),"units",0);Set(M(E,"hold")->GetObjectField(Good),"cost",0);}
        auto Full=Clone(Empty);Set(M(M(M(Full,"economy"),"hold"),"ore"),"units",8);
        R.Cargo->Model.Finish(Empty);R.Cargo->Apply();const int Base=R.Cargo->GetComponents().Num();
        R.Cargo->Enqueue(Empty,Full);bool Carried=false;for(int T=0;T<9000&&R.Cargo->Model.Busy();++T){R.Cargo->Advance(.02f,true);Carried|=R.Cargo->Model.CarrierVisible;if(!B(Inspect(),"passed"))return Result(false);}
        Metrics.Add(V(Make({{"carried",Carried},{"busy",R.Cargo->Model.Busy()},{"loadingLabels",Count()},{"loadingSnapshot",Inspect()}})).Data);
        if(!Need(Carried&&!R.Cargo->Model.Busy()&&Count()==32,TEXT("review382 loading: 8 cases follow native carrier and bay")))return Result(false);
        R.Cargo->Enqueue(Full,Empty);for(int T=0;T<9000&&R.Cargo->Model.Busy();++T){R.Cargo->Advance(.02f,true);if(!B(Inspect(),"passed"))return Result(false);}
        if(!Need(!R.Cargo->Model.Busy()&&R.Cargo->Model.Received.Num()>0&&Count()==32,TEXT("review382 unload: labels follow received cases")))return Result(false);
        R.Cargo->ClearWarehouse();R.Cargo->Model.Finish(Empty);R.Cargo->Apply();
        if(!Need(Count()==0&&R.Cargo->GetComponents().Num()==Base,TEXT("review382 cleanup no label or widget residue")))return Result(false);
        Metrics.Add(V(Make({{"loadingUnloading",true},{"cleanup",true},{"componentsBaseline",Base},{"sessionUnchanged",Equal(V(Loaded).Data,V(G.Session.Data()).Data)}})).Data);
        for(TActorIterator<AActor> It(R.GetWorld());It;++It){TArray<UStaticMeshComponent*> Cs;It->GetComponents(Cs);for(auto* C:Cs)if(C->GetStaticMesh()&&C->GetStaticMesh()->GetPathName()==TEXT("/Game/Wayfarer/Meshes/batch_010_part_01838.batch_010_part_01838"))Strut=C;}
        if(!Need(Strut&&Strut->GetStaticMesh()->GetRenderData()&&Strut->GetStaticMesh()->GetRenderData()->LODResources[0].GetNumTriangles()==142&&Strut->GetStaticMesh()->GetRenderData()->LODResources[0].VertexBuffers.StaticMeshVertexBuffer.GetNumTexCoords()==2&&Strut->GetMaterial(0)->GetName()==TEXT("MI_mat_0202")&&Strut->GetCollisionEnabled()==ECollisionEnabled::NoCollision,TEXT("review382 permanent C-prime 142 triangles two UV original slot collision")))return Result(false);
        ActionsDone=true;return {};
    }
    if(!Applied){Layout(Step<2?0:1);if(!Need(Strap(Step%2==1),TEXT("review383 exact six strap assets private MID preserves other components")))return Result(false);const TCHAR* Names[]={TEXT("ore-parts-baseline"),TEXT("ore-parts-strap"),TEXT("water-food-baseline"),TEXT("water-food-strap")};Name=Names[Step];Applied=true;Warm=0;}
    R.Cabin->Apply(G,0,R.Ship->GetExtension());R.RefreshInput();
    const FTransform Ship=R.Ship->GetActorTransform();const FVector Local=FVector(-200,30,166);
    Pilot.Camera->bUsePawnControlRotation=false;Pilot.Camera->SetWorldLocationAndRotation(Ship.TransformPosition(Local),Ship.TransformRotation(FRotator(-2.7261769,-176.0995062,0).Quaternion()));Pilot.Camera->SetFieldOfView(76);
    if(CPU){auto Info=Inspect();Metrics.Add(V(Info).Data);if(!Need(B(Info,"passed")&&I(Info,"count")==104,TEXT("review382 native assets, all mounts and material in packaged NullRHI")))return Result(false);R.Cargo->Model.Finish(Loaded);R.Cargo->Apply();return Result(true);}
    if(++Warm<90)return {};
    if(!Pending){auto Info=Inspect();if(!Need(B(Info,"passed")&&I(Info,"count")==104&&Equal(V(Loaded).Data,V(G.Session.Data()).Data),TEXT("review382 graphic invariants and session preserved")))return Result(false);
        Images.Add(V(Make({{"file",Name+TEXT(".png")},{"state",Clone(G.Session.Data())},{"firstScreen",false},{"labels",Info},{"cameraLocal",Local.ToString()},{"cameraWorld",Pilot.Camera->GetComponentLocation().ToString()},{"rotation",Pilot.Camera->GetComponentRotation().ToString()},{"fov",76},{"sameF12",true}})).Data);
        ShotPath=Directory/(Name+TEXT(".png"));FScreenshotRequest::RequestScreenshot(ShotPath,true,false);Pending=true;return {};
    }
    if(IFileManager::Get().FileSize(*ShotPath)<=1024){if(Warm<300)return {};Need(false,TEXT("review382 screenshot timeout"));return Result(false);}
    if(Step==3){R.Cargo->Model.Finish(Loaded);R.Cargo->Apply();return Result(true);}++Step;Applied=Pending=false;return {};
}
