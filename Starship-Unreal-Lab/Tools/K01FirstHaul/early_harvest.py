"""Overlap the hydroponic mesh build with the other ports during the entry plot.

Only math, local arrays and FProcMeshSection on the worker. The same frame,
materials, transform, collision policy and world registration stay on the
game thread. No late appearance or additional work on approach.
"""


def install(read,write,patch):
    f='WayfarerEntry.h'
    k='    void LoadingStep();'
    write(f,patch(read(f),k,k+'''
    inline double CultivationCpuMs=0., CultivationWaitMs=0., CultivationMountMs=0.;
    inline int32 CultivationTriangles=0;'''))

    f='WayfarerHangarSigns.cpp'
    s=patch(read(f),'#include "Async/Async.h"', '''#include "Async/Async.h"
#include "WayfarerEntry.h"''')
    s=patch(s,'    bool MovingRoot=false;', '''    bool MovingRoot=false;
    bool SingleComponent=false;''')
    s=patch(s,'        split(Finish);','        if(!SingleComponent)split(Finish);')
    k='static bool cropRoom(AWayfarerWorld& Owner,'
    s=patch(s,k,'''struct FPropagationSheet {
    FlatPack Parts;
    int32 Triangles=0;
    double WorkMs=0.;
};
using FPropagationLoad=TFuture<TUniquePtr<FPropagationSheet>>;
static TUniquePtr<FPropagationSheet> makeLeaves(){
    const double StartSeconds=FPlatformTime::Seconds();
    auto Result=MakeUnique<FPropagationSheet>();
    auto& Pack=Result->Parts;
    // The room is activated as one visibility group. Do not break it into
    // pieces intended for the distant station's incremental upload queue.
    Pack.SingleComponent=true;
    {
        Metal Growth;
        Harvest Bed(Growth);
        Bed.living();
        for(int i=0;i<Count;++i){
            auto& Layer=Growth.Sections[i];
            const int32 N=Layer.Vertex.Num();
            if(!N)continue;
            // The unplated leaf surface only authors UV0. As with the engine
            // CreateMeshSection path, an incomplete optional stream is all zero.
            if(Layer.MidCm.Num()!=N)Layer.MidCm.Init(V2(0.,0.),N);
            if(Layer.SpanCm.Num()!=N)Layer.SpanCm.Init(V2(0.,0.),N);
            Result->Triangles+=Layer.Face.Num()/3;
        }
        Growth.form(TEXT("CultivationRows"),&Pack,nullptr,nullptr);
    }
    int32 N=0;
    for(int i=0;i<Count;++i)N+=Pack.Sections[i].ProcIndexBuffer.Num();
    Pack.Valid &= N>0 && N==3*Result->Triangles && Pack.Loads.IsEmpty();
    Result->WorkMs=1000.*(FPlatformTime::Seconds()-StartSeconds);
    return Result;
}
static bool cropRoom(FPropagationLoad& PendingRows,AWayfarerWorld& Owner,''')
    k='    for(auto& Port:Stations){'
    s=patch(s,k,'''    auto PendingRows=Async(EAsyncExecution::ThreadPool,[]{return makeLeaves();});
    for(auto& Port:Stations){
        WFEntry::LoadingStep();''')
    s=patch(s,'!cropRoom(Owner,Room,Font,Pal,Laminate)','!cropRoom(PendingRows,Owner,Room,Font,Pal,Laminate)')
    s=patch(s,'''        Metal Bloom;A bed(Bloom);bed.living();
        auto* leaves=Bloom.mount(Owner,Room,Room,Greens,TEXT("CultivationRows"));''',
        '''        const double Enter=FPlatformTime::Seconds();
        while(!PendingRows.WaitFor(FTimespan::FromMilliseconds(40)))WFEntry::LoadingStep();
        auto Rows=PendingRows.Consume();
        if(!Rows||!Rows->Parts.Valid)return false;
        const double ReadyAt=FPlatformTime::Seconds();
        Metal Bloom;
        auto* leaves=Bloom.mount(Owner,Room,Room,Greens,TEXT("CultivationRows"),&Rows->Parts);
        WFEntry::CultivationCpuMs=Rows->WorkMs;
        WFEntry::CultivationWaitMs=1000.*(ReadyAt-Enter);
        WFEntry::CultivationMountMs=1000.*(FPlatformTime::Seconds()-ReadyAt);
        WFEntry::CultivationTriangles=Rows->Triangles;
        WFEntry::LoadingStep();''')
    write(f,s)
