"""Run the bounded asset-only correction in the established hidden native host."""
import importlib.util,json,os,sys
from pathlib import Path
sys.dont_write_bytecode=True
L=Path(__file__).resolve().parents[2];E=L/'Automation/Evidence/Foundation574';H=L/'Automation/Work/Release382Assets'
sys.path.insert(0,str(L/'Tools'))
from Workflow.resource_budget import reserve
from Foundation574.admit import read,write,sha
spec=importlib.util.spec_from_file_location('g',L/'Tools/World279/native.py');g=importlib.util.module_from_spec(spec);spec.loader.exec_module(g)
g.idle(H);out=E/'native-shadow';assert not out.exists();out.mkdir()
original=read(E/'native-query/assets.json');rel,old=next(iter(original['assets'].items()));asset=H/rel
assert sha(asset)==old
backup=out/'before.uasset';backup.write_bytes(asset.read_bytes())
deps=read(E/'native-query/dependencies.json');made=[]
try:
    for n,h in deps.items():
        assert sha(L/n)==h
        p=H/n
        if p.exists():assert sha(p)==h
        else:p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes((L/n).read_bytes());made.append(n)
    for phase in ('create','reload'):
        env=dict(os.environ,WF561_LAB=str(L),WF561_PHASE=phase,WAYFARER_COMMANDLET='1',PYTHONDONTWRITEBYTECODE='1')
        args=[str(g.base.ENGINE/'Binaries/Win64/UnrealEditor-Cmd.exe'),str(H/'HostProject.uproject'),'-run=pythonscript','-script='+str(Path(__file__).with_name('shadow_native.py')),*g.FLAGS]
        with reserve('texture',timeout=60):code=g.hidden(args,H,env,phase,out)
        assert code==0 and read(out/(phase+'.json'))['passed'],phase
    write(out/'assets.json',dict(original,assets={rel:sha(asset)},correction='Only DistanceFieldSelfShadowBias 500 cm on mother rock',rollback=str(backup)))
finally:
    for n in made:
        p=H/n;assert p.resolve().is_relative_to(H.resolve()) and sha(p)==deps[n];p.unlink()
    assert all(sha(L/n)==h for n,h in deps.items())
    write(out/'protection.json',dict(productionUnchanged=True,personalSaveAccessed=False,temporaryCopiesRemoved=len(made)))
print('Private mesh self-shadow bias saved/reopened; geometry, normals, UVs, slots and query unchanged.')
