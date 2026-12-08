"""Cook only the planet surface material into a private container."""
import os,sys
from pathlib import Path
sys.dont_write_bytecode=True
LAB=Path(__file__).resolve().parents[2];OUT=LAB/'Automation/Evidence/Planet428'
sys.path.insert(0,str(LAB/'Tools/World279'));import native as g
sys.path.insert(0,str(LAB/'Tools'))
from Session370.capture import read,write,sha
from Workflow.resource_budget import reserve

def run():
    host=g.HOST;g.idle(host);r=read(OUT/'surface-material/receipt.json');target=OUT/'surface-bundle'
    assert r['passed'] and not (target/'manifest.json').exists()
    assert all(sha(host/p)==h for p,h in r['assets'].items())
    targets=['/Game/'+Path(p).relative_to('Content').with_suffix('').as_posix() for p in r['assets']]
    target.mkdir(parents=True,exist_ok=True);engine=g.base.ENGINE/'Binaries/Win64'
    args=[str(engine/'UnrealEditor-Cmd.exe'),str(host/'HostProject.uproject'),'-run=Cook','-TargetPlatform=Windows',
          '-CookSinglePackageNoRefs','-Map='+'+'.join(targets),'-NoZenStore','-unversioned','-nop4',*g.FLAGS]
    with reserve('cook',timeout=60):assert g.hidden(args,host,dict(os.environ,WAYFARER_COMMANDLET='1'),'cook',target)==0
    cooked=host/'Saved/Cooked/Windows';content=cooked/'HostProject/Content'
    assets={str(p):sha(p) for p in (content/'Planet428/Materials').glob('*') if p.is_file()}
    assert {Path(p).relative_to(content).as_posix() for p in assets if p.endswith('.uasset')}=={Path(p).relative_to('Content').as_posix() for p in r['assets']}
    io=[];pak=[]
    for p in assets:
        rel=Path(p).relative_to(content).as_posix()
        io.append(f'"{p}" "../../../HostProject/Content/{rel}"')
        pak.append(f'"{p}" "../../../WayfarerCandidate/Content/{rel}"')
    for name,rows in (('iostore-response.txt',io),('pak-response.txt',pak)):(target/name).write_text('\n'.join(rows)+'\n','utf8')
    commands=target/'commands.txt';commands.write_text(f'-Output="{target / "Planet428.utoc"}" -ContainerName=Planet428 -ResponseFile="{target / "iostore-response.txt"}"\n','utf8')
    tool=str(engine/'UnrealPak.exe');meta=cooked/'HostProject/Metadata';flags=['-unattended','-NoCrashDialog','-notraceserver','-notracethreading','-traceautostart=0']
    with reserve('cook',timeout=60):
        assert g.hidden([tool,str(host/'HostProject.uproject'),'-CreateGlobalContainer='+str(target/'global.utoc'),'-CookedDirectory='+str(cooked),'-Commands='+str(commands),'-ScriptObjects='+str(meta/'scriptobjects.bin'),'-PackageStoreManifest='+str(meta/'packagestore.manifest'),*flags],host,os.environ.copy(),'iostore',target)==0
        assert g.hidden([tool,str(target/'Planet428.pak'),'-Create='+str(target/'pak-response.txt'),*flags],host,os.environ.copy(),'pak',target)==0
    write(target/'manifest.json',dict(testOnly=True,installed=False,assets=assets,files={str(target/n):sha(target/n) for n in ('Planet428.utoc','Planet428.ucas','Planet428.pak')},nativeReceiptSha256=sha(OUT/'surface-material/receipt.json')))
    print('Planet surface private container complete; no GPU or production files changed.')

if __name__=='__main__':run()
