"""Split independent durable boundaries of seated F3 cargo jobs only."""
GATE="""namespace WFDock319 {
    // Confined to the first persist during the next-frame command. Never a
    // general save cache. Other slots, other threads and retries are ordinary.
    static thread_local bool FirstWrite=false;
    void OnNextFrame(TFunctionRef<void()> Execute){
        check(IsInGameThread());
        TGuardValue<bool> First(FirstWrite,true);
        Execute();
    }
}
"""
MATCH="""    // We just persisted this checkpoint on the prior frame. Only reuse
    // bytes that are STILL present, valid, and exactly equal, handling and
    // crew pose included. The exclusive slot gate and revision check above
    // are unconditional. Subsequent writes (including the receipt) cannot hit.
    if(WFDock319::FirstWrite){
        WFDock319::FirstWrite=false;
        if(!RouteBytes.IsValid()&&Expected==Token){
            FString Confirmed319;
            if(!Read(FilePath,Confirmed319)||!Confirmed319.Equals(Text,ESearchCase::CaseSensitive)
                ||!Decode(Confirmed319).IsValid())return false;
            return true;
        }
    }"""
def install(change,unit):
    step='bool FWayfarerSaveStore::Attempt(const Map& State)'
    encoded='    const auto Expected=Digest(Text);'
    change('SaveStore.cpp',(step,GATE+step),(encoded,encoded+'\n'+MATCH))
    include='#include "WayfarerGameRuntime.h"'
    send='    void Command(const FString& Id){'
    tick='        WarmInk316();'
    change('ClientHUD.cpp',(include,include+'\nnamespace WFDock319 {void OnNextFrame(TFunctionRef<void()> Execute);}'),
        (tick,'        FinishWork319();\n'+tick),
        (send,unit("dock_click319.inl")+send+'if(StartWork319(Id))return;'))
