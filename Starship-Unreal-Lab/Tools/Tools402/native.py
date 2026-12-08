"""GP012 native import in an asset-only host; never changes production Content."""
import argparse,importlib.util,json,os,sys
from pathlib import Path
sys.dont_write_bytecode=True
LAB=Path(__file__).resolve().parents[2];HERE=Path(__file__).parent
OUT=LAB/'Automation/Evidence/Tools402';HOST=LAB/'Automation/Work/Tools402Assets'
PKG=LAB.parent/'Starship-Interior/artifacts/gameplay-art/ART-GP-012-service-tools-v1/staging-p0'
MOUNT=PKG.parent/'prep-mount-main400'
s=importlib.util.spec_from_file_location('tools402_guard',LAB/'Tools/Review380/native.py');g=importlib.util.module_from_spec(s);s.loader.exec_module(g)
def identity():
    prior=json.loads((LAB/'Automation/Evidence/Repair400/author-cpu.json').read_bytes())
    mapping=json.loads((MOUNT/'mapping/gp012-unreal-mapping.json').read_bytes())
    assert g.sha(PKG/'SHA256SUMS.txt')=='3792ce2f5cb632fa2d7e2a702c37209929b114ae2d39f44a1660d0e32a9e4232'
    assert g.sha(MOUNT/'SHA256SUMS.txt')=='0860c5f842bc820b15195d4711b3ff2020541fce61e1765e52d18d7aafdb84da'
    # Only dependencies actually used; unchanged prior CPU geometry acceptance is reused.
    refs={x['path']:x['sha256'] for x in prior['tools']+prior['textures']}
    assert all(g.sha(Path(p))==h for p,h in refs.items())
    for m in mapping['meshes']:
        for lod in m['lods']:assert g.sha(PKG/lod['path'])==lod['sha256']
    g.write(OUT/'inputs.json',dict(packageSha=g.sha(PKG/'SHA256SUMS.txt'),mountSha=g.sha(MOUNT/'SHA256SUMS.txt'),references=refs,mappingSha=g.sha(MOUNT/'mapping/gp012-unreal-mapping.json')))
    return mapping
def main(action):
    identity();g.g.idle(HOST);HOST.mkdir(parents=True,exist_ok=True);(HOST/'Config').mkdir(exist_ok=True)
    for name in ['HostProject.uproject','Config/DefaultEngine.ini','Config/DefaultGame.ini']:(HOST/name).write_bytes((g.HOST/name).read_bytes())
    env=dict(os.environ,WF402_LAB=str(LAB),WF402_OUT=str(OUT/'native'),PYTHONDONTWRITEBYTECODE='1',WAYFARER_COMMANDLET='1')
    (OUT/'native').mkdir(exist_ok=True)
    base=['C:/Program Files/Epic Games/UE_5.8/Engine/Binaries/Win64/UnrealEditor-Cmd.exe',str(HOST/'HostProject.uproject')]
    if action=='import':
        for phase in ['create','reload']:
            assert not (OUT/'native'/(phase+'.json')).exists(),'Evidence retained; inspect failure before retry'
            env['WF402_PHASE']=phase
            with g.resource_budget.reserve('texture',timeout=120):code=g.g.hidden(base+['-run=pythonscript','-script='+str(HERE/'assets.py')]+g.g.FLAGS,HOST,env,phase,OUT/'native')
            assert code==0 and json.loads((OUT/'native'/(phase+'.json')).read_bytes())['passed']
        g.write(OUT/'native-assets.json',{p.relative_to(HOST).as_posix():g.sha(p) for p in (HOST/'Content/Tools402').glob('*.uasset')})
    else:
        assert json.loads((OUT/'native/reload.json').read_bytes())['passed']
        with g.resource_budget.reserve('cook',timeout=120):code=g.g.hidden(base+['-run=Cook','-TargetPlatform=Windows','-CookDir='+str(HOST/'Content/Tools402'),'-NoZenStore','-unversioned','-nop4']+g.g.FLAGS,HOST,env,'cook',OUT/'native')
        assert code==0
        g.write(OUT/'cooked-assets.json',{str(p):g.sha(p) for p in (HOST/'Saved/Cooked/Windows/HostProject/Content/Tools402').glob('*') if p.is_file()})
    identity();print(action+' complete',flush=True)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('action',choices=['import','cook']);main(p.parse_args().action)
