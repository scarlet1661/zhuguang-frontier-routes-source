"""Stage a single visual-only material substitution and a four-image comparison."""
import ast, hashlib, importlib, json, sys
from pathlib import Path
sys.dont_write_bytecode=True
L=Path(__file__).resolve().parents[2];T=Path(__file__).parent;E=L/'Automation/Evidence/Surface577/pad-material';O=E.parent/'normal-r4'
sys.path.insert(0,str(L/'Tools'))
from Workflow import plan
read=lambda p:json.loads(p.read_bytes())
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,d):
    p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes((json.dumps(d,ensure_ascii=False,indent=2)+'\n').encode())
def once(s,a,b):
    assert s.count(a)==1,(a,s.count(a));return s.replace(a,b,1)

def main():
    assert not (E/'code-changes.json').exists()
    assert read(E/'native-r7/assets.json')['passed']
    P=L/'Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private'
    edits={}
    p=P/'WayfarerOuterPorts.cpp';s=p.read_text('utf8')
    s=once(s,'        Visual(Pad,FVector::ZeroVector,FVector(14000,12000,50),2);', '''        auto PadVisual=Visual(Pad,FVector::ZeroVector,FVector(14000,12000,50),2);
        if(Place.Id==TEXT("belt_mine")){
            auto Surface=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/World428/PadSurface577/MI_W14_Berth"));
            if(!Surface)return false;
            PadVisual->SetMaterial(0,Surface);
            PadVisual->ComponentTags.Add(TEXT("belt_mine/pad577/surface"));
        }''')
    edits[p]=s
    p=P/'WayfarerSurface577Audit.inl';s=p.read_text('utf8')
    s=once(s,'Map Surface577Equipment(','Map Surface577Pad(')
    a=s.index(' auto Show=');b=s.index(' auto Site=',a)
    s=s[:a]+''' static UStaticMeshComponent* PadVisual=nullptr;static UBoxComponent* PadQuery=nullptr;
 static TStrongObjectPtr<UMaterialInterface> OldSurface,NewSurface;
 auto Show=[&](bool Candidate){if(PadVisual)PadVisual->SetMaterial(0,Candidate?NewSurface.Get():OldSurface.Get());};
'''+s[b:]
    s=once(s,'{"equipment",DeviceBindings},','{"equipment",DeviceBindings},{"padSurface",true},')
    s=once(s,'  ActionsDone=true;return {};', '''  for(auto* C:All)if(C->ComponentTags.Contains(TEXT("belt_mine/pad577/surface")))PadVisual=C;
  if(!PadVisual)return Fail(TEXT("surface577 tagged berth visual"));
  PadQuery=Cast<UBoxComponent>(PadVisual->GetAttachParent());
  if(!PadQuery||!PadQuery->GetUnscaledBoxExtent().Equals(FVector(7000,6000,25))||
    !PadQuery->GetRelativeLocation().Equals(FVector(0,0,-190))||PadVisual->GetCollisionEnabled()!=ECollisionEnabled::NoCollision)
   return Fail(TEXT("surface577 original pad contact geometry"));
  NewSurface.Reset(PadVisual->GetMaterial(0));
  if(!NewSurface.IsValid()||NewSurface->GetPathName()!=TEXT("/Game/World428/PadSurface577/MI_W14_Berth.MI_W14_Berth"))
   return Fail(TEXT("surface577 new pad material staged"));
  auto* Base=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/Wayfarer/Materials/M_Industrial"));
  if(!Base)return Fail(TEXT("surface577 original pad material available"));
  auto* Original=UMaterialInstanceDynamic::Create(Base,&R);
  Original->SetVectorParameterValue(TEXT("Tint"),FLinearColor(.09,.105,.12));
  Original->SetScalarParameterValue(TEXT("Roughness"),.72);Original->SetScalarParameterValue(TEXT("Metallic"),.25);
  OldSurface.Reset(Original);
  Record("originalPadContact",true);ActionsDone=true;return {};''')
    s=once(s,'  Record("originalEquipmentQueries",SameQueries);', '''  const bool PadSame=PadQuery&&PadQuery->GetUnscaledBoxExtent().Equals(FVector(7000,6000,25))&&
   PadQuery->GetRelativeLocation().Equals(FVector(0,0,-190))&&PadQuery->GetCollisionResponseToChannel(ECC_Pawn)==ECR_Block&&
   PadVisual->GetCollisionEnabled()==ECollisionEnabled::NoCollision;
  if(!Record("padCollisionUnchanged",PadSame))return End(false);
  Record("originalEquipmentQueries",SameQueries);''')
    s=once(s,'TEXT("berth-connections")','TEXT("berth-pad")')
    s=once(s,'{"siteRoot",Site()->GetComponentTransform().ToString()},', '''{"padMaterial",PadVisual->GetMaterial(0)->GetPathName()},{"padMesh",PadVisual->GetStaticMesh()->GetPathName()},
   {"padTransform",PadVisual->GetRelativeTransform().ToString()},{"padCollision",int(PadVisual->GetCollisionEnabled())},
   {"padQueryTransform",PadQuery->GetRelativeTransform().ToString()},{"padQueryExtent",PadQuery->GetUnscaledBoxExtent().ToString()},
   {"siteRoot",Site()->GetComponentTransform().ToString()},''')
    edits[p]=s
    p=P/'WayfarerPackageAudit.cpp';edits[p]=once(p.read_text('utf8'),'if(auto Result=Surface577Equipment(R,*Person))','if(auto Result=Surface577Pad(R,*Person))')
    p=L/'Tools/UI298/release.py';s=p.read_text('utf8')
    s=once(s,'    originals={f:f.read_bytes() if f.exists() else None for f in changes}', '''    if version==577 and OUT.name=='normal-r4':
        native=read(E/'Surface577/pad-material/native-r7/assets.json')
        assert native['passed'] and native['persistedGraphVerified'] and len(native['assets'])==2
        for name,digest in native['assets'].items():
            rel=Path(name);assert rel.parts[:3]==('Content','World428','PadSurface577') and '..' not in rel.parts
            src=LAB/'Automation/Work/Release382Assets'/rel;assert sha(src)==digest
            changes[HOST/rel]=src.read_bytes()

    originals={f:f.read_bytes() if f.exists() else None for f in changes}''')
    edits[p]=s
    p=L/'Tools/Session370/capture.py';s=p.read_text('utf8')
    s=once(s,"            if p.get('equipment') and len(p.get('samples',[]))==2:","            if p.get('padSurface'):\n                from Surface577.check_pad import metrics\n            elif p.get('equipment') and len(p.get('samples',[]))==2:")
    s=once(s,"        normal_roots = {","        normal_roots = {\n            (LAB/'Automation/Evidence/Surface577/normal-r4').resolve(): (577, 'Surface577'),")
    s=once(s,"        if normal_version==577 and Path(normal).name=='normal-r2':", "        if normal_version==577 and Path(normal).name=='normal-r4': expected_terminal='terminal-r4'\n        if normal_version==577 and Path(normal).name=='normal-r2':")
    s=once(s,"    if normal is not None and version==577 and Path(normal).name=='normal-r2':", "    if normal is not None and version==577 and Path(normal).name=='normal-r4': revision='-r4'\n    if normal is not None and version==577 and Path(normal).name=='normal-r2':")
    edits[p]=s
    rows=[]
    for p,s in edits.items():
        if p.suffix=='.py':ast.parse(s)
        back=E/'before'/p.relative_to(L);back.parent.mkdir(parents=True,exist_ok=True);back.write_bytes(p.read_bytes())
        rows.append(dict(path=p.relative_to(L).as_posix(),before=sha(p),backup=str(back)))
        p.write_bytes(s.replace('\r\n','\n').replace('\n','\r\n').encode());rows[-1]['after']=sha(p)
    write(E/'code-changes.json',dict(task='MAIN577-pad-surface',files=rows,scope='Only central belt_mine pad material. Existing cube, collision, markings, other sites, light and exposure retained. Reuse installed 6m deck plating; author supports are separate.'))
    finalize()

def finalize():
    importlib.reload(plan)
    paths=[x['path'] for x in read(E/'code-changes.json')['files']]
    paths += ['Tools/Workflow/plan.py']
    paths += ['Tools/Surface577/'+n for n in ('prepare_pad_release.py','native_pad_material.py','create_pad_material.py','check_pad.py','capture_r4.py','release_r4.py','finish_pad.py')]
    paths += ['Automation/Work/Release382Assets/'+n for n in read(E/'native-r7/assets.json')['assets']]
    q=plan.create(paths,task='MAIN577',publish=True,surfaces=1,impacts=['visual','navigation'],baseline='Automation/Evidence/Surface577/normal-r2/static.json',
       scope_review='Central belt_mine pad only: private painted-plate material, existing deck texture pair, measured cube UV spans; no vertex, collision, markings, source art, ship, route or lighting changes. Native persisted graph checked. One ordinary hub-to-mine journey verifies original pad contact and two paired berth views per resolution. No unrelated transaction regressions. Author pad-support draft not included.')
    assert not q['fullRegression'],[(n,plan.classify(n)) for n in paths if plan.classify(n)=='core']
    write(O/'acceptance-plan.json',q)
    write(O/'capture-plan.json',[dict(height=h,state=s) for h in (720,1080) for s in ('berth-pad-before','berth-pad-after')])
    for n in paths:
        if Path(n).suffix=='.py':ast.parse((L/n).read_bytes())
    write(O/'workflow-tests.json',dict(passed=True,inputHashes=q['inputs'],pythonSyntaxPassed=True))
    print(q['requiredChecks'])
if __name__=='__main__':main()
