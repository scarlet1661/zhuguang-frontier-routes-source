"""Enable the accepted CPU candidate only in the new ordinary release; keep desktop437."""
import sys,json,hashlib
from pathlib import Path
sys.dont_write_bytecode=True
LAB=Path(__file__).resolve().parents[2];E=LAB/'Automation/Evidence/Quantum441'
SRC=LAB/'Plugins/WayfarerRuntime/Source/WayfarerRuntime'
E.mkdir(parents=True,exist_ok=True)
def edit(p,replacements):
    raw=p.read_bytes();text=raw.decode('utf-8-sig').replace('\r\n','\n')
    for old,new,count in replacements:
        assert text.count(old)==count,(p.name,old[:80],text.count(old))
        text=text.replace(old,new)
    back=E/'source-before'/p.relative_to(LAB);assert not back.exists()
    back.parent.mkdir(parents=True,exist_ok=True);back.write_bytes(raw)
    p.write_bytes(text.replace('\n','\r\n').encode('utf8'))
edit(SRC/'Private/WayfarerPackageAudit.cpp',[
    ('#include "WayfarerPackageAudit.h"','#include "WayfarerPackageAudit.h"\n#include "WayfarerSmoothFlight.h"\n#include "WayfarerQuantumNavigation.h"',1),
    ('#include "WayfarerSpecialization437Audit.inl"','#include "WayfarerSpecialization437Audit.inl"\n#include "WayfarerRapid441Audit.inl"',1),
    ('!FParse::Param(Cmd,TEXT("WayfarerSpecialization437"))','!FParse::Param(Cmd,TEXT("WayfarerSpecialization437"))&&!FParse::Param(Cmd,TEXT("WayfarerRapid441"))',2),
    ('!FParse::Param(FCommandLine::Get(),TEXT("WayfarerSpecialization437"))','!FParse::Param(FCommandLine::Get(),TEXT("WayfarerSpecialization437"))&&!FParse::Param(FCommandLine::Get(),TEXT("WayfarerRapid441"))',1),
    ('    if(Phase==127&&!FParse::Param(FCommandLine::Get(),TEXT("WayfarerRelay435"))','    if((Phase==125||Phase==126||Phase==127)&&FParse::Param(FCommandLine::Get(),TEXT("WayfarerRapid441"))){if(auto Result=Rapid441(R,*Person)){PresentationMetrics=Result;Check(TEXT("rapid departure chain and physical handoff"),B(Result,"passed"));Finish(R);}return;}\n    if(Phase==127&&!FParse::Param(FCommandLine::Get(),TEXT("WayfarerRelay435"))',1),
])
edit(LAB/'Tools/Session370/capture.py',[
    ('r.get("baseVersion") in (435,437)','r.get("baseVersion") in (435,437,441)',1),
    ('def campaign_flags(version):','def campaign_flags(version):\n    if version == 441:\n        return [\'-WayfarerRapid441\']',1),
    ("        normal_roots = {","        normal_roots = {\n            (LAB/'Automation/Evidence/Quantum441/normal').resolve(): (441, 'Quantum441'),",1),
    ('normal_version in (435,437)','normal_version in (435,437,441)',1),
])
edit(LAB/'Tools/UI298/release.py',[
    ('    originals={f:f.read_bytes() if f.exists() else None for f in changes}',"    if version>=441:\n        changes[config]+=b'\\n[WayfarerFlightExperience]\\nRapidQuantumRoutes=True\\n'\n    originals={f:f.read_bytes() if f.exists() else None for f in changes}",1),
])
print('MAIN441 ordinary capture wired; installed program and editor config unchanged.')
