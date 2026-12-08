"""One-time exact integration of the reviewed visual and its ordinary-client audit."""
import sys
from pathlib import Path
LAB=Path(__file__).resolve().parents[2];sys.path.insert(0,str(LAB/'Tools'))
from Session370.capture import read,write,sha
from Workflow import plan
SOURCE='Plugins/WayfarerRuntime/Source/WayfarerRuntime/'
def edit(path,old,new,count=1):
    p=LAB/path;raw=p.read_bytes();a=old.encode();b=new.encode()
    if raw.count(b)==count:return
    assert raw.count(a)==count,(path,old[:80]);p.write_bytes(raw.replace(a,b))
def main():
    p=SOURCE+'Private/WayfarerPackageAudit.cpp'
    edit(p,'#include "WayfarerProcessing.h"','#include "WayfarerProcessing.h"\n#include "WayfarerRelayProject.h"')
    edit(p,'#include "WayfarerStation434Audit.inl"','#include "WayfarerStation434Audit.inl"\n#include "WayfarerRelay435Audit.inl"')
    edit(p,'||Phase==125||Phase==127){','||Phase==125||(Phase==127&&!FParse::Param(Cmd,TEXT("WayfarerRelay435")))){',2)
    edit(p,'if(Phase==127){if(auto Result=Exterior411','if(Phase==127&&!FParse::Param(FCommandLine::Get(),TEXT("WayfarerRelay435"))){if(auto Result=Exterior411')
    edit(p,'    if(Phase==125||Phase==126){if(auto Result=',
        '    if((Phase==125||Phase==126||Phase==127)&&FParse::Param(FCommandLine::Get(),TEXT("WayfarerRelay435"))){if(auto Result=Relay435(R,*Person)){PresentationMetrics=Result;Check(TEXT("persistent relay construction and supply"),B(Result,"passed"));Finish(R);}return;}\n    if(Phase==125||Phase==126){if(auto Result=')
    p='Tools/Session370/capture.py'
    edit(p,'def campaign_flags(version):','def campaign_flags(version):\n    if version == 435:\n        return [\'-WayfarerRelay435\']')
    edit(p,"(LAB/'Automation/Evidence/Station434/normal').resolve(): (434, 'Station434'),","(LAB/'Automation/Evidence/Station434/normal').resolve(): (434, 'Station434'),\n            (LAB/'Automation/Evidence/Relay435/normal').resolve(): (435, 'Relay435'),")
    edit(p,'assert SHOTS.keys()==({127} if','assert SHOTS.keys()==({125,126,127} if normal_version==435 else {127} if')
    edit(p,'if phase in (120,123,126):','if phase in (120,123,126) or (phase==127 and prior.get("baseVersion")==435):')
    p='Tools/UI298/release.py'
    old='    originals={f:f.read_bytes() if f.exists() else None for f in changes}'
    new='''    if version>=435:
        relay=read(E/'Relay435/assets/reload.json')
        assert relay['passed'] and relay['triangles']==180 and relay['originalBoundsMaxDifferenceCm']==0
        for name,digest in relay['assets'].items():
            rel=Path(name);assert rel.parts[:2]==('Content','Relay435') and rel.suffix=='.uasset' and '..' not in rel.parts
            original=LAB/'Automation/Work/Exterior427Assets'/rel;assert sha(original)==digest
            changes[HOST/rel]=original.read_bytes()
        changes[config]+=b'\\n[/Script/UnrealEd.ProjectPackagingSettings]\\n+DirectoriesToAlwaysCook=(Path="/Game/Relay435")\\n[WayfarerWorld]\\nRelayRestoration=True\\n'
'''+old
    edit(p,old,new)
    paths=read(LAB/'Automation/Evidence/Relay435/development-plan.json')['paths']
    paths+= [SOURCE+n for n in ('Public/WayfarerWorld.h','Private/WayfarerOuterArt.cpp','Private/WayfarerGameRuntime.cpp','Private/WayfarerWorldStellar.cpp','Private/WayfarerRelay435Audit.inl','Private/WayfarerPackageAudit.cpp')]
    paths+=['Tools/UI298/release.py','Tools/Session370/capture.py','Tools/Relay435/wire.py','Automation/Evidence/Relay435/assets/reload.json']
    write(LAB/'Automation/Evidence/Relay435/development-visual-plan.json',plan.create(list(dict.fromkeys(paths)),task='MAIN435',impacts=['core','navigation','transaction','visual'],surfaces=2))
    print('Ordinary candidate only; installed client and editor remain MAIN434.')
if __name__=='__main__':main()
