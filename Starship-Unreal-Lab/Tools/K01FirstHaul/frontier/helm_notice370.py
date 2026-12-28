"""T0022. End the auto-alignment cue on the same control edge as the helm.
Show an expired approach while blocked, never extend a save failure or another toast.
"""
def install(change,read,unit):
    change('Flight.cpp',
        ('if(Cruise||Docking){ManualThrottle=FMath::Clamp(FVector3f::DotProduct(Helm104.Velocity104(),Forward()),0.f,PropulsionLimit);Helm104.Ease104=0.f;}',
         'if(Cruise||Docking){ManualThrottle=FMath::Clamp(FVector3f::DotProduct(Helm104.Velocity104(),Forward()),0.f,PropulsionLimit);Helm104.Ease104=0.f;Notice=TEXT("手动接管");}'),
        ('if((Cleared&&!WFLane::Renew369())||Enters104(P)||Ahead>1200.f||',
         'if(In<-.01f||(Cleared&&!WFLane::Renew369())||Enters104(P)||Ahead>1200.f||'))
    anchor='    if(!EventNotice.IsEmpty()){NavigationFailureToast=false;DisplayToast=EventNotice;ToastUntil=FPlatformTime::Seconds()+3;}'
    change('ClientHUD.cpp',(anchor,anchor+"""
    // Retain only the current, unresolved approach block. A lost reply is
    // neither a braking command nor a new journal notice on every tick.
    if(EventNotice.IsEmpty()&&!NavigationFailureToast&&G.Panel.IsEmpty()&&!G.Paused&&
       (G.Seated||G.External)&&G.Flight.State.Dock.IsEmpty()&&G.Flight.Destination==TEXT("haven")&&
       G.Message==G.Flight.Notice&&G.Message==LastMessage&&
       (G.Message==TEXT("进港 · 等待重连")||G.Message==TEXT("等待续签进港许可"))&&
       !DisplayToast.IsEmpty()&&DisplayToast==WFUI226::ShortText(WFUI225::Toast(G)))
        ToastUntil=FMath::Max(ToastUntil,FPlatformTime::Seconds()+.25);
"""))
