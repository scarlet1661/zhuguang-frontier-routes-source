"""Cook only the private P8 dependency closure into an isolated test container."""
import os,sys,importlib.util
from pathlib import Path
sys.dont_write_bytecode=True
L=Path(__file__).resolve().parents[2];E=L/'Automation/Evidence/Vessel472';H=L/'Automation/Work/Release382Assets'
DIGEST='a940ab58fe019fe6f80643555c0b21d04bd5ae06a58f6cc21b84492155f6ee5b'
sys.path.insert(0,str(L/'Tools'))
from Session370.capture import read,write,sha
from Workflow.resource_budget import reserve
def load_guard():
    s=importlib.util.spec_from_file_location('guard472bundle',L/'Tools/World279/native.py');m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
def comparison_folder(digest,with_joints=False):
    assert digest==DIGEST and not with_joints;return E/'compare'
def bundle_dir(digest,with_joints=False):return comparison_folder(digest,with_joints)/'bundle'
def identity(digest,with_joints=False):
    comparison_folder(digest,with_joints);r=read(E/'native-r2/assets.json');assert r['passed'] and r['protectedUnchanged']
    assert all(sha(H/p)==h for p,h in r['assets'].items())
    return dict(files=r['assets'])
def run():
    r=identity(DIGEST);target=bundle_dir(DIGEST)
    # Admission previously timed out before any tool ran; only an empty directory may resume.
    assert not target.exists() or not any(target.iterdir());target.mkdir(parents=True,exist_ok=True)
    g=load_guard();g.idle(H);engine=g.base.ENGINE/'Binaries/Win64'
    meshes=['/Game/Wayfarer/Inspection472/C03Interior/Meshes/'+n for n in ('SM_C03_Deck','SM_C03_Interior','SM_C03_Cooling_A','SM_C03_Cooling_B')]
    args=[str(engine/'UnrealEditor-Cmd.exe'),str(H/'HostProject.uproject'),'-run=Cook','-TargetPlatform=Windows','-Map='+ '+'.join(meshes),'-NoZenStore','-unversioned','-nop4',*g.FLAGS]
    with reserve('cook',timeout=60):assert g.hidden(args,H,dict(os.environ,WAYFARER_COMMANDLET='1'),'cook',target)==0
    cooked=H/'Saved/Cooked/Windows';content=cooked/'HostProject/Content'
    assets={str(p):sha(p) for p in (content/'Wayfarer/Inspection472').rglob('*') if p.is_file()}
    actual={Path(p).relative_to(content).as_posix() for p in assets if p.endswith('.uasset')}
    assert actual=={Path(p).relative_to('Content').as_posix() for p in r['files']}
    io=[];pak=[]
    for p in assets:
        rel=Path(p).relative_to(content).as_posix();io.append(f'"{p}" "../../../HostProject/Content/{rel}"');pak.append(f'"{p}" "../../../WayfarerCandidate/Content/{rel}"')
    ip=target/'iostore-response.txt';pp=target/'pak-response.txt';ip.write_text('\n'.join(io)+'\n','utf8');pp.write_text('\n'.join(pak)+'\n','utf8')
    commands=target/'commands.txt';commands.write_text(f'-Output="{target / "Vessel472.utoc"}" -ContainerName=Vessel472 -ResponseFile="{ip}"\n','utf8')
    tool=str(engine/'UnrealPak.exe');meta=cooked/'HostProject/Metadata';flags=['-unattended','-NoCrashDialog','-notraceserver','-notracethreading','-traceautostart=0']
    args=[tool,str(H/'HostProject.uproject'),'-CreateGlobalContainer='+str(target/'global.utoc'),'-CookedDirectory='+str(cooked),'-Commands='+str(commands),'-ScriptObjects='+str(meta/'scriptobjects.bin'),'-PackageStoreManifest='+str(meta/'packagestore.manifest'),*flags]
    with reserve('cook',timeout=60):
        assert g.hidden(args,H,os.environ.copy(),'iostore',target)==0
        assert g.hidden([tool,str(target/'Vessel472_P.pak'),'-Create='+str(pp),*flags],H,os.environ.copy(),'pak',target)==0
    write(target/'manifest.json',dict(testOnly=True,installed=False,candidateManifestSha256=DIGEST,assets=assets,
        files={str(target/n):sha(target/n) for n in ('Vessel472.utoc','Vessel472.ucas','Vessel472_P.pak')},nativeReceiptSha256=sha(E/'native-r2/assets.json')))
    print('Private P8 container ready.')
if __name__=='__main__':run()
