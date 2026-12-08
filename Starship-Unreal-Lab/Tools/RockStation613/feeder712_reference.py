"""Capture the original continuous stream on the published north-wall lighting and berth floor."""
import sys
from pathlib import Path

if __name__ == '__main__' and sys.argv[1:] == ['build']:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'UI298'))
    import release

from candidate_review import game, observe_stop_request

evidence = game.lab / 'Automation/Evidence'
split = evidence / 'Feeder711/uv/split'
dest = split / 'reference712'
desk = evidence / 'BenchLight712/normal'
source = game.lab / 'Plugins/WayfarerRuntime/Source'
archived = evidence / 'Berth711/bench-light/release-baseline'


def build():
    from beacon_distance671 import build as compile_client
    from Build516 import benchmark
    from Workflow.resource_budget import reserve
    baseline = game.read(desk / 'static.json')['sourceHashes']
    current = benchmark.release.playable.candidate.hashes(game.lab)
    rotor = game.read(split / 'client-r2/build.json')['sourceHashes']
    overrides = {key: archived / key for key, digest in baseline.items() if current[key] != digest}
    assert all(game.digest(path) == baseline[key] for key, path in overrides.items())
    expected = baseline.copy()
    for name in ('Private/WayfarerOuterArt.cpp', 'Private/WayfarerWorld.cpp',
                 'Private/WayfarerGameRuntime.cpp', 'Public/WayfarerWorld.h'):
        key = 'WayfarerRuntime/' + name
        tested = split / 'client-r2/sources' / name
        assert game.digest(tested) == rotor[key]
        text = tested.read_bytes()
        base = overrides.get(key, source / key).read_bytes()
        if name.endswith('OuterArt.cpp'):
            anchor = b'        ServiceLamp({3000,7300,3345}'
            call = next(line for line in base.splitlines(keepends=True) if b'ServiceLamp({-9550,11100,1785}' in line)
            assert text.count(anchor) == 1 and call not in text
            text = text.replace(anchor, call + anchor)
        elif name.endswith('World.cpp'):
            # Take only the proven rotor function. Gate movement stays at the released version.
            start = text.index(b'void AWayfarerWorld::AdvanceMineFeeder(')
            anchor = b'void AWayfarerWorld::Advance(float Delta'
            end = text.index(anchor, start)
            assert base.count(anchor) == 1 and b'AdvanceMineFeeder' not in base
            text = base.replace(anchor, text[start:end] + anchor)
        path = dest / 'sources' / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(text)
        overrides[key] = path
        expected[key] = game.digest(path)
    assert {k for k in expected if expected[k] != baseline[k]} == {
        k for k in expected if k.startswith('WayfarerRuntime/') and (dest / 'sources' / k.split('/', 1)[1]).is_file()}
    benchmark.g.guard.require_no_authorization(benchmark.g.guard.processes(), dest/'authorization.json', 0)
    with reserve('build'):
        compile_client(dest, 712, isolated_sources=overrides)
    receipt = game.read(dest / 'build.json')
    assert receipt['hostRestored'] and receipt['sourceHashes'] == expected
    receipt.update(testOnly=True, ordinarySources=False, desktopEligible=False)
    game.write(dest / 'build.json', receipt)


def capture(height=720):
    info = game.read(dest / 'build.json')
    exe = dest / info['binary']
    assert info['testOnly'] and info['hostRestored'] and game.digest(exe) == info['sha256']
    game.capture('Cavern615', binary=exe, folder=dest / str(height),
                 bundle_dir=split / 'client/bundle', height=height, base_version=712)


if __name__ == '__main__':
    observe_stop_request()
    if sys.argv[1]=='build':
        build()
    else:
        capture(720 if sys.argv[1]=='capture' else int(sys.argv[1]))
