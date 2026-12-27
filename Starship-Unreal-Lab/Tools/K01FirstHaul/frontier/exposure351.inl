// Two exposures from the existing cutaway. Only the three controller inserts
// can change for a quotation. All cabin fittings retain their installed pose.
FPass Face351,Deck351;
UDirectionalLightComponent* Reading351=nullptr;
FVector2D Targets351[3],Locator351;
int Draft351=-1,Ready351=-1,Passes351=0;
bool Placed351=false;
FVector Centres351[3];
FTransform Frame351;
UProceduralMeshComponent* Printed351[3]={};
UProceduralMeshComponent* TableTrial351[4]={};
int Expected351=-1,Mounted351=-1;
bool Instruments351(const FTransform& datum,const ZGBus::Assembly& proposal){
    UProceduralMeshComponent* actual[17]={};
    int code[17]={};
    Mounted351=ZGCartridge::Instruments351(*Fitted.Get(),actual,code);
    if(Mounted351<0)return false;
    ZGBus::Assembly real;real.Hardware=Mounted351;
    const auto hasReader=[](const ZGBus::Assembly& fit){
        for(int i=0;i<3;++i)if(fit.slot(i)==ZGBus::Lab)return true;
        return false;
    };
    const bool installed=hasReader(real);
    const bool want=Draft351<0?installed:hasReader(proposal);
    for(int i=0;i<17;++i){
        auto* src=actual[i];
        if(!src)continue;
        FPanel* row=LivePanels.FindByPredicate([&](const FPanel& x){return x.From.Get()==src;});
        const bool visible=code[i]>=0&&(i<3||want);
        if(!row&&!visible)continue;
        if(!row){
            row=&LivePanels.AddDefaulted_GetRef();
            row->From=src;
            row->Shape=WFLiftOff::Blank<UProceduralMeshComponent>();
            Studio->AddComponent(row->Shape,src->GetComponentTransform().GetRelativeTransform(datum));
        }
        auto* mesh=row->Shape;
        if(mesh->IsVisible()!=visible){mesh->SetVisibility(visible);MotionChanged=true;}
        if(!visible||row->Paint351==code[i])continue;
        mesh->ClearAllMeshSections();
        for(int k=0;k<src->GetNumSections();++k){
            auto* sec=src->GetProcMeshSection(k);
            if(!sec||!sec->bSectionVisible||!sec->ProcIndexBuffer.Num())continue;
            mesh->SetProcMeshSection(k,*sec);mesh->SetMaterial(k,src->GetMaterial(k));
        }
        row->Paint351=code[i];MotionChanged=true;
    }
    for(int i=0;i<4;++i){
        auto*& trial=TableTrial351[i];
        if(want&&!installed&&!trial){
            // The reader, crucible, slide and closed lid. Do not invent samples or lamp results.
            auto* part=WFLiftOff::Blank<UProceduralMeshComponent>();
            Studio->AddComponent(part,Frame351);
            if(!ZGCartridge::Proof351(*Fitted.Get(),*part,13+i))return false;
            trial=part;
        }
        if(trial&&trial->IsVisible()!=(want&&!installed)){
            trial->SetVisibility(want&&!installed);
            MotionChanged=true;
        }
    }
    return true;
}
void Inserts351(const FTransform& datum){
    Placed351=false;
    if(Snow||!Fitted.IsValid())return;
    UProceduralMeshComponent* sources[3]={};
    FTransform carrier;
    int real[3]={};
    if(!ZGCartridge::View351(*Fitted.Get(),sources,carrier,Centres351,real))return;
    Frame351=carrier.GetRelativeTransform(datum);
    ZGBus::Assembly ticket;ticket.Hardware=Draft351;
    for(int j=0;j<3;++j){
        FPanel* p=LivePanels.FindByPredicate([&](const FPanel& v){return v.From.Get()==sources[j];});
        if(!p||!p->Shape||p->Intersects||p->Remove)return;
        auto* piece=p->Shape;
        const int id=Draft351<0?real[j]:ticket.slot(j);
        if(p->Paint351!=id){
            p->Paint351=-1;
            if(!ZGCartridge::Proof351(*Fitted.Get(),*piece,id))return;
            p->Paint351=id;MotionChanged=true;
        }
        Printed351[j]=piece;
    }
    Placed351=Instruments351(datum,ticket);
}
void Expose351(FPass& shot,const FRotator& facing,const FVector& centre,double wide,double high,double nearToFace,double range){
    FMatrix projection=FMatrix::Identity;
    projection.M[0][0]=2./wide;
    projection.M[1][1]=2./high;
    projection.M[2][2]=-1./range;
    projection.M[3][2]=1.;
    auto* lens=shot.Eye;
    lens->OrthoWidth=float(wide);
    lens->bUseCustomProjectionMatrix=true;
    lens->CustomProjectionMatrix=projection;
    lens->SetWorldLocationAndRotation(centre-facing.Vector()*nearToFace,facing);
    lens->CaptureScene();shot.Compose();
}
void Print351(int code){
    if(!Ready()||Ready351==code||Snow||!Fitted.IsValid()||!Subject.IsValid()||!Source.IsValid())return;
    TGuardValue<int> draft(Draft351,code);
    TGuardValue<bool> open(Closed,false),live(Live,true);
    Ready351=-1;
    Dirty=true; // next trade builds from the real parts, even after a declined quote
    if(Pattern.IsValid())Pattern->SetActorHiddenInGame(true);
    Observe(true);
    if(!Placed351||Expected351!=Mounted351)return;
    if(!Face351.Eye){
        Face351.Create(*Studio,1344,512);
        Deck351.Create(*Studio,768,400);
        Reading351=NewObject<UDirectionalLightComponent>();
        Reading351->SetMobility(EComponentMobility::Movable);
        Reading351->SetCastShadows(false);
        Reading351->SetSpecularScale(.28f);
        Reading351->SetIntensity(6.25f);
        Reading351->SetLightColor(FLinearColor(.92f,.96f,1.f));
        Reading351->SetVisibility(false);
        Studio->AddComponent(Reading351,FTransform(Frame351.GetRotation()*FRotator(-21.,154.,0.).Quaternion()));
    }
    Studio->GetWorld()->SendAllEndOfFrameUpdates();
    for(auto* piece:Printed351)if(!piece||!piece->GetSceneProxy())return;
    for(auto* item:TableTrial351)if(item&&item->IsVisible()&&!item->GetSceneProxy())return;
    const FRotator detail=(Frame351.GetRotation()*FRotator(-6.,180.,0.).Quaternion()).Rotator();
    const FRotator above(-64.,-90.,0.);
    const FVector centre=Frame351.TransformPosition(Centres351[1]);
    const FVector deck(-104.,0.,116.);
    const auto project=[](const FRotator& angle,const FVector& delta,double wide,double high){
        const FRotationMatrix basis(angle);
        return FVector2D(.5+FVector::DotProduct(delta,basis.GetUnitAxis(EAxis::Y))/wide,
                         .5-FVector::DotProduct(delta,basis.GetUnitAxis(EAxis::Z))/high);
    };
    constexpr double faceWidth=63.,faceHeight=24.;
    for(int j=0;j<3;++j)Targets351[j]=project(detail,Frame351.TransformPosition(Centres351[j])-centre,faceWidth,faceHeight);
    Locator351=project(above,centre-deck,2700.,1406.25);
    {TGuardValue<int32> deckLight(Zone,0);const FRotationMatrix basis(above);
     Horizon(basis.GetUnitAxis(EAxis::Y),basis.GetUnitAxis(EAxis::Z),above.Vector());}
    // In the close-up, use a single soft inspection key from the aisle.
    // The cutaway's key casts shadows through the ship. Its unoccluded
    // sliver at the port upright must not be a second light on slot A.
    auto* sun351=Studio->DirectionalLight;
    const bool lit351=sun351->IsVisible();
    for(auto* aisle351:Tasks)aisle351->SetVisibility(false);
    sun351->SetVisibility(false);
    Reading351->SetVisibility(true);
    Studio->GetWorld()->SendAllEndOfFrameUpdates();
    Expose351(Face351,detail,centre,faceWidth,faceHeight,48.,89.);
    Reading351->SetVisibility(false);
    sun351->SetVisibility(lit351);
    for(auto* aisle351:Tasks)aisle351->SetVisibility(!Closed);
    Studio->GetWorld()->SendAllEndOfFrameUpdates();
    Expose351(Deck351,above,deck,2700.,1406.25,3400.,7100.);
    Ready351=code;
    ++Passes351;
}
