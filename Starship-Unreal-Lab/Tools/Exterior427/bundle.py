"""Package the new T2 mesh plus accepted right assets into one private test container."""
import os
from pathlib import Path
import sys
sys.dont_write_bytecode=True
import common as c


def load_guard(): return c.guard()
def comparison_folder(digest,with_joints=False):
    c.require(digest==c.SHA and not with_joints,'Fixed T2/right batch only')
    return c.ROOT/'compare-prepared'/digest
def bundle_dir(digest,with_joints=False): return comparison_folder(digest,with_joints)/'bundle-r4'


def identity(digest,with_joints=False):
    comparison_folder(digest,with_joints)
    c.preflight()
    r=c.read(c.ROOT/'native/native-assets.json')
    c.require(r['reopened'] and r['candidateManifestSha256']==digest,'T2 native receipt required')
    files=dict(r['files'])
    c.require(len(files)==1,'Only the changed mesh; materials already in MAIN425')
    for p,h in files.items():c.require(c.sha(c.HOST/p)==h,'Native asset changed: '+p)
    return dict(r,files=files)


def run():
    r=identity(c.SHA);target=bundle_dir(c.SHA)
    c.require(not target.exists() or not any(target.iterdir()),'Prior nonempty bundle retained')
    g=load_guard();g.idle(c.HOST)
    sys.path.insert(0,str(c.LAB/'Tools/Workflow'));import resource_budget
    target.mkdir(parents=True,exist_ok=True)
    engine=Path('C:/Program Files/Epic Games/UE_5.8/Engine/Binaries/Win64')
    args=[str(engine/'UnrealEditor-Cmd.exe'),str(c.HOST/'HostProject.uproject'),'-run=Cook',
        '-TargetPlatform=Windows','-CookSinglePackageNoRefs','-Map='+c.MESH,
        '-NoZenStore','-unversioned','-nop4',*g.FLAGS]
    with resource_budget.reserve('cook',timeout=60):
        c.require(g.hidden(args,c.HOST,dict(os.environ,WAYFARER_COMMANDLET='1'),'cook',target)==0,'Private cook failed')
    cooked=c.HOST/'Saved/Cooked/Windows';content=cooked/'HostProject/Content'
    assets={str(p):c.sha(p) for folder in ('Exterior427',) for p in sorted((content/folder).rglob('*')) if p.is_file()}
    actual={Path(p).relative_to(content).as_posix() for p in assets if p.endswith('.uasset')}
    expected={Path(p).relative_to('Content').as_posix() for p in r['files']}
    c.require(actual==expected,'Cooked candidate inventory differs')
    io=[];pak=[]
    for src in assets:
        rel=Path(src).relative_to(content).as_posix()
        io.append(f'"{src}" "../../../HostProject/Content/{rel}"')
        pak.append(f'"{src}" "../../../WayfarerCandidate/Content/{rel}"')
    io_path=target/'iostore-response.txt';pak_path=target/'pak-response.txt'
    io_path.write_text('\n'.join(io)+'\n','utf-8');pak_path.write_text('\n'.join(pak)+'\n','utf-8')
    commands=target/'commands.txt'
    commands.write_text(f'-Output="{target / "Exterior427.utoc"}" -ContainerName=Exterior427 -ResponseFile="{io_path}"\n','utf-8')
    tool=str(engine/'UnrealPak.exe');meta=cooked/'HostProject/Metadata'
    flags=['-unattended','-NoCrashDialog','-notraceserver','-notracethreading','-traceautostart=0']
    args=[tool,str(c.HOST/'HostProject.uproject'),'-CreateGlobalContainer='+str(target/'global.utoc'),
        '-CookedDirectory='+str(cooked),'-Commands='+str(commands),'-ScriptObjects='+str(meta/'scriptobjects.bin'),
        '-PackageStoreManifest='+str(meta/'packagestore.manifest'),*flags]
    with resource_budget.reserve('cook',timeout=60):
        c.require(g.hidden(args,c.HOST,os.environ.copy(),'iostore',target)==0,'IoStore failed')
        c.require(g.hidden([tool,str(target/'Exterior427_P.pak'),'-Create='+str(pak_path),*flags],
            c.HOST,os.environ.copy(),'pak',target)==0,'Pak failed')
    files={str(target/n):c.sha(target/n) for n in ('Exterior427.utoc','Exterior427.ucas','Exterior427_P.pak')}
    c.write(target/'manifest.json',dict(testOnly=True,installed=False,candidateManifestSha256=c.SHA,
        assets=assets,files=files,nativeReceiptSha256=c.sha(c.ROOT/'native/native-assets.json')))
    print('Combined private container prepared; no GPU or client launch.')


if __name__=='__main__':run()
