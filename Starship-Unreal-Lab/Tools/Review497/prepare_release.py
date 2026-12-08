"""MAIN498: fix the actual counter lifetime and install only two accepted private meshes."""
import json, shutil, sys
from pathlib import Path
sys.dont_write_bytecode=True
L=Path(__file__).resolve().parents[2]; E=L/'Automation/Evidence/Review497'
sys.path.insert(0,str(L/'Tools'))
from Session370.capture import read,write,sha
rows=[]
def edit(rel, transform):
    p=L/rel; old=p.read_bytes(); b=E/'release-before'/rel
    assert not b.exists(),str(b)
    new=transform(old.decode('utf-8')).encode('utf-8'); assert new!=old
    b.parent.mkdir(parents=True,exist_ok=True); b.write_bytes(old); p.write_bytes(new)
    rows.append(dict(path=rel,before=sha(b),after=sha(p),backup=str(b)))
def once(t,a,b):
    assert t.count(a)==1,(a,t.count(a)); return t.replace(a,b,1)
edit('Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private/WayfarerGameRuntime.cpp',lambda t:once(t,'Game->Flight.State.Dock!=TEXT("outer_hub")||','Game->Flight.State.Dock!=Stations->DockedPort||'))
def audit(t):
    t=once(t,'if(Stage>=41&&Stage<=46)','if(Stage>=41&&Stage<=49)')
    t=once(t,'if(R.InteractionTarget()!=TEXT("station_trade")||!Press(Pilot,EKeys::E)||G.StationService!=TEXT("station_trade")||!Click(TEXT("market")))return Fail(TEXT("walked counter E opens existing industrial market"));','if(R.InteractionTarget()!=TEXT("station_trade")||!G.StationService.IsEmpty())return Fail(TEXT("walked counter is reachable before opening"));')
    t=once(t,'if(Stage==45){if(!Press(Pilot,EKeys::E)||!G.StationService.IsEmpty())return Fail(TEXT("E leaves counter to walking"));Leg=0;WalkStart=FPlatformTime::Seconds();Stage=46;return {};}', '''if(Stage==45){if(!Press(Pilot,EKeys::E)||G.StationService!=TEXT("station_trade")||!Click(TEXT("market")))return Fail(TEXT("walked counter E opens existing industrial market"));Warm=0;Stage=48;return {};}
    if(Stage==48){if(G.StationService!=TEXT("station_trade"))return Fail(TEXT("industrial market survives normal runtime ticks"));if(++Warm<60)return {};Stage=49;return {};}
    if(Stage==49){if(!Press(Pilot,EKeys::E)||!G.StationService.IsEmpty())return Fail(TEXT("E leaves counter to walking"));Leg=0;WalkStart=FPlatformTime::Seconds();Stage=46;return {};}''')
    return t
edit('Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private/WayfarerInterstellar492Audit.inl',audit)
assets=read(E/'native-r1/assets.json'); assert assets['passed']
host=L/'Automation/Work/Release382Assets'
for name,h in assets['assets'].items():
    p=L/name; src=host/name; assert sha(src)==h and not p.exists()
    p.parent.mkdir(parents=True,exist_ok=True); shutil.copy2(src,p)
    rows.append(dict(path=Path(name).as_posix(),before=None,after=sha(p)))
def assembly(t):
    a=json.loads(t); original=json.loads(t); n=0
    for r in a['pieces']:
        if r['id'] in ['industrial_exchange/interior/010','industrial_exchange/interior/018','industrial_exchange/interior/019']:
            r['asset']=r['asset'].replace('/Game/Station434/Meshes/SM_W05_','/Game/Industrial495/Interior/SM_W06I_')
            r['source']='ART-WORLD-06 candidate-counter-material-p0'; n+=1
    assert n==3 and a['contacts']==original['contacts']
    return json.dumps(a,ensure_ascii=False,indent=2)+'\n'
edit('Content/Industrial495/Data/assembly.json',assembly)
ai=read(L/'Automation/Evidence/Review496/asset-integration.json')
ai['assets']={Path(n).as_posix():h for n,h in ai['assets'].items()}
ai['data']={Path(n).as_posix():h for n,h in ai['data'].items()}
for n,h in assets['assets'].items():ai['assets'][Path(n).as_posix()]=h
ai['data']['Content/Industrial495/Data/assembly.json']=sha(L/'Content/Industrial495/Data/assembly.json')
write(E/'asset-integration.json',ai)
edit('Tools/UI298/release.py',lambda t:once(t,"industrial=read(E/'Review496/asset-integration.json')","industrial=read(E/('Review497/asset-integration.json' if version>=498 else 'Review496/asset-integration.json'))"))
def runner(t):
    t=once(t,'if version == 497:','if version in (497,498):')
    t=once(t,"(LAB/'Automation/Evidence/Review496/normal').resolve(): (497, 'Review496'),","(LAB/'Automation/Evidence/Review496/normal').resolve(): (497, 'Review496'),\n            (LAB/'Automation/Evidence/Review497/normal').resolve(): (498, 'Review497'),")
    t=t.replace('normal_version in (494,497)','normal_version in (494,497,498)').replace('normal_version==497','normal_version in (497,498)')
    return t
edit('Tools/Session370/capture.py',runner)
write(E/'release-integration.json',dict(task='MAIN498',files=rows,reason='Actual MAIN497 client closed industrial station market on next tick because guard was hardcoded to outer_hub.',
    counterScope='Contract service-P1 geometry replaces installed P0 only for industrial 010/018/019; bounds within .01 cm; existing boxes unchanged; total +976 triangles.',installed=False))
print('MAIN498 prepared; desktop unchanged.')
