"""Compare the existing close tank LOD on MAIN649, with only an isolated assembly override."""
import os
import shutil
import sys
import tempfile
import uuid
from pathlib import Path
from hangar646 import game, probe, seed
from diagnose import L, read, write, ref, sha

out=L/'Automation/Evidence/TankDistance650'
normal=out.parent/'Tank649/normal'
stop=L/'Automation/stop-shipping-acceptance'


def prepare():
    out.mkdir(exist_ok=True)
    table=read(L/'Content/World428/Data/assembly.json')
    assert table==read(Path(read(normal/'packaged-world/review.json')['actual']['path']))
    row,=[r for r in table['pieces'] if r['id']=='outer_hub/reuse00']
    assert row['asset']=='/Game/World428/Reuse/SM_W02_Meadow_Tanks' and row['forcedLod']==3
    row['forcedLod']=1
    write(out/'assembly.json',table)
    listing=out/'contents.txt'
    mount='../../../WayfarerCandidate/Content/World428/Data/assembly.json'
    listing.write_text(f'"{out/"assembly.json"}" "{mount}"\n',encoding='utf8')
    pak=out/'Tanks650_P.pak'
    with game.reserve('cook'):
        game.run_tool([str(game.engine/'UnrealPak.exe'),str(pak),'-Create='+str(listing),
                      '-unattended','-NoCrashDialog','-notraceserver'],game.host,'pak',out)
    write(out/'inputs.json',dict(pak=ref(pak),assembly=ref(out/'assembly.json'),fixture=ref(seed),
           desktopPlan=ref(normal/'plan.json')))


def capture(height):
    assert height in (720,1080) and not stop.exists()
    base=read(normal/'static.json')
    root=Path(base['root']);dest=out/str(height);dest.mkdir()
    inputs=read(out/'inputs.json');pak=out/'Tanks650_P.pak'
    assert inputs['pak']==ref(pak) and inputs['fixture']==ref(seed) and inputs['desktopPlan']==ref(normal/'plan.json')
    client=probe.module('distance650guard',L/'Tools/World279/native.py')
    original_guard=client.guard.processes
    def guarded_processes():
        assert not stop.exists()
        return original_guard()
    client.guard.processes=guarded_processes
    with tempfile.TemporaryDirectory(prefix='Tanks650-test-',dir=L/'Builds') as tmp:
        clone=Path(tmp).resolve()
        assert clone.parent==(L/'Builds').resolve() and not clone.is_symlink()
        for name,digest in base['hashes'].items():
            rel=Path(name)
            assert not rel.is_absolute() and '..' not in rel.parts and not {'saved','playerdata','userdata'} & {s.lower() for s in rel.parts}
            if len(rel.parts)<2:continue
            src=root/rel;target=clone/rel
            assert sha(src)==digest
            target.parent.mkdir(exist_ok=True,parents=True)
            if rel==probe.EXE:shutil.copy2(src,target)
            else:os.link(src,target)
        target=clone/'WayfarerCandidate/Content/Paks'/pak.name
        assert not target.exists()
        shutil.copy2(pak,target)
        ident=uuid.uuid4().hex
        fixture=clone/'WayfarerCandidate/Automation/Verification'/('save_package_'+ident)
        cfg=fixture/'UserData/Saved/Config/Windows'
        cfg.mkdir(parents=True)
        (cfg/'Engine.ini').write_text('[SystemSettings]\nt.MaxFPS=30\n',encoding='utf8')
        shutil.copy2(seed,fixture/'crew-seed.json')
        args=[str(clone/probe.EXE),'-WayfarerPackageAudit','-WayfarerAuditId='+ident,'-WayfarerAuditPhase=108',
              '-WayfarerTank649','-UserDir='+str(fixture/'UserData'),'-RenderOffScreen','-unattended','-nosplash',
              '-nosound','-NoAudio','-NoCrashDialog','-NoEpicPortal','-notraceserver','-windowed','-ForceRes',
              f'-ResX={height*16//9}',f'-ResY={height}']
        try:
            assert client.hidden(args,clone,dict(os.environ),'client',dest)==0
            result=read(fixture/'phase-108.json')
            assert result['passed'] and not any(result[k] for k in ('nativeWindow','osInput','personalSaveAccessed'))
            baseline=out.parent/f'Tank649/terminal/shipping/{height}'
            assert result['presentationMetrics']==read(baseline/'phase-108.json')['presentationMetrics']
            shot=fixture/'orbit-feet.png'
            shutil.copy2(shot,dest/shot.name)
            write(dest/'comparison.json',dict(candidate=ref(dest/shot.name),baseline=ref(baseline/shot.name),
                 executable=ref(root/probe.EXE),override=ref(pak),cameraMatched=True,
                 isolated=True,installed=False,personalSaveAccessed=False))
        finally:
            client.guard.processes=original_guard
            if (fixture/'phase-108.json').exists():shutil.copy2(fixture/'phase-108.json',dest/'phase-108.json')


if __name__=='__main__':
    if sys.argv[1]=='prepare':prepare()
    else:capture(int(sys.argv[1]))
