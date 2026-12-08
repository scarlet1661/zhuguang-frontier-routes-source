"""Import/reopen one reviewed MAIN514 texture pair in the existing isolated host."""
import argparse
import importlib.util
import os
import sys
from pathlib import Path
sys.dont_write_bytecode = True
L = Path(__file__).resolve().parents[2]
T = Path(__file__).parent
ROOT = L/'Automation/Evidence/Surface514'
H = L/'Automation/Work/Release382Assets'
sys.path.insert(0, str(L/'Tools'))
from Session370.capture import read, write, sha
from Workflow.resource_budget import reserve

def main(kind, resume_textures=False):
    report = ROOT/('p20-textures.json' if kind=='exterior' else 'p21-textures.json')
    r = read(report)
    assert r['kind']==kind and r['structuralChecksPassed']
    cp=L/'Docs/ArtContracts/ART-SHIP-C03-surface-finish-main514.json'
    assert sha(cp)==r['contractSHA256']
    c=read(cp); scope=c['primary' if kind=='exterior' else 'backup']
    p=Path(r['package'])
    assert sha(p/'SHA256SUMS.txt')==r['packageSHA256SUMS']
    assert all(sha(p/n)==v for n,v in r['textureSHA256'].items())
    if kind=='deck':
        assert read(ROOT/'p21-scope-review.json')['passed'], 'Review actual source face/UV ownership first'
    E=ROOT/('native-'+kind+('-r1' if resume_textures else ''))
    assert not E.exists(), 'Inspect previous outcome; never overwrite/restart silently'
    spec=importlib.util.spec_from_file_location('native514guard',L/'Tools/World279/native.py')
    g=importlib.util.module_from_spec(spec);spec.loader.exec_module(g)
    g.idle(H)
    if resume_textures:
        assert kind=='exterior'
        failed=ROOT/'native-exterior'
        assert read(failed/'create-safety.json')['exitCode']!=0
        assert 'assert edit.set_material_instance_texture_parameter_value' in (failed/'create.log').read_text('utf-8-sig')
        folder=H/'Content/Wayfarer/Inspection514/Exterior'
        assert {x.relative_to(folder).as_posix() for x in folder.rglob('*.uasset')}=={'Textures/T_C03_Exterior514_BC.uasset','Textures/T_C03_Exterior514_ORM.uasset'}
    protected={str(cp):sha(cp),str(p/'SHA256SUMS.txt'):sha(p/'SHA256SUMS.txt')}
    refs=[c['baseline']['nativeAssets'][n] for n in scope['assetIds']]+[scope['installedParent']]
    for v in refs:
        rel=Path(v['path']).relative_to(L)
        for root in (L,H):
            file=root/rel
            assert sha(file)==v['sha256'],str(file)
            protected[str(file)]=sha(file)
    for v in read(ROOT/'scope-plan.json')['engineeringPreparation']['existingMaterialRollbackReferences']:
        rel=Path(v['path']).relative_to(L)
        for root in (L,H):
            file=root/rel
            assert sha(file)==v['sha256'],str(file)
            protected[str(file)]=sha(file)
    E.mkdir(parents=True)
    write(E/'protected.json',protected)
    env=dict(os.environ,WF514_LAB=str(L),WF514_OUT=str(E),WF514_CHECK=str(report),WAYFARER_COMMANDLET='1',PYTHONDONTWRITEBYTECODE='1')
    for phase in ('finish' if resume_textures else 'create','reload'):
        env['WF514_PHASE']=phase
        args=[str(g.base.ENGINE/'Binaries/Win64/UnrealEditor-Cmd.exe'),str(H/'HostProject.uproject'),'-run=pythonscript','-script='+str(T/'native_assets.py'),*g.FLAGS]
        with reserve('texture',timeout=60): code=g.hidden(args,H,env,phase,E)
        assert code==0 and read(E/(phase+'.json'))['passed'], phase
    assert all(sha(Path(n))==v for n,v in protected.items())
    folder=H/'Content/Wayfarer/Inspection514'/('Exterior' if kind=='exterior' else 'Deck')
    assets={f.relative_to(H).as_posix():sha(f) for f in folder.rglob('*.uasset')}
    assert len(assets)==(9 if kind=='exterior' else 4)
    write(E/'assets.json',dict(passed=True,kind=kind,assets=assets,protectedUnchanged=True,unrealVerified=True,gpuVerified=False,installed=False))
    print(kind+' imported and reopened; production/source materials unchanged.')

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('kind',choices=['exterior','deck'])
    parser.add_argument('--resume-textures',action='store_true')
    args=parser.parse_args();main(args.kind,args.resume_textures)
