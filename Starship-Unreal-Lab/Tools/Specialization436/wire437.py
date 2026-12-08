"""Exact audit routing only; preserve previous release paths and frozen evidence."""
import sys
from pathlib import Path
LAB=Path(__file__).resolve().parents[2];sys.path.insert(0,str(LAB/'Tools'))
from Session370.capture import read,write,sha
def edit(path,old,new,count=1):
    p=LAB/path;raw=p.read_bytes();a=old.encode();b=new.encode()
    if raw.count(b)==count:return
    assert raw.count(a)==count,(path,old[:80]);p.write_bytes(raw.replace(a,b))
if __name__=='__main__':
    p='Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private/WayfarerPackageAudit.cpp'
    edit(p,'#include "WayfarerRelayProject.h"','#include "WayfarerRelayProject.h"\n#include "WayfarerShipProfile.h"')
    edit(p,'#include "WayfarerRelay435Audit.inl"','#include "WayfarerRelay435Audit.inl"\n#include "WayfarerSpecialization437Audit.inl"')
    edit(p,'!FParse::Param(Cmd,TEXT("WayfarerRelay435"))','!FParse::Param(Cmd,TEXT("WayfarerRelay435"))&&!FParse::Param(Cmd,TEXT("WayfarerSpecialization437"))',2)
    edit(p,'if(Phase==127&&!FParse::Param(FCommandLine::Get(),TEXT("WayfarerRelay435")))','if(Phase==127&&!FParse::Param(FCommandLine::Get(),TEXT("WayfarerRelay435"))&&!FParse::Param(FCommandLine::Get(),TEXT("WayfarerSpecialization437")))')
    old='    if((Phase==125||Phase==126||Phase==127)&&FParse::Param(FCommandLine::Get(),TEXT("WayfarerRelay435")))'
    edit(p,old,'    if((Phase==125||Phase==126||Phase==127)&&FParse::Param(FCommandLine::Get(),TEXT("WayfarerSpecialization437"))){if(auto Result=Specialization437(R,*Person)){PresentationMetrics=Result;Check(TEXT("specialization and durable cold freight"),B(Result,"passed"));Finish(R);}return;}\n'+old)
    p='Tools/Session370/capture.py'
    edit(p,'def campaign_flags(version):','def campaign_flags(version):\n    if version == 437:\n        return [\'-WayfarerSpecialization437\']')
    edit(p,'r.get("baseVersion")==435','r.get("baseVersion") in (435,437)')
    edit(p,"(LAB/'Automation/Evidence/Relay435/normal').resolve(): (435, 'Relay435'),","(LAB/'Automation/Evidence/Relay435/normal').resolve(): (435, 'Relay435'),\n            (LAB/'Automation/Evidence/Specialization437/normal').resolve(): (437, 'Specialization437'),")
    edit(p,'{125,126,127} if normal_version==435','{125,126,127} if normal_version in (435,437)')
    print('MAIN437 audit routing ready; no installed client changed.')
