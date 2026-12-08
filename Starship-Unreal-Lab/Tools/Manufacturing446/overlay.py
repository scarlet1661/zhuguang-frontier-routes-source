"""Extend the accepted MAIN445 overlay only; production and its release inputs stay frozen."""
import hashlib,json
from pathlib import Path
HERE=Path(__file__).resolve().parent
LAB=HERE.parents[1]
SRC=LAB/'Plugins/WayfarerRuntime/Source/WayfarerRuntime'
BASE=LAB/'Tools/Manufacturing445/candidate'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def build():
    m=json.loads((BASE/'manifest.json').read_text('utf8'));data={};originals={}
    for r in m['changes']:
        p=BASE/r['path'];q=SRC/r['path'];assert sha(p)==r['candidateSHA256']
        assert (sha(q) if q.exists() else None)==r['originalSHA256']
        originals[r['path']]=r['originalSHA256'];data[r['path']]=p.read_text('utf8')
    def edit(name,old,new):
        if name not in data:
            originals[name]=sha(SRC/name);data[name]=(SRC/name).read_text('utf-8-sig')
        assert data[name].count(old)==1,(name,old)
        data[name]=data[name].replace(old,new,1)
    hud='Private/WayfarerClientHUD.cpp';bench='Private/WayfarerWorkbench298.inl'
    edit(hud,'#include "WayfarerClientHUD.h"','#include "WayfarerClientHUD.h"\n#include "WayfarerManufacturingPanel.h"\n#include "WayfarerManufacturing.h"\n#include "WayfarerModelPreview.h"')
    edit(hud,'TradePanel.Synchronize(G);if(Context!=QuoteContext)','TradePanel.Synchronize(G);ModulePanel446.Synchronize(G);if(Context!=QuoteContext)')
    edit(hud,'        DrillMotion->Detach();','        if(FactoryPreview446&&(Bench!=EBench::Dock||DockSection!=TEXT("factory")||Runtime->Game->Paused||!Runtime->Game->Panel.IsEmpty()))FactoryPreview446->Suspend();\n        DrillMotion->Detach();')
    edit(hud,'In(Entry.Kind,{"processing_collect","relay_install"})','In(Entry.Kind,{"processing_collect","relay_install","module_fit"})')
    edit(bench,'    void Factory348(TSharedRef<SVerticalBox> Mid,TSharedRef<SVerticalBox> Detail){',
         '#include "WayfarerManufacturing446.inl"\n    void PartsFactory348(TSharedRef<SVerticalBox> Mid,TSharedRef<SVerticalBox> Detail){')
    edit(bench,'!B(WFProcessing::Status(G.Session.Data()),"active"))continue;',
         '!B(WFProcessing::Status(G.Session.Data()),"active")&&!WFManufacturing::Occupied(M(G.Session.Data(),"economy")))continue;')
    edit(bench,'        Row298(Right,TEXT("当前在船成本"),CR298(I(Summary,"inventoryCost")),WFBenchColor::Text,true);',
         '        Row298(Right,TEXT("当前在船成本"),CR298(I(Summary,"inventoryCost")),WFBenchColor::Text,true);\n'
         '        if(I(Summary,"manufacturingCost")>0)Row298(Right,TEXT("厂内组件成本"),CR298(I(Summary,"manufacturingCost")),WFBenchColor::Text,true);')
    edit(bench,'            if(Cold&&!Owned){Row298(Detail,TEXT("自备配件"),TEXT("4 U"));',
         '            if(Cold&&!Owned)BenchAction(TEXT("refit:manufacture"),WFManufacturing::Occupied(E)?TEXT("查看制造进度"):FString::Printf(TEXT("委托制造 · %d CR"),WFManufacturing::Fee),[this](){FactoryProduct446=TEXT("module");DockPage(TEXT("factory"));Rebuild();},true);\n'
         '            if(Cold&&!Owned){Row298(Detail,TEXT("自备配件"),TEXT("4 U"));')
    edit('Private/WayfarerUILayout.cpp','    if(Kind==TEXT("processing_start"))',
         '    if(Kind==TEXT("module_start"))return TEXT("委托制造 · 冷链组件");\n'
         '    if(Kind==TEXT("module_fit"))return TEXT("安装 · 冷链组件");\n    if(Kind==TEXT("processing_start"))')
    for name in ('WayfarerManufacturingPanel.h','WayfarerManufacturingPanel.cpp','WayfarerManufacturing446.inl','WayfarerModelPreview.h','WayfarerModelPreview.cpp'):
        rel=('Public/' if name.endswith('.h') else 'Private/')+name
        assert not (SRC/rel).exists();originals[rel]=None;data[rel]=(HERE/name).read_text('utf8')
    out=HERE/'candidate';changes=[]
    for rel,text in data.items():
        p=out/rel;p.parent.mkdir(parents=True,exist_ok=True);encoded=text.encode('utf8')
        if not p.exists() or p.read_bytes()!=encoded:p.write_bytes(encoded)
        changes.append(dict(path=rel,originalSHA256=originals[rel],candidateSHA256=sha(p)))
    manifest=dict(task='MAIN446',base=dict(path=str(BASE/'manifest.json'),sha256=sha(BASE/'manifest.json')),isolated=True,installed=False,changes=changes)
    (out/'manifest.json').write_bytes((json.dumps(manifest,ensure_ascii=False,indent=2)+'\n').encode('utf8'))
    return {rel:(out/rel).read_bytes() for rel in data}
if __name__=='__main__':print('Isolated UI candidate files:',len(build()))
