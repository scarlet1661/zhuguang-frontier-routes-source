"""Fixed source hashes, CPU-only import and cook; no production assets or saves."""
import argparse,hashlib,importlib.util,json,os,sys
from pathlib import Path
sys.dont_write_bytecode=True
LAB=Path(__file__).resolve().parents[2];HERE=Path(__file__).parent
OUT=LAB/'Automation/Evidence/Review380';HOST=LAB/'Automation/Work/Cargo380Assets'
PKG=LAB.parent/'Starship-Interior/artifacts/gameplay-art/ART-GP-002-cargo-labels/staging'
s=importlib.util.spec_from_file_location('guard380native',LAB/'Tools/World279/native.py');g=importlib.util.module_from_spec(s);s.loader.exec_module(g)
sys.path.insert(0,str(LAB/'Tools/Workflow'));import resource_budget
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def write(p,obj):p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(obj,ensure_ascii=False,indent=2),'utf8')
def run(action):
    assert sha(PKG/'SHA256SUMS.txt')=='ee1a00463b2719e49bdbc610f9caab55fbb67e503d5475500e2b536dcf02bde7'
    entries=dict((n,h) for h,n in (x.split('  ',1) for x in (PKG/'SHA256SUMS.txt').read_text('utf-8-sig').splitlines()))
    assert all(sha(PKG/n)==h for n,h in entries.items());write(OUT/'frozen.json',entries)
    HOST.mkdir(parents=True,exist_ok=True);g.idle(HOST)
    cfg=HOST/'Config';cfg.mkdir(exist_ok=True)
    write(HOST/'HostProject.uproject',{'FileVersion':3,'EngineAssociation':'5.8','Plugins':[{'Name':n,'Enabled':v} for n,v in [('PythonScriptPlugin',True),('EditorScriptingUtilities',True),('ProceduralMeshComponent',True),('UdpMessaging',False),('TcpMessaging',False),('TraceUtilities',False)]]})
    # Same renderer section as current game; no maps or gameplay module in this asset-only host.
    import configparser
    text=(LAB/'Config/DefaultEngine.ini').read_text('utf-8-sig')
    renderer=text.split('[/Script/Engine.RendererSettings]',1)[1].split('\n[',1)[0]
    (cfg/'DefaultEngine.ini').write_text('[/Script/Engine.RendererSettings]'+renderer+'\n[/Script/WindowsTargetPlatform.WindowsTargetSettings]\nDefaultGraphicsRHI=DefaultGraphicsRHI_DX12\n!D3D12TargetedShaderFormats=ClearArray\n+D3D12TargetedShaderFormats=PCD3D_SM6\n[DevOptions.Shaders]\nNumUnusedShaderCompilingThreads='+str(max(1,(os.cpu_count() or 4)-2))+'\nNumUnusedShaderCompilingThreadsDuringGame='+str(max(1,(os.cpu_count() or 4)-2))+'\nShaderCompilerCoreCountThreshold=9999\nWorkerProcessPriority=-1\n','utf8')
    (cfg/'DefaultGame.ini').write_text('[/Script/UnrealEd.ProjectPackagingSettings]\nbUseZenStore=False\nbShareMaterialShaderCode=False\nbUseIoStore=False\nbUsePakFile=False\nIncludeCrashReporter=False\n','utf8')
    engine=Path('C:/Program Files/Epic Games/UE_5.8/Engine/Binaries/Win64/UnrealEditor-Cmd.exe')
    base=[str(engine),str(HOST/'HostProject.uproject')]
    env=os.environ.copy();env.update(WF380_SOURCE=str(PKG),WF380_OUT=str(OUT/'native'),PYTHONDONTWRITEBYTECODE='1',WAYFARER_COMMANDLET='1')
    (OUT/'native').mkdir(parents=True,exist_ok=True)
    if action=='import':
        for phase in ['create','reload']:
            assert not (OUT/'native'/(phase+'.json')).exists(),'Existing evidence retained; inspect before retry'
            env['WF380_PHASE']=phase
            with resource_budget.reserve('texture',timeout=120):code=g.hidden(base+['-run=pythonscript','-script='+str(HERE/'assets.py')]+g.FLAGS,HOST,env,phase,OUT/'native')
            assert code==0 and json.loads((OUT/'native'/(phase+'.json')).read_bytes())['passed']
        write(OUT/'native-assets.json',{p.relative_to(HOST).as_posix():sha(p) for p in (HOST/'Content/Cargo380').glob('*.uasset')})
    else:
        assert json.loads((OUT/'native/reload.json').read_bytes())['passed']
        with resource_budget.reserve('cook',timeout=120):code=g.hidden(base+['-run=Cook','-TargetPlatform=Windows','-CookDir='+str(HOST/'Content/Cargo380'),'-NoZenStore','-unversioned','-nop4']+g.FLAGS,HOST,env,'cook',OUT/'native')
        assert code==0
        logs=(OUT/'native/cook.log').read_text('utf8',errors='replace')
        assert not any(x in logs for x in ['LogShaderCompilers: Error','Failed to compile Material','Error:'])
        cooked=HOST/'Saved/Cooked/Windows/HostProject/Content/Cargo380'
        tex=cooked/'T_CargoLabel_Atlas_BC.uasset';assert b'PF_DXT1' in tex.read_bytes()
        write(OUT/'cooked-assets.json',{str(p):sha(p) for p in cooked.glob('*') if p.is_file()})
    assert all(sha(PKG/n)==h for n,h in entries.items())
    print(action+' passed',flush=True)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('action',choices=['import','cook']);run(p.parse_args().action)
