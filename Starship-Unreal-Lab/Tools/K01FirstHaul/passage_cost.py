"""No gameplay changes. Observe frame stages between game tick and the Slate tick
in the measurement twin. All callbacks are scoped to its only game world. No files
or actor handles survive the process. All costs in milliseconds from tick end.
"""
def watch(read,write,hud,patch):
    import switch_cost
    hud=switch_cost.admission(read,write,switch_cost.monitor(read,write,hud,patch),patch)
    fn='WayfarerGameRuntime.cpp'
    pre='''#include "Engine/World.h"
#include "Engine/GameViewportClient.h"
#include "ProceduralMeshComponent.h"
namespace FirstHaulObserver {
double Handoff[6]={};
int Dirty[5]={},StagedEqual=-1;
FString Buffer,Changed;
static void WatchPort(UWorld* Realm){
    static bool Bound=false;
    for(auto& SE:Handoff)SE=0.;
    if(Bound||!Realm->GetGameViewport())return;
    Bound=true;
    FWorldDelegates::OnWorldPostActorTick.AddLambda([Realm](UWorld* W,ELevelTick,float){
        if(Realm==W)Handoff[0]=FPlatformTime::Seconds();
    });
    FWorldDelegates::OnWorldTickEnd.AddLambda([Realm](UWorld* W,ELevelTick,float){
        if(Realm==W)Handoff[1]=FPlatformTime::Seconds();
    });
    FWorldDelegates::OnWorldPreSendAllEndOfFrameUpdates.AddLambda([Realm](UWorld* W){
        if(Realm==W&&!Handoff[2])Handoff[2]=FPlatformTime::Seconds();
    });
    Realm->GetGameViewport()->OnBeginDraw().AddLambda([](){Handoff[3]=FPlatformTime::Seconds();});
    Realm->GetGameViewport()->OnDrawn().AddLambda([](){Handoff[4]=FPlatformTime::Seconds();});
    Realm->GetGameViewport()->OnEndDraw().AddLambda([](){Handoff[5]=FPlatformTime::Seconds();});
}
static void Proxies(AActor* OwnerActor){
    for(auto& B:Dirty)B=0;Changed.Reset();
    if(!OwnerActor)return;
    for(UActorComponent* C:OwnerActor->GetComponents()){
        if(!C||!C->IsRenderStateDirty())continue;
        ++Dirty[0];
        auto* M=Cast<UProceduralMeshComponent>(C);
        if(!M)continue;
        ++Dirty[1];
        int32 Total=0;
        for(int i=0;i<M->GetNumSections();i++){
            if(auto* Sub=M->GetProcMeshSection(i))Total+=Sub->ProcIndexBuffer.Num()/3;
        }
        if(Total>=2500 && Changed.Len()<8192){
            int V=0;for(int i=0;i<M->GetNumSections();i++)V+=M->IsMeshSectionVisible(i)?1:0;
            const auto* Parent=M->GetAttachParent();
            Changed+=FString::Printf(TEXT("%d/%d%d/P%d/%d:%d/CC%d/%s/%s/%s;"),
                Total,int(M->IsVisible()),int(M->bHiddenInGame),int(Parent&&Parent->IsVisible()),V,M->GetNumSections(),int(M->GetCollisionEnabled()),
                M->ComponentTags.IsEmpty()?TEXT("-"):*M->ComponentTags[0].ToString(),*M->GetName(),Parent?*Parent->GetName():TEXT("-"));
        }
        Dirty[2]+=Total;
        Dirty[3]=FMath::Max(Dirty[3],Total);
        if(M->IsVisible()&&!M->bHiddenInGame)Dirty[4]+=Total;
    }
}
}
'''
    s=patch(read(fn),'    auto* PilotTiming=FirstHaulObserver::PilotT;', '''    FirstHaulObserver::WatchPort(GetWorld());
    auto* PilotTiming=FirstHaulObserver::PilotT;''')
    s=patch(s,'    PilotTiming[1]=FPlatformTime::Seconds();','''    FirstHaulObserver::Proxies(Stations);
    PilotTiming[1]=FPlatformTime::Seconds();''')
    s=patch(s,'++FirstHaulObserver::Prepared;return Save->StageRoute(D);','''++FirstHaulObserver::Prepared;
            FirstHaulObserver::Buffer=WFData::Json(D);
            return Save->StageRoute(D);''')
    s=patch(s,'double SaveAt=FPlatformTime::Seconds();', '''FirstHaulObserver::StagedEqual=FirstHaulObserver::Buffer.IsEmpty()?-1:
            int(FirstHaulObserver::Buffer.Equals(WFData::Json(Payload),ESearchCase::CaseSensitive));
        FirstHaulObserver::Buffer.Empty();
        double SaveAt=FPlatformTime::Seconds();''')
    write(fn,pre+s)
    fields=','.join('{"to'+n+'",O::Handoff['+str(i)+']>0.?1000.*(O::Handoff['+str(i)+']-O::PilotT[3]):-1.}' for i,n in enumerate(('Actors','EndWorld','EndUpdates','Draw','Rendered','PostDraw')))
    fields+=','+','.join('{"'+n+'",O::Dirty['+str(i)+']}' for i,n in enumerate(('dirty','proc','regen','largest','shown')))
    m='    Map Packet=Make({'
    return 'namespace FirstHaulObserver {extern FString Changed;extern double Handoff[6];extern int Dirty[5],StagedEqual;}\n'+patch(hud,m,m+fields+',{"profiles",O::Changed},{"preflight",O::StagedEqual},')
