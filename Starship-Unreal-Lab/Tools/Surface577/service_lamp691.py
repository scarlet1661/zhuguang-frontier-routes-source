"""Capture the frozen lamp and the calibrated spot together in the isolated Haven berth."""
import os
import sys

import numpy as np
from reel687 import L, art, base, copy_material_inputs, flight_audit, game, module, Path, probe, read, ref, reserve, seed, sha, write

out = L / 'Automation/Evidence/ServiceLamp691'
package = art / 'candidate-gear-service-lamp-p0'
asset = '/Game/Wayfarer/Hangar690/Meshes/SM_W08_GearServiceLamp'


def admit():
    manifest = package / 'SHA256SUMS.txt'
    handoff = read(art / 'handoff-main690-gear-service-lamp.json')
    assert sha(manifest) == handoff['deliver']['sha256sums'] == '8c6fb960e7181a12e27c0a81c891d142ac339fe38f1e7627c72ceb3cc4da1e9f'
    rows = [line.split(maxsplit=1) for line in manifest.read_text('utf-8-sig').splitlines()]
    files = {p.relative_to(package).as_posix() for p in package.rglob('*') if p.is_file() and p != manifest}
    assert len(rows) == len(files) == 14 and {name for _, name in rows} == files
    assert all(sha(package / name) == digest for digest, name in rows)
    binding = read(package / 'data/binding.json')
    src = package / binding['newVisual']['fbx']
    model, = module('lamp691_fbx', package / 'source/k1_fbx.py').batch_models(src).values()
    names = [slot['name'] for slot in binding['slots']]
    assert names == model['slots'] == ['wmat_0011', 'wmat_0009', 'wmat_0008']
    counts = [int((model['sizes'][model['mat'] == i] - 2).sum()) for i in range(3)]
    assert sum(counts) == 508
    vertices = model['V'] * [100, -100, 100]
    bounds = np.array([vertices.min(0), vertices.max(0)])
    assert np.allclose(bounds + [700,750,-163], np.array(list(binding['envelopeWorldCm'].values())).T, atol=.06)
    write(out / 'admission.json', dict(asset=asset, manifest=ref(manifest), verifiedIncludingManifest=15,
          source=str(src), fbxSHA=sha(src), counts=counts, boundsCm=bounds.tolist(),
          materials=[dict(slot=i, name=n, path='/Game/Wayfarer/Runtime/World/Materials/MI_'+n) for i,n in enumerate(names)]))


def prepare():
    record = read(out / 'admission.json')
    game.guard.idle(game.host)
    copy_material_inputs(out)
    if not (out / 'asset.json').exists():
        with reserve('texture'):
            game.run_tool([str(game.engine/'UnrealEditor-Cmd.exe'), game.project, '-run=pythonscript',
                '-script='+str(Path(__file__).with_name('yard643_import.py')), *game.guard.FLAGS], game.host, 'import', out,
                dict(os.environ, WF_YARD643=str(out), WAYFARER_COMMANDLET='1'))
    native = read(out / 'asset.json')
    assert native['counts'] == record['counts'] and native['slotOrder'] == [m['name'] for m in record['materials']] and not native['collision']
    current = read(base / 'packaged-world/review.json')['actual']
    table = Path(current['path'])
    assert sha(table) == current['sha256']
    if not (out / 'bundle/files.json').exists():
        game.bundle(out, Path(asset[6:]), 'ServiceLamp691Cook', assembly=read(table))


def edit(name, raw):
    anchor = b'    Hangars=Data->GetArrayField'
    assert name == 'WayfarerWorld.cpp' and raw.count(anchor) == 1
    assembly = b'''    auto* Haven = Nodes.FindChecked(TEXT("wpart_00280")).Get();
    auto* Asset = LoadObject<UStaticMesh>(nullptr,TEXT("/Game/Wayfarer/Hangar690/Meshes/SM_W08_GearServiceLamp.SM_W08_GearServiceLamp"));
    if (!Asset || !Haven->GetComponentTransform().Equals(FTransform::Identity,.01)) return false;
    auto* Stand = NewObject<UStaticMeshComponent>(this,TEXT("HavenServiceLamp691"));
    AddInstanceComponent(Stand);
    Stand->SetMobility(EComponentMobility::Movable);
    Stand->SetupAttachment(Haven);
    Stand->SetRelativeLocation(FVector(700,750,-163));
    Stand->SetStaticMesh(Asset);
    Stand->SetCollisionEnabled(ECollisionEnabled::NoCollision);
    Stand->SetGenerateOverlapEvents(false);
    Stand->SetCanEverAffectNavigation(false);
    Stand->RegisterComponent();
    auto* Spot = NewObject<USpotLightComponent>(this,TEXT("HavenServiceSpot691"));
    AddInstanceComponent(Spot);
    Spot->SetMobility(EComponentMobility::Movable);
    Spot->SetupAttachment(Stand);
    Spot->SetRelativeLocationAndRotation(FVector(0,0,90),FVector(-.3576,-.9327,-.0468).Rotation());
    Spot->SetUseInverseSquaredFalloff(true);
    Spot->SetIntensityUnits(ELightUnits::Candelas);
    Spot->SetIntensity(16);
    Spot->SetAttenuationRadius(1200);
    Spot->SetInnerConeAngle(14);
    Spot->SetOuterConeAngle(24);
    Spot->SetSourceRadius(6);
    Spot->SetCastShadows(true);
    Spot->RegisterComponent();
'''
    return b'#include "Components/SpotLightComponent.h"\n'+raw.replace(anchor, assembly+anchor)


def review():
    from PIL import Image, ImageDraw, ImageFont
    from gear_light690_review import projected_parts, xyz

    folder = out/'720'
    calibration = out.parent/'GearLight690/low/720'
    sample = read(calibration/'phase-108.json')['presentationMetrics']['samples'][0]
    actual = read(folder/'captures.json')['samples'][0]
    assert np.allclose(xyz(actual['eye']),xyz(sample['eye']),atol=.01)
    assert np.allclose(xyz(actual['rotation']),xyz(sample['rot']),atol=.01) and actual['fov']==sample['fov']
    paths = [package/'views/gear-stock_before_720.png',calibration/'gear-16cd.png',folder/'haven-glass.png']
    images = [Image.open(p).convert('RGB') for p in paths]
    assert all(img.size==(1280,720) for img in images)
    board = Image.new('RGB',(3*248,210),'#172024')
    draw = ImageDraw.Draw(board)
    for i,(title,image) in enumerate(zip(('现装','仅光源 · 16 cd','灯具与光源 · 16 cd'),images)):
        draw.text((i*248+4,4),title,font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',16),fill='white')
        board.paste(image.crop((650,406,894,582)),(i*248+2,30))
    board.save(folder/'comparison.png')
    parts,labels = projected_parts(sample,1280,720)
    lum = np.array([np.asarray(im)@[.2126,.7152,.0722] for im in images])
    readings = {}
    for i,p in enumerate(parts):
        mask = labels==i
        if mask.any():
            readings[p['id']] = dict(projectedPixels=int(mask.sum()), median=np.median(lum[:,mask],axis=1).round(2).tolist(),
                                      brighterBy12=int(((lum[2]-lum[0])[mask]>12).sum()))
    write(out/'review.json',dict(images=[ref(p) for p in paths],comparison=ref(folder/'comparison.png'),parts=readings,
        adjacentFloorMedian=np.median(lum[:,491:515,740:860],axis=(1,2)).round(2).tolist(),
        camera=actual,lighting=dict(cd=16,rangeCm=1200,inner=14,outer=24,sourceRadiusCm=6),isolated=True,installed=False))


if __name__ == '__main__':
    out.mkdir(exist_ok=True)
    assert not (L/'Automation/stop-shipping-acceptance').exists()
    step = sys.argv[1]
    if step == 'admit':
        admit()
    elif step == 'import':
        prepare()
    elif step == 'build':
        flight_audit.OUT = out/'build'
        flight_audit.OUT.mkdir(exist_ok=True)
        flight_audit.build(prepare=lambda: read(out/'admission.json'), audit=L/probe.SOURCE/'Private/WayfarerPatch323Audit.inl',
                           edit_names={'WayfarerWorld.cpp'}, edit_source=edit, marker='HavenServiceLamp691')
    elif step == '720':
        exe = out/'build'/game.exe.name
        receipt = read(out/'build/build.json')
        assert receipt['hostRestored'] and sha(exe) == receipt['sha']
        game.capture('Canopy657', binary=exe, folder=out/'720', height=720, seed=seed, bundle_dir=out/'bundle', base_version=665)
    elif step == 'review':
        review()
    else:
        raise ValueError(step)
