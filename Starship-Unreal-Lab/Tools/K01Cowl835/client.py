"""Photograph the joined aft assembly with MAIN834's ordinary Shipping client and recorded views."""
import argparse
import os
from pathlib import Path
import shutil
import sys

LAB = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(LAB / 'Tools'))
from K01Cowl834.client import (
    DETAIL, EVIDENCE, NORMAL, SEED, WIDE, background_scope, exterior, game,
    packet, prepare_playable, use_host_shell,
)

PREV = EVIDENCE / 'K01Cowl834'
OUT = EVIDENCE / 'K01Cowl835'
PREVIOUS_ASSETS = PREV / 'assets/1b938bf40934'
PARTS = {'part_02478', 'part_02479', 'part_02484'}


def baseline(height):
    receipt = game.read(PREV / 'playable.json')
    binary = Path(receipt['executable'])
    folder = PREV / 'shipping/after' / str(height)
    captures = game.read(folder / 'captures.json')
    pins = game.read(folder / 'inputs.json')
    assert game.digest(binary) == captures['clientSha256'] == receipt['binarySha256']
    assert game.digest(SEED) == pins['seedSHA256']
    assert pins['mountedSHA256'] == receipt['bundleSha256'] == game.digest(PREVIOUS_ASSETS / 'mounted/files.json')
    for filename, digest in captures['images'].items():
        assert game.digest(folder / filename) == digest
    return receipt, binary, folder, captures


def overlay(assets):
    # These two 834 containers contain only the three meshes being replaced.
    # Mount just the unaffected packages plus the three new meshes so each
    # revised package has a single owner in the isolated build.
    earlier = EVIDENCE / 'K01Cowl833/assets/3b53afa9fb52/mounted'
    actual = game.read(PREVIOUS_ASSETS / 'mounted/files.json')
    priorMeshes = game.read(PREVIOUS_ASSETS / 'bundle/files.json')
    shared = game.read(earlier / 'files.json')
    assert set(actual) == set(priorMeshes) | set(shared)
    assert all(actual[n] == value for group in (shared, priorMeshes) for n, value in group.items())
    native = game.read(assets / 'reopen.json')
    assert native.keys() == PARTS and native == game.read(assets / 'import.json')
    destinations = {row['asset'] for row in native.values()}
    def packages(io):
        paths = [s.split(' "../../../HostProject/Content/')[1].rstrip('"') for s in io.read_text('utf8').splitlines()]
        return {'/Game/' + p.rsplit('.', 1)[0] for p in paths}
    first = PREV / 'assets/88287efc82a7'
    assert packages(first / 'bundle/io.txt') | packages(PREVIOUS_ASSETS / 'bundle/io.txt') == destinations
    assert packages(assets / 'bundle/io.txt') == destinations
    return packet(earlier, assets / 'bundle', assets / 'mounted'), native


def photograph(assets, mounted, native, height, case_dir):
    _, binary, old, reference = baseline(height)
    destination = case_dir / 'shipping/after' / str(height)
    frames = WIDE + ([DETAIL] if height == 1080 else [])
    pins = dict(assetRecipe=assets.name, mountedSHA256=game.digest(mounted/'files.json'),
                baseline=str(old), baselineImages=reference['images'], seedSHA256=game.digest(SEED))
    def verify(metrics):
        assert metrics['passed'] and metrics['normalEntry'] and metrics['normalSessionUnchanged']
        assert [s['file'] for s in metrics['samples']] == frames
        for revised, previous in zip(metrics['samples'], reference['samples'], strict=True):
            assert all(revised[k] == previous[k] for k in (
                'file', 'camera', 'rotation', 'fov', 'external', 'exposure', 'vpWidth', 'vpHeight'))
            pieces, old_pieces = revised['meshParts'], previous['meshParts']
            assert pieces.keys() == old_pieces.keys() and PARTS <= pieces.keys()
            for name, item in pieces.items():
                if name not in PARTS:
                    assert item == old_pieces[name], name
                    continue
                expected = native[name]
                assert item['visible'] and not item['collision']
                assert item['mesh'].rsplit('.',1)[0] == expected['asset']
                assert item['triangles'] == expected['triangles'], (name, item['triangles'], expected['triangles'])
                assert {s:v.rsplit('.',1)[0] for s,v in item['materials'].items()} == expected['bindings']
                assert all(item[k] == old_pieces[name][k] for k in ('location', 'rotation', 'scale'))

    if not (destination / 'captures.json').exists():
        exterior.observe_stop_request()
        game.capture('Distribution725', binary=binary, folder=destination, bundle_dir=mounted,
                     seed=SEED, base_version=821, height=height, fixed_step=True,
                     expected_images=frames, distribution_check=verify)
        game.write(destination / 'inputs.json', pins)
    assert game.read(destination / 'inputs.json') == pins
    phase = game.read(destination / 'phase-110.json')
    verify(phase['presentationMetrics'])
    assert phase['actualPackagedClient'] and not any(phase[k] for k in ('nativeWindow','osInput','personalSaveAccessed'))
    safety = game.read(destination / 'client-safety.json')
    assert safety['exitCode'] == safety['windows'] == safety['endpoints'] == 0
    receipt = game.read(destination / 'captures.json')
    assert receipt['clientSha256'] == reference['clientSha256']
    assert set(receipt['images']) == set(frames)
    assert all(game.digest(destination/n) == h for n,h in receipt['images'].items())
    print(destination, flush=True)


def playable(assets, mounted):
    previous, binary, _, _ = baseline(720)
    prepare_playable(binary, output=OUT, build_name='K01-Cowl-835-'+assets.name,
                     release_manifest=NORMAL/'static.json', overlay=mounted)
    path = OUT / 'playable.json'
    current = game.read(path)
    previous_launcher = Path(previous['launcher'])
    launcher = Path(current['workingDirectory']) / previous_launcher.name
    if not launcher.exists():
        shutil.copy2(previous_launcher, launcher)
    assert game.digest(launcher) == previous['launcherSha256']
    save = Path(current['isolatedSave'])
    assert save.is_relative_to(launcher.parent) and save.stat().st_nlink == 1
    game.write(path, dict(current, launcher=str(launcher), launcherSha256=previous['launcherSha256'],
                          installedOnDesktop=False))
    print(launcher, flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('assets', type=Path)
    parser.add_argument('--study-height', type=int, choices=(720, 1080),
                        help='Capture one resolution as a design study; keep final evidence and launcher separate.')
    args = parser.parse_args()
    assets = args.assets.resolve(strict=True)
    assert assets.parent == OUT/'assets'
    if shell := shutil.which('pwsh.exe'):
        os.environ.setdefault('WF_AUDIT_POWERSHELL', shell)
    use_host_shell()
    with background_scope(OUT, task='K01 MAIN835 aft assembly comparison'):
        mounted, native = overlay(assets)
        case_dir = OUT / 'studies' / assets.name if args.study_height else OUT
        for height in ([args.study_height] if args.study_height else (1080, 720)):
            photograph(assets, mounted, native, height, case_dir)
        if not args.study_height:
            playable(assets, mounted)
