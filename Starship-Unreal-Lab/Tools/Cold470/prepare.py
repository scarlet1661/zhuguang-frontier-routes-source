"""User-selected standby cooling / propulsion tradeoff, isolated over MAIN469."""
import hashlib,json
from pathlib import Path
L=Path(__file__).resolve().parents[2];T=Path(__file__).parent;OLD=L/'Tools/Cold469'
S=L/'Plugins/WayfarerRuntime/Source/WayfarerRuntime';rows={}
def sha(b):return hashlib.sha256(b).hexdigest()
for r in json.loads((OLD/'overlay.json').read_bytes())['files']:
    p=S/r['path'];b=(OLD/'candidate'/r['path']).read_bytes()
    assert sha(b)==r['candidateSHA256']
    if sha(p.read_bytes())!=r['productionSHA256']:
        assert r['path']=='Private/WayfarerInterface231.cpp'
        old='if(A.Id.StartsWith(TEXT("drive_")))continue;'
        new='if(A.Id.StartsWith(TEXT("drive_"))||In(A.Id,{"kit_issue","kit_return"}))continue;'
        assert sha(p.read_bytes().replace(new.encode(),old.encode()))==r['productionSHA256']
        assert b.count(old.encode())==1;b=b.replace(old.encode(),new.encode())
    rows[r['path']]=b
def edit(n,old,new):
    b=rows.get(n,(S/n).read_bytes());t=b.decode('utf-8-sig').replace('\r\n','\n')
    assert t.count(old)==1,(n,old)
    rows[n]=t.replace(old,new).replace('\n','\r\n').encode()
edit('Public/WayfarerColdChain.h','WAYFARERRUNTIME_API bool Standby(const Map& D);',
     'WAYFARERRUNTIME_API bool Standby(const Map& D);\nWAYFARERRUNTIME_API double DriveSpeedScale(const Map& D);')
edit('Private/WayfarerColdChain.cpp','bool Standby(const Map& D){',
     '// Equipment remains derated even after unloading, until the real repair completes.\n'
     'double DriveSpeedScale(const Map& D){return Broken(D)&&WFFleet::Model(M(D,"economy"))==TEXT("snowowl_c03")?.75:1.;}\n'
     'bool Standby(const Map& D){')
edit('Private/WayfarerGameplay.cpp','WFCold::Active(D)&&WFCold::Bypassed(D)?100.f:180.f,',
     'WFCold::Active(D)&&WFCold::Bypassed(D)?100.f:float(180.*WFCold::DriveSpeedScale(D)),')
edit('Public/WayfarerFreightPursuit.h','bool AtHelm=true,bool Hold=false);',
     'bool AtHelm=true,bool Hold=false,double SpeedScale=1.);')
edit('Private/WayfarerFreightPursuit.cpp','bool AtHelm,bool Hold){','bool AtHelm,bool Hold,double SpeedScale){')
edit('Private/WayfarerFreightPursuit.cpp','!FMath::IsFinite(Vertical))return false;',
     '!FMath::IsFinite(Vertical)||!FMath::IsFinite(SpeedScale)||SpeedScale<=0||SpeedScale>1)return false;')
edit('Private/WayfarerFreightPursuit.cpp','const auto Before=R;const auto Drive=WFPursuit::Hauler(Next.Load,R.TwinDrive->Available());',
     'const auto Before=R;auto Drive=WFPursuit::Hauler(Next.Load,R.TwinDrive->Available());\n'
     '        Drive.SpeedLimit=FMath::Min(Drive.SpeedLimit,WFPursuit::Hauler(Next.Load,1.).SpeedLimit*SpeedScale);')
edit('Private/WayfarerGameplayStellar.cpp','WFFreightPursuit::Advance(R,Delta,Manual,Vertical,External||Seated)',
     'WFFreightPursuit::Advance(R,Delta,Manual,Vertical,External||Seated,false,WFCold::DriveSpeedScale(Session.Data()))')
edit('Private/WayfarerGameplayStellar.cpp','#include "WayfarerDriveDamage.h"',
     '#include "WayfarerDriveDamage.h"\n#include "WayfarerColdChain.h"')
edit('Private/WayfarerInterface225.cpp','R.Limit=WFPursuit::Hauler(Pursuit.Load,Pursuit.Run.TwinDrive->Available()).SpeedLimit;',
     'R.Limit=FMath::Min(WFPursuit::Hauler(Pursuit.Load,Pursuit.Run.TwinDrive->Available()).SpeedLimit,WFPursuit::Hauler(Pursuit.Load,1.).SpeedLimit*WFCold::DriveSpeedScale(D));')
edit('Private/WayfarerInterface225.cpp','FString::Printf(TEXT("旁路保冷 · 推进上限 %.0f m/s"),R.Limit)',
     '(WFCold::DriveSpeedScale(D)<1?FString::Printf(TEXT("备用冷却 · 推进上限 %.0f m/s"),R.Limit):Bypass?FString::Printf(TEXT("旁路保冷 · 推进上限 %.0f m/s"),R.Limit):FString::Printf(TEXT("推进上限 %.0f m/s"),R.Limit))')
entries=[]
for n,b in rows.items():
    p=T/'candidate'/n;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b)
    entries.append(dict(path=n,productionSHA256=sha((S/n).read_bytes()),candidateSHA256=sha(b)))
o=dict(task='MAIN470',basis=str(OLD/'overlay.json'),basisSHA256=sha((OLD/'overlay.json').read_bytes()),files=entries,
       choice='Standby preserves freight; unrepaired C03 has 75% of normal load-dependent conventional speed ceiling. Existing lower damage limit wins. No quantum-duration change.',installed=False)
(T/'overlay.json').write_text(json.dumps(o,ensure_ascii=False,indent=2),encoding='utf8')
print('MAIN470 isolated overlay:',len(entries),'files; production unchanged.')
