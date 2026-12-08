"""Bounded MAIN495 integration; preserve the exact prior engineering files."""
import sys
from pathlib import Path
sys.dont_write_bytecode=True
L=Path(__file__).resolve().parents[2];sys.path.insert(0,str(L/'Tools'))
from Review496.receive import read,write,sha,E
from Workflow.plan import create
S=L/'Plugins/WayfarerRuntime/Source/WayfarerRuntime'
changes={}
def edit(name,a,b):
    p=S/name;t=changes.get(p,p.read_text('utf-8-sig'))
    assert t.count(a)==1,(name,a[:100]);changes[p]=t.replace(a,b,1)
edit('Public/WayfarerGameplay.h','    bool InterstellarSample(WFInterstellar::FPlan& Plan,WFInterstellar::FState& State) const;',
     '    bool InterstellarSample(WFInterstellar::FPlan& Plan,WFInterstellar::FState& State) const;\n    bool NeedsInterstellarResume() const {return InterstellarResumeRequired;}')
edit('Public/WayfarerInterface225.h','    bool DynamicVisible=false,SegmentAvailable=false;',
     '    bool DynamicVisible=false,SegmentAvailable=false;\n    bool Interstellar=false,CanCancelInterstellar=false,InterstellarResumeRequired=false;')
edit('Private/WayfarerInterface225.cpp','    if(F.State.InterstellarTransfer){\n        WFInterstellar::FPlan IP;',
     '    if(F.State.InterstellarTransfer){\n        R.Interstellar=true;R.InterstellarResumeRequired=G.NeedsInterstellarResume();\n        WFInterstellar::FPlan IP;')
edit('Private/WayfarerInterface225.cpp','            R.DynamicVisible=R.DynamicVisible&&R.Auto;',
     '            R.DynamicVisible=R.DynamicVisible&&R.Auto;\n            R.CanCancelInterstellar=R.DynamicVisible&&WFInterstellar::CanCancel(IP,IS);')
edit('Private/WayfarerInterface225.cpp','if(!R.Docked){R.Distance=G.NavigationDistance();',
     'if(!R.Docked){R.Distance=R.Interstellar?TEXT("—"):G.NavigationDistance();')
edit('Private/WayfarerInterface225.cpp','(R.Eta>=0?TEXT("进近点 "):TEXT(""))',
     '(R.Eta>=0?(R.Interstellar?TEXT("剩余 "):TEXT("进近点 ")):TEXT(""))')
edit('Private/WayfarerClientHUD.cpp',
     '        if(G.Flight.State.InterstellarTransfer){WFInterstellar::FPlan P;WFInterstellar::FState S;\n            return !G.TransitPresentation().Suspended&&G.InterstellarSample(P,S)&&WFInterstellar::CanCancel(P,S);}',
     '        if(G.Flight.State.InterstellarTransfer)return UI.CanCancelInterstellar;')
edit('Private/WayfarerInstrument225.h','Text(20,104,TEXT("至进近点 约"),28,Dim,260);',
     'Text(20,104,S.Interstellar?TEXT("剩余"):TEXT("至进近点 约"),28,Dim,260);')
edit('Private/WayfarerInstrument225.h','Text(Fast?300:225,172,Fast?TEXT("km/s"):TEXT("m/s"),36,Sub,92);',
     'if(!S.Interstellar)Text(Fast?300:225,172,Fast?TEXT("km/s"):TEXT("m/s"),36,Sub,92);')
edit('Private/WayfarerManufacturing446.inl','    TSharedPtr<SWayfarerModelPreview> FactoryPreview446;',
     '    TSharedPtr<SWayfarerModelPreview> FactoryPreview446;\n    FString FactoryPreviewAsset446;')
edit('Private/WayfarerManufacturing446.inl','''        if(!Jump){
        if(!FactoryPreview446)FactoryPreview446=SNew(SWayfarerModelPreview)
            .AssetPath(TEXT("/Game/Wayfarer/Runtime/Manufacturing/SM_ColdChainComponent.SM_ColdChainComponent")).Font(Style(18));
        FactoryPreview446->Resume();
        Line(Detail,TEXT("冷链组件"),30);''','''        const FString PreviewAsset=Jump?TEXT("/Game/Wayfarer/Runtime/Manufacturing/SM_JumpCore.SM_JumpCore"):
            TEXT("/Game/Wayfarer/Runtime/Manufacturing/SM_ColdChainComponent.SM_ColdChainComponent");
        if(FactoryPreviewAsset446!=PreviewAsset){
            if(FactoryPreview446)FactoryPreview446->Suspend();
            FactoryPreview446.Reset();FactoryPreviewAsset446=PreviewAsset;
        }
        if(!FactoryPreview446)FactoryPreview446=SNew(SWayfarerModelPreview).AssetPath(PreviewAsset).Font(Style(18));
        FactoryPreview446->Resume();
        Line(Detail,Jump?TEXT("跃迁核心"):TEXT("冷链组件"),30);''')
edit('Private/WayfarerManufacturing446.inl','''        }else{if(FactoryPreview446)FactoryPreview446->Suspend();Line(Detail,TEXT("跃迁核心"),30);
            Line(Detail,TEXT("解锁跨星系航道"),22);''','''        if(Jump){Line(Detail,TEXT("解锁跨星系航道"),22);''')
edit('Private/WayfarerOuterArt.cpp','''        P.Site=TEXT("industrial_exchange");Pieces.Add(P);''','''        P.Site=TEXT("industrial_exchange");
        const TCHAR* PrivateName=nullptr;
        if(P.Id==TEXT("industrial_exchange/003"))PrivateName=TEXT("Tower");
        else if(P.Id==TEXT("industrial_exchange/004"))PrivateName=TEXT("Spine");
        else if(P.Id==TEXT("industrial_exchange/006"))PrivateName=TEXT("Terminal");
        else if(P.Id==TEXT("industrial_exchange/009")||P.Id==TEXT("industrial_exchange/010")||P.Id==TEXT("industrial_exchange/011"))PrivateName=TEXT("CargoBay");
        else if(P.Id==TEXT("industrial_exchange/000"))PrivateName=TEXT("SolarBoom");
        else if(P.Id==TEXT("industrial_exchange/002"))PrivateName=TEXT("SupplyArm");
        if(PrivateName){
            auto Mesh=LoadObject<UStaticMesh>(nullptr,*FString::Printf(TEXT("/Game/Industrial495/Placed/SM_W06_Industrial_%s"),PrivateName));
            if(!Mesh||Mesh->GetNumLODs()!=1||!Mesh->GetBodySetup()||Mesh->GetBodySetup()->CollisionTraceFlag!=CTF_UseComplexAsSimple||
               !Mesh->GetBoundingBox().Equals(P.Mesh->GetBoundingBox(),.03))return false;
            P.Mesh=Mesh;P.Lod=1;
        }
        Pieces.Add(P);''')
backup=E/'production-before';assert not backup.exists()
rows=[]
for p,t in changes.items():
    rel=p.relative_to(L);q=backup/rel;q.parent.mkdir(parents=True,exist_ok=True);q.write_bytes(p.read_bytes())
    p.write_bytes(t.replace('\r\n','\n').replace('\n','\r\n').encode('utf8'))
    rows.append(dict(path=rel.as_posix(),before=sha(q),after=sha(p)))
write(E/'source-integration.json',dict(files=rows,scope='Read-only interstellar fields/instrument labels, core preview, eight port-only private mesh bindings. No transactions, navigation rules or save format changes.'))
write(E/'test-plan.json',create([r['path'] for r in rows],task='MAIN496',test_only=True,impacts=('visual','navigation'),surfaces=3,
    scope_review='Only changed read-only states and actual world mesh ownership/preview are tested; MAIN487-494 persistence and economic journey evidence reused.'))
print('Prepared',len(rows),'bounded source changes with exact rollback copies.')
