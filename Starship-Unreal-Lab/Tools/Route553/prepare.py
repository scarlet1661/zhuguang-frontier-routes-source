import ast,hashlib,json,sys
from pathlib import Path
L=Path(__file__).resolve().parents[2];E=L/'Automation/Evidence/Route553';O=E/'normal';R=L/'Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private'
sys.dont_write_bytecode=True;sys.path.insert(0,str(L/'Tools'));from Workflow import plan,shared_markdown as md
def read(p):return json.loads(p.read_bytes())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,v):p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes((json.dumps(v,ensure_ascii=False,indent=2)+'\n').encode())
def main():
    assert not (O/'acceptance-plan.json').exists() and read(E/'native/assets.json')['passed']
    changes={}
    def edit(p,pairs):
        s=p.read_text('utf8')
        for a,b in pairs:assert s.count(a)==1,(str(p),a);s=s.replace(a,b)
        changes[p]=md.crlf(s) if p.suffix=='.inl' else s.encode()
    edit(R/'WayfarerRoute551Audit.inl',[
        ('  Route551Frames.Add(','''  Map Instrument=Make();
  if(FParse::Param(FCommandLine::Get(),TEXT("WayfarerDigits553"))&&Name==TEXT("quantum-cockpit")&&Runtime->Cabin){
   TArray<UWidgetComponent*> Widgets;Runtime->Cabin->GetComponents(Widgets);
   for(auto* W:Widgets)if(W->GetAttachParent()&&W->GetAttachParent()->GetName()==TEXT("instrument0")){
    auto* RT=W->GetRenderTarget();auto* M=W->GetMaterialInstance();TArray<FColor> Pixels;
    FReadSurfaceDataFlags Flags(RCM_UNorm);Flags.SetLinearToGamma(false);
    const bool Read=RT&&RT->GameThread_GetRenderTargetResource()->ReadPixels(Pixels,Flags)&&Pixels.Num()==RT->SizeX*RT->SizeY;
    bool Saved=false;if(Read){TArray<uint8> Bytes;Bytes.SetNumUninitialized(Pixels.Num()*sizeof(FColor));FMemory::Memcpy(Bytes.GetData(),Pixels.GetData(),Bytes.Num());Saved=FFileHelper::SaveArrayToFile(Bytes,*(Directory/TEXT("instrument-raw.bgra")));}
    Instrument=Make({{"rawRead",Read},{"rawSaved",Saved},{"size",Array({RT?RT->SizeX:0,RT?RT->SizeY:0})},
      {"file","instrument-raw.bgra"},{"hasPixelAnimation",M&&M->HasPixelAnimation()},
      {"masked",M&&M->GetBlendMode()==BLEND_Masked},{"material",W->GetMaterial(0)?W->GetMaterial(0)->GetPathName():FString()}});
   }
  }
  Route551Frames.Add('''),
        ('{"file",Name+TEXT(".png")},{"frame",double(GFrameCounter)},','{"file",Name+TEXT(".png")},{"frame",double(GFrameCounter)},{"instrument",Instrument},')])
    edit(L/'Tools/UI298/release.py',[("        pixel=read(E/'Route552/native/assets.json')\n","        pixel=read(E/'Route552/native/assets.json')\n        if version>=553:\n            response=read(E/'Route553/native/assets.json')\n            assert response['passed'] and response['importedAndReopened']\n            pixel['assets'].update(response['assets'])\n")])
    edit(L/'Tools/Session370/capture.py',[
        ("r.get('baseVersion') in (527,537,551,552)","r.get('baseVersion') in (527,537,551,552,553)"),
        ("r.get('baseVersion') in (551,552)","r.get('baseVersion') in (551,552,553)"),
        ("if r.get('baseVersion')==552:","if r.get('baseVersion') in (552,553):"),
        ("                    assert all(ref['centerErrorCm']<0.01 for x in p['nativeProjectionFrames'] for ref in x['references'])","                    assert all(ref['centerErrorCm']<0.01 for x in p['nativeProjectionFrames'] for ref in x['references'])\n                if r.get('baseVersion')==553:\n                    widget=next(x['instrument'] for x in p['nativeProjectionFrames'] if x['file']=='quantum-cockpit.png')\n                    assert widget['rawSaved'] and widget['hasPixelAnimation'] and widget['masked']\n                    assert widget['material'].startswith('/Game/Wayfarer/Route552/MI_InstrumentMasked')"),
        ('def campaign_flags(version):\n',"def campaign_flags(version):\n    if version==553:return ['-WayfarerRoute527','-WayfarerRoute551','-WayfarerDigits553']\n"),
        ('        normal_roots = {\n',"        normal_roots = {\n            (LAB/'Automation/Evidence/Route553/normal').resolve(): (553, 'Route553'),\n"),
        ('548,549,550,551,552)','548,549,550,551,552,553)'),
        ("                if item.is_file() and item.suffix in ('.png', '.json'):","                if item.is_file() and (item.suffix in ('.png', '.json') or (version==553 and item.name=='instrument-raw.bgra')):")])
    for p,b in changes.items():
        back=E/'before'/p.relative_to(L);assert not back.exists();back.parent.mkdir(parents=True,exist_ok=True);back.write_bytes(p.read_bytes());p.write_bytes(b)
    names=sorted({p.relative_to(L).as_posix() for p in changes}|set(read(E/'native/assets.json')['assets'])|{p.relative_to(L).as_posix() for p in Path(__file__).parent.glob('*.py')})
    q=plan.create(names,task='MAIN553',publish=True,impacts=['visual'],surfaces=2,baseline='Automation/Evidence/Route552/normal/static.json',scope_review='MAIN552 current-camera celestial projection passed both resolutions and is reused. HasPixelAnimation alone did not clear digit ghosts; private instrument parent now uses native UE TemporalResponsivenessOutput=1 to reject stale history, preserving masked depth-tested geometry, font, 10Hz sampling and global TSR. One opt-in raw widget readback identifies Slate output separately from final image. Same six route views per resolution; no changed assets or gameplay beyond the private material.')
    assert not q['fullRegression'];write(O/'acceptance-plan.json',q)
    write(O/'capture-plan.json',[dict(height=h,state=a+'-'+b) for h in (720,1080) for a in ('depart','quantum','approach') for b in ('cockpit','exterior')])
    for p in [*Path(__file__).parent.glob('*.py'),L/'Tools/Session370/capture.py',L/'Tools/UI298/release.py']:ast.parse(p.read_bytes())
    write(O/'workflow-tests.json',dict(passed=True,syntax=True,inputHashes=q['inputs']))
    from Session370 import capture as c
    assert not c.accepted(L/'Automation/Evidence/Route552/terminal/shipping/720','old-shader',720)
    write(O/'audit-negative.json',dict(passed=True,sourceHashes=q['sourceHashes'],oldMaterialClientRejected=True))
    write(L/'Automation/Evidence/Route552/visual-observations.json',dict(passed=False,backgroundPassed=True,dynamicDigitsPassed=False,reason='HasPixelAnimation alone did not remove changing-distance ghosts in either ordinary resolution; not installed.',sha256=read(L/'Automation/Evidence/Route552/normal/plan.json')['normalExecutableSHA']))
    block='''## MAIN553 · 仪表数字历史残留定向修复（Codex，2026-11-15）

MAIN552两档六机位实际航程完成：背景同帧投影误差低于0.01cm、硬直边消失，保留该修复；仪表仅HasPixelAnimation标记仍有数字残影，整版不发布。按本机UE5.8 MaterialExpressionTemporalResponsivenessOutput契约，私有仪表材质增加输出1，只拒绝该表面的旧历史；Masked、深度、字体/布局、10Hz与全局TSR保持。只在显式诊断下读一次原1024×512仪表纹理，分开看Slate源与最终画面，不用关闭全局AA掩盖。

新候选仍沿同自然航线六图/档，核字形、屏框/运动边缘与帧时；552背景证据复用，旧残影图保留。桌面550保持到视觉通过。无作者资产缺陷，Claude不需重包或补图；个人档/Unity/冻结包保持，无OS窗口输入。
'''
    for p in (L/'Docs/ArtRequests.md',L.parent/'Starship-Interior/docs/并行开发.md'):md.insert_before(p,'## MAIN552 · 航行背景同帧投影与仪表动态像素',block,identity='## MAIN553 · 仪表数字历史残留定向修复')
    print(q['requiredChecks'])
if __name__=='__main__':main()
