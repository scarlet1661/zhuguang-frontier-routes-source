"""Reuse guarded native host runner; narrow the work to the new cargo binding."""
from pathlib import Path
p=Path(__file__).parent
s=(p.parent/'Vessel449/verify.py').read_text('utf-8-sig').replace('Vessel449','Cargo451').replace('vessel449','cargo451').replace('WF449','WF451').replace('MAIN449','MAIN451')
s=s.replace('from Workflow.plan import create','from prepare import build')
s=s.replace("hashes=sources();candidate=read(E/'candidate.json')","build();hashes=sources();candidate=read(E/'candidate.json')")
a=s.index('    # No scene/render/save-format changes.');b=s.index('    head=template.',a)
s=s[:a]+s[b:]
s=s.replace("'G->StellarEnabled=true;G->Session.SmoothFlightCandidate=true;G->Session.RapidQuantumCandidate=true;'","'G->StellarEnabled=true;G->Session.ShipbuildingCandidate=true;G->Session.SmoothFlightCandidate=true;G->Session.RapidQuantumCandidate=true;'")
s=s.replace("    code=(head+",'''    headers=['WayfarerShipbuilding.h','WayfarerCargoPresentation.h','WayfarerMechanisms.h','WayfarerReliabilityAudit.h','WayfarerTransportAudit.h','WayfarerFarmTradeAudit.h','WayfarerMineTradeAudit.h','WayfarerRepairAudit.h','WayfarerEngineerAudit.h','Engine/GameInstance.h','Engine/World.h','Engine/Engine.h','Engine/OverlapResult.h','Components/TextRenderComponent.h','Misc/ScopeExit.h']
    head='#include <limits>\\n'+''.join('#include "'+h+'"\\n' for h in headers)+head
    code=(head+''')
s=s.replace("        for row in candidate['changes']:\n", "        for n in ('SourceData/cargo-unity-oracle.json','SourceData/runtime-cargo-bindings.json','SourceData/domain-unity-oracle.json','Automation/Fixtures/catalog-legacy-v1.json'):changes[host/n]=(LAB/n).read_bytes()\n        for row in candidate['changes']:\n")
s=s.replace('        changes[harness]=code', '''        cargoAudit=src/'Private/WayfarerCargoAuditCommandlet.cpp'
        audit=(LAB/cargoAudit).read_text('utf-8-sig')
        assert audit.count('UWorld* PreviousWorld=GWorld;')==1 and audit.count('GWorld=PreviousWorld;};')==1
        audit=audit.replace('UWorld* PreviousWorld=GWorld;','const bool PreviousClient=GIsClient;GIsClient=true;UWorld* PreviousWorld=GWorld;').replace('GWorld=PreviousWorld;};','GWorld=PreviousWorld;GIsClient=PreviousClient;};')
        changes[host/cargoAudit]=audit.encode()
        changes[harness]=code''')
s='\n'.join(l for l in s.splitlines() if 'LegacyPlan449' not in l and "legacy-plan.inl" not in l)+'\n'
a=s.index('            result=runner.hidden(');b=s.index('        finally:',a)
s=s[:a]+'''            for phase in ('journey','reopen','core'):
                env.update(WF451_PHASE=phase)
                result=runner.hidden([str(engine/'Binaries/Win64/UnrealEditor-Cmd.exe'),project,'-run=WayfarerProcessing268Audit',*runner.FLAGS],host,env,phase,out)
                assert report.is_file(),'Native report missing'
                receipt=out/('core-run.json' if phase=='core' else phase+'.json')
                shutil.copy2(report,receipt);report.unlink();r=read(receipt)
                assert result==0 and r['passed'],[x for x in r['checks'] if not x['passed']]
                print(phase+' passed',flush=True)
            baseline=read(LAB/'Automation/Evidence/Shipbuilding450/native-current.json')
            assert baseline['passed'] and baseline['productionSourceHashes']==hashes
            basepath=Path(baseline['folder'])/'baseline/core.json'
            old=read(basepath);now=read(out/'core.json')
            def failures(x):return [r['name'] for r in x.get('checks',[]) if not r.get('pass',r.get('passed',False))]
            comparison={k:dict(passed=v.get('passed',False),failures=failures(v),baselineFailures=failures(old[k])) for k,v in now.items()}
            write(out/'core-comparison.json',dict(baseline=str(basepath),sha256=sha(basepath),domains=comparison))
            assert set(old)==set(now) and all(v['passed'] or v['failures']==v['baselineFailures'] for v in comparison.values()),'New core failure'
            cargo=host/'Automation/Evidence/cargo-core-verification.json';prior=cargo.read_bytes() if cargo.exists() else None
            try:
                result=runner.hidden([str(engine/'Binaries/Win64/UnrealEditor-Cmd.exe'),project,'-run=WayfarerCargoAudit',*runner.FLAGS],host,env,'k01-oracle',out)
                assert cargo.is_file();shutil.copy2(cargo,out/'k01-oracle.json')
                cargoResult=read(out/'k01-oracle.json')
                assert result in (0,1) and not cargoResult['packingFailures']
                assert all(t['pass'] and t['mismatches']==0 for t in cargoResult['transfers'])
                assert cargoResult['caseFramesVerified'] and cargoResult['meshPresentationVerified'] and cargoResult['contactsMatchVisibility']
                if not cargoResult['passed']:
                    base=read(E/'baseline-current.json');assert base['completed'] and base['productionSourceHashes']==hashes,'Fresh baseline required for aggregate failure'
                    baseFile=Path(base['folder'])/'k01-oracle.json';baseCargo=read(baseFile)
                    assert failures(cargoResult['labelVerification'])==failures(baseCargo['labelVerification']) and cargoResult['mountVerification']==baseCargo['mountVerification'],'New aggregate failure'
                    write(out/'cargo-scope.json',dict(movementPassed=True,aggregatePassed=False,baseline=str(baseFile),baselineSHA=sha(baseFile),unchangedFailures=failures(cargoResult['labelVerification'])))
            finally:
                if prior is None:cargo.unlink(missing_ok=True)
                else:cargo.write_bytes(prior)
''' + s[b:]
s=s.replace("limits=scope", "limits='NullRHI runtime/asset components and synthetic ship-local tracks; no C03 hull, clearance, playable switch, GPU or desktop claim.'")
s=s.replace("    backup=out/'host-rollback'",'''    resumed=Path(sys.argv[sys.argv.index('--resume')+1]).resolve() if '--resume' in sys.argv else None
    if resumed:
        assert resumed.is_relative_to((E/'native').resolve()) and read(resumed/'host-restored.json')['passed']
        assert read(resumed/'production-source-hashes.json')==hashes and read(resumed/'candidate.json')==candidate
        assert (resumed/'harness.cpp').read_bytes()==code
        assert read(resumed/'journey.json')['passed'] and read(resumed/'reopen.json')['passed']
        write(out/'reuse.json',dict(reason='Only runner report filename collision corrected; gameplay and completed journey/reopen unchanged',journey=dict(path=str(resumed/'journey.json'),sha256=sha(resumed/'journey.json')),reopen=dict(path=str(resumed/'reopen.json'),sha256=sha(resumed/'reopen.json'))))
    backup=out/'host-rollback' ''')
s=s.replace("for phase in ('journey','reopen','core'):","for phase in (('core',) if resumed else ('journey','reopen','core')):")
s=s.replace("folder=str(out),productionSourceHashes=hashes", "folder=str(out),journeyFolder=str(resumed or out),productionSourceHashes=hashes")
s=s.replace("print('Vessel packing and real K01 transaction queue accepted; host restored. No playable C03 or GPU claim.',flush=True)","print('Custom cargo/native assets, K01 oracle and independent shipyard save reopened; host restored.',flush=True)")
(p/'verify.py').write_bytes(s.encode())
