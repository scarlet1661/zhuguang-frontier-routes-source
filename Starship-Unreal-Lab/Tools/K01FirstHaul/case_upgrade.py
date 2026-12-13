"""Fit closed reusable transport skins to K01 crates.
Keep cargo identity, actor graph, collision, cradle and per-case webbing at their datums.
"""
def install(read,write,unit,patch,version):
    name='WayfarerCargoPresentation.cpp'
    base=read(name)
    where='Ship=Mechanisms;auto Slots=A(M(Data,"motion"),"cargoSlots");'
    base=patch(base,where,"""if(Mechanisms){
        for(int Tier:{1,4}){
            const FString Product=FString::Printf(TEXT("SM_Insulated%d"),Tier);
            const FString Package=FString(TEXT("/Game/FirstHaulPress/"))+Product+TEXT(".")+Product;
            auto* Mould=LoadObject<UStaticMesh>(nullptr,*Package);
            if(!Mould||Mould->GetStaticMaterials().Num()!=1||!Mould->GetMaterial(0)||
               Mould->GetMaterial(0)->GetName()!=TEXT("M_Freight")){
                UE_LOG(LogTemp,Error,TEXT("Missing K01 packing mould: %s"),*Package);
                return false;
            }
            const double HalfY=Tier==4?55.75:27.,H=Tier==4?103.5:50.;
            const auto Test=Mould->GetBoundingBox();
            if(!Test.Min.Equals(FVector(-25.,-HalfY,0.),.01)||!Test.Max.Equals(FVector(25.,HalfY,H),.01)){
                UE_LOG(LogTemp,Error,TEXT("K01 packing envelope changed: %s"),*Package);
                return false;
            }
            Meshes.AddUnique(Mould);ByAsset.Add(Product,Mould);
        }
    }
    """+where)
    old='for(auto V:A(Data,"models")){auto D=V->AsObject();if(S(D,"sourcePath").StartsWith(Prefix))AddMesh(D,Parent,FTransform(Vector(A(D,"origin"))));}'
    base=patch(base,old,"""
        const bool NewPress=Ship && !Model.UsesCustomRig() && (Case.Units==1||Case.Units==4);
        const double HalfDepth=Case.Units==1?27.:55.75;
        const double Height=Case.Units==1?50.:103.5;
        for(auto V:A(Data,"models")){
            const auto D=V->AsObject();
            const FString FullPath=S(D,"sourcePath");
            if(!FullPath.StartsWith(Prefix))continue;
            const FVector Pivot=Vector(A(D,"origin"));
            if(!NewPress || S(D,"kind")!=TEXT("visual")){
                AddMesh(D,Parent,FTransform(Pivot));continue;
            }
            if(FullPath.EndsWith(TEXT("/Package00"))){
                // The stock box is the insulated inner case, bottom origin.
                const FVector Reduce(.88,1.-2.65/HalfDepth,1.-5.5/Height);
                AddMesh(D,Parent,FTransform(FQuat::Identity,FVector(0.,0.,2.35),Reduce));continue;
            }
            // Do not carry the unrelated cube handles & trim through the
            // outer shell. Only the old webbing lies beyond the shell.
            const auto Bottom=Vector(A(D,"boundsMin")),Top=Vector(A(D,"boundsMax"));
            if(Bottom.Z>Height || Top.Y<-HalfDepth || Bottom.Y>HalfDepth){
                if(FMath::Abs(Pivot.X)>14. && FMath::Abs(Pivot.X)<18.)AddMesh(D,Parent,FTransform(Pivot));
            }
        }
        if(NewPress){
            auto* Shell=NewObject<UStaticMeshComponent>(this);
            AddInstanceComponent(Shell);
            Shell->SetupAttachment(Parent);
            Shell->SetMobility(EComponentMobility::Movable);
            Shell->SetRelativeTransform(FTransform::Identity);
            Shell->SetStaticMesh(ByAsset.FindChecked(Case.Units==4?TEXT("SM_Insulated4"):TEXT("SM_Insulated1")));
            Shell->SetCollisionEnabled(ECollisionEnabled::NoCollision);
            Shell->SetGenerateOverlapEvents(false);
            Shell->SetCanEverAffectNavigation(false);
            Shell->SetCastShadow(true);
            Shell->RegisterComponent();
        }
        """)
    write(name,base)
