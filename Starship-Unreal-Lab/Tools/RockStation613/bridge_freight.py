"""Reproduce the packaged freight check with the corrected observer in an isolated copy."""
import os
from pathlib import Path
import shutil
import sys
import tempfile
import uuid
from candidate_review import game, observe_stop_request

out = game.lab/'Automation/Evidence/BridgeFreight639'
source = game.lab/'Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private'
normal = game.lab/'Automation/Evidence/BinBridge637/normal'


def build():
    sys.path.insert(0,str(game.lab/'Tools/Patrol334'))
    import flight_audit
    flight_audit.OUT = out/'build'
    flight_audit.OUT.mkdir(parents=True,exist_ok=True)
    assert not (flight_audit.OUT/'build.json').exists()
    flight_audit.build(prepare=lambda: None, audit=source/'WayfarerPatch323Audit.inl',
                       edit_names=set(), marker=b'stellarMetresMoved')


def verify():
    checked = game.read(out/'build/build.json')
    program = out/'build'/game.exe.name
    origin = game.read(normal/'static.json')
    assert checked['testOnly'] and checked['hostRestored'] and game.digest(program)==checked['sha']
    assert origin['version']==637 and not origin['testOnly']
    previous = origin['sourceHashes']
    current = checked['productionSources']
    assert current.keys() == previous.keys()
    changed = {n for n in current if current[n] != previous[n]}
    audit_sources = {'WayfarerRuntime/Private/' + n for n in (
        'WayfarerPackageAudit.cpp', 'WayfarerClientAuditCommandlet.cpp', 'WayfarerFreightRiskAudit.inl',
        'WayfarerRoutePreviewAudit.cpp', 'WayfarerStellarArtAudit.cpp')}
    assert 'WayfarerRuntime/Private/WayfarerPackageAudit.cpp' in changed and changed <= audit_sources, changed
    root=game.lab/'Builds'
    with tempfile.TemporaryDirectory(prefix='BridgeFreight639-',dir=root) as td:
        clone=Path(td).resolve()
        assert clone.parent==root and not clone.is_symlink()
        for name,expected in origin['hashes'].items():
            rel=Path(name)
            assert not rel.is_absolute() and '..' not in rel.parts and not {'saved','playerdata','userdata'}.intersection(p.lower() for p in rel.parts)
            if len(rel.parts)==1: continue
            src=Path(origin['root'])/rel
            assert game.digest(src)==expected
            dst=clone/rel
            dst.parent.mkdir(parents=True,exist_ok=True)
            if rel==game.exe: shutil.copyfile(program,dst)
            else: os.link(src,dst)
        key=uuid.uuid4().hex
        fixture=clone/'WayfarerCandidate/Automation/Verification'/('save_package_'+key)
        fixture.mkdir(parents=True)
        for phase in range(4):
            logs=out/('phase-'+str(phase))
            logs.mkdir()
            args=[str(clone/game.exe),'-WayfarerPackageAudit','-WayfarerAuditId='+key,'-WayfarerAuditPhase='+str(phase),
                '-UserDir='+str(fixture/'UserData'),'-RenderOffScreen','-windowed','-ForceRes','-ResX=1280','-ResY=720',
                '-unattended','-nosplash','-nosound','-NoAudio','-NoLoadingScreen','-NoCrashDialog','-NoEpicPortal','-notraceserver']
            try:
                game.run_tool(args,clone,'client',logs)
            finally:
                for suffix in ('json','png'):
                    p=fixture/f'phase-{phase}.{suffix}'
                    if p.is_file(): shutil.copy2(p,logs/p.name)
            d=game.read(logs/f'phase-{phase}.json')
            assert d['passed'] and d['actualPackagedClient'] and not d['personalSaveAccessed']
            if phase==1:
                metrics=d['presentationMetrics']
                assert metrics['stellarMetresMoved']>0 and metrics['stellarElapsedAfter']>metrics['stellarElapsedBefore']
    game.write(out/'result.json',dict(passed=True,testOnly=True,phases=[0,1,2,3],installed=False,
                                      personalSaveAccessed=False,sha256=checked['sha']))

if __name__=='__main__':
    observe_stop_request()
    {'build':build,'verify':verify}[sys.argv[1]]()
