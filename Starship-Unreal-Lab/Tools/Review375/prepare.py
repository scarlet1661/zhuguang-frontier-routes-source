"""Pin a narrow, deferred material integration; never install or change a game asset."""
import json
import sys
from pathlib import Path

sys.dont_write_bytecode = True
from review import LAB, ROOT, OUT, read, sha
sys.path.insert(0, str(LAB / 'Tools/Workflow'))
from handoff import verify
from builds import write

def main():
    package = ROOT / 'Starship-Interior/artifacts/gameplay-art/ART-OPT-01-material-consistency-v1/staging-p0'
    package_sha = 'db43ebeb74038a660eb3de28426ecfb7908f14f5abbdda891b6550eb89a5aa5b'
    verify(package, package_sha)
    inputs = read(package / 'inputs.json')
    previous = read(LAB / 'Automation/Evidence/Review374/material-resources.json')
    # Reuse the completed CPU statistics; only check identities relevant to deployment.
    assert previous['passed'] and previous['sha256sums'] == package_sha
    assets = inputs['unrealAssetsReadOnly']
    for value in assets.values():
        assert sha(ROOT / value['path']) == value['sha256']
    manifest_path = LAB / 'SourceData/import-manifest.json'
    assert sha(manifest_path) == inputs['sources']['import-manifest.json']['sha256']
    manifest = read(manifest_path)
    targets = [p for p in manifest['parts'] if p['id'] == 'part_02611']
    assert len(targets) == 1 and targets[0]['kind'] == 'visual'
    assert targets[0]['slots'] == ['mat_0246']
    shared = [p['id'] for p in manifest['parts'] if 'mat_0246' in p.get('slots', [])]
    assert len(shared) > 1 and 'part_02611' in shared
    binding_path = LAB / 'SourceData/runtime-cabin-bindings.json'
    assert sha(binding_path) == inputs['sources']['runtime-cabin-bindings.json']['sha256']
    bindings = read(binding_path)
    assert not any(p.get('id') == 'part_02611' for p in bindings['items'])
    source = LAB / 'Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private/WayfarerCabinPresentation.cpp'
    text = source.read_text('utf8')
    assert 'if(Ready)return true;' in text and 'TMap<FString,AActor*> Actors;' in text
    assert text.count('    Ready=true;return true;') == 1
    sys.path.insert(0, str(LAB / 'Tools/Review374'))
    import capture
    build = read(capture.OUT / 'shipping/build.json')
    assert build['testOnly'] and build['hostRestored'] and not build['installed']
    assert sha(capture.OUT / 'shipping' / capture.EXE.name) == build['sha']
    assert {k.removeprefix('WayfarerRuntime/'):v for k,v in build['productionSources'].items()} == capture.sources()
    queue_results = {str(h): capture.accepted(capture.OUT / f'shipping/{h}', build['sha'], h) for h in (720,1080)}
    candidate = {k:v for k,v in inputs['candidate']['OPT01_c1_frame'].items() if k not in ('from','why')}
    contract = dict(task='MAIN375', status='prepared-not-installed', sourcePackage=str(package),
        sha256sums=package_sha, targetActorTag='part_02611', targetMesh='batch_013_part_02611',
        targetSlotIndex=0, expectedMaterial='/Game/Wayfarer/Materials/Instances/MI_mat_0246.MI_mat_0246',
        sourceIdentities={str(source.relative_to(LAB)):sha(source), str(manifest_path.relative_to(LAB)):sha(manifest_path),
                          str(binding_path.relative_to(LAB)):sha(binding_path)},
        protectedAssetIdentities=assets, existingSharedUsers=shared, parameters=candidate,
        implementation=dict(hook='AWayfarerCabinPresentation::InitializeBindings',
            lookup='Use the exact existing Actors entry; part_02611 is not in bindings.items / ById.',
            scope='One runtime MID on the exact component; never alter the shared material or mesh asset.',
            lifecycle='Apply once per world initialization; Ready guard prevents per-frame allocation. Keep MID owned/referenced by component.',
            guards='Before mutation require unique tag + exact mesh + one slot + expected original material. Mismatch keeps original and records a technical diagnostic.',
            unchanged=['geometry','UV','screen','light','exposure','collision','shadow','save format','gameplay','other material users']),
        acceptance=dict(comparisonClientSHA=build['sha'], queueIds=[95,96], comparisonRuntimePassed=queue_results,
            visualReviewRequired=True, requiredViews=['front','oblique','work'], resolutions=[720,1080],
            check=['frame remains readable and distinct from shell', 'same camera and scene lighting',
                   'actual parameter readback', 'other components and session unchanged', 'restore matches original'],
            ordinaryClient=['new ordinary Shipping build after source integration',
                'same implemented material at both resolutions, console interaction and real new-process reopening',
                'existing presentation regression, cross-process freight and navigation smoke',
                'review screenshots against the exact ordinary binary SHA before install']),
        release=dict(desktopBaseVersion=372, oldReceipt='Automation/Evidence/Session372/normal/installed.json',
            shortcutReceipt='Automation/Evidence/Session372/desktop-installation.json',
            preserve='Existing shortcut target, arguments and save routing. Only approved program whitelist updates.',
            forbidden='Do not install Review374 testOnly executable or relabel it as an ordinary build.',
            distributedBuildRequested=False),
        unrealVerified=False, gpuVerified=False, installed=False)
    path = LAB / 'Docs/ArtContracts/ART-OPT-01-integration-main375.json'
    write(path, contract)
    write(OUT / 'integration-preflight.json', dict(passed=True, target=targets[0],
        sharedUsers=len(shared), notInDynamicBindings=True, protectedAssetCount=len(assets),
        comparisonClientSHA=build['sha'], productionSourceCount=len(capture.sources()),
        comparisonRuntimePassed=queue_results, contract=str(path), contractSHA=sha(path),
        sourceOrAssetMutation=False, compiledIntegration=False, installed=False))
    print(json.dumps(dict(passed=True, sharedMaterialUsers=len(shared), protectedAssets=len(assets),
                         comparisonRuntimePassed=queue_results, installed=False)))

if __name__ == '__main__':
    main()
