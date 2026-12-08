import hashlib,json,shutil
from pathlib import Path
L=Path(__file__).resolve().parents[2];H=Path(__file__).parent;C=H/'candidate';SRC=L/'Plugins/WayfarerRuntime/Source/WayfarerRuntime'
B=json.loads((H/'baseline.json').read_text('utf-8'))
for n in ('Public/WayfarerManufacturingPanel.h','Private/WayfarerManufacturingPanel.cpp','Private/WayfarerUILayout.cpp'):
    assert not (C/n).exists();shutil.copy2(SRC/n,C/n);B[n]=hashlib.sha256((SRC/n).read_bytes()).hexdigest()
(H/'baseline.json').write_text(json.dumps(B,indent=2)+'\n',encoding='utf-8',newline='\n')
def edit(n,reps):
    p=C/n;s=p.read_text('utf-8')
    for a,b in reps:
        assert s.count(a)==1,(n,a,s.count(a));s=s.replace(a,b)
    p.write_text(s,encoding='utf-8',newline='\n')
edit('Public/WayfarerManufacturingPanel.h',[
 ('    void Synchronize(', '    void SelectRecipe(const FString& Id);\n    void Synchronize('),
 ('    FString Context,Feedback;', '    FString Context,Feedback,Recipe=TEXT("cold_chain_v1");')])
edit('Private/WayfarerManufacturingPanel.cpp',[
 ('void FWayfarerManufacturingPanel::Cancel()', '''void FWayfarerManufacturingPanel::SelectRecipe(const FString& Id)
{
    if(!In(Id,{"cold_chain_v1","jump_core_v1"})||Recipe==Id)return;
    Recipe=Id;Cancel();
}
void FWayfarerManufacturingPanel::Cancel()'''),
 ('const bool Owned=WFShipProfile::OwnedCold(E),Active=B(Job,"active");', 'const bool Active=B(Job,"active");\n    if(Active)Recipe=S(Job,"recipe");\n    const bool Jump=Recipe==TEXT("jump_core_v1"),Owned=Jump?WFManufacturing::OwnedJump(E):WFShipProfile::OwnedCold(E);'),
 ('{"parts",I(M(M(E,"hold"),"parts"),"units")},{"feedback",Feedback}', '{"parts",I(M(M(E,"hold"),"parts"),"units")},{"feedback",Feedback},{"recipe",Recipe}'),
 ('const auto Offer=G.Session.ManufacturingQuote();\n        if(Quote', 'const auto Offer=G.Session.ManufacturingQuote(Recipe);\n        if(Quote'),
 ('Set(View,"inputUnits",WFManufacturing::Input);Set(View,"fee",WFManufacturing::Fee);', 'Set(View,"inputUnits",Jump?WFManufacturing::JumpInput:WFManufacturing::Input);Set(View,"fee",Jump?WFManufacturing::JumpFee:WFManufacturing::Fee);\n        Set(View,"space",Jump?WFManufacturing::JumpSpace:4);'),
 ('Set(View,"arrivals",WFManufacturing::Cycles);', 'Set(View,"arrivals",Jump?WFManufacturing::JumpCycles:WFManufacturing::Cycles);'),
 ('const auto Offer=G.Session.ManufacturingQuote();if(!B(Offer,"ok"))', 'const auto Offer=G.Session.ManufacturingQuote(Recipe);if(!B(Offer,"ok"))')])
edit('Private/WayfarerUILayout.cpp',[
 ('if(Kind==TEXT("module_start"))return TEXT("委托制造 · 冷链组件");','if(Kind==TEXT("module_start"))return S(E,"recipe")==TEXT("jump_core_v1")?TEXT("委托制造 · 跃迁核心"):TEXT("委托制造 · 冷链组件");'),
 ('if(Kind==TEXT("module_fit"))return TEXT("安装 · 冷链组件");','if(Kind==TEXT("module_fit"))return S(E,"recipe")==TEXT("jump_core_v1")?TEXT("安装 · 跃迁核心"):TEXT("安装 · 冷链组件");')])
print('Recipe-aware panel data and ledger labels prepared; Slate product selection pending')
