"""Meadow. Link both sides of the real freight seal and the third growing bay."""
def growing_parts(unit,transfer=False,cupped=False,field=True):
    code=unit('seedbeds.inl')
    slot='    // FIRSTHAUL_LIGHTWELL'
    assert code.count(slot)==1
    picker=unit('picker35.inl')
    lift=unit('racklift37.inl')
    if transfer:
        # Replace only the active crew's three trays. Do not edit either
        # original author file or assume an item has already been harvested.
        call='for(int k=0;k<3;k++)tote35(seat35('
        assert picker.count(call)==1
        picker=picker.replace(call,call.replace('tote35','crate38'))
        lift=unit('shuttle47.inl')
        for step,where in enumerate(('dock,bed+.25','1.36,tableZ')):
            origin='Q(0.,'+where+')'
            anchor='crate38('+origin+',side,X);'
            assert lift.count(anchor)==1
            lift=lift.replace(anchor,anchor+'\n        fillReturn('+origin+',side,84+levelIndex*7+'+str(step)+');')
    light=unit('lightwell.inl')
    if not transfer:
        light=light.replace('headLeaf(root+Z*.003,key,rearScale,fresh,false,true);','headLeaf(root+Z*.003,key,rearScale,fresh);')
    if transfer:
        a=light.index('    // Older outer leaves')
        b=light.index('    // Each riser is attached',a)
        leaves=unit('lamina.inl')
        if cupped:
            leaves=unit('rosette.inl')+(unit('basket54.inl') if field else leaves[leaves.index('    Harvest* Picking='):])
        light=light[:a]+leaves+'\n'+light[b:]
    if cupped and field:
        import cultivar
        light=cultivar.rooted(light,unit)
        code=cultivar.other_walks(code)
    return code.replace(slot,light+'\n'+picker+'\n'+lift)

def apply(read,write,unit,patch,version):
    from crossing import iteration
    name='WayfarerWorld.h'
    k='    float YardPass=0.f;'
    write(name,patch(read(name),k,k+"""
    TWeakObjectPtr<USceneComponent> CropRail;
    TArray<TWeakObjectPtr<USceneComponent>> CropLeaves;
    float CropPass[2]{};
    TWeakObjectPtr<UMaterialInstanceDynamic> OuterLeaf,NewLeaf;
    TArray<TWeakObjectPtr<USceneComponent>> PumpInserts;
    TArray<TWeakObjectPtr<class USpotLightComponent>> GrowCircuit;"""))
    if iteration(version)>=168:
        z='    TWeakObjectPtr<USceneComponent> CropRail;'
        write(name,patch(read(name),z,z+'\n    TWeakObjectPtr<USceneComponent> HarvestOutput;\n    TOptional<bool> HarvestCounted;'))
        # The cycle survives a reload. Show a real load only if new produce
        # was received, and the cooperative still has stock on hand. Read
        # a fresh stock value even when the recovery phase did not change.
        artwork='WayfarerSurfaceArt.cpp'
        marker='    if(Phase!=GreenhousePhase&&GreenhouseSigns.Num()==4){'
        write(artwork,patch(read(artwork),marker,'''    if(auto* Output=HarvestOutput.Get()){
        const auto Freight=M(State,"economy");
        const bool Filled=Phase==TEXT("recovered")&&Has(Freight,"dispatch")
            &&I(M(M(Freight,"dispatch"),"nursery"),"crop")>0
            &&I(M(M(Freight,"stocks"),"meadow"),"food")>0;
        if(!HarvestCounted.IsSet()||HarvestCounted.GetValue()!=Filled){
            const bool InStation=(!ContextsEnabled||ActiveContext==TEXT("meadow"))&&!QuantumExteriorHidden;
            for(auto& Component:StellarComponents)if(Component.Component.Get()==Output){
                Component.Visible=Filled;HarvestCounted=Filled;break;
            }
            Output->SetVisibility(Filled&&InStation,false);
        }
    }
'''+marker))
    name='WayfarerGameplay.h'
    k='Flight.State.Dock!=TEXT("relay")&&Flight.State.Dock!=TEXT("haven")'
    write(name,patch(read(name),k,k+'&&Flight.State.Dock!=TEXT("meadow")'))
    name='WayfarerWorld.cpp'
    s=read(name)
    k='const bool haven=PortId==TEXT("haven");'
    s=patch(s,k,k+'\n        const bool growing=PortId==TEXT("meadow");')
    assert s.count('haven||PortId==TEXT("relay")')==2
    s=s.replace('haven||PortId==TEXT("relay")','growing||haven||PortId==TEXT("relay")')
    s=patch(s,'permitRail=haven?YardRail:ApronRail','permitRail=growing?CropRail:haven?YardRail:ApronRail')
    s=patch(s,'if(!haven&&(berthed||permitFraction','if(!growing&&!haven&&(berthed||permitFraction')
    pos=s.index('            const bool wanted=berthed&&PersonFeet&&Back>.99f')
    end=s.index('\n        }\n        int32 I=0;',pos)
    # One passage, two slides. Never derive the state from a menu, cargo or payment.
    s=s[:pos]+'''            if(growing){
                const double d=-traveller.X-5610.;
                const bool entry=berthed&&PersonFeet&&Back>.99f&&FMath::Abs(traveller.Y+1140.)<236.&&traveller.Z<116.;
                const int nearGate=d<307.5?0:1;
                const double gap=FMath::Abs(d-615.*nearGate);
                const bool demand=entry&&gap<286.;
                const bool stand=demand&&gap<85.;
                // Close the other door first. At the threshold, even on
                // the first tick after loading, provide a full capsule gap.
                const int farGate=1-nearGate;
                CropPass[farGate]=stand?0.f:FMath::FInterpConstantTo(CropPass[farGate],0.f,Delta,3.27f);
                const float aim=demand&&CropPass[farGate]<=0.f?1.f:0.f;
                CropPass[nearGate]=stand?1.f:FMath::FInterpConstantTo(CropPass[nearGate],aim,Delta,3.27f);
                for(int j=0;j<CropLeaves.Num();j++)if(auto* piece=CropLeaves[j].Get()){
                    const double swing=CropPass[j/2];
                    const double offset=(j%2?99.:-99.)*swing*swing*(3.-2.*swing);
                    const FVector pose(-615.*(j/2),offset,0.);
                    if(!piece->GetRelativeLocation().Equals(pose,.0001))piece->SetRelativeLocation(pose);
                }
            }else{
'''+s[pos:end]+'\n            }'+s[end:]
    write(name,s)
    name='WayfarerHangarSigns.cpp'
    s=read(name)
    s=patch(s,'void houseLamp(AWayfarerWorld& Owner','USpotLightComponent* houseLamp(AWayfarerWorld& Owner')
    s=patch(s,'    WashLight->RegisterComponent();','    WashLight->RegisterComponent();return WashLight;')
    k='// The lock, the customs gallery'
    chamber=unit('seedroom.inl')
    if iteration(version)>=168:
        chamber=patch(chamber,'Metal Frame;A bay(Frame);bay.install();','''Metal Frame,Basket;A bay(Frame),load(Basket);bay.Picking=&load;
        bay.install();
        auto* Produce=Basket.mount(Owner,Room,Room,Greens,TEXT("SortedHarvest"));
        if(!Produce)return false;
        Produce->SetCastShadow(true);Produce->SetVisibility(false);
        Owner.HarvestOutput=Produce;Owner.HarvestCounted.Reset();''')
    s=patch(s,k,growing_parts(unit,iteration(version)>=168,iteration(version)>=175,iteration(version)>=176)+'\n'+chamber+'\n'+k)
    s=patch(s,'            const bool FarmBay=Port.Id==TEXT("meadow")&&Side==1;\n','')
    a=s.index('            // The notice is inside the still jamb')
    b=s.index('            auto* TailSheet=',a)
    assert 'Owner.FarmNotice' in s[a:b]
    s=s[:a]+s[b:]
    k='                Light->SetVectorParameterValue(TEXT("Emission"),FLinearColor::Black);'
    s=patch(s,k,k+'\n                if(Port.Id==TEXT("meadow")&&!cropRoom(Owner,Room,Font,Pal,Laminate))return false;')
    for message,new in (("三号温室  已复产","运行"),("三号温室  安装中","安装中"),("三号温室  等待泵件","待换泵")):
        s=patch(s,'TEXT("'+message+'")','TEXT("'+new+'")')
    k='if(HouseBar&&HouseGreens&&HouseTips){'
    s=patch(s,k,'''    // State is from the frontier cycle alone. Never swap the machine on proximity.
    if(OuterLeaf.IsValid()&&NewLeaf.IsValid()){
        OuterLeaf->SetVectorParameterValue(TEXT("Tint"),Running?FLinearColor(.073f,.143f,.071f):FLinearColor(.079f,.114f,.052f));
        NewLeaf->SetVectorParameterValue(TEXT("Tint"),Running?FLinearColor(.179f,.235f,.088f):FLinearColor(.133f,.176f,.073f));
    }
    for(const auto& Ref:GrowCircuit)if(auto* Feed=Ref.Get()){
        Feed->SetLightColor(Running?FLinearColor(.857f,1.f,.768f):
            Connect?FLinearColor(1.f,.709f,.419f):FLinearColor(.635f,.786f,1.f));
        Feed->SetIntensity(Running?57.f:Connect?27.f:11.f);
    }
    const bool present=(!ContextsEnabled||ActiveContext==TEXT("meadow"))&&!QuantumExteriorHidden;
    for(int j=0;j<PumpInserts.Num();j++)if(auto* motor=PumpInserts[j].Get()){
        bool fitted=j==(Running?2:Connect?1:0);
        for(auto& C:StellarComponents)if(C.Component.Get()==motor){C.Visible=fitted;break;}
        motor->SetVisibility(present&&fitted,false);
    }
    '''+k)
    write(name,s)
