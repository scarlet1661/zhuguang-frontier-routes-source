"""Read actual emitter positions and isolate the near downlight in a private capture."""
def stage(source):
    path=source/'HelmInstallAudit.inl'
    data=path.read_text(encoding='utf8')
    begin='    const auto D=Views[Index]->AsObject();'
    end='        Samples.Add(V(SampleObj).Data);'
    assert data.count(begin)==data.count(end)==1
    data=data.replace(begin,begin+'''
    static TArray<TWeakObjectPtr<ULocalLightComponent>> MutedOptics;
    static List OpticsReadings;
    if(WarmFrames==0 && !R.FixtureDirectory.IsEmpty()){
        for(auto& Weak:MutedOptics)if(auto* L=Weak.Get())L->SetVisibility(true);
        MutedOptics.Reset();
        OpticsReadings.Reset();
        if(D->HasField(TEXT("opticsLamp"))){
            const FVector Lens(100,-140,254.06);
            for(TActorIterator<AActor> It(Pilot.GetWorld());It;++It){
                TInlineComponentArray<ULocalLightComponent*> Components(*It);
                for(auto* L:Components){
                    const FVector Position=L->GetComponentLocation();
                    const double Range=FVector::Dist(Position,Lens);
                    if(!L->IsVisible() || Range>L->AttenuationRadius+12.)continue;
                    FString Tags;
                    for(const auto& Tag:It->Tags)if(Tag.ToString().Contains(TEXT("part_")))Tags+=Tag.ToString();
                    const bool Mute=S(D,"opticsLamp")==TEXT("near-off") && Range<=38.;
                    OpticsReadings.Add(V(Make({{"actor",It->GetName()},{"id",Tags},{"component",L->GetName()},
                        {"class",L->GetClass()->GetName()},{"xyz",Position.ToString()},
                        {"axis",L->GetForwardVector().ToString()},{"rangeCm",Range},{"radius",double(L->AttenuationRadius)},
                        {"intensity",double(L->Intensity)},{"muted",Mute}})).Data);
                    if(Mute){L->SetVisibility(false);MutedOptics.Add(L);}
                }
            }
        }
    }''')
    data=data.replace(end,'''        if(D->HasField(TEXT("opticsLamp")))SampleObj->SetArrayField(TEXT("opticsEmitters"),OpticsReadings);
'''+end)
    path.write_text(data,encoding='utf8')
