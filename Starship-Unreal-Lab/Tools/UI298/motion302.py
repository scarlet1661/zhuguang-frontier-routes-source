"""Exercise the native motion bindings through the existing isolated trade and cargo widgets."""
import sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from UI297 import verify as guards

trade=guards.trade
SOURCES=guards.SOURCES
WIDGET=guards.WIDGET
OUT=trade.E/'WorkbenchMotion302'
BUILD_WAIT=600
CAPTURE=False
CAPTURE_REASON='Normal game viewport is captured separately.'
validate_native=guards.validate_native

def instrument(hud,sales):
    hud,sales=guards.instrument(hud,sales)
    start=hud.index('bool Trade298Audit(){')
    end=hud.index('bool CheckOutlets293(',start)
    head,body,tail=hud[:start],hud[start:end],hud[end:]
    def after(marker,probe):
        nonlocal body
        body=trade.one(body,marker,marker+'\n'+probe)
    after('bool Trade298Audit(){','''
    SetReducedMotion(false,false);
    WorkbenchInput(EKeys::F2);TickBenchMotion(.04f);
    const float From=Motion->Progress(Cue::Switch);
    if(!Expect295(From>0&&From<1,TEXT("switch runs before input completes")))return false;
    WorkbenchInput(EKeys::F3);WorkbenchInput(EKeys::F2);
    if(!Expect295(Bench==EBench::Dock&&FMath::IsNearlyEqual(From,Motion->Progress(Cue::Switch)),TEXT("rapid switching continues from current opacity")))return false;
    SetReducedMotion(true,false);WorkbenchInput(EKeys::F3);WorkbenchInput(EKeys::F2);
    if(!Expect295(Bench==EBench::Dock&&!Motion->Active&&Motion->Progress(Cue::Switch)==1,TEXT("reduced motion keeps input and uses final appearance")))return false;
    SetReducedMotion(false,false);''')
    after('if(!Lock||!Click295(TEXT("trade:confirm")))return false;','''
        if(!Expect295(Motion->Progress(Cue::Failed)==0&&Motion->Progress(Cue::Saved)==1&&!G.Cargo.Busy(),TEXT("failed write never plays success or queues a cart")))return false;''')
    after('if(!Click295(TEXT("重新报价"))||!Click295(TEXT("trade:confirm"))||!HasText295(TEXT("已成交"))||Click295(TEXT("trade:confirm")))return false;','''
    if(!Expect295(Motion->Progress(Cue::Saved)==0&&Motion->Progress(Cue::Balance)==0,TEXT("durable confirmation triggers receipt and balance")))return false;''')
    after('bool SawFinal=false;','''
    bool GotGrip=false,GotStore=false;
    TickBenchMotion(0);''')
    after('G.Cargo.Tick(.1f,true);','''
        TickBenchMotion(.1f);
        if(Motion->Progress(Cue::Grip)==0){
            GotGrip=true;const FVector3f Obstacle(6.44f,0,0);
            G.Cargo.Tick(.1f,true,&Obstacle);TickBenchMotion(.1f);
            if(!Expect295(G.Cargo.Waiting&&Motion->Progress(Cue::Grip)==0,TEXT("blocked cart holds grip motion")))return false;
        }
        GotStore|=Motion->Progress(Cue::Received)==0;''')
    body=trade.one(body,'    WorkbenchInput(EKeys::F2);\n    if(!Expect295(SawFinal',
        '    if(!Expect295(!DockReady()||Motion->Progress(Cue::Ready)==0,TEXT("ready edge follows the full departure gate")))return false;\n    WorkbenchInput(EKeys::F2);\n    if(!Expect295(SawFinal')
    body=trade.one(body,'if(!Expect295(SawFinal&&HasText295',
        'if(!Expect295(GotGrip&&GotStore&&Motion->Progress(Cue::Saved)==1&&SawFinal&&HasText295')
    return head+body+tail,sales

if __name__=='__main__':
    guards.NEGATIVE=False;guards.suite296.OUT=Path('motion302')
    guards.suite296.prior.check_ubt_trace_access(['UnrealBuildTool.dll'])
    trade.main(suite=sys.modules[__name__])
