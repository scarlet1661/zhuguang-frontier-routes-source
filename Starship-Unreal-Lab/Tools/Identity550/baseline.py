import importlib.util,os
from pathlib import Path
from native import L,H,E,sha,read,write,reserve
def main():
    spec=importlib.util.spec_from_file_location('guard550',L/'Tools/World279/native.py');g=importlib.util.module_from_spec(spec);spec.loader.exec_module(g);g.idle(H)
    name='Content/Exterior417/Textures/T_K01StarboardHullFore_BC.uasset'
    dest='Content/Wayfarer/Identity550/Textures/T_K01StarboardHullFore_Before.uasset'
    original=read(E/'native/sources.json')['sha256']
    assert sha(L/name)==original and not (H/name).exists() and not (H/dest).exists() and not (E/'native/baseline.json').exists()
    (H/name).parent.mkdir(parents=True,exist_ok=True);(H/name).write_bytes((L/name).read_bytes())
    env=dict(os.environ,WF550_LAB=str(L),WAYFARER_COMMANDLET='1',PYTHONDONTWRITEBYTECODE='1')
    args=[str(g.base.ENGINE/'Binaries/Win64/UnrealEditor-Cmd.exe'),str(H/'HostProject.uproject'),'-run=pythonscript','-script='+str(Path(__file__).with_name('baseline_texture.py')),*g.FLAGS]
    with reserve('texture',timeout=60):code=g.hidden(args,H,env,'baseline-copy',E/'native')
    assert code==0 and read(E/'native/baseline.json')['passed']
    data=(H/dest).read_bytes();p=E/'candidate'/dest;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(data)
    write(E/'native/baseline-assets.json',dict(passed=True,assets={dest:sha(p)},comparisonOnly=True))
    for rel,digest in ((name,original),(dest,sha(p))):
        q=H/rel;assert q.resolve().is_relative_to(H.resolve()) and sha(q)==digest;q.unlink()
    assert sha(L/name)==original
    print('Native comparison baseline saved; production remains unchanged.')
if __name__=='__main__':main()
