"""One furnished cabin, graded by the active hold. No new tick or save format."""
def install(read,write,unit,patch,version):
    h='WayfarerCabinPresentation.h'
    key='TWeakObjectPtr<UStaticMeshComponent> KestrelFrontPane;'
    write(h,patch(read(h),key,key+"""
    TWeakObjectPtr<UMaterialInstanceDynamic> FreightBar[4];
    TWeakObjectPtr<class UPointLightComponent> FreightWash[4];
    int8 FreightPhase[4]={-1,-1,-1,-1};
"""))
    n='WayfarerCabinPresentation.cpp'
    src=patch(read(n),'#include "Components/LightComponent.h"','#include "Components/LightComponent.h"\n#include "Components/PointLightComponent.h"')
    key='for(const auto& Id:WFFreightArt::Retired())HiddenLabels.Add(Id);'
    src=patch(src,key,key+"""
    // The ordinary Kestrel's dedicated cabin actor owns these. The alternate
    // vessel path uses InitializeVesselInstruments and never sees this kit.
    {
        UStaticMesh* Coat=LoadObject<UStaticMesh>(nullptr,TEXT("/Game/FirstHaulCoat/SM_Watchcoat.SM_Watchcoat"));
        UStaticMesh* Hold=LoadObject<UStaticMesh>(nullptr,TEXT("/Game/FirstHaulDeck/SM_FreightRoom.SM_FreightRoom"));
        UStaticMesh* Rail=LoadObject<UStaticMesh>(nullptr,TEXT("/Game/FirstHaulDeck/SM_HatchBar.SM_HatchBar"));
        if(!Coat||!Hold||!Rail||!Coat->GetMaterial(0)||!Hold->GetMaterial(0)||!Rail->GetMaterial(0)||
           Coat->GetMaterial(0)->GetName()!=TEXT("M_Mariner")||Hold->GetMaterial(0)->GetName()!=TEXT("M_Dockwork")||
           Rail->GetMaterial(0)!=Hold->GetMaterial(0)){UE_LOG(LogTemp,Error,TEXT("First-haul cabin trim missing"));return false;}
        auto Dress=[&](UStaticMesh* Shape,FVector P,double Heading,bool Shadow){
            Assets.AddUnique(Shape);
            auto* Piece=NewObject<UStaticMeshComponent>(this);
            AddInstanceComponent(Piece);
            Piece->SetMobility(EComponentMobility::Movable);
            Piece->SetupAttachment(RootComponent);
            Piece->SetStaticMesh(Shape);
            Piece->SetRelativeLocationAndRotation(P,FRotator(0,Heading,0));
            Piece->bUseDefaultCollision=false;
            Piece->SetCollisionEnabled(ECollisionEnabled::NoCollision);
            Piece->SetGenerateOverlapEvents(false);
            Piece->SetCanEverAffectNavigation(false);
            Piece->SetCastShadow(Shadow);
            Piece->RegisterComponent();
            return Piece;
        };
        Dress(Coat,FVector(403.52,181.5,178.702),0.,true);
        for(int Base:{2382,2394}) for(int Row=0;Row<3;++Row)for(int Half=0;Half<2;++Half){
            const auto Id=FString::Printf(TEXT("part_%05d"),Base+Row*3+Half);
            if(!Actors.Contains(Id)||!ById.Contains(Id)){UE_LOG(LogTemp,Error,TEXT("Missing room return %s"),*Id);return false;}
            HiddenLabels.Add(Id);
        }
        Dress(Hold,FVector::ZeroVector,0.,false);
        for(int Port=0;Port<4;Port++){
            const double Side=Port%2?1.:-1.;
            const double X=Port<2?-320.:-640.;
            auto* Strip=Dress(Rail,FVector(X,Side*295.75,211.),Side<0?180.:0.,false);
            FreightBar[Port]=Strip->CreateDynamicMaterialInstance(0);
            if(!FreightBar[Port].IsValid())return false;
            UPointLightComponent* Pool=NewObject<UPointLightComponent>(this);
            AddInstanceComponent(Pool);Pool->SetupAttachment(RootComponent);
            Pool->SetMobility(EComponentMobility::Movable);Pool->bUseInverseSquaredFalloff=false;
            Pool->SetRelativeLocation(FVector(X,Side*277.,205.));
            Pool->SetAttenuationRadius(231.f);Pool->SetSourceRadius(7.f);
            Pool->SetSourceLength(55.f);Pool->SetIntensity(0.f);
            Pool->SetCastShadows(false);Pool->SetSpecularScale(.42f);
            Pool->RegisterComponent();
            FreightWash[Port]=Pool;
        }
    }""")
    key='for(auto& Bind:CargoMountBindings){'
    src=patch(src,key,"""
    // Local illumination follows physical pallet motion. Reserve the night
    // channel for the display wall with no tray in the unmodified hull.
    for(int Port=0;Port<4;Port++){
        const int Primary=Port==2?3:Port;
        const int Upper=Port==0?2:4;
        const bool Travelling=Port<3 && (Moving[Primary]||(Port<2&&Moving[Upper]));
        const bool Latched=Port<3 && (Locked[Primary]||(Port<2&&Locked[Upper]));
        const int8 State=Game.EmergencyLighting()?3:Travelling?2:Latched?1:0;
        if(State==FreightPhase[Port])continue;
        const FLinearColor Hue=State==3?FLinearColor(1.f,.18f,.046f):
            State==2?FLinearColor(1.f,.54f,.17f):
            State==1?FLinearColor(.57f,.98f,.84f):FLinearColor(.71f,.81f,1.f);
        if(auto* BarMID=FreightBar[Port].Get())BarMID->SetVectorParameterValue(TEXT("Pilot"),Hue*(State==2?6.2f:State==1?3.4f:1.04f));
        if(auto* Pool=FreightWash[Port].Get()){
            Pool->SetLightColor(Hue,false);
            Pool->SetIntensity(State==2?3.52f:State==1?1.78f:State==3?1.2f:.94f);
        }
        FreightPhase[Port]=State;
    }
    """+key)
    write(n,src)
    h='WayfarerCargoPresentation.h'
    key='UPROPERTY(Transient) TObjectPtr<UMaterialInstanceDynamic> SecuredStrapMaterial;'
    write(h,patch(read(h),key,key+'\n    UPROPERTY(Transient) TArray<TObjectPtr<UMaterialInstanceDynamic>> StockTones;'))
    n='WayfarerCargoPresentation.cpp'
    key='Ship=Mechanisms;auto Slots=A(M(Data,"motion"),"cargoSlots");'
    src=patch(read(n),key,"""
    if(Mechanisms){
        UMaterialInterface* Lacquer=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/FirstHaulDeck/M_Issue.M_Issue"));
        if(!Lacquer)return false;
        StockTones.Reset(5);
        auto TintLot=[&](FLinearColor Mould,FLinearColor Cuff){
            auto* Pigment=UMaterialInstanceDynamic::Create(Lacquer,this);
            Pigment->SetVectorParameterValue(TEXT("Mould"),Mould);
            Pigment->SetVectorParameterValue(TEXT("Cuff"),Cuff);
            StockTones.Add(Pigment);
        };
        TintLot(FLinearColor::White,FLinearColor::White);
        TintLot(FLinearColor(.47f,.73f,.91f),FLinearColor(.19f,.48f,.75f)); // water
        TintLot(FLinearColor(.94f,.78f,.495f),FLinearColor(.67f,.39f,.143f)); // dry food
        TintLot(FLinearColor(1.f,1.06f,1.08f),FLinearColor(.81f,.245f,.144f)); // medical
        TintLot(FLinearColor(.665f,.743f,.628f),FLinearColor(.348f,.55f,.425f)); // spares
    }
    """+key)
    key='Shell->SetCollisionEnabled(ECollisionEnabled::NoCollision);'
    src=patch(src,key,"""
    const auto& ManifestGood=Case.Role==TEXT("trade")?Case.Good:Case.ContentGood;
    const int32 Lot=Case.Units==4?0:ManifestGood==TEXT("water")?1:ManifestGood==TEXT("food")?2:
         ManifestGood==TEXT("medicine")?3:ManifestGood==TEXT("parts")?4:0;
    Shell->SetMaterial(0,StockTones[Lot]);
    """+key)
    write(n,src)
