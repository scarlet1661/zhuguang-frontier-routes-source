"""Keep the physical player clear of freight: trade at the counter before walking back."""
import sys
from pathlib import Path
sys.dont_write_bytecode=True
L=Path(__file__).resolve().parents[2];E=L/'Automation/Evidence/Review497';sys.path.insert(0,str(L/'Tools'))
from Session370.capture import read,write,sha
p=L/'Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private/WayfarerInterstellar492Audit.inl'
b=E/'walk-before/WayfarerInterstellar492Audit.inl';assert not b.exists();b.parent.mkdir();b.write_bytes(p.read_bytes());t=p.read_text('utf8')
def change(a,v):
    global t
    assert t.count(a)==1,(a,t.count(a));t=t.replace(a,v,1)
change('auto Drain=[&](){Control();return Until','auto Drain=[&](){if(G.StationService.IsEmpty())Control();return Until')
change('return Page(TEXT("market"))&&Click(FString(TEXT("good:"))+Good);','return (G.StationService==TEXT("station_trade")?Click(TEXT("market")):Page(TEXT("market")))&&Click(FString(TEXT("good:"))+Good);')
change('const TArray<FVector> Counter={FVector(0,10245,0),FVector(-316,10770,0)};','const TArray<FVector> Counter={FVector(0,10245,0),FVector(-316,10710,0)};')
change('PC->SetControlRotation((At-Pilot.Camera->GetComponentLocation()).Rotation());\n            if(R.InteractionTarget()', 'PC->SetControlRotation((InteriorFrame.TransformPosition(FVector(-316,10901,0))-Pilot.Camera->GetComponentLocation()).Rotation());\n            if(R.InteractionTarget()')
change('if(++Warm<60)return {};Stage=49;return {};','if(++Warm<60)return {};if(!Market(TEXT("food"))||!Quantity8()||!Click(TEXT("trade:food:sell")))return Fail(TEXT("standing counter gives real food sale quote"));Capture(TEXT("industrial-trade"),15);return {};')
change('if((Stage==14&&!Industrial497)||Stage==47){','if(Stage==14&&!Industrial497){')
change('        Control();if(!Click(TEXT("services:show"))||!Click(TEXT("port:silent_relay")))return Fail(TEXT("industrial route offers the return corridor"));','        if(Industrial497){Stage=49;return {};}Stage=50;return {};\n    }\n    if(Stage==47||Stage==50){\n        Control();if(!Click(TEXT("services:show"))||!Click(TEXT("port:silent_relay")))return Fail(TEXT("industrial route offers the return corridor"));')
# More precise evidence if a real freight obstruction remains. No skipped check.
change('if(Json(S0.Data())!=Sold||!Drain()||!Market(TEXT("parts"))||!Quantity8()||!Click(TEXT("trade:parts:buy"))||!Click(TEXT("trade:confirm"))||!Drain())return Fail(TEXT("return goods purchased and loaded once"));', 'if(Json(S0.Data())!=Sold)return Fail(TEXT("repeat sale changes committed state"));if(!Drain())return Fail(TEXT("counter sale unload completes clear of player"));if(!Market(TEXT("parts"))||!Quantity8()||!Click(TEXT("trade:parts:buy"))||!Click(TEXT("trade:confirm")))return Fail(TEXT("counter return goods purchased once"));if(!Drain())return Fail(TEXT("counter purchase loads clear of player"));')
p.write_bytes(t.encode())
write(E/'walk-adjustment.json',dict(before=sha(b),after=sha(p),scope='Opt-in audit only. Trade and complete freight while player stands at counter; then physically return to vessel. No cargo, economy, navigation or production service changes.',
    prior='client/terminal/shipping/720/phase-126.json',priorPassed=dict(counterSurvivesTicks=True,counterClosesViaE=True,walkingReturn=True),oldFailureRetained=True))
print('Only opt-in walking audit changed.')
