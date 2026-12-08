"""Photograph the K-01 under way and exercise the title menu on disposable profiles."""
import os
import shutil
import sys
import tempfile
import uuid
from pathlib import Path

LAB=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(LAB/'Tools'))
from K01Bedding.publish_berth_wall import exact_link
from VesselSwitch821.candidate import background_scope,game,use_host_shell
from Workflow.builds import digest,load
from Workflow.resource_budget import acceptance_session,reserve

EV=LAB/'Automation/Evidence'
OUT=EV/'TitleDeparture1002'
BASE=EV/'PublicTitle1001/normal'

def photograph(spec,height,phase,output):
    root=Path(spec['root'])
    exe=Path(spec['exe']).relative_to(root)
    output.mkdir(parents=True,exist_ok=True)
    stamp=output/f'phase-{phase}.json'
    if not stamp.exists():
        with tempfile.TemporaryDirectory(dir=LAB/'Builds',prefix='QA-Departure-') as tmp:
            run=Path(tmp).resolve()
            assert run.parent==(LAB/'Builds').resolve()
            for name in spec['hashes']:
                rel=Path(name)
                assert not rel.is_absolute() and not {'..','saved','playerdata','userdata'}.intersection(s.lower() for s in rel.parts)
                if len(rel.parts)>1 and rel.suffix!='.pdb': exact_link(root/rel,run/rel)
            assert digest(run/exe)==spec['hashes'][exe.as_posix()]
            ident=uuid.uuid4().hex
            fixture=run/'WayfarerCandidate/Automation/Verification'/('save_package_'+ident)
            user=fixture/'UserData'
            config=user/'Saved/Config/Windows'
            config.mkdir(parents=True)
            (config/'Engine.ini').write_bytes(b'[SystemSettings]\nt.MaxFPS=30\n')
            args=[str(run/exe),'-WayfarerPackageAudit',f'-WayfarerAuditPhase={phase}','-WayfarerAuditId='+ident,
                  '-UserDir='+str(user),'-RenderOffScreen','-windowed','-ForceRes',f'-ResX={height*16//9}',f'-ResY={height}',
                  '-unattended','-nosplash','-nosound','-NoAudio','-NoLoadingScreen','-NoCrashDialog','-NoEpicPortal',
                  '-notraceserver','-UseFixedTimeStep','-FPS=60']
            if phase==108:
                args.append('-WayfarerFraming569')
                shutil.copyfile(EV/'Framing569/terminal-r1/shipping/720/crew-seed.json',fixture/'crew-seed.json')
            with reserve('texture'):
                try: game.run_tool(args,run,'client',output)
                finally:
                    for path in fixture.iterdir():
                        if path.is_file() and path.suffix in ('.json','.png'): shutil.copyfile(path,output/path.name)
    result=load(stamp)
    assert result['actualPackagedClient'] and result['passed'],result
    assert not any(result[key] for key in ('personalSaveAccessed','osInput','nativeWindow'))
    safety=load(output/'client-safety.json')
    assert safety['exitCode']==safety['windows']==safety['endpoints']==0
    return result

def prepare():
    if shell:=shutil.which('pwsh.exe'): os.environ.setdefault('WF_AUDIT_POWERSHELL',shell)
    use_host_shell()

if __name__=='__main__':
    prepare()
    with background_scope(OUT,task='K-01 title photograph'),acceptance_session():
        photograph(load(BASE/'static.json'),1080,108,OUT/'photography')
