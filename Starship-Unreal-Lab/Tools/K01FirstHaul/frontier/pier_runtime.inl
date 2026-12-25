// ZG-FRONTIER-HARBOUR-67. Runtime of the pier signals. Game thread only.
// Nothing here owns an object. The parts are not listed in the station's
// insulation, so no station sweep, chart or count sees them; they follow the
// HavenPiers shell instead and are scrapped as soon as it is gone.
struct Head67{
    TWeakObjectPtr<UProceduralMeshComponent> Body;
    TWeakObjectPtr<UMaterialInstanceDynamic> Glass[Aspect67::Lenses];
    Aspect67 State;
    double Stamp=-1.e9;
    float Shown[Aspect67::Lenses]={-1.f,-1.f,-1.f,-1.f,-1.f};
    bool Amber[Aspect67::Lenses]={};
    bool Ask=false;
    int32 Out=-1;
};
struct Post67{
    TWeakObjectPtr<UProceduralMeshComponent> Body;
    TWeakObjectPtr<UMaterialInstanceDynamic> Glass;
    Divider67 State;
    float Shown=-1.f;
    bool Amber=false;
    int32 Out=-1;
};
struct Quay67{
    TWeakObjectPtr<AWayfarerWorld> Owner;
    TWeakObjectPtr<UProceduralMeshComponent> Anchor;
    Head67 Door[3];
    Post67 Post[2];
    FTimerHandle Watch;
    int32 Home=0;
};
static TArray<Quay67>& quays67(){static TArray<Quay67> All;return All;}
// Peak emission of a lens at level 1. The window band of this quay runs at
// 1.77 warm and 0.92 cool in the same material.
static const FLinearColor Cool67(.42f,.80f,.84f),Amber67(1.30f,.55f,.07f);
static void scrap67(Quay67& Q){
    for(Head67& H:Q.Door)if(auto* Body=H.Body.Get())Body->DestroyComponent();
    for(Post67& P:Q.Post)if(auto* Body=P.Body.Get())Body->DestroyComponent();
    if(auto* World=Q.Owner.Get())World->GetWorldTimerManager().ClearTimer(Q.Watch);
}
static void retire67(){
    auto& All=quays67();
    for(int32 i=All.Num()-1;i>=0;--i)if(!All[i].Owner.IsValid()||!All[i].Anchor.IsValid()){
        scrap67(All[i]);All.RemoveAt(i);
    }
}
// Writes a component or a material only when its value changed. Returns
// whether any door is still asked to be on show.
static bool drive67(Quay67& Q,double Now){
    auto* Anchor=Q.Anchor.Get();
    const bool sighted=Anchor&&Anchor->GetNumSections()>0&&Anchor->IsMeshSectionVisible(0);
    bool any=false;
    for(Head67& H:Q.Door){
        H.State.Age=Now-H.Stamp;H.State.Seen=H.Ask;H.State.solve();
        const bool show=H.Ask&&sighted;any|=H.Ask;
        if(int32(show)!=H.Out){
            if(auto* Body=H.Body.Get()){Body->SetVisibility(show);Body->SetHiddenInGame(!show);}
            H.Out=show;
        }
        for(int k=0;k<Aspect67::Lenses;++k){
            if(H.State.Level[k]==H.Shown[k]&&H.State.Warm[k]==H.Amber[k])continue;
            if(auto* Paint=H.Glass[k].Get())
                Paint->SetVectorParameterValue(TEXT("Emission"),(H.State.Warm[k]?Amber67:Cool67)*H.State.Level[k]);
            H.Shown[k]=H.State.Level[k];H.Amber[k]=H.State.Warm[k];
        }
    }
    for(int i=0;i<2;++i){
        Post67& P=Q.Post[i];
        P.State.solve(Q.Door[i].State,Q.Door[i+1].State);
        const bool show=sighted&&(Q.Door[i].Ask||Q.Door[i+1].Ask);
        if(int32(show)!=P.Out){
            if(auto* Body=P.Body.Get()){Body->SetVisibility(show);Body->SetHiddenInGame(!show);}
            P.Out=show;
        }
        if(P.State.Level==P.Shown&&P.State.Warm==P.Amber)continue;
        if(auto* Paint=P.Glass.Get())
            Paint->SetVectorParameterValue(TEXT("Emission"),(P.State.Warm?Amber67:Cool67)*P.State.Level);
        P.Shown=P.State.Level;P.Amber=P.State.Warm;
    }
    return any;
}
// Dead-man watch, twice a second and only while a door is on show. A caller
// that falls silent cannot leave a lamp burning: two seconds without a
// refresh and that door is dark.
static void watch67(){
    retire67();
    const double Now=FPlatformTime::Seconds();
    for(Quay67& Q:quays67())if(!drive67(Q,Now))
        if(auto* World=Q.Owner.Get())World->GetWorldTimerManager().ClearTimer(Q.Watch);
}
// Called by dawn() for the Haven pier row. Piers is the HavenPiers shell
// just mounted; Home is WFLane::HomeBay297() of this build. A rebuilt dock
// replaces the previous set. Everything starts hidden and dark: a client
// that never presents a door never shows this hardware.
static bool harbour67(AWayfarerWorld& Owner,USceneComponent* Base,UMaterialInterface* Stock,UPrimitiveComponent* Piers,int32 Home){
    retire67();
    auto& All=quays67();
    for(int32 i=All.Num()-1;i>=0;--i)if(All[i].Owner.Get()==&Owner){scrap67(All[i]);All.RemoveAt(i);}
    auto* Anchor=Cast<UProceduralMeshComponent>(Piers);
    if(!Anchor||!Base||!Stock||Home<0||Home>2)return false;
    auto coat=[&](const FLinearColor& Tint,float Rough,float Metallic)->UMaterialInstanceDynamic*{
        auto* D=UMaterialInstanceDynamic::Create(Stock,&Owner);
        if(D){
            D->SetVectorParameterValue(TEXT("Tint"),Tint);
            D->SetVectorParameterValue(TEXT("Emission"),FLinearColor::Black);
            D->SetScalarParameterValue(TEXT("Roughness"),Rough);
            D->SetScalarParameterValue(TEXT("Metallic"),Metallic);
        }
        return D;
    };
    auto* Case=coat(FLinearColor(.016f,.020f,.024f),.62f,.20f);
    auto* Steel=coat(FLinearColor(.19f,.21f,.20f),.50f,.55f);
    if(!Case||!Steel)return false;
    Quay67 Q;
    Q.Owner=&Owner;Q.Anchor=Anchor;Q.Home=Home;
    const FVector Sill=AWayfarerWorld::Port(TEXT("haven"));
    auto hang=[&](Metal& Kit,UMaterialInterface** Paint,const FVector& At)->UProceduralMeshComponent*{
        auto* Body=Kit.mount(Owner,Base,Base,Paint,TEXT("PierSignal67"));
        if(!Body)return nullptr;
        Body->SetRelativeLocation(At);
        Body->SetCastShadow(false);
        Body->SetVisibility(false);Body->SetHiddenInGame(true);
        return Body;
    };
    bool ok=true;
    for(int d=0;d<3&&ok;++d){
        Head67& H=Q.Door[d];
        UMaterialInterface* Paint[Count];
        for(int k=0;k<Count;++k)Paint[k]=Steel;
        Paint[Seal]=Case;
        // Unlit, the numeral is pale paint and stays readable; the arrows and
        // the hold bar are smoked glass and say nothing.
        const int Slot[Aspect67::Lenses]={Frost,Glass,Lamp,Edge,Mark};
        for(int k=0;k<Aspect67::Lenses&&ok;++k){
            auto* Lens=coat(k==Aspect67::Numeral?FLinearColor(.56f,.60f,.58f):FLinearColor(.030f,.034f,.036f),.34f,.10f);
            ok=Lens!=nullptr;H.Glass[k]=Lens;Paint[Slot[k]]=Lens;
        }
        if(!ok)break;
        Metal Kit;Signal67 Maker(Kit);Maker.door(d+1);
        H.Body=hang(Kit,Paint,Sill+FVector(0.,doorY67(d+1,Home),0.));
        ok=H.Body.IsValid();
    }
    for(int i=0;i<2&&ok;++i){
        Post67& P=Q.Post[i];
        UMaterialInterface* Paint[Count];
        for(int k=0;k<Count;++k)Paint[k]=Steel;
        Paint[Seal]=Case;
        auto* Lens=coat(FLinearColor(.030f,.034f,.036f),.34f,.10f);
        ok=Lens!=nullptr;P.Glass=Lens;Paint[Lamp]=Lens;
        if(!ok)break;
        Metal Kit;Signal67 Maker(Kit);Maker.post();
        P.Body=hang(Kit,Paint,Sill+FVector(0.,doorY67(i+1,Home),0.));
        ok=P.Body.IsValid();
    }
    if(!ok){scrap67(Q);return false;}
    All.Add(MoveTemp(Q));
    return true;
}
// Door is the painted number 1..3. Flow 0 idle, 1 inbound, 2 outbound.
void present67(AWayfarerWorld& World,int32 Door,int32 Flow,bool Mine,bool Cleared,float Motion,bool Visible,float Dt){
    if(Door<1||Door>3)return;
    retire67();
    const double Now=FPlatformTime::Seconds();
    for(Quay67& Q:quays67()){
        if(Q.Owner.Get()!=&World)continue;
        Head67& H=Q.Door[Door-1];
        H.Ask=Visible;H.Stamp=Now;
        H.State.refresh(Flow,Mine,Cleared,Motion,Visible,double(Dt));
        auto& Clock=World.GetWorldTimerManager();
        if(drive67(Q,Now)&&!Clock.IsTimerActive(Q.Watch))
            Clock.SetTimer(Q.Watch,FTimerDelegate::CreateStatic(&watch67),.5f,true);
        return;
    }
}
// Link lost: every lamp out now, hardware stays where it is.
void dark67(AWayfarerWorld& World){
    retire67();
    for(Quay67& Q:quays67())if(Q.Owner.Get()==&World){
        for(Head67& H:Q.Door)H.Stamp=-1.e9;
        drive67(Q,FPlatformTime::Seconds());
    }
}
// Leaving the shared quay: hardware off show, watch stopped.
void stow67(AWayfarerWorld& World){
    retire67();
    for(Quay67& Q:quays67())if(Q.Owner.Get()==&World){
        for(Head67& H:Q.Door){H.Ask=false;H.Stamp=-1.e9;}
        drive67(Q,FPlatformTime::Seconds());
        World.GetWorldTimerManager().ClearTimer(Q.Watch);
    }
}
// Doors built for this world, 3 when the kit stands, 0 otherwise.
int32 count67(AWayfarerWorld& World){
    for(Quay67& Q:quays67())if(Q.Owner.Get()==&World&&Q.Anchor.IsValid()){
        int32 n=0;for(Head67& H:Q.Door)n+=H.Body.IsValid();
        return n;
    }
    return 0;
}
