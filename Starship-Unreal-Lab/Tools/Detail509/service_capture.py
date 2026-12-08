"""Compare the bound C03 A cabinet in isolated copies of the same Shipping client."""
import argparse
from pathlib import Path
import sys

lab = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(lab/'Tools/UI298'), str(lab/'Tools/RockStation613')]
import release  # Load the build host's shipping module before the art-capture helpers.
from candidate_review import game, observe_stop_request
from beacon_distance671 import build
from Workflow.resource_budget import reserve


def main(height, bundle, expected_asset):
    observe_stop_request()
    evidence = lab/'Automation/Evidence'
    normal = evidence/'DeskHint720/normal'
    expected = game.read(normal/'static.json')['sourceHashes'].copy()
    pins = {k: lab/v for k, v in game.read(normal/'acceptance-plan.json')['options']['baseline_sources'].items()}
    private = 'WayfarerRuntime/Private/'
    # Keep the independent, unpublished mine work out of the cabinet comparison.
    pins[private+'WayfarerOuterArt.cpp'] = evidence/'BinFold715/source/WayfarerOuterArt.cpp'
    pins[private+'WayfarerCavern613Audit.inl'] = evidence/'Notch713/rock-group/isolated/uv3/source/WayfarerCavern613Audit.inl'
    source = lab/'Plugins/WayfarerRuntime/Source'
    audit = private+'WayfarerDetail510Audit.inl'
    expected[audit] = game.digest(source/audit)
    for key, checksum in expected.items():
        if game.digest(pins.get(key, source/key)) != checksum:
            raise ValueError(f'Shipping source mismatch: {key}')
    out = evidence/'Detail509/cooling-a-service'/expected[audit][:16]
    binaries = out/'build'
    if not (binaries/'build.json').exists():
        with reserve('build'):
            build(binaries, 720, isolated_sources=pins)
    proof = game.read(binaries/'build.json')
    binary = binaries/proof['binary']
    assert proof['sourceHashes'] == expected and proof['hostRestored'] and game.digest(binary) == proof['sha256']
    seed = evidence/'Vessel459/native/20261111-155234-985967/snowowl.json'
    target = out/('stock' if bundle is None else game.digest(bundle/'files.json')[:16])/str(height)
    if not (target/'captures.json').exists():
        game.capture('CoolingService', binary=binary, folder=target, bundle_dir=bundle, height=height,
                     seed=seed, base_version=720, base_content_only=bundle is None, fixed_step=True)
    receipt = game.read(target/'captures.json')
    m = game.read(target/'phase-108.json')['presentationMetrics']
    assert receipt['clientSha256'] == proof['sha256'] and m['cabinetBindings']['mesh'] == expected_asset
    assert all(game.digest(target/file) == sha for file, sha in receipt['images'].items())
    if bundle:
        baseline = game.read(out/'stock'/str(height)/'phase-108.json')['presentationMetrics']
        for old, new in zip(baseline['samples'], m['samples'], strict=True):
            assert all(old[k] == new[k] for k in ('file', 'state', 'camera', 'rotation', 'exposure')), new['file']
    print(target)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('height', type=int, choices=[720, 1080])
    parser.add_argument('--bundle', type=Path)
    parser.add_argument('--asset', help='Expected candidate mesh object path')
    args = parser.parse_args()
    if bool(args.bundle) != bool(args.asset):
        parser.error('Supply both the candidate bundle and expected asset, or neither for stock')
    main(args.height, args.bundle, args.asset or '/Game/Wayfarer/Inspection509/C03ColdChain/Meshes/SM_C03_Cooling_A.SM_C03_Cooling_A')
