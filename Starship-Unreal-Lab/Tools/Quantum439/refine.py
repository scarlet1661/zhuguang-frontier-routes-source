"""One-time continuation of the rapid-route candidate; preserve pre-task source bytes."""
import hashlib,json,sys
from pathlib import Path
sys.dont_write_bytecode=True
LAB=Path(__file__).resolve().parents[2]
SRC=LAB/'Plugins/WayfarerRuntime/Source/WayfarerRuntime'
E=LAB/'Automation/Evidence/Quantum439'
sys.path.insert(0,str(LAB/'Tools'))
from Workflow.plan import create
edits={}
def change(name,old,new):
    text=edits.get(name,(SRC/name).read_text('utf-8-sig'))
    assert text.count(old)==1,(name,old[:100],text.count(old))
    edits[name]=text.replace(old,new)

change('Private/WayfarerGameplay.cpp','#include "WayfarerGameplay.h"','#include "WayfarerGameplay.h"\n#include "WayfarerQuantumNavigation.h"')
change('Private/WayfarerGameplay.cpp','if(Before.Animate)EmitPresentationCue', 'WFTransit::FPlan StopPlan;WFTransit::FState StopState;const bool Rapid=StellarSample(StopPlan,StopState)&&StopPlan.RapidQuantum;if(Before.Animate&&!Rapid)EmitPresentationCue')
change('Private/WayfarerGameplay.cpp','    if(!Flight.State.SceneContext.IsEmpty()&&Flight.State.SceneContext==Flight.OriginPort&&((Flight.Cruise&&Flight.Leg==TEXT("transit"))||ManualExit)){', '''    const bool RapidExit=Session.RapidQuantumCandidate&&Flight.Cruise&&Flight.Leg==TEXT("depart")&&
        BoardingStowed&&!Cargo.Busy()&&!Flight.SaveFailed&&!ExitSaveFailed&&Flight.StopReason.IsEmpty()&&
        WFQuantumNavigation::AdmitEntry(Flight.OriginPort,FVector3d(Local));
    if(!Flight.State.SceneContext.IsEmpty()&&Flight.State.SceneContext==Flight.OriginPort&&(RapidExit||(Flight.Cruise&&Flight.Leg==TEXT("transit"))||ManualExit)){''')
change('Private/WayfarerStellarTransit.cpp','A->QuantumGate,Smooth(S.Elapsed/P.EscapeSeconds)','P.RapidQuantum?P.Route.Points[0]:A->QuantumGate,Smooth(S.Elapsed/P.EscapeSeconds)')
change('Private/WayfarerSmoothFlight.cpp','!WFQuantumNavigation::SafePoint(Pose(P,FMath::Min(P.Duration(),C.StartElapsed+C.StartRate*C.Length*.5)).Position,P.Smooth->HullRadiusMetres)','!WFQuantumNavigation::SafeStop(P,FMath::Min(P.Duration(),C.StartElapsed+C.StartRate*C.Length*.5),P.Smooth->HullRadiusMetres)')
change('Private/WayfarerRoutePreview.cpp','const auto Entry=Origin==TEXT("agri_surface")?FVector3d(WFSurface::Gate(WFSurface::AgriculturalProfile(),{})):Origin==TEXT("mine_surface")?FVector3d(WFSurface::Gate(WFSurface::MiningProfile(),{})):FVector3d(0,0,-300);','const auto Entry=WFQuantumNavigation::DepartureGate(Origin);')
change('Private/WayfarerGameplayStellar.cpp','    if(PresentationBefore.Animate&&Interrupted)\n        EmitPresentationCue(WFTransitPresentation::ECue::Interrupted);', '''    const bool SafeManual=P.RapidQuantum&&From.Smooth&&Preview.State.Smooth&&
        From.Smooth->Mode!=WFSmoothFlight::EMode::Manual&&Preview.State.Smooth->Mode==WFSmoothFlight::EMode::Manual&&!Preview.Blocked;
    if(PresentationBefore.Animate&&(P.RapidQuantum?SafeManual:Interrupted))
        EmitPresentationCue(WFTransitPresentation::ECue::Interrupted);
    if(SafeManual)Message=TEXT("已交回手动驾驶");''')
change('Private/WayfarerTransitPresentation.cpp','R.Control=S.Running?TEXT("navigation"):TEXT("manual");','R.Control=P.RapidQuantum&&R.Phase==TEXT("braking")?TEXT("braking"):S.Running?TEXT("navigation"):TEXT("manual");')
change('Private/WayfarerFlightGuidance.cpp',' if(B(Route,"valid"))Set(R.Card,"quantumSeconds",N(Route,"quantumSeconds"));return R;', ''' WFTransit::FPlan ActivePlan;WFTransit::FState ActiveState;
 if(G.StellarSample(ActivePlan,ActiveState))Set(R.Card,"quantumSeconds",ActivePlan.Route.Duration());
 else if(B(Route,"valid"))Set(R.Card,"quantumSeconds",N(Route,"quantumSeconds"));return R;''')
for old,new in [('Food(const WFData::Map& Campaign);','Food(const WFData::Map& Campaign,bool RapidQuantum=false);'),('Parts(const WFData::Map& Campaign,int32 Quantity);','Parts(const WFData::Map& Campaign,int32 Quantity,bool RapidQuantum=false);'),('FoodPurchase(const WFData::Map& Campaign,const WFData::Map& PendingQuote);','FoodPurchase(const WFData::Map& Campaign,const WFData::Map& PendingQuote,bool RapidQuantum=false);')]:change('Public/WayfarerTradeRoutes.h',old,new)
for old,new in [('HeldSale(const Map& D,const FString& Good,int32 Qty)','HeldSale(const Map& D,const FString& Good,int32 Qty,bool RapidQuantum)'),('WFRoutePreview::Query(Origin,Place.Id)','WFRoutePreview::Query(Origin,Place.Id,RapidQuantum)'),('WFTradeRoutes::Food(const Map& D){return HeldSale(D,TEXT("food"),I(M(M(M(D,"economy"),"hold"),"food"),"units"));}','WFTradeRoutes::Food(const Map& D,bool RapidQuantum){return HeldSale(D,TEXT("food"),I(M(M(M(D,"economy"),"hold"),"food"),"units"),RapidQuantum);}'),('WFTradeRoutes::Parts(const Map& D,int32 Quantity){return HeldSale(D,TEXT("parts"),Quantity);}','WFTradeRoutes::Parts(const Map& D,int32 Quantity,bool RapidQuantum){return HeldSale(D,TEXT("parts"),Quantity,RapidQuantum);}'),('WFTradeRoutes::FoodPurchase(const Map& D,const Map& Pending)','WFTradeRoutes::FoodPurchase(const Map& D,const Map& Pending,bool RapidQuantum)'),('auto Result=Food(Projected);','auto Result=Food(Projected,RapidQuantum);')]:change('Private/WayfarerTradeRoutes.cpp',old,new)
change('Private/WayfarerViewTrade.cpp','WFTradeRoutes::FoodPurchase(G.Session.Data(),PendingQuote)','WFTradeRoutes::FoodPurchase(G.Session.Data(),PendingQuote,G.Session.RapidQuantumCandidate)')
change('Private/WayfarerViewTrade.cpp','WFTradeRoutes::Food(G.Session.Data())','WFTradeRoutes::Food(G.Session.Data(),G.Session.RapidQuantumCandidate)')
change('Private/WayfarerClientHUD.cpp','WFTradeRoutes::Parts(D,Qty)','WFTradeRoutes::Parts(D,Qty,Runtime->Game->Session.RapidQuantumCandidate)')
change('Private/WayfarerTransportChoices.cpp','WFRoutePreview::Query(C->FixedOrigin,C->FixedDestination)','WFRoutePreview::Query(C->FixedOrigin,C->FixedDestination,Session.RapidQuantumCandidate)')
change('Private/WayfarerTransportChoices.cpp','WFRoutePreview::Query(Session.Dock(),C->FixedOrigin)','WFRoutePreview::Query(Session.Dock(),C->FixedOrigin,Session.RapidQuantumCandidate)')

before=json.loads((E/'before.json').read_text('utf-8-sig'))
for name in edits:
    if name not in before:
        data=(SRC/name).read_bytes(); p=E/'source-before'/name
        assert not p.exists();p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(data)
        before[name]=hashlib.sha256(data).hexdigest()
paths=['Plugins/WayfarerRuntime/Source/WayfarerRuntime/'+n for n in before]
paths+=['Tools/Quantum439/refine.py','Tools/Quantum439/verify.py','Tools/Quantum439/native.inl']
plan=create(paths,task='MAIN439',test_only=True,impacts=('navigation','core'),scope_review='Earlier swept departure handoff, safe quantum braking, canonical route previews and old in-flight preservation. Synthetic saves only; production toggle stays off.')
(E/'test-plan.json').write_bytes(json.dumps(plan,ensure_ascii=False,indent=2).encode('utf8'))
(E/'before.json').write_bytes(json.dumps(before,ensure_ascii=False,indent=2).encode('utf8'))
for name,text in edits.items():(SRC/name).write_bytes(text.replace('\n','\r\n').encode('utf8'))
print('Updated',len(edits),'runtime files; original bytes preserved.')
