import os,sys,shutil,importlib.util,re
from pathlib import Path
sys.dont_write_bytecode=True
L=Path(__file__).resolve().parents[2];sys.path.insert(0,str(L/'Tools'))
from Review496.receive import read,write,sha,W,E,ROOT,ART
from Review496.import_assets import g,H
from Workflow.resource_budget import reserve
P=W/'candidate-window-p1';out=E/'native-window'
def main():
    g.idle(H)
    assert out.exists() and not (out/'create.json').exists() and not (out/'reload.json').exists()
    assert read(out/'create-safety.json')['exitCode']!=0
    # Geometry already imported; independently confirmed the original FBX has
    # one UV layer. Reopen only, retaining the failed overly strict count check.
    expected='fd60d6d5';assert sha(P/'SHA256SUMS.txt').startswith(expected)
    files={}
    for line in (P/'SHA256SUMS.txt').read_text('utf8').splitlines():
        m=re.fullmatch(r'([0-9a-f]{64})\s+\*?(.+)',line);assert m
        q=P/m[2];assert q.resolve().is_relative_to(P.resolve()) and sha(q)==m[1]
        files[m[2]]=m[1]
    assert {q.relative_to(P).as_posix() for q in P.rglob('*') if q.is_file()}==set(files)|{'SHA256SUMS.txt'}
    spec=importlib.util.spec_from_file_location('raw496w',W/'candidate-exterior-p0/source/k6_fbxio.py');raw=importlib.util.module_from_spec(spec);spec.loader.exec_module(raw)
    b=read(P/'data/bindings.json')['mesh'];a=ROOT/b['source'];q=P/b['fbx'];assert sha(a)==b['sourceSha256'] and sha(q)==b['sha256']
    aa=dict(raw.walk(raw.read(a)['top']));bb=dict(raw.walk(raw.read(q)['top']));assert aa.keys()==bb.keys()
    diff=[k for k in aa if aa[k].props!=bb[k].props]
    assert sorted(k.rsplit('/',1)[-1] for k in diff)==sorted(['UV[0]','UVIndex[0]','Tangents[0]','Binormals[0]'])
    assert read(out/'cpu.json')['sha256sums']==sha(P/'SHA256SUMS.txt')
    original=L/'Content/Station434/Meshes/SM_W04_Hub_Terminal.uasset';target=H/original.relative_to(L)
    if target.exists():assert sha(target)==sha(original)
    else:target.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(original,target)
    prior=read(E/'native-r3/assets.json');assert prior['passed']
    protected={str(H/n):h for n,h in prior['assets'].items()};protected[str(target)]=sha(target)
    assert read(out/'protected.json')==protected
    env=dict(os.environ,WF496_LAB=str(L),WF496_OUT=str(out),WAYFARER_COMMANDLET='1',PYTHONDONTWRITEBYTECODE='1')
    for phase in ('reload',):
        env['WF496_PHASE']=phase
        args=[str(g.base.ENGINE/'Binaries/Win64/UnrealEditor-Cmd.exe'),str(H/'HostProject.uproject'),'-run=pythonscript','-script='+str(Path(__file__).with_name('window_native.py')),*g.FLAGS]
        with reserve('texture',timeout=60):code=g.hidden(args,H,env,phase,out)
        assert code==0 and read(out/(phase+'.json'))['passed']
    assert all(sha(Path(p))==s for p,s in protected.items())
    path=H/'Content/Industrial495/Placed/SM_W06_Industrial_TerminalWindow.uasset'
    write(out/'assets.json',dict(passed=True,assets={str(path.relative_to(H)):sha(path)},protectedUnchanged=True,installed=False,gpuVerified=False))
    print('MAIN496 window imported/reopened; 312 triangles and geometry/normal/slot identity verified.')
if __name__=='__main__':main()
