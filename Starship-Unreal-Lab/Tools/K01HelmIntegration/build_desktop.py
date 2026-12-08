"""Rebuild the released 1002 source selection with only the private K01 cockpit integration."""
import argparse
import hashlib
import json
import mmap
import os
from pathlib import Path
import re
import shutil
import struct
import subprocess
import sys
import uuid

HERE=Path(__file__).resolve().parent
LAB=HERE.parents[1]
E=LAB/'Automation/Evidence'
OUT=E/'K01HelmDesktop/production'
SRC=LAB/'Plugins/WayfarerRuntime/Source'
TEMP=Path(os.environ['LOCALAPPDATA'])/'Temp'
TEMPLATE=TEMP/'WayfarerPackaging/20261031-182805-0c5b8b53'
HOST=TEMP/'ZGHelmDesktop1008'
PRI='WayfarerRuntime/Private/'
PUB='WayfarerRuntime/Public/'
ENGINE=Path('C:/Program Files/Epic Games/UE_5.8/Engine')


def sha(data):
    return hashlib.sha256(data).hexdigest()


def file_sha(path):
    with path.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()


def write(path,data):
    path.parent.mkdir(exist_ok=True,parents=True)
    if not path.exists() or path.read_bytes()!=data:path.write_bytes(data)


def dump(path,data):
    write(path,json.dumps(data,indent=2,ensure_ascii=False).encode('utf8'))


def rel(path):
    return path.relative_to(LAB).as_posix()


def revert_instrument(data):
    result=re.sub(rb'^        if\((Flightdeck|Index==3)\)Key[^\n]*\n',b'',data,flags=re.M)
    result,count=re.subn(rb'^        if\(Flightdeck &&.*?^        \}\r?\n',b'',result,flags=re.M|re.S)
    assert count==1
    for token in [b'Flightdeck=A._Flightdeck;',b'bool Flightdeck=false;',b' SLATE_ARGUMENT(bool,Flightdeck)',b':_Flightdeck(false)']:
        assert result.count(token)==1;result=result.replace(token,b'')
    return result


def select():
    baseline=json.loads((E/'TitleDeparture1002/normal/static.json').read_bytes())
    shipped=json.loads((E/'TitleDeparture1002/ordinary/build.json').read_bytes())
    assert shipped['sourceHashes']==baseline['sourceHashes']
    assert baseline['version']==1002 and shipped['sha256']==baseline['hashes']['WayfarerCandidate/Binaries/Win64/WayfarerCandidate-Win64-Shipping.exe']
    pins=json.loads((E/'K01Release1000/production-selection.json').read_bytes())['sourcePaths']
    base_hashes=baseline['sourceHashes']
    base={k:LAB/pins[k] if k in pins else SRC/k for k in base_hashes}
    base[PUB+'WayfarerCabinPresentation.h']=E/'K01BeddingStudy/galley-dining-b/mess-warming-c/source'/(PUB+'WayfarerCabinPresentation.h')
    base[PRI+'WayfarerInterface225.cpp']=E/'LockerDisplay746/quiet-preview/source'/(PRI+'WayfarerInterface225.cpp')
    k=PUB+'WayfarerInterface225.h'
    h=(SRC/k).read_bytes().replace(b',CurrentPort;',b';')
    h=re.sub(rb'^    double Heading=0;\r?\n',b'',h,flags=re.M)
    reconstructed={k:h,PRI+'WayfarerInstrument225.h':revert_instrument((SRC/PRI/'WayfarerInstrument225.h').read_bytes())}
    for k,data in reconstructed.items():
        if sha(data)!=base_hashes[k]:raise ValueError('1002 preimage mismatch '+k)
        base[k]=OUT/'baseline'/k;write(base[k],data)
    for k,path in base.items():
        if file_sha(path)!=base_hashes[k]:raise ValueError('Source does not match released 1002: '+k)
    changes={}
    for k in [PUB+'WayfarerInterface225.h',PUB+'WayfarerCabinPresentation.h',PRI+'WayfarerInterface225.cpp',PRI+'WayfarerInstrument225.h',
              PRI+'WayfarerKestrelHelm.cpp',PRI+'WayfarerKestrelDisplayFace.inl']:
        changes[k]=(SRC/k).read_bytes()
    # The stock K01 retains its cached actor lookup, cumulative pump, distribution,
    # workbay and cargo machinery. Only stage the cockpit installation, local
    # footwell lighting and the K01-specific four-screen projection.
    k=PRI+'WayfarerCabinPresentation.cpp'
    orig=base[k].read_text(encoding='utf8');working=(SRC/k).read_text(encoding='utf8')
    for anchor,start,end in [
        ('    ServiceToolsLid=ConfigureServiceTools402(*this,RootComponent);','    if(!InstallKestrelHelm(Actors))','    Ready=true;return true;'),
        ('    AdvanceBunkDoors(Game.Paused ? 0.f : Delta);','    SetHavenFootwellLighting(','    if(auto* Pane=')]:
        assert orig.count(anchor)==working.count(anchor)==working.count(start)==1
        extra=working[working.index(start):working.index(end,working.index(start))]
        orig=orig.replace(anchor+'\n',anchor+'\n'+extra)
    pos='    auto Projection=WFUI225::Read(Game);';end='    return Projection;'
    assert orig.count(pos)==orig.count(end)==working.count(pos)==working.count(end)==1
    section=working[working.index(pos):working.index(end)]
    result=orig[:orig.index(pos)]+section+orig[orig.index(end):]
    changes[k]=result.replace('\n','\r\n' if b'\r\n' in base[k].read_bytes() else '\n').encode('utf8')
    k=PRI+'WayfarerPackageAudit.cpp';opener='#include "WayfarerCockpit600Audit.inl"'
    before='    if(Phase==108&&FParse::Param(FCommandLine::Get(),TEXT("WayfarerCockpit600")))'
    hook='    if(Phase==108&&FParse::Param(FCommandLine::Get(),TEXT("K01HelmInspect"))){if(auto Result=KestrelHelmInstallation(R,*Person)){PresentationMetrics=Result;Check(TEXT("K01 helm installation"),B(Result,"passed"));Finish(R);}return;}'
    source=base[k].read_text(encoding='utf8')
    assert source.count(opener)==source.count(before)==1
    source=source.replace(opener,opener+'\n#include "HelmInstallAudit.inl"').replace(before,hook+'\n'+before)
    changes[k]=source.replace('\n','\r\n' if b'\r\n' in base[k].read_bytes() else '\n').encode('utf8')
    changes[PRI+'HelmInstallAudit.inl']=(HERE/'HelmInstallAudit.inl').read_bytes()
    selected=dict(base)
    for k,data in changes.items():
        selected[k]=OUT/'source'/k;write(selected[k],data)
    paths={k:rel(p) for k,p in sorted(selected.items())}
    hashes={k:file_sha(LAB/p) for k,p in paths.items()}
    changed=sorted(k for k,v in hashes.items() if v!=base_hashes.get(k))
    if changed!=sorted(changes):raise ValueError('Selection differs outside the K01 change list')
    table={'baselineVersion':1002,'baselineExecutableSHA256':shipped['sha256'],'testOnly':False,'baseSourceHashes':base_hashes,
           'baseSourcePaths':{k:rel(p) for k,p in sorted(base.items())},'sourcePaths':paths,'sourceHashes':hashes,'changedFiles':changed,
           'observer':'Only -K01HelmInspect under the explicit phase-108 audit entry.'}
    dump(OUT/'production-selection.json',table)
    return table


def match_symbols(exe,pdb):
    with pdb.open('rb') as f:
        block_size,_,_,dsize,_,map_block=struct.unpack_from('<6I',f.read(56),32)
        f.seek(map_block*block_size)
        number=(dsize+block_size-1)//block_size
        page_numbers=struct.unpack('<'+'I'*number,f.read(number*4))
        directory=b''
        for page in page_numbers:
            f.seek(page*block_size);directory+=f.read(block_size)
        count=struct.unpack_from('<I',directory)[0];sizes=struct.unpack_from('<'+'I'*count,directory,4)
        stream0=(sizes[0]+block_size-1)//block_size if sizes[0]!=0xffffffff else 0
        info_block=struct.unpack_from('<I',directory,4+4*count+4*stream0)[0]
        f.seek(info_block*block_size);_,_,age,guid=struct.unpack('<III16s',f.read(28))
    with exe.open('rb') as f,mmap.mmap(f.fileno(),0,access=mmap.ACCESS_READ) as data:
        pos=data.find(b'RSDS'+guid+struct.pack('<I',age))
        if pos<0:raise ValueError('Linked executable does not reference this PDB GUID and age')
        embedded=data[pos+24:data.find(b'\0',pos+24)].decode('utf8')
    if Path(embedded).name.lower()!=pdb.name.lower():raise ValueError(embedded)
    return {'guid':str(uuid.UUID(bytes_le=guid)),'age':age,'embeddedPath':embedded}


def released_host_inputs(selection):
    # The ordinary publisher records author source hashes, then selects the
    # package-local vs personal save in its temporary host under an explicit
    # shortcut argument. Preserve that existing shipping behaviour byte-for-byte.
    k=PRI+'WayfarerSaveStore.cpp';raw=(LAB/selection['sourcePaths'][k]).read_bytes()
    target=b'FPaths::ProjectSavedDir()/TEXT("WayfarerRuntime/campaign-unreal.json")'
    include=b'#include "WayfarerSaveStore.h"'
    if raw.count(target)!=1 or raw.count(include)!=1:raise ValueError('Original save routing changed')
    effective=raw.replace(include,include+b'\n#include "Misc/CommandLine.h"').replace(target,
        b'(FParse::Param(FCommandLine::Get(),TEXT("WayfarerDesktopProfile"))?'+target+b':FPaths::ProjectDir()/TEXT("PlayerData/campaign-unreal.json"))')
    hook_source=LAB/'Tools/UI298/release.py'
    if b'changes[store]=raw.replace(include,include+b\'\\n#include "Misc/CommandLine.h"\')' not in hook_source.read_bytes():
        raise ValueError('Ordinary shipping save routing recipe changed')
    p=OUT/'effective-source'/k;write(p,effective)
    hashes=dict(selection['sourceHashes']);hashes[k]=sha(effective)
    host_inputs=dict(selection['sourcePaths']);host_inputs[k]=rel(p)
    dump(OUT/'effective-host-inputs.json',{'sourcePaths':host_inputs,'sourceHashes':hashes,
        'saveRoutingSource':rel(hook_source),'effectiveSaveSHA256':hashes[k],'ordinarySaveSelector':'WayfarerDesktopProfile'})
    return host_inputs,hashes


def build(selection):
    plugin=Path('Plugins/WayfarerRuntime')
    project=HOST/'WayfarerCandidate.uproject'
    for file in ['WayfarerCandidate.uproject',plugin/'WayfarerRuntime.uplugin']:
        write(HOST/file,(TEMPLATE/file).read_bytes())
    for folder in ['Config','Intermediate/Source']:
        for path in (TEMPLATE/folder).rglob('*'):
            if path.is_file() and path!=TEMPLATE/'Config/DefaultEngine.ini':write(HOST/path.relative_to(TEMPLATE),path.read_bytes())
    engine=HOST/'Config/DefaultEngine.ini';origin=(TEMPLATE/'Config/DefaultEngine.ini').read_bytes()
    expected=json.loads((E/'TitleDeparture1002/ordinary/build/renderer-config.json').read_bytes())
    key=b'r.Velocity.TemporalResponsiveness.Supported=1'
    if sha(origin)!=expected['hostBeforeSHA']:raise ValueError('Ordinary host renderer config drifted')
    write(engine,origin+b'\n[/Script/Engine.RendererSettings]\n'+key+b'\n')
    host_inputs,hashes=released_host_inputs(selection)
    for k,p in host_inputs.items():write(HOST/plugin/'Source'/k,(LAB/p).read_bytes())
    actual={p.relative_to(HOST/plugin/'Source').as_posix():file_sha(p) for p in (HOST/plugin/'Source').rglob('*') if p.is_file()}
    if actual!=hashes:raise ValueError('Private host does not match the exact released selection and K01 changes')
    log_prefix='incremental-' if (OUT/'build.json').is_file() else ''
    cmd=[ENGINE/'Binaries/ThirdParty/DotNet/10.0/win-x64/dotnet.exe',ENGINE/'Binaries/DotNET/UnrealBuildTool/UnrealBuildTool.dll',
         'WayfarerCandidate','Win64','Shipping',f'-Project={project}','-WaitMutex','-NoHotReload','-NoUBA','-NoXGE',
         '-NoUBTMakefiles','-MaxParallelActions=6',f'-log={OUT/(log_prefix+"ubt.log")}']
    sys.path.insert(0,str(LAB/'Tools'))
    from Workflow.resource_budget import reserve
    with reserve('build'):
        with (OUT/(log_prefix+'compiler-output.log')).open('w',encoding='utf8') as log:
            subprocess.run([str(arg) for arg in cmd],cwd=HOST,stdout=log,stderr=subprocess.STDOUT,check=True,
                           env={**os.environ,'DOTNET_CLI_TELEMETRY_OPTOUT':'1'},creationflags=subprocess.CREATE_NO_WINDOW)
    name='WayfarerCandidate-Win64-Shipping.exe'
    exe=OUT/name;pdb=exe.with_suffix('.pdb')
    for p in (exe,pdb):shutil.copy2(HOST/'Binaries/Win64'/p.name,p)
    report={'binary':name,'exe':str(exe),'sha256':file_sha(exe),'pdb':pdb.name,'pdbSHA256':file_sha(pdb),
            'symbols':match_symbols(exe,pdb),'baseContent':1002,'testOnly':False,'ordinarySources':True,'host':str(HOST),
            'sourceHashes':selection['sourceHashes'],'sourcePaths':selection['sourcePaths'],'changedFiles':selection['changedFiles'],
            'selectionSHA256':file_sha(OUT/'production-selection.json'),'effectiveHostInputSHA256':file_sha(OUT/'effective-host-inputs.json'),
            'effectiveSourceHashes':hashes,'hostRestored':True,'sharedHostTouched':False,
            'hostRestorationScope':'The ordinary shared host remained intact. Only the dedicated private host retains the compiled selection.'}
    dump(OUT/'build.json',report)
    print(name,report['sha256'],report['symbols']['guid'],flush=True)


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--selection-only',action='store_true')
    args=parser.parse_args();table=select()
    if not args.selection_only:build(table)
