"""Extend existing manufacturing with a second recipe; isolated only."""
import hashlib,json,shutil,sys
from pathlib import Path
sys.dont_write_bytecode=True
L=Path(__file__).resolve().parents[2];H=Path(__file__).parent;C=H/'candidate';SRC=L/'Plugins/WayfarerRuntime/Source/WayfarerRuntime'
assert not C.exists()
shutil.copytree(L/'Tools/Interstellar487/candidate',C)
B=json.loads((L/'Tools/Interstellar487/baseline.json').read_text('utf-8'))
for name in ('Public/WayfarerManufacturing.h','Private/WayfarerManufacturing.cpp','Private/WayfarerSessionManufacturing.cpp','Private/WayfarerShipProfile.cpp'):
    shutil.copy2(SRC/name,C/name);B[name]=hashlib.sha256((SRC/name).read_bytes()).hexdigest()
(H/'baseline.json').write_text(json.dumps(B,indent=2)+'\n',encoding='utf-8',newline='\n')
def edit(n,reps):
    p=C/n;s=p.read_text('utf-8')
    for a,b in reps:
        assert s.count(a)==1,(n,a,s.count(a));s=s.replace(a,b)
    p.write_text(s,encoding='utf-8',newline='\n')
edit('Public/WayfarerManufacturing.h',[
 ('constexpr int32 Schema=18,Input=4,Fee=150,Cycles=2;', 'constexpr int32 Schema=18,Input=4,Fee=150,Cycles=2;\n// Trial recipe; not a change to the published cold-chain recipe.\nconstexpr int32 JumpSchema=24,JumpInput=8,JumpFee=600,JumpCycles=2,JumpSpace=4;\nWAYFARERRUNTIME_API bool OwnedJump(const WFData::Map& Economy);'),
 ('Quote(const WFData::Map& State);','Quote(const WFData::Map& State,const FString& Recipe=TEXT("cold_chain_v1"));'),
 ('StartEntry(const WFData::Map& Economy);','StartEntry(const WFData::Map& Economy,const FString& Recipe=TEXT("cold_chain_v1"));')])
edit('Public/WayfarerSession.h', [('ManufacturingQuote() const;', 'ManufacturingQuote(const FString& Recipe=TEXT("cold_chain_v1")) const;')])
edit('Public/WayfarerCatalog.h',[('LatestSaveSchema=23','LatestSaveSchema=24')])
edit('Public/WayfarerSaveStore.h',[('LatestEnvelopeVersion=32','LatestEnvelopeVersion=33')])
edit('Private/WayfarerSaveStore.cpp',[('if(I(State,"state_schema")>=23)return 32;', 'if(I(State,"state_schema")>=24)return 33;if(I(State,"state_schema")>=23)return 32;')])
edit('Private/WayfarerShipProfile.cpp',[
 ('if(In(S(Row,"kind"),{"ship_fit","module_fit"}))Profile=S(Row,"to");','if(S(Row,"kind")==TEXT("ship_fit")||(S(Row,"kind")==TEXT("module_fit")&&S(Row,"recipe")==TEXT("cold_chain_v1")))Profile=S(Row,"to");'),
 ('||S(Row,"kind")==TEXT("module_fit"))return true;', '||(S(Row,"kind")==TEXT("module_fit")&&S(Row,"recipe")==TEXT("cold_chain_v1")))return true;'),
 ('return Current(E)==TEXT("cold_chain")?-4:0;', 'return (Current(E)==TEXT("cold_chain")?-4:0)-(WFManufacturing::OwnedJump(E)?WFManufacturing::JumpSpace:0);'),
 ('24+4*WFEconomy::Level(E,TEXT("hold"))-(Profile==TEXT("cold_chain")?4:0)', '24+4*WFEconomy::Level(E,TEXT("hold"))-(Profile==TEXT("cold_chain")?4:0)-(WFManufacturing::OwnedJump(E)?WFManufacturing::JumpSpace:0)')])
edit('Private/WayfarerEconomy.cpp', [
 ('if(I(D,"state_schema")<WFManufacturing::Schema||!WFManufacturing::Replay(Replay,Entry))', 'if(I(D,"state_schema")<(S(Entry,"recipe")==TEXT("jump_core_v1")?WFManufacturing::JumpSchema:WFManufacturing::Schema)||!WFManufacturing::Replay(Replay,Entry))')])
edit('Private/WayfarerSessionManufacturing.cpp', [
 ('ManufacturingQuote() const{return ReadOnly?Reject("存档已保护。"):WFManufacturing::Quote(State);}', 'ManufacturingQuote(const FString& Recipe) const{return ReadOnly?Reject("存档已保护。"):WFManufacturing::Quote(State,Recipe);}'),
 ('const auto Current=ManufacturingQuote();', 'const auto Current=ManufacturingQuote(S(M(Q,"event"),"recipe"));'),
 ('FMath::Max(WFManufacturing::Schema,I(D,"state_schema"))', 'FMath::Max(S(M(Current,"event"),"recipe")==TEXT("jump_core_v1")?WFManufacturing::JumpSchema:WFManufacturing::Schema,I(D,"state_schema"))'),
 ('return Commit(D,TEXT("冷链组件已开始制造。"));', 'return Commit(D,S(M(Current,"event"),"recipe")==TEXT("jump_core_v1")?TEXT("跃迁核心已开始制造。"):TEXT("冷链组件已开始制造。"));'),
 ('return Commit(D,TEXT("冷链配置已安装。"));', 'return Commit(D,S(Event,"recipe")==TEXT("jump_core_v1")?TEXT("跃迁核心已安装。"):TEXT("冷链配置已安装。"));')])
edit('Private/WayfarerSession.cpp',[
 ('#include "WayfarerInterstellar.h"','#include "WayfarerInterstellar.h"\n#include "WayfarerManufacturing.h"'),
 ('if(Cross&&(!InterstellarCandidate', 'if(Cross&&!WFManufacturing::OwnedJump(M(State,"economy")))return Failure(TEXT("请先制造并安装跃迁核心。"));\n    if(Cross&&(!InterstellarCandidate'),
 ('(!InterstellarCandidate||!WFRelayProject::Online(M(State,"economy"))||!WFInterstellar::CorridorPlan(Dock(),Target).Valid)', '(!InterstellarCandidate||!WFManufacturing::OwnedJump(M(State,"economy"))||!WFRelayProject::Online(M(State,"economy"))||!WFInterstellar::CorridorPlan(Dock(),Target).Valid)')])
edit('Private/WayfarerSessionInterstellar.cpp',[
 ('#include "WayfarerColdChain.h"','#include "WayfarerColdChain.h"\n#include "WayfarerManufacturing.h"'),
 ('!WFRelayProject::Online(M(D,"economy"))||', '!WFRelayProject::Online(M(D,"economy"))||!WFManufacturing::OwnedJump(M(D,"economy"))||'),
 ('if(!InterstellarCandidate||ReadOnly||!State||', 'if(!InterstellarCandidate||ReadOnly||!State||!WFManufacturing::OwnedJump(M(State,"economy"))||')])
print('MAIN488 manufacturing/admission overlay prepared')
