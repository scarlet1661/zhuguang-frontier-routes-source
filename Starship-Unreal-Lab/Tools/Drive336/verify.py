"""Exercise signed freight damage using the isolated Unreal commandlet and synthetic saves."""
import argparse
import datetime
import hashlib
import json
import os
from pathlib import Path
import shutil
import sys
import tempfile
import uuid

HERE = Path(__file__).resolve().parent
TOOLS = HERE.parent
LAB = TOOLS.parent
sys.path.insert(0, str(TOOLS / 'World279'))
sys.path.insert(0, str(TOOLS))
import native as runner
from Workflow.resource_budget import check_ubt_trace_access, reserve


def sha(path):
    with path.open('rb') as fp:
        return hashlib.file_digest(fp, 'sha256').hexdigest()


def main():
    import ctypes
    ctypes.windll.kernel32.SetErrorMode(0x8003)
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument('--field-patch', action='store_true')
    modes.add_argument('--crew-patch', action='store_true')
    modes.add_argument('--emergency-return', action='store_true')
    modes.add_argument('--diversion', action='store_true')
    modes.add_argument('--yard-preview', action='store_true')
    modes.add_argument('--supply-delivery', action='store_true')
    modes.add_argument('--current-repair-return', action='store_true')
    modes.add_argument('--crew-entry', action='store_true')
    modes.add_argument('--pump-stock', action='store_true')
    modes.add_argument('--repair-scope', action='store_true')
    modes.add_argument('--yard-recovery', action='store_true')
    parser.add_argument('--baseline399',action='store_true')
    parser.add_argument('--reuse-pump-native',type=Path)
    args = parser.parse_args()
    assert not args.baseline399 or args.pump_stock
    assert not args.reuse_pump_native or (args.pump_stock and not args.baseline399)
    patch = args.field_patch or args.crew_patch or args.repair_scope
    check_ubt_trace_access(['UnrealBuildTool.dll'])
    host = runner.HOST
    engine = runner.base.ENGINE
    plugin = Path('Plugins/WayfarerRuntime')
    source = plugin / 'Source/WayfarerRuntime'
    template = LAB / 'Tools/Processing268/WayfarerProcessing268AuditCommandlet.cpp'
    harness = host / source / 'Private' / template.name
    assert (host / 'processing268-marker.json').is_file() and sha(harness) == sha(template)
    task = 'MAIN337' if patch else 'MAIN336'
    suite = 'FieldPatch337' if patch else 'Drive336'
    if args.crew_patch:
        task, suite = 'MAIN344', 'Crew344'
    if args.emergency_return:
        task, suite = 'MAIN338', 'Emergency338'
    if args.diversion:
        task, suite = 'MAIN339', 'Emergency339'
    if args.yard_preview:
        task, suite = 'MAIN341', 'Yard341'
    if args.supply_delivery:
        task, suite = 'MAIN345', 'Supply345'
    if args.current_repair_return:
        task, suite = 'MAIN364', 'Drive364/native'
    if args.crew_entry:
        task, suite = 'MAIN368', 'Crew368/native'
    if args.pump_stock:
        task, suite = 'MAIN399', 'Repair399/baseline' if args.baseline399 else 'Repair399/native'
    if args.repair_scope:
        task, suite = 'MAIN400', 'Repair400/native'
    if args.yard_recovery:
        task, suite = 'MAIN401', 'Recovery401/native'
    out = LAB / 'Automation/Evidence' / suite / datetime.datetime.now().strftime('%Y%m%d-%H%M%S-%f')
    out.mkdir(parents=True)
    source_snapshot = {p.relative_to(LAB/source).as_posix():sha(p) for p in (LAB/source).rglob('*') if p.is_file()}
    if args.crew_entry or args.pump_stock or args.repair_scope or args.yard_recovery:
        (out/'source-hashes.json').write_text(json.dumps(source_snapshot,indent=2),'utf-8')
    fixtures = host / 'Automation/Verification' / ('save_drive336_' + uuid.uuid4().hex)
    assert not fixtures.exists()
    report = host / 'Automation/Evidence' / ('emergency338-native.json' if args.emergency_return else 'field337-native.json' if patch else 'drive336-native.json')
    assert not report.exists()
    env = dict(os.environ, WAYFARER_COMMANDLET='1', WAYFARER_PROCESSING268_FIXED='MAIN268',
               WF336_ROOT=str(fixtures), DOTNET_CLI_TELEMETRY_OPTOUT='1')
    code = template.read_text('utf-8-sig').split('    Check(TEXT("new and static legacy')[0]
    code = code.replace('#include "WayfarerProcessing.h"', '#include "WayfarerProcessing.h"\n#include "WayfarerDriveDamage.h"\n#include "WayfarerPursuit.h"')
    if args.emergency_return or args.diversion or args.yard_preview or args.yard_recovery:
        code = '#include "WayfarerStellarTransit.h"\n#include "WayfarerFreightSecurity.h"\n' + code
    code = code.replace('FPaths::ProjectDir()/TEXT("Automation/Verification/save_processing268_")+FGuid::NewGuid().ToString(EGuidFormats::Digits)', 'FPlatformMisc::GetEnvironmentVariable(TEXT("WF336_ROOT"))')
    code = code.replace('auto Finish=[&]', 'auto Stats=Make();auto Finish=[&]')
    if args.crew_entry:
        code = code.replace('bool WriteOk=true;', 'TFunction<bool(const Map&)> Reject;int Rejected=0;bool WriteOk=true;')
        code = code.replace('Writes++;return WriteOk&&Store->Persist(D);', 'Writes++;if(Reject&&Reject(D)){Rejected++;return false;}return WriteOk&&Store->Persist(D);')
        env['WF368_OUT'] = str(out)
    code = code.replace('{"task","MAIN268"}','{"task","'+task+'"},{"metrics",Stats}').replace('processing268-native.json',report.name)
    journey = (HERE / 'damage-audit.inl').read_text('utf-8')
    if args.crew_entry:
        journey = (TOOLS / 'Crew368/native.inl').read_text('utf-8')
        pin = json.loads((LAB/'Automation/Evidence/Return340/development.json').read_bytes())
        evidence = (LAB/pin['journey']).resolve()
        assert evidence.is_relative_to((LAB/'Automation/Evidence').resolve()) and sha(evidence)==pin['sha256']
        raw = evidence.read_text('utf-8-sig').split('"returnChoiceSeed":',1)[1].lstrip()
        value, end = json.JSONDecoder().raw_decode(raw)
        assert hashlib.sha256(raw[:end].encode('utf-8-sig')).hexdigest()==pin['seedSha256']
        assert value['credits']==value['economy']['opening']==0 and value['paid']==value['economy']['legacy_paid']==[]
        value['credits']=value['economy']['opening']=1010
        value['paid']=['legacy-training-freight'];value['economy']['legacy_paid']=list(value['paid'])
        seed=out/'return-seed.json';seed.write_text(json.dumps(value,ensure_ascii=False),'utf-8')
        env['WF368_SEED']=str(seed)
        (out/'inputs.json').write_text(json.dumps(dict(source=str(evidence),sha256=sha(evidence),seed=str(seed),seedSha256=sha(seed)),indent=2),'utf-8')
    if args.current_repair_return:
        proof = LAB / 'Automation/Evidence/Drive364/shipping'
        expected = '2964f410d6e7fe68b3b399ed9f935a047243a4c6f21acf268206e7a5e42819dd'
        seeds = {}
        for label, mode in [('PLAYER', 'portkit720'), ('CREW', 'crewdrive1080')]:
            receipt = json.loads((proof / (mode + '.json')).read_text('utf-8-sig'))
            assert receipt['passed'] and receipt['pid'] is None and receipt['sha256'] == expected
            fixture = Path(receipt['fixture']).resolve()
            assert fixture.parent == (LAB / 'Builds/Wayfarer-Playable-362-r3/Windows/WayfarerCandidate/Automation/Verification').resolve()
            assert fixture.name.startswith('save_package_') and not fixture.is_symlink()
            assert sha(fixture / 'audit-seed.json') == receipt['seedSha256']
            state = (fixture / 'campaign-unreal.json').resolve()
            assert state.parent == fixture
            env['WF364_' + label] = str(state)
            seeds[label] = dict(receipt=str(proof / (mode + '.json')), path=str(state), sha256=sha(state))
        (out / 'inputs.json').write_text(json.dumps(seeds, indent=2), encoding='utf-8')
        journey = (TOOLS / 'Drive364/continuation.inl').read_text('utf-8')
    if args.supply_delivery:
        proof = LAB / 'Automation/Evidence/Supply345/normal'
        run = json.loads((proof/'portkit1080.json').read_text('utf-8-sig'))
        assert run['passed'] and run['pid'] is None and run['mode']=='portkit1080'
        assert run['sha256']==json.loads((proof/'plan.json').read_text('utf-8-sig'))['normalExecutableSHA']
        fixture = Path(run['fixture']).resolve()
        assert fixture.parent==(LAB/'Builds/Wayfarer-Playable-345/Windows/WayfarerCandidate/Automation/Verification').resolve()
        assert fixture.name.startswith('save_package_') and sha(fixture/'audit-seed.json')==run['seedSha256']
        for label, name in [('DIRECT','audit-seed.json'),('PATCHED','campaign-unreal.json')]:
            src=(fixture/name).resolve()
            assert src.parent==fixture
            env['WF345_'+label]=str(src)
        journey=(HERE/'supply-delivery.inl').read_text('utf-8')
    if args.emergency_return:
        journey = (TOOLS / 'Emergency338' / 'return-audit.inl').read_text('utf-8')
    if args.diversion or args.yard_preview or args.yard_recovery:
        journey = (TOOLS / 'Emergency338' / 'diversion-audit.inl').read_text('utf-8')
    if args.yard_recovery:
        code='#include "WayfarerYard.h"\n#include "WayfarerRepairAudit.h"\n#include "WayfarerEngineerAudit.h"\n#include "WayfarerTransportAudit.h"\n#include "WayfarerFarmTradeAudit.h"\n#include "WayfarerMineTradeAudit.h"\n#include "WayfarerReliabilityAudit.h"\n'+code
        env['WF401_OUT']=str(out)
        anchor='    if(!Check(TEXT("reach origin of signed eight-unit food run")'
        prefix='''    auto Initial401=FWayfarerSession::Initial();Set(Initial401,"credits",1010);Set(Initial401,"paid",Array({"synthetic-prior-voyage"}));Set(Initial401,"economy",WFEconomy::Initial(1010,A(Initial401,"paid")));
    if(!Check(TEXT("independent funded legacy campaign"),F.Seed(Initial401)))return Finish();
'''
        assert journey.count(anchor)==1;journey=journey.replace(anchor,prefix+anchor)
        anchor='    F.G->Session.DriveDamageCandidate=true;F.G->Session.SmoothFlightCandidate=true;'
        journey=journey.replace(anchor,'    FFileHelper::SaveStringToFile(Json(F.D()),*(FPlatformMisc::GetEnvironmentVariable(TEXT("WF401_OUT"))/TEXT("shipping-seed.json")),FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);\n'+anchor)
        anchor='    if(!Check(TEXT("reload at yard and deliver at the original mining port exactly once")'
        assert journey.count(anchor)==1;journey=journey.replace(anchor,(TOOLS/'Recovery401/native.inl').read_text('utf-8')+'\n'+anchor)
        anchor='    return Finish();\n'
        pos=journey.rfind(anchor)
        core='''    Check(TEXT("complete high-risk voyage retains paid recovery at settlement"),WFDriveDamage::Capacity(F.D(),true)==1.&&A(F.D(),"paid").Num()==2);
    auto Core=Make({{"freight",WFReliabilityAudit::Freight()},{"transport",WFTransportAudit::Run()},{"farm",WFFarmTradeAudit::Run()},{"mine",WFMineTradeAudit::Run()},{"repair",WFRepairAudit::Run()},{"crew",WFEngineerAudit::Run()}});
    FFileHelper::SaveStringToFile(Json(Core),*(FPlatformMisc::GetEnvironmentVariable(TEXT("WF401_OUT"))/TEXT("core.json")),FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);
'''
        journey=journey[:pos]+core+journey[pos:]
        # One prior synthetic payment funds the test; original voyage remains separate.
        journey=journey.replace('A(F.D(),"paid").Num()==1','A(F.D(),"paid").Num()==2').replace('A(F.D(),"paid").IsEmpty()','A(F.D(),"paid").Num()==1')
    if args.yard_preview:
        code='#include "WayfarerYard.h"\n'+code
        anchor='    if(!Check(TEXT("reload at yard and deliver at the original mining port exactly once")'
        assert journey.count(anchor)==1
        journey=journey.replace(anchor,(HERE/'yard-preview.inl').read_text('utf-8')+'\n'+anchor)
    if patch:
        head, tail = journey.rsplit('return Finish();', 1)
        assert not tail.strip()
        journey = head + (HERE / 'field-patch-audit.inl').read_text('utf-8')
    if args.crew_patch:
        anchor='    const auto WithKit=Clone(F.D());'
        assert journey.count(anchor)==1
        journey=journey.replace(anchor,anchor+'\n{\n'+(HERE/'crew-patch-audit.inl').read_text('utf-8')+'\n}')
    if args.repair_scope:
        code='#include "WayfarerRepair.h"\n#include "WayfarerYard.h"\n#include "WayfarerRepairAudit.h"\n#include "WayfarerEngineerAudit.h"\n#include "WayfarerTransportAudit.h"\n#include "WayfarerFarmTradeAudit.h"\n#include "WayfarerMineTradeAudit.h"\n#include "WayfarerReliabilityAudit.h"\n'+code
        head,tail=journey.rsplit('return Finish();',1);assert not tail.strip()
        journey=head+(TOOLS/'Repair400/native.inl').read_text('utf-8')
        env['WF400_OUT']=str(out)
        env['WF400_BASECORE']=str(LAB/'Automation/Evidence/Repair399/baseline/20261107-223829-533206/core.json')
    if args.pump_stock:
        code='#include \"WayfarerPumpStock.h\"\n#include \"WayfarerColdChain.h\"\n#include \"WayfarerPackageAudit.h\"\n#include \"WayfarerRepairAudit.h\"\n#include \"WayfarerEngineerAudit.h\"\n'+code
        journey=(TOOLS/'Repair399/native.inl').read_text('utf-8')
        env['WF399_OUT']=str(out)
        env['WF399_BASECORE']=str(LAB/'Automation/Evidence/Repair399/baseline/20261107-223829-533206/core.json')
        code='#include \"WayfarerTransportAudit.h\"\n#include \"WayfarerFarmTradeAudit.h\"\n#include \"WayfarerMineTradeAudit.h\"\n#include \"WayfarerReliabilityAudit.h\"\n'+code
    if args.baseline399:
        code=template.read_text('utf-8-sig').split('    Check(TEXT(\"new and static legacy')[0]
        code='#include \"WayfarerTransportAudit.h\"\n#include \"WayfarerMineTradeAudit.h\"\n#include \"WayfarerReliabilityAudit.h\"\n'+code
        code=code.replace('processing268-native.json',report.name)
        journey='auto Core=Make({{\"freight\",WFReliabilityAudit::Freight()},{\"transport\",WFTransportAudit::Run()},{\"mine\",WFMineTradeAudit::Run()}}); FFileHelper::SaveStringToFile(Json(Core),*(FPlatformMisc::GetEnvironmentVariable(TEXT(\"WF399_OUT\"))/TEXT(\"core.json\")));return Finish();'
    code += journey + '\n}\n'
    project = str(host / 'HostProject.uproject')
    build = [str(engine/'Binaries/ThirdParty/DotNet/10.0/win-x64/dotnet.exe'), str(engine/'Binaries/DotNET/UnrealBuildTool/UnrealBuildTool.dll'),
             'UnrealEditor','Win64','Development','-Project='+project,'-NoHotReload','-NoUBA','-NoXGE','-MaxParallelActions=3','-log='+str(out/'ubt.log')]
    if args.pump_stock:build.append('-ForceHeaderGeneration')
    run = [str(engine/'Binaries/Win64/UnrealEditor-Cmd.exe'),project,'-run=WayfarerProcessing268Audit',*runner.FLAGS]
    print(out, flush=True)
    save_report=host/'Automation/Evidence/save-core-verification.json'
    old_save_report=save_report.read_bytes() if (args.pump_stock or args.yard_recovery) and save_report.exists() else None
    with reserve('build',timeout=60,three_action_compile=True), tempfile.TemporaryDirectory(prefix='wf336-restore-') as backup:
        runner.idle(host)
        changes = {}
        incoming_times = {}
        incoming=LAB/'Automation/Evidence/Repair399/source-before' if args.baseline399 else LAB/source
        for src in incoming.rglob('*'):
            if src.suffix not in ('.h','.cpp','.inl','.cs'):continue
            dst = host/source/src.relative_to(incoming)
            if not dst.is_file() or sha(dst)!=sha(src):
                changes[dst]=src.read_bytes()
                incoming_times[dst]=(src.stat().st_atime_ns,src.stat().st_mtime_ns)
        changes[harness] = code.encode()
        if (args.pump_stock and not args.baseline399) or args.yard_recovery:
            for relative in ('SourceData/domain-unity-oracle.json','Automation/Fixtures/catalog-legacy-v1.json'):
                changes[host/relative]=(LAB/relative).read_bytes()
        binaries = [p for p in [*(host/plugin/'Binaries/Win64').glob('UnrealEditor*'),host/'Binaries/Win64/UnrealEditor.target'] if p.is_file()]
        assert len(binaries)>=3
        before = {p:p.read_bytes() if p.exists() else None for p in changes}
        before_times = {p:(p.stat().st_atime_ns,p.stat().st_mtime_ns) for p in changes if p.exists()}
        for p in binaries:shutil.copy2(p,Path(backup)/p.name)
        cache_file=host/'pump399-materialized.json'
        cache=json.loads(cache_file.read_bytes()) if args.pump_stock and cache_file.exists() else {}
        applied_cache={}
        try:
            for p,b in changes.items():
                p.parent.mkdir(exist_ok=True,parents=True)
                p.write_bytes(b)
                if not args.pump_stock and p!=harness and p in incoming_times:os.utime(p,ns=incoming_times[p])
                if args.pump_stock:
                    key=str(p.relative_to(host));digest=hashlib.sha256(b).hexdigest()
                    if p!=harness and cache.get(key,{}).get('sha')==digest:os.utime(p,ns=(cache[key]['time'],cache[key]['time']))
                    applied_cache[key]=dict(sha=digest,time=p.stat().st_mtime_ns)
            if runner.hidden(build,host,env,'compile',out):raise RuntimeError('Build failed: '+str(out/'ubt.log'))
            if args.pump_stock:cache_file.write_text(json.dumps(applied_cache),'utf8')
            if args.reuse_pump_native:
                prior=args.reuse_pump_native.resolve()
                assert prior.parent==(LAB/'Automation/Evidence/Repair399/native').resolve()
                previous_sources=json.loads((prior/'source-hashes.json').read_bytes())
                changed={k for k in set(previous_sources)|set(source_snapshot) if previous_sources.get(k)!=source_snapshot.get(k)}
                assert changed <= {'Private/WayfarerPump399Audit.inl'}, 'Only the fixed Shipping audit may differ; gameplay evidence cannot be relabelled'
                for phase in ('journey','reopen'):
                    result=json.loads((prior/(phase+'.json')).read_text('utf-8-sig'))
                    safety_root=prior
                    while not (safety_root/(phase+'-safety.json')).is_file():
                        link=json.loads((safety_root/'reused-native.json').read_bytes())
                        origin=Path(link['source']).resolve()
                        assert origin.parent==prior.parent and origin!=safety_root and sha(origin/(phase+'.json'))==link['hashes'][phase+'.json']
                        safety_root=origin
                    safety=json.loads((safety_root/(phase+'-safety.json')).read_bytes())
                    assert result['passed'] and safety['exitCode']==0 and safety['windows']==safety['endpoints']==0
                    shutil.copy2(safety_root/(phase+'-safety.json'),out/(phase+'-safety.json'))
                reused={}
                for name in ('journey.json','reopen.json','cases.json','core.json','legacy.json'):
                    shutil.copy2(prior/name,out/name);reused[name]=sha(prior/name)
                (out/'reused-native.json').write_text(json.dumps(dict(source=str(prior),hashes=reused,auditOnlyChanges=sorted(changed)),indent=2),'utf8')
            for phase in (() if args.reuse_pump_native else ('journey',) if args.baseline399 else ('journey','reopen')):
                env['WF336_PHASE'] = phase
                rc = runner.hidden(run,host,env,phase,out)
                if not report.is_file():raise RuntimeError('Missing report: '+str(out))
                dest = out/(phase+'.json')
                shutil.copy2(report,dest);report.unlink()
                result=json.loads(dest.read_text('utf-8-sig'))
                if rc or not result['passed']:raise RuntimeError(str([c for c in result['checks'] if not c['passed']]))
            if (args.pump_stock and not args.baseline399) or args.yard_recovery:
                prior_storage=prior/'save-core.json' if args.reuse_pump_native else None
                if prior_storage and prior_storage.is_file():
                    assert json.loads(prior_storage.read_text('utf-8-sig'))['passed']
                    shutil.copy2(prior_storage,out/'save-core.json')
                    reused['save-core.json']=sha(prior_storage)
                    (out/'reused-native.json').write_text(json.dumps(dict(source=str(prior),hashes=reused,auditOnlyChanges=sorted(changed)),indent=2),'utf8')
                else:
                    save_run=[str(engine/'Binaries/Win64/UnrealEditor-Cmd.exe'),project,'-run=WayfarerSaveAudit',*runner.FLAGS]
                    rc=runner.hidden(save_run,host,env,'save-core',out)
                    assert save_report.is_file(), 'Missing full storage regression'
                    shutil.copy2(save_report,out/'save-core.json')
                    assert rc==0 and json.loads(save_report.read_text('utf-8-sig'))['passed'], 'Storage regression failed'
            written=json.loads((out/'journey.json').read_text('utf-8-sig'))['finalState']
            if written != result['finalState']:raise RuntimeError('Reopened campaign differs from the settled campaign')
            if args.current_repair_return:
                before_metrics=json.loads((out/'journey.json').read_text('utf-8-sig'))['metrics']
                if before_metrics != result['metrics']:raise RuntimeError('Player or robot continuation differs after reopen')
                for label, seed in seeds.items():
                    assert sha(Path(seed['path'])) == seed['sha256'], label + ' Shipping seed changed'
        finally:
            if args.pump_stock or args.yard_recovery:
                if old_save_report is None:save_report.unlink(missing_ok=True)
                else:save_report.write_bytes(old_save_report)
            for p,b in before.items():
                if b is None:p.unlink(missing_ok=True)
                else:
                    p.write_bytes(b)
                    os.utime(p,ns=before_times[p])
            for p in binaries:
                shutil.copy2(Path(backup)/p.name,p)
                assert sha(p)==sha(Path(backup)/p.name)
            if fixtures.is_dir():
                assert fixtures.resolve().parent==(host/'Automation/Verification').resolve() and fixtures.name.startswith('save_drive336_') and not fixtures.is_symlink()
                shutil.rmtree(fixtures)
    if args.crew_entry:
        assert source_snapshot=={p.relative_to(LAB/source).as_posix():sha(p) for p in (LAB/source).rglob('*') if p.is_file()}, 'Source changed while testing'
        pin=dict(folder=str(out),sources=source_snapshot,hashes={n:sha(out/n) for n in ('journey.json','reopen.json','crew-seed.json')})
        (LAB/'Automation/Evidence/Crew368/native-current.json').write_text(json.dumps(pin,indent=2),'utf-8')
    if args.pump_stock and not args.baseline399:
        assert source_snapshot=={p.relative_to(LAB/source).as_posix():sha(p) for p in (LAB/source).rglob('*') if p.is_file()}
        (LAB/'Automation/Evidence/Repair399/native-current.json').write_text(json.dumps(dict(folder=str(out),sources=source_snapshot),indent=2),'utf-8')
    if args.repair_scope:
        assert source_snapshot=={p.relative_to(LAB/source).as_posix():sha(p) for p in (LAB/source).rglob('*') if p.is_file()}
        (LAB/'Automation/Evidence/Repair400/native-current.json').write_text(json.dumps(dict(folder=str(out),sources=source_snapshot),indent=2),'utf-8')
    if args.yard_recovery:
        assert source_snapshot=={p.relative_to(LAB/source).as_posix():sha(p) for p in (LAB/source).rglob('*') if p.is_file()}
        (LAB/'Automation/Evidence/Recovery401/native-current.json').write_text(json.dumps(dict(folder=str(out),sources=source_snapshot),indent=2),'utf-8')
    print(f'{task}: passed both isolated native processes.',flush=True)


if __name__=='__main__':main()
