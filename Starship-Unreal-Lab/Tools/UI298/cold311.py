"""Record player and engineer repairs on the same medical freight save in a disposable game world."""
import sys
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from UI297 import verify as guards

trade = guards.trade
SOURCES = guards.SOURCES
WIDGET = guards.WIDGET
OUT = trade.E / 'Cold311'
CAPTURE = False
CAPTURE_REASON = 'Native CPU replay of repair ownership and settlement only.'
BUILD_WAIT = 600


def instrument(hud, sales):
    hud, sales = guards.instrument(hud, sales)
    # Runtime holds a forward declaration; our physical attendance probe uses the complete type.
    hud = '#include "WayfarerEngineerPawn.h"\n#include "WayfarerMechanisms.h"\n#include "WayfarerColdChain.h"\n' + hud
    marker = '    if(!Fixture(TEXT("widget")))return {};'
    sales = trade.one(sales, marker, (HERE / 'cold311.inl').read_text('utf8') + '\n' + marker)
    return hud, trade.one(sales, '{"receipts",Trades}', '{"receipts",Trades},{"cold311",Cold311}')


def validate_native(report):
    cold = report['cold311']
    assert cold['sameFault'] and cold['syntheticSaveOnly']
    assert [b['actor'] for b in cold['branches']] == ['player', 'engineer']
    for branch in cold['branches']:
        frames = branch['frames']
        assert frames[0]['event'] == 'fault-at-helm' and frames[0]['broken'] and frames[0]['auto']
        assert frames[-1]['event'] == 'paid' and frames[-1]['dock'] == 'relay'
        assert not frames[-1]['broken'] and branch['receipt']['parts'] == 120
        events = {r['event']: r for r in frames}
        if branch['actor'] == 'engineer':
            assert events['authorization-required']['crew']['phaseId'] == 'permission'
            assert events['material-authorized']['materialCr'] == 0
            assert events['material-authorized']['crew']['partsAuthorized']
        else:
            refused = events['replace-write-failed']
            assert refused['step'] == 2 and refused['spare'] and refused['materialCr'] == 0
            assert events['replace']['materialCr'] == 120 and not events['replace']['spare']
    origin = json.dumps(cold['origin'], sort_keys=True, ensure_ascii=False, separators=(',', ':')).encode('utf8')
    evidence = {'scope': '隔离 Unreal，无图形；玩家直接定位到设备，轮机员用现有寻路到岗。计时不用于推算真实步行耗时。',
                'originSha256': hashlib.sha256(origin).hexdigest(), 'routes': []}
    for branch in cold['branches']:
        rows = []
        for frame in branch['frames']:
            public = {k: frame[k] for k in ('event','dock','panel','seated','auto','broken','step','spare',
                                             'temperatureC','quality','materialCr','cashCr')}
            public.update(nextAction=frame['plan']['canonicalActionId'], station=frame['plan']['targetStationId'],
                          owner=frame['plan']['owner'], crewPhase=frame['crew']['phaseId'],
                          atStation=frame['crew'].get('atStation'), partsAuthorized=frame['crew']['partsAuthorized'])
            rows.append(public)
        evidence['routes'].append(dict(actor=branch['actor'], contract=branch['contract'],
                                       receipt=branch['receipt'], frames=rows))
    trade.write(OUT / 'repair-branches.json', evidence)
    return {'nativeBranchCount': len(cold['branches']), 'syntheticSaveOnly': True}


if __name__ == '__main__':
    guards.NEGATIVE = False
    guards.suite296.OUT = Path('cold311')
    guards.suite296.prior.check_ubt_trace_access(['UnrealBuildTool.dll'])
    trade.main(suite=sys.modules[__name__])
