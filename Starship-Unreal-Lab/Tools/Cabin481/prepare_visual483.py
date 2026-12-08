from pathlib import Path
import sys,ast
sys.dont_write_bytecode=True
l=Path(__file__).resolve().parents[2];t=Path(__file__).parent;e=l/'Automation/Evidence/Cabin483';sys.path.insert(0,str(l/'Tools'));from Session370.capture import read,write,sha
s=(t/'bundle482.py').read_text().replace('Cabin482','Cabin483').replace('Inspection482','Inspection483').replace("'native-r1/assets.json'","'native/assets.json'").replace('98e7843fb4950ac24c7a97fd504b79040d5458410426331ce9c944d257c9a86f','bed28847b8f4559f076a49619e247b4b689f7d5f81a46900a32875f19a34d386');(t/'bundle483.py').write_bytes(s.encode())
b=read(t/'fixtures-candidate/gpu-bindings.json');p=l.parent/'Starship-Interior/artifacts/gameplay-art/ART-SHIP-C03-playable-v1/candidate-p12-airlock-thin';r=read(p/'data/instances.json')['instances'][0]
light=next(x for x in b['scene']['lights'] if x['id']=='airlock_wash');assert light['position']==r['p11Light']['positionUECm']
light['fixture']=dict(mesh='/Game/Wayfarer/Inspection483/SM_C03_Fixture_PanelThin',housing='/Game/Wayfarer/Materials/Instances/MI_mat_0004',lens='/Game/Wayfarer/Inspection482/Fixtures/M_C03_FixtureLens',matrix=[[r['rotationMatrixColumnsXYZ'][j][i] for j in range(3)]+[r['locationUECm'][i]] for i in range(3)]+[[0,0,0,1]])
write(t/'binding483.json',b)
s=(t/'interior.inl').read_text();a=s.index(' const FPair Pairs[]=');z=s.index('\n struct FView',a)
s=s[:a]+' const FPair Pairs[]={'+','.join('{TEXT("/Game/Wayfarer/Inspection452/C03P0/'+n+'.'+n+'"),TEXT("/Game/Wayfarer/Inspection483/'+n+'.'+n+'")}' for n in ('SM_C03_AirlockStair','SM_C03_AirlockStair_Lower'))+'};'+s[z:]
a=s.index(' const FView Views[]=');z=s.index('\n struct FPart',a)
s=s[:a]+''' const FView Views[]={
 {TEXT("boarding-before"),FVector(160,1440,-90),FVector(160,540,15),76.f,false},
 {TEXT("boarding-after"),FVector(160,1440,-90),FVector(160,540,15),76.f,true},
 {TEXT("stowed-before"),FVector(160,1300,110),FVector(160,480,100),76.f,false},
 {TEXT("stowed-after"),FVector(160,1300,110),FVector(160,480,100),76.f,true},
 {TEXT("airlock-thin"),FVector(90,170,145),FVector(160,353,279),76.f,true}};'''+s[z:]
s=s.replace('Inspection472/','Inspection483/').replace('P8','P13')
s=s.replace(' static TArray<FPart> Parts;',' static TArray<FPart> Parts;static TArray<TPair<TWeakObjectPtr<USceneComponent>,FTransform>> Pivots;')
s=s.replace('auto Restore=[&](){','auto Restore=[&](){for(auto& P:Pivots)if(P.Key.IsValid())P.Key->SetRelativeTransform(P.Value);for(auto& P:Parts)if(P.After.IsValid())P.Transform=P.Component->GetComponentTransform();')
s=s.replace('  ActionsDone=true;return {};','''  TArray<UStaticMeshComponent*> Fixtures;R.VesselPlayerRoot->GetOwner()->GetComponents(Fixtures);int Thin=0;
  for(auto C:Fixtures)if(C->ComponentHasTag(TEXT("C03Fixture"))&&C->ComponentHasTag(TEXT("airlock_wash"))){++Thin;
   if(!Need(C->GetRelativeLocation().Equals(FVector(160.21,353.182,279.607),.002)&&C->GetRelativeRotation().Quaternion().Equals(FQuat(.815588,-.047535,-.067697,.57269),.00001)&&!C->CastShadow&&C->GetCollisionEnabled()==ECollisionEnabled::NoCollision,TEXT("thin483 actual transform and rendering flags")))return Finish(false);
  }if(!Need(Thin==1,TEXT("thin483 unique fixture")))return Finish(false);
  for(auto& P:Parts)if(P.After.IsValid())Pivots.Add({P.Component->GetAttachParent(),P.Component->GetAttachParent()->GetRelativeTransform()});
  ActionsDone=true;return {};''')
s=s.replace(' if(!Applied){for(auto& P:Parts)', ''' if(!Applied){for(auto& P:Pivots)P.Key->SetRelativeTransform((Step==2||Step==3)?FTransform::Identity:P.Value);
  for(auto& P:Parts)if(P.After.IsValid())P.Transform=P.Component->GetComponentTransform();
  for(auto& P:Parts)''')
(t/'boarding483.inl').write_bytes(s.encode())
s=(t/'capture482.py').read_text().replace('Evidence/Cabin482/visual-r1','Evidence/Cabin483/visual').replace('fixtures-visual482.inl','boarding483.inl')
s=s.replace("['fixtures-aisle','fixtures-helm','doors-before','doors-after']","['boarding-before','boarding-after','stowed-before','stowed-after','airlock-thin']").replace("p['captureBudgetPerResolution']==4","p['captureBudgetPerResolution']==5")
s=s.replace("OUT.parent/'runtime/native-current.json'","LAB/'Automation/Evidence/Cabin482/runtime/native-current.json'").replace('Tools/Cabin481/fixtures-candidate/gpu-bindings.json','Tools/Cabin481/binding483.json')
s=s.replace("marker='fixtures482 isolated normal title entry'","marker='exterior406 isolated docked fixture only'")
a=s.index("    assert len(p['fixtures'])");z=s.index('    assert all(sha(result/n)',a)
s=s[:a]+'''    for i in (0,2):
        before,after=p['samples'][i:i+2]
        assert not before['candidate'] and after['candidate']
        for key in ('exposure','camera','rotation','fov','state'):assert before[key]==after[key]
'''+s[z:]
s=s.replace("OUT.parent/'compare/bundle/manifest.json'","LAB/'Automation/Evidence/Cabin482/compare/bundle/manifest.json'").replace("(OUT.parent/'compare/bundle').resolve()","(LAB/'Automation/Evidence/Cabin482/compare/bundle').resolve()")
anchor='        fixture = clone/';a=s.index(anchor)
s=s[:a]+'''        import bundle483
        extra483=read(bundle483.bundle_dir(bundle483.DIGEST)/'manifest.json');bundle483.identity(bundle483.DIGEST)
        for file,digest in extra483['files'].items():
            p=Path(file);assert p.parent.resolve()==bundle483.bundle_dir(bundle483.DIGEST).resolve() and sha(p)==digest
            assert p.name in {'Cabin483.utoc','Cabin483.ucas','Cabin483_P.pak'}
            dest=clone/'WayfarerCandidate/Content/Paks'/p.name.replace('Cabin483_P.pak','Cabin483.pak');assert not dest.exists();shutil.copy2(p,dest)
        state['boardingContainers']=extra483['files']
'''+s[a:]
s=s.replace("bindingSHA256=sha(LAB/'Tools/Cabin481/binding483.json'),","boardingNativeSHA256=sha(LAB/'Automation/Evidence/Cabin483/native/assets.json'),bindingSHA256=sha(LAB/'Tools/Cabin481/binding483.json'),")
(t/'capture483.py').write_bytes(s.encode());s=(t/'visual482.py').read_text().replace('capture482','capture483');(t/'visual483.py').write_bytes(s.encode())
p=read(l/'Automation/Evidence/Cabin482/visual-r1/comparison.json');p.update(fixtureSha256=sha(t/'boarding483.inl'),frames=[dict(name=n) for n in ('boarding-before','boarding-after','stowed-before','stowed-after','airlock-thin')],captureBudgetPerResolution=5,reason='New thin fixture plus UV-only boarding materials. Fixed deployed/stowed poses, no transaction or old UI replay.');write(e/'visual/comparison.json',p)
for n in ('capture483.py','visual483.py','bundle483.py'):ast.parse((t/n).read_text())
