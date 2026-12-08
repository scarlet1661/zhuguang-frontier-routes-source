"""Reuse the guarded before/after Shipping fixture; only C03 meshes and views change."""
import sys,ast
from pathlib import Path
L=Path(__file__).resolve().parents[2];T=Path(__file__).parent;E=L/'Automation/Evidence/Vessel471'
sys.path.insert(0,str(L/'Tools'))
from Session370.capture import read,write,sha
base=L/'Tools/Exterior427'
text=(base/'capture.py').read_text('utf8')
text=text.replace("ROOT = LAB / 'Automation/Evidence/Exterior427'","ROOT = LAB / 'Automation/Evidence/Vessel471'")
text=text.replace("SHOTS = {108: ['rear-before','rear-after']}","SHOTS = {108: ['front-before','front-after','rear-before','rear-after','door-before','door-after']}")
text=text.replace("BASE_STATIC = LAB/'Automation/Evidence/Outer425/normal/static.json'","BASE_STATIC = LAB/'Automation/Evidence/Vessel464/normal-r3/static.json'")
text=text.replace('70ccaf727c4b0abce53cc987e904d55299ce5d099beeae16b61733c6c4395076','ec4b1029abc65ee99804660c303fdbe3d9e477f94bbac27fdb3f4e5854b84e01')
text=text.replace('Wayfarer-Playable-425/Windows','Wayfarer-Playable-464-r3/Windows').replace("static['version']==425","static['version']==464").replace('version=425','version=464')
text=text.replace("p['baselineVersion']==425 and p['captureBudgetPerResolution']==2","p['baselineVersion']==464 and p['captureBudgetPerResolution']==6")
text=text.replace("ROOT/'native/native-assets.json'","ROOT/'native-r2/assets.json'")
text=text.replace('Exterior427.utoc','Vessel471.utoc').replace('Exterior427.ucas','Vessel471.ucas').replace('Exterior427_P.pak','Vessel471_P.pak').replace('Exterior427.pak','Vessel471.pak')
text=text.replace('Exterior427-test-','Vessel471-test-').replace("task='MAIN427'","task='MAIN471'")
a=text.index('    seed=LAB/',text.index('def native_identity():'));b=text.index('def edit_source',a)
text=text[:a]+'''    seed=LAB/'Automation/Evidence/Vessel459/native/20261111-155234-985967/snowowl.json'
    assert read(seed)['flight']['dock']=='haven'
    return seed


'''+text[b:]
a=text.index("    assert not p['samples'][0]['candidate']");b=text.index('    assert all(sha(result/n)',a)
text=text[:a]+'''    for i in (0,2,4):
        before,after=p['samples'][i:i+2]
        assert not before['candidate'] and after['candidate']
        for key in ('exposure','camera','rotation','fov','state'):assert before[key]==after[key]
        assert len(after['bindings'])==3
        assert all(x['active'].startswith('/Game/Wayfarer/Inspection471/') for x in after['bindings'])
'''+text[b:]
ast.parse(text);(T/'capture.py').write_text(text,'utf8')
raw=(L/'Tools/Exterior417/compare.inl.template').read_text('utf8')
a=raw.index('     const bool Hull=');b=raw.index('\n    }Parts.Add',a)
raw=raw[:a]+'''     if(!Need(B.Num()==A.Num(),TEXT("P7 unchanged material slot count")))return Finish(false);
     for(int J=0;J<A.Num();++J)
      if(!Need(B[J].MaterialSlotName==A[J].MaterialSlotName&&B[J].MaterialInterface&&B[J].MaterialInterface->GetPathName().StartsWith(TEXT("/Game/Wayfarer/Inspection471/")),TEXT("P7 private material and original slot")))return Finish(false);
'''+raw[b:]
parts=[]
for i in read(L.parent/'Starship-Interior/artifacts/gameplay-art/ART-SHIP-C03-playable-v1/candidate-p7-exterior-material/data/rollback.json')['targetedReplacement']:
    old='/Game/'+i['nativeTarget'].removeprefix('Content/').removesuffix('.uasset');name=i['mesh']
    parts.append('{TEXT("'+old+'.'+name+'"),TEXT("/Game/Wayfarer/Inspection471/C03Exterior/Meshes/'+name+'.'+name+'")}')
views={'front':([3200,-3400,1550],[-300,0,40]),'rear':([-4400,-3400,1550],[-400,0,40]),'door':([-530,-1700,150],[-390,-520,65])}
frames=[];cpp=[]
for name,(eye,target) in views.items():
    for after in (False,True):
        n=name+('-after' if after else '-before');frames.append(dict(name=n,candidate=after,view=name))
        v=lambda a:'FVector('+','.join(map(str,a))+')'
        cpp.append('{TEXT("%s"),%s,%s,64.f,%s}'%(n,v(eye),v(target),'true' if after else 'false'))
raw=raw.replace('@@PARTS@@',','.join(parts)).replace('@@FRAMES@@',',\n'.join(cpp))
raw=raw.replace(' const auto& View=Views[Step];',' auto View=Views[Step];\n if(!Need(R.VesselPlayerRoot!=nullptr,TEXT("C03 real vessel root")))return Finish(false);\n const auto Root=R.VesselPlayerRoot->GetComponentTransform();View.Eye=Root.TransformPosition(View.Eye);View.Target=Root.TransformPosition(View.Target);')
out=E/'compare';out.mkdir(exist_ok=True);probe=out/'WayfarerTerminal372Audit.inl';assert not probe.exists();probe.write_text(raw,'utf8')
native=read(E/'native-r2/assets.json')
write(out/'comparison.json',dict(task='MAIN471',testOnly=True,baselineVersion=464,candidateManifestSha256=read(E/'cpu.json')['manifestSHA'],
    fixtureSha256=sha(probe),nativeReceiptSha256=sha(E/'native-r2/assets.json'),nativeFiles=native['assets'],frames=frames,views=views,
    captureBudgetPerResolution=6,resolutions=[720,1080],scope='Real C03 assembled in current game map; stationary before/after with identical lighting and state. No save mutation or gameplay regression.'))
print('Six before/after frames per resolution, existing Shipping guards retained.')
