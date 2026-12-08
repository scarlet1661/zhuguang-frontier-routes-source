"""Use the accepted full-map route and the new release's own cooked shader."""
import importlib.util
from pathlib import Path
import sys
HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('commission291',HERE.parent/'Flight291/probe.py')
prior=importlib.util.module_from_spec(spec);spec.loader.exec_module(prior)
ship=prior.ship
seed=prior.seed
version=292
def source_changes():
    static=ship.read(ship.OLD/'static.json')
    assert not static['testOnly'] and static['version']==version
    return static['sourceChanges']
def instrument(s,changed,module,once):
    s=prior.instrument(s, changed,module,once)
    s=once(s,'G.StartProcessing(Quote)&&!G.StartProcessing(Quote)',
        'HUD->ClickAuditButton(TEXT("贸易"))&&HUD->ClickAuditButton(TEXT("processing:quote"))&&HUD->ClickAuditButton(TEXT("processing:confirm"))&&!G.StartProcessing(Quote)')
    s=once(s,'if(!Booking&&!G.Cargo.Busy()){','if(!Booking&&!G.Cargo.Busy()&&T.Time>3&&!T.Pending){')
    s=once(s,'Booking=true;', 'HUD->ClickAuditButton(TEXT("航行"));Booking=true;')
    s=once(s,'G.CollectProcessing(Job)&&!G.CollectProcessing(Job)',
        'HUD->ClickAuditButton(TEXT("贸易"))&&HUD->ClickAuditButton(TEXT("processing:collect"))&&!G.CollectProcessing(Job)')
    # Keep the receipt on screen long enough for a real viewport readback.
    s=once(s,'T.Step=5;Returned=true;', 'T.Step=5;T.At=T.Time;Returned=true;')
    s=once(s,'if(T.Step==5&&!G.Cargo.Busy()&&!T.Pending){','if(T.Step==5&&!G.Cargo.Busy()&&!T.Pending&&T.Time-T.At>2.){')
    # Resolve the genuine end-of-cruise deceleration, which would otherwise
    # have only one screenshot for the entire cruise phase.
    s=once(s,'if(Lock && FinishLeg){','''const bool BrakeFrames=Lock && Phase==36 && T.Step==2 && Snapshot.Phase==TEXT("cruise") && R.FlightVisuals &&
        R.FlightVisuals->State.FlowRate>0 && R.FlightVisuals->State.FlowRate<.98;
    if(BrakeFrames)Label+=FString::Printf(TEXT("-slow-%d"),FMath::FloorToInt(R.FlightVisuals->State.FlowRate*8));
    if(Lock && FinishLeg){''')
    return s
if __name__=='__main__':
    ship.MOTION=sys.modules[__name__];ship.OUT=ship.E/'Flight292-20261101/shipping';ship.OLD=ship.OUT.parent/'normal'
    if sys.argv[1:]==['build']:ship.build()
    elif sys.argv[1:] in (['external'],['cockpit']):ship.render(sys.argv[1],1080,brake=True,replay=sys.argv[1]=='external')
    else:raise SystemExit('build | external | cockpit')
