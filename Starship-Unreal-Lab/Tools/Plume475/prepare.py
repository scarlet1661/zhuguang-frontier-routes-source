"""Prepare an isolated C03 plume delta; frozen authors and MAIN474 stay unchanged."""
import sys
from pathlib import Path
sys.dont_write_bytecode=True
L=Path(__file__).resolve().parents[2];H=Path(__file__).parent;E=L/'Automation/Evidence/Plume475'
sys.path[:0]=[str(L/'Tools'),str(L/'Tools/Workflow')]
from Session370.capture import read,write,sha
from Workflow.handoff import record
from Workflow.plan import create
from Workflow import shared_markdown as md
P=L.parent/'Starship-Interior/artifacts/gameplay-art/ART-SHIP-C03-playable-v1/candidate-p10-plume-fit'
HASH='c5c52ee898be0deaaa22b8b70ad8097509e28c7c68a6f65105b7d4e8d9c29a18'

def main():
    reg=record(P,HASH)
    manifest=read(P/'manifest.json')
    for path,h in manifest['sourcesBySha'].items():assert sha(L.parent/path)==h,path
    assert sha(L.parent/manifest['contract']['path'])==manifest['contract']['sha256']
    fit=read(P/'data/plume-fit.json');s=112/62
    for side,y in [('left',-387),('right',387)]:
        r=fit['sides'][side]
        assert r['exitCentre']==[-1685.,y,79.67] and r['origin']==[-1686.5,y,79.67]
        assert r['exhaust']==[-1.,0.,0.] and r['coneRotationPitchYawRoll']==[0,180,0]
    for r in fit['sizes']:
        o=r['o'];length=300*s*(.45+.55*o);width=110*s*(.8+.2*o)
        assert abs(r['cardLengthCm']-length)<.011 and abs(r['cardWidthCm']-width)<.011
        assert abs(r['intensity']-3.5*o)<1e-6
    write(E/'package.json',dict(package=str(P),sha256sums=HASH,files=16,registry=str(reg),sourceReferencesVerified=True,
        mappingIndependentlyRecomputed=True,authorGeometryReport=dict(path=str(P/'reports/check-p10.json'),sha256=sha(P/'reports/check-p10.json')),
        gpuVerified=False,installed=False))
    src=L/'Plugins/WayfarerRuntime/Source/WayfarerRuntime';changes={}
    header=(src/'Public/WayfarerFlightVisuals.h').read_text('utf8')
    header=header.replace('double Starboard,bool Balanced);','double Starboard,bool Balanced,USceneComponent* VesselRoot=nullptr);',1)
    header=header.replace('void InitializeDrivePlumes();','void InitializeDrivePlumes(USceneComponent* VesselRoot=nullptr);\n    void ClearDrivePlumes();\n    TWeakObjectPtr<USceneComponent> DriveRoot;\n    bool SnowowlPlumes=false;',1)
    changes['Public/WayfarerFlightVisuals.h']=header
    cpp=(src/'Private/WayfarerFlightVisuals.cpp').read_text('utf8')
    cpp=cpp.replace('Powered?WFDriveDamage::Capacity(Campaign,true):0.,false);','Powered?WFDriveDamage::Capacity(Campaign,true):0.,false,R.VesselPlayerRoot.Get());',1)
    cpp=cpp.replace('for(int I=0;I<CoreMaterials.Num();++I){','for(int I=0;I<PlumeMeshes.Num()/2;++I){',1)
    cpp=cpp.replace('{"coreGain",CoreGain[I]},','{"coreGain",CoreGain[I]},{"coreDriven",CoreMaterials.IsValidIndex(I)},',1)
    cpp=cpp.replace('return Make({{"sunDriven",SunDriven}', 'return Make({{"plumeVessel",SnowowlPlumes?"snowowl_c03":"kestrel_k01"},{"driveClock",DriveClock},{"sunDriven",SunDriven}',1)
    old='for(int I=0;I<CoreOriginals.Num();++I)if(IsValid(Cores[I])&&Cores[I]->GetMaterial(0)==CoreMaterials[I])Cores[I]->SetMaterial(0,CoreOriginals[I]);'
    assert cpp.count(old)==1;cpp=cpp.replace(old,'ClearDrivePlumes();')
    changes['Private/WayfarerFlightVisuals.cpp']=cpp
    changes['Private/WayfarerDrivePlumes330.inl']=(H/'drive.inl').read_text('utf8')
    rows=[]
    for rel,text in changes.items():
        p=H/'candidate'/rel;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(text.encode('utf8'))
        rows.append(dict(path=rel,productionSHA256=sha(src/rel),candidateSHA256=sha(p)))
    write(H/'overlay.json',dict(task='MAIN475',files=rows,packageSha256sums=HASH))
    write(E/'test-plan.json',create(['Tools/Plume475/prepare.py','Tools/Plume475/verify.py','Tools/Plume475/harness.cpp',*[str((H/'candidate'/r['path']).relative_to(L)) for r in rows]],task='MAIN475',test_only=True,impacts=['ui'],
        scope_review='Rendering-only vessel-specific plume placement, transforms, dynamic material lifetime and switching. Actual native components on the current map; output, idle, pause, rebase and K01/C03 changeover. No geometry, material assets, physics, economy or saves change. Ordinary MAIN474 stays fixed. GPU appearance remains pending.'))
    text='''## MAIN475 · 雪鸮双喷口尾焰隔离适配（Codex，2026-11-11）

P10 c5c52ee8 已冻结交齐，16文件及引用源SHA核对、两喷口坐标/朝向与三档尺寸独立复算通过。复用作者17项几何报告，不重新出图或跑旧包。工程在Tools/Plume475隔离3个源文件：C03读取已确认船体坐标并跟随实际船体根变换，跳过船壳核心发光；船型切换清理旧尾焰并恢复K01原材质。正式MAIN474源和现成普通候选保持不动，先做原生组件/出力/暂停/换船检查。

当前GPU门禁有NIKKE，未启动图形。P7/P8与本次尾焰的真实光照/透明遮挡待空闲；CPU图不作实拍。P9仅备用，不导入。已告知用户：P10制作收口，暂无作者阻断，先复用并验现包，不追加盲目材质精修或核心发光。作者保留源、包与引用；需要实拍证实的局部修复时另开目录。个人档、Unity、冻结包与共享材质不动。

'''
    for p in (L/'Docs/ArtRequests.md',L.parent/'Starship-Interior/docs/并行开发.md'):
        md.insert_before(p,'## MAIN474 · 雪鸮备用冷却普通客户端已封包',text,identity='## MAIN475 · 雪鸮双喷口尾焰隔离适配')
    print('P10 verified; MAIN475 isolated source prepared; ordinary MAIN474 unchanged.')

if __name__=='__main__':main()
