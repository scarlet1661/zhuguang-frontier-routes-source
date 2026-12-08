"""Mount the four-slot candidate on the same 712 reference and record actual simulation time."""
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

if __name__ == '__main__' and sys.argv[1:] == ['build']:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'UI298'))
    import release

from feeder712_reference import game, observe_stop_request, archived, desk, split

reference = split / 'reference712'
batch = split.parent / 'splash/batch'
dest = batch / 'client712'
patch = game.lab.parent / '交付包/Antigravity-逐光美术/19-砾环间歇落料接入/feeder711-intermittent-client-r2.patch'


def build():
    from beacon_distance671 import build as compile_client
    from Build516 import benchmark
    from Workflow.resource_budget import reserve
    package = game.read(batch / 'cook/package-check.json')
    assert package['ok'] and package['inPak']==40
    baseline = game.read(desk / 'static.json')['sourceHashes']
    current = benchmark.release.playable.candidate.hashes(game.lab)
    staged = {k:archived/k for k in baseline if current[k]!=baseline[k]}
    assert all(game.digest(v)==baseline[k] for k,v in staged.items())
    ref_hashes = game.read(reference/'build.json')['sourceHashes']
    rotor_hashes = game.read(split/'client-r2/build.json')['sourceHashes']
    audit = Path('Private/WayfarerCavern613Audit.inl')
    src = dest/'sources'
    with tempfile.TemporaryDirectory() as temp:
        sandbox = Path(temp)
        for path in (reference/'sources').rglob('*'):
            if path.is_file():
                rel = path.relative_to(reference/'sources')
                assert game.digest(path)==ref_hashes['WayfarerRuntime/'+rel.as_posix()]
                (sandbox/rel).parent.mkdir(exist_ok=True,parents=True)
                shutil.copyfile(path,sandbox/rel)
        audit_source = split/'client-r2/sources'/audit
        assert game.digest(audit_source)==rotor_hashes['WayfarerRuntime/'+audit.as_posix()]
        shutil.copyfile(audit_source,sandbox/audit)
        digest = game.digest(patch)
        subprocess.run(['git','apply',str(patch)],cwd=sandbox,check=True)
        assert (sandbox/'Public/WayfarerFeederStream711.h').is_file() and game.digest(patch)==digest
        # Freeze while readback is pending. Advance precisely once between screenshot requests.
        text=(sandbox/audit).read_text('utf8')
        old='if(Frame==3 && Settle>0){constexpr float Step=1.f/30.f;R.Simulate(Step);RotorSeconds+=Step;}'
        marker='if(++RotorSample>=32)return End(true,TEXT("berth rotor recorded"));'
        assert text.count(old)==text.count(marker)==1
        # Cover the longest release gap (0.5 s) and its transit to the bin (0.82 s).
        finish=marker.replace('>=32','>=48')
        (sandbox/audit).write_bytes(text.replace(old,'').replace(marker,finish+'\n        constexpr float Step=1.f/30.f;R.Simulate(Step);RotorSeconds+=Step;').encode('utf8'))
        shutil.copytree(sandbox,src,dirs_exist_ok=True)
    sources={'WayfarerRuntime/'+p.relative_to(src).as_posix():p for p in src.rglob('*') if p.is_file()}
    assert len(sources)==6
    staged.update(sources)
    expected={**baseline,**{k:game.digest(v) for k,v in staged.items()}}
    game.guard.guard.require_no_authorization(game.guard.guard.processes(),dest/'authorization.json',0)
    with reserve('build'):
        compile_client(dest,712,isolated_sources=staged)
    receipt=game.read(dest/'build.json')
    assert receipt['sourceHashes']==expected and receipt['hostRestored']
    receipt.update(testOnly=True,ordinarySources=False,desktopEligible=False,runtimePatch=digest)
    game.write(dest/'build.json',receipt)


def capture(height):
    receipt=game.read(dest/'build.json')
    exe=dest/receipt['binary']
    assert receipt['testOnly'] and game.digest(exe)==receipt['sha256']
    game.capture('Cavern615',binary=exe,folder=dest/str(height),height=height,
                 bundle_dir=batch/'cook/bundle',base_version=712)


if __name__=='__main__':
    observe_stop_request()
    if sys.argv[1]=='build':
        build()
    else:
        capture(int(sys.argv[1]))
