"""Exercise the three standard VerifyClient gates in a restored, synthetic-save world."""
import argparse
import sys
from pathlib import Path

HERE=Path(__file__).resolve().parent
TOOLS=HERE.parent
sys.path.insert(0,str(TOOLS))
from UI296 import verify as suite296

trade=suite296.prior.trade
WIDGET=suite296.WIDGET
SOURCES=(*suite296.SOURCES,'Private/WayfarerPresentationRegression.cpp','WayfarerRuntime.Build.cs')

def prepare_isolated_sources(module,edits):
    if not NEGATIVE:
        return
    # Restore the three pathological behaviours only in the disposable host.
    probes={
        'WayfarerClientHUD.cpp':('RepairUI=WFUI231::Read(G,UI);','RepairUI=WFUI231::Read(G);'),
        'WayfarerInstrument225.h':('if(Key==Last)return false;',
            'Key+=FString::SanitizeFloat(V.Pitch);if(Key==Last)return false;'),
        'WayfarerFlightVisuals.cpp':('SelectBuoyLOD(Distance,Same?Previous:INDEX_NONE)',
            'SelectBuoyLOD(Distance,INDEX_NONE)')}
    for name,(old,new) in probes.items():
        path=module/'Private'/name
        edits[path]=trade.one(edits[path].decode('utf-8-sig'),old,new).encode('utf8')
    screen=module/'Private/WayfarerInstrument225.h'
    text=edits[screen].decode('utf8')
    text=trade.one(text,'V.Fault,V.Limited','false,V.Limited')
    text=trade.one(text,'V.Temperature>8,V.Backup>0','false,V.Backup>0')
    edits[screen]=trade.one(text,'V.Offset>.01,V.Limit<180','false,false').encode('utf8')

def instrument(hud,sales):
    hud,sales=suite296.instrument(hud,sales)
    needle='Measurements=Widget->Measure296();'
    sales=trade.one(sales,needle,needle+'''
        Set(Measurements,"standardGate",WFPresentationRegression::Run(R));
''')
    return hud,sales

def validate_native(report):
    measurements=report['stability']
    gate=measurements['standardGate']
    domains=('hud','instruments','buoys')
    rejected=[name for name in domains if not gate[name]['passed']]
    if not gate['campaignPreserved']:
        raise RuntimeError('Presentation checks changed the synthetic campaign')
    if NEGATIVE:
        hud,panels,buoys=(gate[name] for name in domains)
        reproduced=(hud['projectionReads']==1200 and panels['systemsRedraws']==600 and
                    panels['cargoRedraws']==600 and not panels['faultAndRecovery'] and
                    not panels['temperatureAndRecovery'] and not panels['flightSymbolEdges'] and
                    buoys.get('unexpectedVisibleLOD')==240 and buoys['crossingsAndReentry'] and
                    buoys['cameraMisses']==0 and buoys['invalidVisibility']==0)
        if gate['passed'] or rejected!=list(domains) or not reproduced:
            raise RuntimeError(f'Negative control did not reproduce all three regressions: {gate}')
        return {'candidateAccepted':False,'regressionsCaught':rejected}
    if not gate['passed'] or rejected:
        raise RuntimeError(f'Stability regression: {gate}')
    baseline_file=trade.E/'Interface296/before/210406-206995/native.json'
    baseline_sha=trade.sha(baseline_file)
    if baseline_sha!='5b66d399650322d59286146a4667d84875499cffc89a6b32e93202cb8a2872df':
        raise RuntimeError('Original same-fixture HUD measurement changed')
    baseline=trade.read(baseline_file)['stability']['refreshP95Us']
    budget=baseline*.75
    if measurements['refreshP95Us']>budget:
        raise RuntimeError(f'HUD P95 {measurements["refreshP95Us"]:.0f} us exceeds this machine\'s {budget:.0f} us budget')
    return {'candidateAccepted':True,'sameFixtureP95BudgetUs':budget,'baselineSHA256':baseline_sha}

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('mode',choices=('current','negative'))
    NEGATIVE=parser.parse_args().mode=='negative'
    CAPTURE=not NEGATIVE
    OUT=trade.E/'Interface297'/('negative' if NEGATIVE else 'current')
    suite296.OUT=Path('negative' if NEGATIVE else 'scene')
    suite296.prior.check_ubt_trace_access(['UnrealBuildTool.dll'])
    trade.main(suite=sys.modules[__name__])
    if CAPTURE:
        suite296.verify_scene(trade.read(OUT/'verified.json'))
