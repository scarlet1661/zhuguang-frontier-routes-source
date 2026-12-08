"""Use separate headless game processes to resume the same synthetic pump repair."""
import hashlib
import json
import os
import sys
import uuid
from pathlib import Path

import cold311

trade = cold311.trade
HERE = Path(__file__).resolve().parent
OUT = trade.E / 'RepairResume312'
SOURCES = cold311.SOURCES
WIDGET = cold311.WIDGET
CAPTURE = False
CAPTURE_REASON = 'Cross-process gameplay only, no GPU or human input.'
BUILD_WAIT = 600


def prepare_command(command):
    old = 'R->FixtureDirectory=FPaths::ProjectDir()/TEXT("Automation/Verification/save_trade293_")+FGuid::NewGuid().ToString(EGuidFormats::Digits);'
    new = '''
    const FString Run=FPlatformMisc::GetEnvironmentVariable(TEXT("WF312_RUN"));
    FGuid Key;
    if(!FGuid::ParseExact(Run,EGuidFormats::Digits,Key))return 8;
    R->FixtureDirectory=FPaths::ProjectDir()/TEXT("Automation/Verification/save_repair312_")+Run;
    if(FPlatformMisc::GetEnvironmentVariable(TEXT("WF312_PHASE"))==TEXT("0")){
        auto Store=FWayfarerSaveStore::Fixture(R->FixtureDirectory);FString Bytes;
        if(!Store||FPaths::FileExists(Store->Path())||!FFileHelper::LoadFileToString(Bytes,*FPlatformMisc::GetEnvironmentVariable(TEXT("WF312_SEED"))))return 9;
        auto Origin=M(Parse(Bytes),"cold311")->GetObjectField(TEXT("origin"));Store->Load();
        if(!FWayfarerSession::Valid(Origin)||!Store->Persist(Origin))return 10;
    }
    '''
    return trade.one(command, old, new)


def instrument(hud, sales):
    hud, _ = cold311.guards.instrument(hud, sales)
    headers = '#include "WayfarerEngineerPawn.h"\n#include "WayfarerMechanisms.h"\n#include "WayfarerColdChain.h"\n'
    return headers + hud, (HERE / 'recover312.inl').read_text('utf8')


def validate_native(first):
    directory = Path(first['report']).parent
    host = trade.runner.HOST
    command = [str(trade.base.ENGINE / 'Binaries/Win64/UnrealEditor-Cmd.exe'), str(host / 'HostProject.uproject'), '-run=WayfarerFlight275Audit', *trade.runner.FLAGS]
    phases = [first]
    for n in (1, 2, 3):
        path = directory / f'phase-{n}.json'
        env = dict(os.environ, WAYFARER_COMMANDLET='1', WAYFARER_FLIGHT275_FIXED='MAIN275', WF312_PHASE=str(n), WF293_REPORT=str(path))
        rc = trade.runner.hidden(command, host, env, f'reopen-{n}', directory)
        report = trade.read(path)
        assert rc == 0 and report['passed'] and report['passStartup'], report['checks']
        assert phases[-1]['end'] == report['start'], f'Persisted game state changed on reopen {n}'
        phases.append(report)
    assert all(v['readOnlyProjection'] and v['loadKind'] == 'primary' and v['file'] == first['file'] for v in phases)
    assert len({v['pid'] for v in phases}) == 4
    seed = trade.read(Path(os.environ['WF312_SEED']))['cold311']['origin']
    assert first['start'] == seed
    settled = phases[2]['end']
    assert settled['paid'].count(settled['receipt']['id']) == 1 and settled['paid'] == phases[3]['end']['paid']
    receipt = settled['receipt']
    assert receipt['gross'] - receipt['service'] - receipt['parts'] - receipt['loss'] - receipt['fuel'] == receipt['net']
    assert settled['credits'] == seed['credits'] + receipt['net'] == phases[3]['end']['credits']
    result = dict(task='MAIN312', renderer='NullRHI', passed=True, sameSyntheticStore=True,
                  phasePids=[v['pid'] for v in phases], fileCheckpointsMatched=3,
                  phases=[v['events'] for v in phases], receipt=receipt, finalCash=settled['credits'],
                  scope='实际地图与终端命令；玩家直接定位到设备，轮机员使用船内寻路；未测真实步行时间及画面。')
    trade.write(OUT / 'takeover-reopens.json', result)
    return dict(sales=[receipt], inputSHA=trade.sha(Path(os.environ['WF312_SEED'])),
                freshGameProcesses=4, primaryReloadsAfterExit=3)


if __name__ == '__main__':
    seed = Path(trade.read(trade.E / 'Cold311/verified.json')['native'])
    assert seed.resolve().is_relative_to((trade.E / 'Cold311').resolve())
    document = trade.read(seed)
    origin = json.dumps(document['cold311']['origin'], sort_keys=True, ensure_ascii=False, separators=(',', ':')).encode('utf8')
    assert document['passed'] and hashlib.sha256(origin).hexdigest() == trade.read(trade.E / 'Cold311/repair-branches.json')['originSha256']
    os.environ.update(WF312_RUN=uuid.uuid4().hex, WF312_PHASE='0', WF312_SEED=str(seed))
    cold311.guards.NEGATIVE = False
    cold311.guards.suite296.OUT = Path('repair312')
    cold311.guards.suite296.prior.check_ubt_trace_access(['UnrealBuildTool.dll'])
    trade.main(suite=sys.modules[__name__])
