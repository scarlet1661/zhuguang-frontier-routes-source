"""One checkpoint, one receipt. Split seated F3 only, never relax the save gate."""
SHARED="""namespace WFDock320 {
bool AfterCheckpoint(FWayfarerGameplay& G,const FString& Action){
    if(!In(Action,{"load","deliver","handover"}))return false;
    auto Before=Clone(G.Session.Data());
    auto Result=G.Session.Act(Action);
    G.Message=Result.Message;
    if(Result.Ok){
        G.Cargo.Enqueue(Before,G.Session.Data());
        G.PresentTransfer(Action,Result.Message);
    }
    return Result.Ok;
}
}
"""
def install(change,unit):
    # Keep the synchronous callers on exactly the same path. Only F3 queues
    # the second piece. Session.Act and SaveStore still do all durable work.
    lead='bool FWayfarerGameplay::Act(const FString& Action,const FString& Station)'
    anchor='    auto Before=Clone(Session.Data());\n    auto Result=Session.Act(Action);'
    transfer='if(In(Action,{"load","deliver","handover"}))Cargo.Enqueue(Before,Session.Data());else Cargo.Sync(Session.Data());'
    change('Gameplay.cpp',(lead,SHARED+lead),
           (anchor,'    if(In(Action,{"load","deliver","handover"}))return WFDock320::AfterCheckpoint(*this,Action);\n    auto Result=Session.Act(Action);'),
           (transfer,'Cargo.Sync(Session.Data());'))
    include='#include "WayfarerGameRuntime.h"'
    send='    void Command(const FString& Id){'
    tick='        WarmInk316();'
    change('ClientHUD.cpp',(include,include+'\nclass FWayfarerGameplay;\nnamespace WFDock320 {bool AfterCheckpoint(FWayfarerGameplay&,const FString&);}'),
        (tick,'        FinishWork320();\n'+tick),
        (send,unit("dock_click320.inl")+send+'if(StartWork320(Id))return;'))
