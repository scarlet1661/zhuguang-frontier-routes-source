"""One isolated cut-slot material comparison using MAIN608's existing cooked assets."""
import os
import shutil
import sys
import tempfile
import uuid
from pathlib import Path

sys.dont_write_bytecode=True
from diagnose import L, read, ref, sha, write, module

OUT=L/'Automation/Evidence/Surface577/cut-tile/native-probe'
BASE=L/'Automation/Evidence/Cabin608/normal-r1/static.json'
SEED=L/'Automation/Evidence/Relay435/native/20261110-190919-990478/online-at-hub.json'
SRC=L/'Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private'
SOURCE=SRC/'WayfarerRockMaterial578Audit.inl'
EXE=Path('WayfarerCandidate/Binaries/Win64/WayfarerCandidate-Win64-Shipping.exe')


def inputs():
    s=read(BASE)
    assert s['passed'] and not s['testOnly'] and s['version']==608
    return dict(testOnly=True,installed=False,base=ref(BASE),seed=ref(SEED),observerBase=ref(SOURCE),
                driver=ref(Path(__file__)),finding=ref(OUT.parent/'measurement.json'),
                scope='Only mother rock material index 1. Existing rock photo normal, colour and roughness at 3 m and 7.5 m. Macro atlas disabled because cut faces keep 16 m wrapping UVs. No new texture or geometry.')


def observer(name,raw):
    assert name==SOURCE.name
    text=raw.decode('utf-8-sig')
    start=text.index(' static TStrongObjectPtr<UStaticMesh> Before')
    end=text.index(' auto Site=',start)
    text=text[:start]+'''
 static TStrongObjectPtr<UMaterialInstanceDynamic> Cut;
 static List Bindings;
 auto Show=[&](bool Trial){if(Cut.IsValid()) {
   if(Trial)Visuals[0]->SetMaterial(1,Cut.Get());
   else Visuals[0]->EmptyOverrideMaterials();
 }};
'''+text[end:]
    text=text.replace('Show(true);return Make({{"passed",OK}', 'Show(false);return Make({{"passed",OK},{"testOnly",true},{"restored",Cut.IsValid() && Visuals.Num()==1 && Visuals[0]->OverrideMaterials.Num()==0}')
    start=text.index('  Before.Reset(')
    end=text.index('  ActionsDone=true;',start)
    text=text[:start]+'''
  auto* C=Visuals[0];
  UStaticMesh* M=C->GetStaticMesh();
  if(!M || M->GetPathName()!=TEXT("/Game/World428/RockMaterial578/Meshes/SM_W14_MotherRock.SM_W14_MotherRock") ||
     C->GetNumMaterials()!=2 || C->OverrideMaterials.Num()!=0 ||
     !C->GetMaterial(0) || !C->GetMaterial(1) ||
     C->GetMaterial(0)->GetName()!=TEXT("MI_W14_RockPhoto") || C->GetMaterial(1)->GetName()!=TEXT("MI_W11_CutFace"))
     return Fail(TEXT("cut tile isolated trial: expected installed materials"));
  Cut.Reset(UMaterialInstanceDynamic::Create(C->GetMaterial(0),C));
  if(!Cut.IsValid())return Fail(TEXT("cut tile private instance"));
  const TMap<FString,float> Params={{TEXT("DetailTiling"),16.f/3.f},{TEXT("SecondTiling"),16.f/7.5f},
    {TEXT("ToneAmount"),0},{TEXT("CrackDarken"),0},{TEXT("MacroNormal"),0},{TEXT("DetailNormalCrack"),0},{TEXT("CrackRough"),0}};
  Map Actual=Make({});
  for(const auto& K:Params){
    float Old=0,Now=0;
    if(!Cut->GetScalarParameterValue(FMaterialParameterInfo(FName(*K.Key)),Old))return Fail(TEXT("cut tile missing scalar"));
    Cut->SetScalarParameterValue(FName(*K.Key),K.Value);
    if(!Cut->GetScalarParameterValue(FMaterialParameterInfo(FName(*K.Key)),Now)||!FMath::IsNearlyEqual(Now,K.Value))return Fail(TEXT("cut tile scalar not set"));
    Actual->SetNumberField(K.Key,Now);
  }
  Bindings.Add(V(Make({{"parameters",Actual},{"mesh",M->GetPathName()},{"base",C->GetMaterial(1)->GetPathName()},
    {"trialParent",Cut->Parent->GetPathName()}})).Data);
'''+text[end:]
    marker='{"camera",Eye.ToString()}'
    assert text.count(marker)==1
    text=text.replace(marker,'{"trialBound",Visuals[0]->GetMaterial(1)==Cut.Get()},'+marker)
    assert 'return Make({{"passed",OK},{"testOnly",true}' in text
    return text.encode()


def build():
    from_path=L/'Tools/Patrol334'
    sys.path.insert(0,str(from_path))
    import flight_audit
    flight_audit.OUT=OUT/'build'
    flight_audit.OUT.mkdir(parents=True,exist_ok=True)
    assert not (flight_audit.OUT/'build.json').exists()
    write(OUT/'inputs.json',inputs())
    flight_audit.build(prepare=inputs,audit=SRC/'WayfarerPatch323Audit.inl',
                       edit_names={SOURCE.name},edit_source=observer,marker='cut tile isolated trial')


def capture():
    from_root=L/'Tools'
    sys.path.insert(0,str(from_root))
    from Session370.capture import sources
    import json
    assert inputs()==read(OUT/'inputs.json')
    build_record=read(OUT/'build/build.json')
    assert build_record['hostRestored'] and build_record['testOnly'] and not build_record['installed']
    assert {k.removeprefix('WayfarerRuntime/'):v for k,v in build_record['productionSources'].items()}==sources()
    binary=OUT/'build'/EXE.name
    assert sha(binary)==build_record['sha']
    guard=module('cut_tile_guard',L/'Tools/World279/native.py')
    folder=OUT/'720'
    folder.mkdir()
    s=read(BASE)
    stop=L/'Automation/stop-shipping-acceptance'
    processes=guard.guard.processes
    def checked():
        assert not stop.exists(),'stop requested'
        return processes()
    guard.guard.processes=checked
    guard.guard.require_no_authorization(checked(),folder/'authorization.json',0)
    with tempfile.TemporaryDirectory(dir=L/'Builds',prefix='CutTile-test-') as td:
        clone=Path(td).resolve()
        assert clone.parent==L/'Builds' and not clone.is_symlink()
        for name,digest in s['hashes'].items():
            rel=Path(name)
            assert not rel.is_absolute() and '..' not in rel.parts and not {'saved','playerdata','userdata'} & {p.lower() for p in rel.parts}
            if len(rel.parts)==1:continue
            src=Path(s['root'])/rel
            assert sha(src)==digest
            dest=clone/rel
            dest.parent.mkdir(parents=True,exist_ok=True)
            if rel==EXE:shutil.copy2(binary,dest)
            else:os.link(src,dest)
        key=uuid.uuid4().hex
        folder_in=clone/'WayfarerCandidate/Automation/Verification'/('save_package_'+key)
        userdir=folder_in/'UserData'
        config=userdir/'Saved/Config/Windows'
        config.mkdir(parents=True)
        (config/'Engine.ini').write_bytes(b'[SystemSettings]\nt.MaxFPS=30\n')
        shutil.copy2(SEED,folder_in/'crew-seed.json')
        args=[str(clone/EXE),'-WayfarerPackageAudit','-WayfarerAuditId='+key,'-WayfarerAuditPhase=108',
              '-WayfarerRockMaterial578','-UserDir='+str(userdir),'-RenderOffScreen','-unattended','-nosplash',
              '-nosound','-NoAudio','-NoLoadingScreen','-NoCrashDialog','-NoEpicPortal','-notraceserver',
              '-windowed','-ForceRes','-ResX=1280','-ResY=720']
        try:
            assert guard.hidden(args,clone,dict(os.environ),'client',folder)==0
        finally:
            for p in folder_in.iterdir():
                if p.is_file() and p.suffix in ('.json','.png'):shutil.copy2(p,folder/p.name)
    d=read(folder/'phase-108.json')
    m=d['presentationMetrics']
    assert d['passed'] and m['passed'] and m['testOnly'] and m['restored'] and m['arrived']
    assert not any(d[k] for k in ('personalSaveAccessed','nativeWindow','osInput'))
    assert len(m['samples'])==4
    for i,name in enumerate(('near-exterior','berth-wide')):
        a,b=m['samples'][i*2:i*2+2]
        assert [a['file'],b['file']]==[name+'-before.png',name+'-after.png']
        assert not a['trialBound'] and b['trialBound']
        assert all(a[k]==b[k] for k in ('camera','rotation','fov','exposure','state','siteRoot'))
    write(folder/'originals.json',{r['file']:sha(folder/r['file']) for r in m['samples']})
    print('Isolated pair from approach and berth captured; restored and arrived.')


if __name__=='__main__':
    {'build':build,'capture':capture}[sys.argv[1]]()
