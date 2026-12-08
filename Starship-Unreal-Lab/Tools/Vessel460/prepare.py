"""Compose accepted isolated candidates and add only C03 instrument bindings."""
import sys
from pathlib import Path
sys.dont_write_bytecode=True
LAB=Path(__file__).resolve().parents[2];HERE=Path(__file__).parent;E=LAB/'Automation/Evidence/Vessel460'
SRC=LAB/'Plugins/WayfarerRuntime/Source/WayfarerRuntime'
P=LAB.parent/'Starship-Interior/artifacts/gameplay-art/ART-SHIP-C03-playable-v1/candidate-p3-cockpit-r1'
sys.path.insert(0,str(LAB/'Tools'))
from Session370.capture import read,write,sha
from Workflow.shared_markdown import insert_before
from Workflow.plan import create

def build():
    data={};origins={}
    for name in ('Shipbuilding450','Vessel456','Vessel457','Vessel458','Vessel459'):
        folder=LAB/'Tools'/name/'candidate'
        for p in folder.rglob('*'):
            if p.is_file():
                rel=p.relative_to(folder).as_posix();data[rel]=p.read_text('utf-8-sig');origins[rel]=str(p)
    def load(name):
        if name not in data:data[name]=(SRC/name).read_text('utf-8-sig');origins[name]=str(SRC/name)
        return data[name]
    def edit(name,old,new):
        body=load(name);assert body.count(old)==1,(name,old);data[name]=body.replace(old,new,1)
    h='Public/WayfarerInterface225.h';c='Private/WayfarerInterface225.cpp'
    edit(h,'    FBay Bays[5];','    int BayCount=5;\n    FBay Bays[5];')
    edit(c,'    for(int J=0;J<5;J++){auto& B0=R.Bays[J];B0.Installed=J!=2&&J!=4||WFEconomy::Level(E,TEXT("hold"))>=(J==2?1:2);B0.Capacity=FWayfarerCargo::BayCapacity[J];',
         '    R.BayCount=FMath::Min(5,G.Cargo.Visible.Num());\n    for(int J=0;J<R.BayCount;J++){auto& B0=R.Bays[J];B0.Installed=G.Cargo.UsesCustomRig()||J!=2&&J!=4||WFEconomy::Level(E,TEXT("hold"))>=(J==2?1:2);B0.Capacity=G.Cargo.SlotCapacity(J);')
    edit(c,'    for(const auto& B0:R.Bays)T+=','    for(int J=0;J<R.BayCount;++J){const auto& B0=R.Bays[J];T+=')
    edit(c,'FString::Printf(TEXT("%d / %d U"),B0.Units,B0.Capacity));','FString::Printf(TEXT("%d / %d U"),B0.Units,B0.Capacity));}')
    n='Private/WayfarerView.cpp'
    edit(n,'const int Caps[]={8,8,4,8,4};for(int J=0;J<5;J++){if(J==2&&WFEconomy::Level(E,TEXT("hold"))<1||J==4&&WFEconomy::Level(E,TEXT("hold"))<2)continue;',
         'for(int J=0;J<G.Cargo.Visible.Num();J++){if(!G.Cargo.UsesCustomRig()&&(J==2&&WFEconomy::Level(E,TEXT("hold"))<1||J==4&&WFEconomy::Level(E,TEXT("hold"))<2))continue;')
    edit(n,'G.Cargo.Visible[J].Units:0,Caps[J]);','G.Cargo.Visible[J].Units:0,G.Cargo.SlotCapacity(J));')
    n='Private/WayfarerInstrument225.h';body=load(n)
    start=body.index('            for(int I=0;I<5;I++){const auto& B=S.Bays[I];')
    end=body.index('\n',start);row=body[start:end]
    new=row.replace('for(int I=0;I<5;I++)','for(int I=0;I<S.BayCount;I++)').replace('double X=24+197.2*I;','const double Width=(976.-10.*(S.BayCount-1))/S.BayCount;double X=24+(Width+10)*I;')
    new=new.replace('181.2','Width-6').replace('187.2','Width').replace('159.','(Width-28)').replace(',159)',',Width-28)')
    edit(n,row,new)
    h='Public/WayfarerCabinPresentation.h';c='Private/WayfarerCabinPresentation.cpp'
    edit(h,'namespace WFUI226 { struct FDevice; }','namespace WFUI226 { struct FDevice; }\nnamespace WFUI225 { struct FSnapshot; }')
    edit(h,'    bool InitializeBindings();','    bool InitializeBindings();\n    bool InitializeVesselInstruments(const WFData::Map& Bindings);')
    edit(h,'    float InstrumentClock=0,DeviceClock=0;','    bool VesselInstruments=false;\n    WFUI225::FSnapshot ApplyInstruments(const FWayfarerGameplay& Game,float Delta,float BoardingExtension);\n    float InstrumentClock=0,DeviceClock=0;')
    edit(c,'    if(!Ready||Game.Cargo.Visible.Num()!=5)return;',
         '    if(!Ready)return;\n    if(VesselInstruments){ApplyInstruments(Game,Delta,BoardingExtension);return;}\n    if(Game.Cargo.Visible.Num()!=5)return;')
    body=load(c);a=body.index('    InstrumentClock+=');b=body.index('    DeviceClock+=',a);block=body[a:b]
    edit(c,block,'    const auto Projection=ApplyInstruments(Game,Delta,BoardingExtension);\n')
    data[c]+='\nWFUI225::FSnapshot AWayfarerCabinPresentation::ApplyInstruments(const FWayfarerGameplay& Game,float Delta,float BoardingExtension)\n{\n'+block+'    return Projection;\n}\n'
    data[c]+=(HERE/'instruments.inl').read_text('utf8')
    changes=[]
    for name,body in data.items():
        p=HERE/'candidate'/name;p.parent.mkdir(parents=True,exist_ok=True);raw=body.encode()
        if not p.exists() or p.read_bytes()!=raw:p.write_bytes(raw)
        changes.append(dict(path=name,sha256=sha(p),base=origins[name]))
    bindings=read(P/'data/surface-bindings.json');screens=[]
    for key,row in bindings['cockpit'].items():
        screens.append(dict(key=key,position=row['nativeSuggestion']['locationCm'],normal=row['normal'],up=row['up'],width=row['validSizeCm'][0],height=row['validSizeCm'][1]))
    write(E/'bindings.json',dict(schema='vessel-instruments/1',screens=screens,camera=bindings['camera'],source=str(P/'data/surface-bindings.json'),sourceSHA256=sha(P/'data/surface-bindings.json')))
    scene=read(LAB/'Automation/Evidence/Vessel457/support-scene.json')
    for row in scene['meshes']:
        if row['id'] in ('SM_C03_Hull','SM_C03_Interior'):row['path']='/Game/Wayfarer/Inspection460/C03Windshield/'+row['id']
    scene['visualSource']='candidate-p4-windshield; accepted mechanical and collision data remain MAIN457'
    write(E/'scene.json',scene)
    write(E/'candidate.json',dict(task='MAIN460',changes=changes,installed=False,scope='Three C03 instrument mounts and actual bay count. Shared 1024x512 Slate, existing content and refresh rules.'))
    write(E/'test-plan.json',create([p.relative_to(LAB).as_posix() for p in HERE.rglob('*') if p.is_file()],task='MAIN460',test_only=True,
        scope_review='One cockpit r1 mesh import/reopen, mount transforms and current cargo/flight data through the real presentation actor in NullRHI. Reuse fleet transaction, robot, routes, support/gear and ports. No full economic regression, saves or GPU claims.'))

if __name__=='__main__':
    build()
    block='''## MAIN460 · 雪鸮驾驶仪表与四货位显示（Codex，2026-11-11，进行中）

复用MAIN459换船事务及MAIN455–458机构、路线与机器人结果。隔离组合候选，将现有三块Slate仪表按candidate-p3-cockpit-r1安装面接入；货运屏读取真实四个8U货位，红隼原五格与升级启用条件不变。只导入一件新增驾驶屏内饰并复验原生材质槽/两UV/朝向；不重跑未变资产或经济全套。只做独立NullRHI工程数据与组件验证，主屏下沿窄余量、字体及风挡真实开口留完整客户端实拍，不称C03可玩或发布。正式工程/桌面仍448，个人档不访问，Unity和冻结包保持。Claude继续MAIN459风挡开口及登船梯踏步可行性备用，无重复派工。

'''
    for p in (LAB/'Docs/ArtRequests.md',LAB.parent/'Starship-Interior/docs/并行开发.md'):
        insert_before(p,'## MAIN459 · 雪鸮停靠换船',block,identity='## MAIN460 · 雪鸮驾驶仪表与四货位显示')
    print('MAIN460 isolated candidate prepared')
