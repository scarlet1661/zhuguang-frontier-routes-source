"""Build a test-only MAIN712 client with the private C00 pair, then use an independent save."""
import sys
from pathlib import Path

if __name__=='__main__' and sys.argv[1:]==['build']:
    sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'UI298'))
    import release
from candidate_review import game, observe_stop_request
from notch_contact_trial import out, display, query


def build():
    from beacon_distance671 import build as compile_client
    from Build516 import benchmark
    from Workflow.resource_budget import reserve
    desk=game.lab/'Automation/Evidence/BenchLight712/normal'
    baseline=game.read(desk/'static.json')['sourceHashes']
    current=benchmark.release.playable.candidate.hashes(game.lab)
    archive=game.lab/'Automation/Evidence/Berth711/bench-light/release-baseline'
    overrides={k:archive/k for k in baseline if baseline[k]!=current[k]}
    assert all(game.digest(p)==baseline[k] for k,p in overrides.items())
    world='WayfarerRuntime/Private/WayfarerBeltEnvironment.cpp'
    audit='WayfarerRuntime/Private/WayfarerConsole603Audit.inl'
    text=overrides.get(world,game.lab/'Plugins/WayfarerRuntime/Source'/world).read_bytes()
    before=b'const FString Display=S(Row,"visualAsset");'
    after=b'const auto Render=P.Visual?'
    assert text.count(before)==text.count(after)==1
    text=text.replace(before,f'const FString Display=P.Id==TEXT("C00")?TEXT("{display}"):S(Row,"visualAsset");'.encode())
    text=text.replace(after,f'if(P.Id==TEXT("C00"))P.Contact=LoadObject<UStaticMesh>(nullptr,TEXT("{query}"));\n        '.encode()+after)
    spec=game.read(out/'cases.json')
    def vec(seq):return 'FVector('+','.join(f'{v:.8f}' for v in seq)+')'
    calls=[f'Fly(TEXT("{key}"),{vec(r["a"])},{vec(r["b"])},{r["new"] if r["new"] is not None else -1});' for key,r in spec.items()]
    observer=(game.lab/'Tools/Surface577/contact_fit_manual.inl').read_bytes()
    assert observer.count(b'/* CASES */')==1
    for k,blob in [(world,text),(audit,observer.replace(b'/* CASES */','\n    '.join(calls).encode()))]:
        p=out/'sources'/k
        p.parent.mkdir(parents=True,exist_ok=True)
        p.write_bytes(blob)
        overrides[k]=p
    expected={**baseline,**{k:game.digest(p) for k,p in overrides.items()}}
    game.guard.guard.require_no_authorization(game.guard.guard.processes(),out/'authorization.json',0)
    with reserve('build'):
        compile_client(out,712,isolated_sources=overrides)
    receipt=game.read(out/'build.json')
    assert receipt['hostRestored'] and receipt['sourceHashes']==expected
    receipt.update(testOnly=True,ordinarySources=False,desktopEligible=False)
    game.write(out/'build.json',receipt)


if __name__=='__main__':
    observe_stop_request()
    if sys.argv[1]=='build':
        build()
    elif sys.argv[1]=='fly':
        info=game.read(out/'build.json')
        binary=out/info['binary']
        assert info['testOnly'] and info['hostRestored'] and info['sha256']==game.digest(binary)
        assert all('assembly.json' not in line for line in (out/'bundle/pak.txt').read_text().splitlines())
        game.capture('Console603',binary=binary,folder=out/'flight',bundle_dir=out/'bundle',base_version=712)
