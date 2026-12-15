"""Leave transform-only ancestors stable while their children change port.

UE 5.8 USceneComponent::SetVisibility(x,false) and SetHiddenInGame(x,false)
both dirty *every descendant*. A registered pressure shell changing section
masks was consequently rebuilt when its unrenderable reference point toggled.
Static mesh actors, lights, contacts, sky and masks retain their own policy.
"""
def apply(read,write,unit,patch,version):
    f='WayfarerWorldStellar.cpp'
    s=read(f)
    s=patch(s,'int32 RetainedShell(USceneComponent* Part){','''// The exact native transform class only. No primitive, visibility
// callback, child geometry, light, effect or collision is exempted.
bool FrameOnly(const USceneComponent* Part){
    return Part->GetClass()==USceneComponent::StaticClass();
}
int32 RetainedShell(USceneComponent* Part){''')
    s=patch(s,'// Do not propagate: some source components are deliberately hidden.',
        '''// Always visit every child. This node itself has no drawing or collision.
        if(FrameOnly(Part))continue;''')
    s=patch(s,'        if(C.PlatingSections){','''        if(FrameOnly(Part)){
            Passed&=Part->IsVisible()==C.Visible && Part->bHiddenInGame==C.Hidden &&
                     !C.PlatingSections && !Part->IsA<UPrimitiveComponent>();
            continue;
        }
        if(C.PlatingSections){''')
    s=patch(s,'                const bool Draw=(ContextsEnabled?', '''                if(FrameOnly(Part))continue;
                const bool Draw=(ContextsEnabled?''')
    write(f,s)
    # Insulation born in the initial scene has no TideStart. Its plates are
    # no less expensive than a staged arrival and submit the same section mask.
    f='WayfarerNearStations.cpp'
    s=read(f)
    s=patch(s,'    G.Stowed=false;\n    G.Ready=true;', '''    for(auto& W:G.Insulation)if(auto* Plate=Cast<UProceduralMeshComponent>(W.Get())){
        if(Plate->GetNumSections()<1||Plate->GetCollisionEnabled()!=ECollisionEnabled::NoCollision){
            G.Failure=TEXT("insulation_requires_visible_sections");return;
        }
        for(int32 n=0;n<Plate->GetNumSections();++n)
            Plate->SetMeshSectionVisible(n,false);
        Plate->SetVisibility(true);
        Plate->SetHiddenInGame(false);
    }
    G.Stowed=false;
    G.Ready=true;''')
    s=patch(s,'if(G.TideStart>=0 && C->IsA<UProceduralMeshComponent>()){','if(C->IsA<UProceduralMeshComponent>()){')
    s=patch(s,'if(G.TideStart>=0)if(auto* Sheet=Cast<UProceduralMeshComponent>(X)){','if(auto* Sheet=Cast<UProceduralMeshComponent>(X)){')
    write(f,s)
