"""Unregistered/re-registered PMC proxies copied the entire fitout when leaving
quantum. Keep the authored artwork resident. Gate ALL of its material sections
together, including shadow casters. This does not gate any collision component,
light, articulated element with hidden faces, old scenery or game interaction.
"""
def install(read,write,unit,patch,version):
    f='WayfarerNearStations.cpp'
    s=read(f)
    s=patch(s,'if(G.Delivery){G.TideStart=G.Insulation.Num();return;}', '''if(G.Delivery){
        for(auto& W:G.Insulation)if(auto* Plate=Cast<UProceduralMeshComponent>(W.Get())){
            for(int32 n=0;n<Plate->GetNumSections();++n)
                Plate->SetMeshSectionVisible(n,false);
            Plate->SetVisibility(true);
            Plate->SetHiddenInGame(false);
        }
        G.TideStart=G.Insulation.Num();return;
    }''')
    s=patch(s,'if(G.TideStart>=0 && i>=G.TideStart){',
          'if(G.TideStart>=0 && C->IsA<UProceduralMeshComponent>()){')
    s=patch(s,'if(Sheet->IsMeshSectionVisible(0)!=(On&&G.Near))Sheet->SetMeshSectionVisible(0,On&&G.Near);',
            '''if(Sheet->GetNumSections()>0 && Sheet->IsMeshSectionVisible(0)!=(On&&G.Near))
                for(int32 n=0;n<Sheet->GetNumSections();++n)Sheet->SetMeshSectionVisible(n,On&&G.Near);''')
    s=patch(s,'Matched+=X->ComponentHasTag(TEXT("PlateRegistered"));',
            '''if(G.TideStart>=0)if(auto* Sheet=Cast<UProceduralMeshComponent>(X)){
            const bool Open=ActiveEnabled&&ActiveId==G.Id&&G.Ready&&G.Near&&G.Failure.IsEmpty();
            if(!Sheet->IsVisible()||Sheet->bHiddenInGame||Sheet->GetNumSections()<1)Stale++;
            for(int n=0;n<Sheet->GetNumSections();++n)
                Stale+=Sheet->IsMeshSectionVisible(n)!=Open;
        }
        Matched+=X->ComponentHasTag(TEXT("PlateRegistered"));''')
    write(f,s)
    f='WayfarerWorld.h'
    s=patch(read(f),'bool Visible=false,Hidden=false;',
                  'bool Visible=false,Hidden=false;\n        int32 PlatingSections=0;')
    write(f,s)
    f='WayfarerWorldStellar.cpp'
    s=patch(read(f),'using namespace WFData;', '''#include "ProceduralMeshComponent.h"
using namespace WFData;

namespace {
int32 RetainedShell(USceneComponent* Part){
    auto* Sheet=Cast<UProceduralMeshComponent>(Part);
    if(!Sheet||!Sheet->IsVisible()||Sheet->bHiddenInGame||
       Sheet->GetCollisionEnabled()!=ECollisionEnabled::NoCollision)return 0;
    if(!(Sheet->ComponentHasTag(TEXT("Slipside"))||
         Sheet->ComponentHasTag(TEXT("LocksideHall"))||
         Sheet->ComponentHasTag(TEXT("FreightThreshold"))||
         Sheet->ComponentHasTag(TEXT("MeadowExchange"))||
         Sheet->ComponentHasTag(TEXT("FreightBack"))))return 0;
    for(int32 j=0;j<Sheet->GetNumSections();++j)
        if(!Sheet->IsMeshSectionVisible(j))return 0;
    return Sheet->GetNumSections();
}
void SetShellDraw(USceneComponent* Part,int32 Sections,bool Draw){
    auto* Sheet=CastChecked<UProceduralMeshComponent>(Part);
    for(int32 j=0;j<Sections;++j)
        if(Sheet->IsMeshSectionVisible(j)!=Draw)Sheet->SetMeshSectionVisible(j,Draw);
}
}''')
    s=patch(s,'C.Collision=P->GetCollisionEnabled();Candidate.Add(C);',
              'C.Collision=P->GetCollisionEnabled();\n            C.PlatingSections=RetainedShell(Part);\n            Candidate.Add(C);')
    s=patch(s,'Part->SetVisibility(On&&C.Visible&&!QuantumExteriorHidden,false);Part->SetHiddenInGame(!On||C.Hidden,false);',
            '''if(C.PlatingSections)SetShellDraw(Part,C.PlatingSections,On&&!QuantumExteriorHidden);
        else{Part->SetVisibility(On&&C.Visible&&!QuantumExteriorHidden,false);Part->SetHiddenInGame(!On||C.Hidden,false);}''')
    s=patch(s,'Part->SetVisibility((ContextsEnabled?C.Port==ActiveContext:C.Port!=TEXT("industrial_exchange"))&&C.Visible&&!QuantumExteriorHidden,false);',
            '''{
                const bool Draw=(ContextsEnabled?C.Port==ActiveContext:C.Port!=TEXT("industrial_exchange"))&&C.Visible&&!QuantumExteriorHidden;
                if(C.PlatingSections)SetShellDraw(Part,C.PlatingSections,Draw);
                else Part->SetVisibility(Draw,false);
            }''')
    # Audit the same effective presentation contract in both modes. Require
    # active proxy, unchanged section count and exact state of *each* section.
    a=s.index('        Passed&=Part->IsVisible()==')
    b=s.index('        if(auto P=Cast<UPrimitiveComponent>',a)
    s=s[:a]+'''        if(C.PlatingSections){
            auto* Sheet=Cast<UProceduralMeshComponent>(Part);
            if(!Sheet||Sheet->GetNumSections()!=C.PlatingSections||
               !Sheet->IsVisible()||Sheet->bHiddenInGame||
               C.Collision!=ECollisionEnabled::NoCollision||!C.Visible||C.Hidden)Passed=false;
            else{
                bool Drawn=false;
                for(int j=0;j<C.PlatingSections;++j){
                    bool Draw=Sheet->IsMeshSectionVisible(j);
                    Passed&=Draw==(On&&!QuantumExteriorHidden);
                    Drawn|=Draw;
                }
                if(Drawn)++Visible;
            }
        }else{
'''+s[a:b]+'''        }
'''+s[b:]
    write(f,s)
