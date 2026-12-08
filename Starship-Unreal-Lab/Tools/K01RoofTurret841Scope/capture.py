"""Photograph the production docked K01 equipment on the existing 840r1 roof assembly."""
import os
from pathlib import Path
import shutil
import sys

TOOLS = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(TOOLS))
from K01Roof839.client import (
    BASE_ONLY, EVIDENCE, NORMAL, ROOF, SEED, WIDE, background_scope, exterior,
    game, observe, use_host_shell,
)
from Build516.benchmark import H

LAB = TOOLS.parent
OUT = EVIDENCE / 'K01RoofTurret841Scope'
OLD = EVIDENCE / 'K01Roof839/observer'
BASE = EVIDENCE / 'K01Roof840r1'


def observer():
    folder = OUT / 'observer'
    folder.mkdir(parents=True, exist_ok=True)
    hashes = game.read(OLD / 'build.json')['sourceHashes'].copy()
    sources = game.read(NORMAL / 'acceptance-plan.json')['options']['baseline_sources']
    pins = {key:LAB/path for key,path in sources.items()}
    header = 'WayfarerRuntime/Private/WayfarerExteriorPresentation411.h'
    pins[header] = EVIDENCE/'K01Cowl834/observer'/Path(header).name
    pins[observe.OWNER] = OLD/Path(observe.OWNER).name
    src = LAB/'Plugins/WayfarerRuntime/Source'
    assert all(game.digest(pins.get(key,src/key)) == value for key,value in hashes.items())
    code = pins[observe.OWNER].read_text('utf8')
    insert = '            Pilot.SetActorTickEnabled(false);'
    # PackageAudit replaces AWFRuntime::Tick. Invoke its existing ordinary dock
    # presentation delegate after Resume, leaving the game and its config alone.
    assert code.count(insert) == 1
    code = code.replace(insert,insert + '''
            if(!Need(G.Started && G.Session.FreightPursuitCandidate && G.Session.Dock()==TEXT("haven"),TEXT("normal K01 dock and production T2 profile enabled"))) return Result(false);
            R.UpdateInterceptor();
            if(!Need(R.PracticeGun.IsValid() && !R.PracticeGun->IsHidden(),TEXT("normal interceptor update created visible onboard T2"))) return Result(false);''')
    insert = '            Name=Close ? TEXT("roof-service.png")'
    assert code.count(insert) == 1
    code = code.replace(insert,'''            List Turret;
            TArray<UStaticMeshComponent*> Equipment;
            R.PracticeGun->GetComponents(Equipment);
            for(auto* Piece:Equipment){
                UStaticMesh* Asset=Piece->GetStaticMesh();
                if(!Asset) continue;
                const auto MeshPath=Asset->GetPathName();
                if(!MeshPath.StartsWith(TEXT("/Game/Turret"))) continue;
                auto* ParentMesh=Cast<UStaticMeshComponent>(Piece->GetAttachParent());
                const bool Shown=Piece->IsRegistered() && Piece->IsVisible() && !Piece->GetOwner()->IsHidden();
                FVector2D Pixel;
                bool Projected=PC->ProjectWorldLocationToScreen(Piece->Bounds.Origin,Pixel);
                Turret.Add(V(Make({{"asset",MeshPath},{"parent",ParentMesh?GetPathNameSafe(ParentMesh->GetStaticMesh()):FString(TEXT("actor root"))},
                    {"visible",Shown},{"world",Piece->GetComponentLocation().ToString()},
                    {"rotation",Piece->GetComponentRotation().ToString()},{"projected",Projected},
                    {"screenX",Projected?Pixel.X:-1.},{"screenY",Projected?Pixel.Y:-1.}})).Data);
            }
            if(!Need(Turret.Num()==5,TEXT("five real T2 mesh components at current hangar"))) return Result(false);
''' + insert)
    insert = '{"external",Pilot.External},{"meshParts",Meshes}'
    assert code.count(insert) == 1
    code = code.replace(insert,insert+',{"turret",Turret},{"dockedAt",G.Session.Dock()},{"freightPursuitCandidate",G.Session.FreightPursuitCandidate}')
    path = folder/Path(observe.OWNER).name
    data = code.encode('utf8')
    if not path.exists() or path.read_bytes()!=data:
        path.write_bytes(data)
    pins[observe.OWNER],hashes[observe.OWNER] = path,game.digest(path)
    receipt = folder/'build.json'
    if not receipt.exists() or game.read(receipt)['sourceHashes']!=hashes:
        exterior.observe_stop_request()
        game.guard.idle(H)
        with exterior.reserve('build'):
            observe.build(folder,809,isolated_sources=pins)
    built = game.read(receipt)
    binary = folder/built['binary']
    assert built['sourceHashes']==hashes and built['hostRestored'] and built['sha256']==game.digest(binary)
    return binary


def capture(binary):
    old_dir = BASE/'shipping/after/1080'
    before = game.read(old_dir/'captures.json')
    prior = game.read(BASE/'playable.json')
    mount = BASE/'assets/1c30fd5fb2d2/mounted'
    folder = OUT/'shipping/after/1080'
    assert game.digest(mount/'files.json')==prior['bundleSha256']
    assert game.digest(SEED)==game.read(old_dir/'inputs.json')['seedSHA256']
    paths = ['/Game/Turret250/Meshes/SM_K01Def_'+part for part in ('base_T2','yaw','arm','carrier')]
    paths += ['/Game/Turret251/Meshes/SM_K01Def_barrels']
    assets = [p+'.'+p.rsplit('/',1)[-1] for p in paths]
    parents = dict(zip(assets,['actor root',*assets],strict=False))

    def verify(metrics):
        assert metrics['passed'] and metrics['normalEntry'] and metrics['normalSessionUnchanged']
        assert [s['file'] for s in metrics['samples']] == WIDE+[ROOF]
        for seen,old in zip(metrics['samples'], before['samples'],strict=True):
            assert all(seen[k]==old[k] for k in ('file','camera','rotation','fov','exposure','vpWidth','vpHeight','external','meshParts'))
            assert seen['dockedAt']=='haven' and seen['freightPursuitCandidate']
            parts=seen['turret']
            assert len(parts)==5 and {p['asset']:p['parent'] for p in parts}==parents
            assert all(p['visible'] and p['projected'] for p in parts)

    if not (folder/'captures.json').exists():
        os.environ[BASE_ONLY]='0'
        game.capture('Distribution725',binary=binary,folder=folder,bundle_dir=mount,seed=SEED,
                     base_version=821,height=1080,fixed_step=True,expected_images=WIDE+[ROOF],distribution_check=verify)
    phase = game.read(folder/'phase-110.json')
    verify(phase['presentationMetrics'])
    safety = game.read(folder/'client-safety.json')
    assert phase['actualPackagedClient'] and not any(phase[k] for k in ('nativeWindow','osInput','personalSaveAccessed'))
    assert safety['exitCode']==safety['windows']==safety['endpoints']==0
    images=game.read(folder/'captures.json')
    assert images['clientSha256']==game.digest(binary)
    assert all(game.digest(folder/k)==v for k,v in images['images'].items())
    game.write(folder/'inputs.json',dict(baselineDirectory=str(old_dir),baselineImages=before['images'],
                mountedSHA256=prior['bundleSha256'],seedSHA256=game.digest(SEED),
                productionUpdate='AWayfarerGameRuntime::UpdateInterceptor',gameplayMode='ordinary docked haven',
                gameplayCodeChanged=False, fiveMeshes=assets))
    print(folder,flush=True)


if __name__=='__main__':
    if pwsh:=shutil.which('pwsh.exe'):
        os.environ.setdefault('WF_AUDIT_POWERSHELL',pwsh)
    use_host_shell()
    with background_scope(OUT,task='K01 840r1 regular docked T2 visibility and comparison'):
        capture(observer())
