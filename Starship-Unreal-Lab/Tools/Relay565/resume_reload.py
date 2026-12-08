"""Only reopen the completed import after its prior tool handle was lost."""
from import_main import *
def main():
    out=E/'native-combined-r1';assert read(out/'create.json')['passed'] and not (out/'assets.json').exists()
    spec=importlib.util.spec_from_file_location('guard565',L/'Tools/World279/native.py');g=importlib.util.module_from_spec(spec);spec.loader.exec_module(g)
    g.idle(H);deps=read(out/'dependencies.json');partial=read(out/'partial-before.json')
    assets={p.relative_to(H).as_posix():sha(p) for p in (H/'Content/World428/Finish565').rglob('*.uasset')};assert len(assets)==12
    repair='Content/World428/Finish565/Meshes/SM_W04_Relay_RecoveryCradle.uasset'
    assert all(assets[n]==h for n,h in partial.items() if n!=repair)
    write(out/'completed-import-before-reopen.json',assets)
    r=read(E/'combined-review.json');originals={x['baseline']:sha(L/('Content/'+x['baseline'].removeprefix('/Game/')+'.uasset')) for x in r['parts']}
    # Lost wrapper ended before cleanup; dependencies remain identical copies.
    original_deps=read(E/'native-main/dependencies.json')
    assert deps==original_deps
    for n,h in deps.items():assert sha(L/n)==sha(H/n)==h
    if (out/'reload.log').exists():
        assert not (out/'reload-interrupted.log').exists();(out/'reload.log').rename(out/'reload-interrupted.log')
    try:
        env=dict(os.environ,WF561_LAB=str(L),WF561_PHASE='reload',WF561_RUN=out.name,WAYFARER_COMMANDLET='1',PYTHONDONTWRITEBYTECODE='1')
        args=[str(g.base.ENGINE/'Binaries/Win64/UnrealEditor-Cmd.exe'),str(H/'HostProject.uproject'),'-run=pythonscript','-script='+str(Path(__file__).with_name('native_main.py')),*g.FLAGS]
        with reserve('texture',timeout=60):code=g.hidden(args,H,env,'reload',out)
        assert code==0 and read(out/'reload.json')['passed']
        assert all(sha(H/n)==h for n,h in assets.items())
        write(out/'assets.json',dict(passed=True,assets=assets,packageSHA256=r['packageSHA256'],importedAndReopened=True,unrealVerified=True,gpuVerified=False,installed=False))
    finally:
        assert all(sha(L/n)==h for n,h in deps.items())
        assert all(sha(L/('Content/'+a.removeprefix('/Game/')+'.uasset'))==h for a,h in originals.items())
        # Dependency copies are retained: preceding wrapper's cleanup list was
        # not persisted, so do not delete possibly preexisting host assets.
        write(out/'protection.json',dict(productionUnchanged=True,dependencyCopiesRetained=True,personalSaveAccessed=False))
    print('Completed import reopened unchanged; 12 private assets.')
if __name__=='__main__':main()
