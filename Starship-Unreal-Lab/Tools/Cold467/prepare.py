"""Build a small isolated standby-cooling overlay; never edit production sources."""
import hashlib,json
from pathlib import Path

L=Path(__file__).resolve().parents[2]
HERE=Path(__file__).parent
SRC=L/'Plugins/WayfarerRuntime/Source/WayfarerRuntime'
rows=[]

def overlay(name,edits):
    p=SRC/name; raw=p.read_bytes(); text=raw.decode('utf-8-sig').replace('\r\n','\n')
    for old,new in edits:
        assert text.count(old)==1,(name,old,text.count(old))
        text=text.replace(old,new,1)
    out=HERE/'candidate'/name;out.parent.mkdir(parents=True,exist_ok=True)
    out.write_bytes(text.replace('\n','\r\n').encode('utf8'))
    rows.append(dict(path=name,productionSHA256=hashlib.sha256(raw).hexdigest(),candidateSHA256=hashlib.sha256(out.read_bytes()).hexdigest()))

overlay('Public/WayfarerColdChain.h',[
 ('WAYFARERRUNTIME_API bool Active(const Map& D);','WAYFARERRUNTIME_API bool Active(const Map& D);\nWAYFARERRUNTIME_API bool Standby(const Map& D);')])
overlay('Private/WayfarerColdChain.cpp',[
 ('#include "WayfarerShipProfile.h"','#include "WayfarerShipProfile.h"\n#include "WayfarerFleet.h"'),
 ('bool Valid(const Map& D)','// Derived from the existing vessel and unresolved fault, not a new saved timer.\nbool Standby(const Map& D){return Active(D)&&Broken(D)&&WFFleet::Model(M(D,"economy"))==TEXT("snowowl_c03");}\nbool Valid(const Map& D)'),
 ('if(Active(D)&&Has(Prior,"response")','if(Active(D)&&!Standby(D)&&Has(Prior,"response")'),
 ('Notes.Add(S(V,"event")==TEXT("fan")?TEXT("冷链警报：风机停转。可离席维修，巡航继续。"):TEXT("冷链警报：冷却泵异常。可离席维修，巡航继续。"));',
  'Notes.Add(Standby(D)?(S(V,"event")==TEXT("fan")?TEXT("风机停转，备用冷却已接管。"):TEXT("冷却泵异常，备用冷却已接管。")):(S(V,"event")==TEXT("fan")?TEXT("冷链警报：风机停转。可离席维修，巡航继续。"):TEXT("冷链警报：冷却泵异常。可离席维修，巡航继续。")));'),
 ('bool Emergency=B(V,"backup_on")&&N(V,"backup_left")>0;','const bool Redundant=Standby(D);\n    bool Emergency=!Redundant&&B(V,"backup_on")&&N(V,"backup_left")>0;'),
 ('double Target=Emergency?6:Bypassed(D)?8:Broken(D)?22:4,Rate=Emergency?.6:',
  'double Target=(Redundant||Emergency)?6:Bypassed(D)?8:Broken(D)?22:4,Rate=(Redundant||Emergency)?.6:'),
 ('if(Action==TEXT("backup"))return Active(D)&&','if(Action==TEXT("backup"))return Active(D)&&!Standby(D)&&'),
 ('if(Action==TEXT("cold_bypass"))return Active(D)&&','if(Action==TEXT("cold_bypass"))return Active(D)&&!Standby(D)&&'),
 ('Set(V,"response","defer");return TEXT("暂缓维修，旁路关闭',
  'Set(V,"response","defer");if(Standby(D))return TEXT("维修已暂缓，备用冷却保持运行。");return TEXT("暂缓维修，旁路关闭'),
 ('TEXT("站点供冷"):B(V,"backup_on")?', 'TEXT("站点供冷"):Standby(D)?TEXT("备用冷却运行"):B(V,"backup_on")?')])
overlay('Private/WayfarerInterface225.cpp',[
 ('#include "WayfarerColdChain.h"','#include "WayfarerColdChain.h"\n#include "WayfarerFleet.h"'),
 ('FString RiskDetails(const FWayfarerGameplay& G){auto D=G.Session.Data();',
  'FString RiskDetails(const FWayfarerGameplay& G){auto D=G.Session.Data();if(WFFleet::Model(M(D,"economy"))==TEXT("snowowl_c03"))return TEXT("主冷却故障时自动切换备用冷却，主系统仍需维修。");'),
 ('R.Backup=B(V,"backup_on")?N(V,"backup_left"):0;', 'R.Backup=!WFCold::Standby(D)&&B(V,"backup_on")?N(V,"backup_left"):0;'),
 ('if(R.Cold&&R.Fault&&!Bypass&&R.Backup<=0', 'if(R.Cold&&R.Fault&&!WFCold::Standby(D)&&!Bypass&&R.Backup<=0'),
 ('R.Cooling=!R.Cold?TEXT("待机"):Bypass?', 'R.Cooling=!R.Cold?TEXT("待机"):WFCold::Standby(D)?TEXT("备用冷却"):Bypass?')])
overlay('Private/WayfarerRepairUI.cpp',[
 ('else if(Id==TEXT("backup"))Reason=', 'else if(WFCold::Standby(D)&&In(Id,{"backup","cold_bypass"}))Reason=TEXT("standby");\n        else if(Id==TEXT("backup"))Reason='),
 ('Id==TEXT("backup")?V(B(V0,"backup_on")&&N(V0,"backup_left")>0)', 'Id==TEXT("backup")?V(!WFCold::Standby(D)&&B(V0,"backup_on")&&N(V0,"backup_left")>0)'),
 ('Effect=Backup?(Bypass?', 'Effect=WFCold::Standby(D)?TEXT("effect.defer.standby"):Backup?(Bypass?')])
overlay('Private/WayfarerInterface231.cpp',[
 ('FString Id=S(A,"reasonId");if(Id==TEXT("missing_part")&&', 'FString Id=S(A,"reasonId");if(Id==TEXT("standby"))return Copy(TEXT("detail.repair.alt.reason.standby"));if(Id==TEXT("missing_part")&&')])
overlay('Private/WayfarerInterfaceCopy231.inl',[
 ('static const struct {const TCHAR* Id;const TCHAR* Text;} CopyRows231[]={',
  'static const struct {const TCHAR* Id;const TCHAR* Text;} CopyRows231[]={\n// MAIN467 isolated candidate: not installed into the production copy table.\n{TEXT("effect.defer.standby"),TEXT("备用冷却继续保冷")},\n{TEXT("detail.repair.alt.reason.standby"),TEXT("备用冷却已接管")},')])
(HERE/'overlay.json').write_text(json.dumps(dict(task='MAIN467',scope='Isolated standby function and truthful projection only; no speed/cost decision, schema migration or production install.',files=rows),ensure_ascii=False,indent=2),'utf8')
print(f'Prepared {len(rows)} isolated files; production untouched.')
