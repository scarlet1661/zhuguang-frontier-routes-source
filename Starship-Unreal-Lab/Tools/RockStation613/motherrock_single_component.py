"""Exercise the single visible/query foundation in Shipping using its existing cooked mesh."""
from pathlib import Path
import sys

if __name__ == '__main__' and sys.argv[1:] == ['audit-berth']:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'UI298'))
    import release

from candidate_review import game, observe_stop_request

out = game.lab/'Automation/Evidence/DriftCut719/whole-motherrock/single-component'
bundle = out/'bundle-mounted'


def main():
    observe_stop_request()
    bundle.mkdir(parents=True,exist_ok=True)
    source = game.lab/'Content/World428/Data/assembly.json'
    native = game.lab/'Automation/Evidence/BinFold715/bundle/assembly.json'
    assert game.digest(source) == game.digest(native)
    table = game.read(source)
    row, = (r for r in table['pieces'] if r['id']=='belt_mine/foundation574/rock00')
    assert row['asset']=='/Game/World428/RockStation613/LaunchChannel/SM_W14_MotherRock'
    previous = row.pop('visualAsset')
    assert previous=='/Game/Inspection660/SM_MineRock_Foreground'
    assembly = bundle/'assembly.json'
    game.write(assembly,table)
    response = bundle/'mount.txt'
    response.write_text(f'"{assembly}" "../../../WayfarerCandidate/Content/World428/Data/assembly.json"\n','utf8')
    pak = bundle/'MotherRockSingle_7_P.pak'
    game.run_tool([str(game.engine/'UnrealPak.exe'),str(pak),'-Create='+str(response),'-unattended',
                   '-notraceserver','-notracethreading','-traceautostart=0'],game.host,'create-pak',bundle)
    # Shipping mounts a patch pak together with its IoStore container. This
    # layout-only patch reuses cooked metadata and contributes no asset chunks.
    cooked=game.lab/'Automation/Work/BinFold715Cook/Windows'
    meta=cooked/'HostProject/Metadata'
    io=bundle/'io.txt'
    io.write_text('','utf8')
    commands=bundle/'commands.txt'
    commands.write_text(f'-Output="{pak.with_suffix(".utoc")}" -ContainerName={pak.stem} -ResponseFile="{io}"\n','utf8')
    game.run_tool([str(game.engine/'UnrealPak.exe'),game.project,'-CreateGlobalContainer='+str(bundle/'global.utoc'),
                   '-CookedDirectory='+str(cooked),'-Commands='+str(commands),'-ScriptObjects='+str(meta/'scriptobjects.bin'),
                   '-PackageStoreManifest='+str(meta/'packagestore.manifest'),'-unattended','-notraceserver'],
                  game.host,'create-container',bundle)
    parts=[pak.with_suffix(s) for s in ('.pak','.utoc','.ucas')]
    game.write(bundle/'files.json',{p.name:game.digest(p) for p in parts})
    folder = out/'shipping720-mounted'
    game.capture('Cavern615',folder=folder,bundle_dir=bundle,height=720,base_version=720,
                 seed=game.lab/'Automation/Evidence/BerthContact641/terminal/shipping/720/crew-seed.json')
    report = game.read(folder/'phase-108.json')
    m = report['presentationMetrics']
    assert m['normalEntry'] and m['photoSurface'] and m['arrived'] and m['manualAndResume'] and m['outboundStarted']
    assert m['bridgeAtBerth'] and not m['rimAtBerth']
    frames = {s['file']:game.digest(folder/s['file']) for s in m['samples']}
    assert {'approach-far.png','approach-near.png','berth-wide.png'} <= frames.keys()
    game.write(out/'review.json',dict(sourceAssemblySHA=game.digest(source),overrideSHA=game.digest(assembly),
               foundation=row['asset'],removedSkin=previous,reportSHA=game.digest(folder/'phase-108.json'),
               ordinaryExecutableVersion=720,isolatedContent=True,cavernRecognized=m['photoSurface'],
               docked=m['arrived'],bridgeVisible=m['bridgeAtBerth'],returned=m['reason'],frames=frames,
               scope='Existing cooked foundation as single mesh. No new rock geometry or manual wall-contact test.'))


def audit_berth():
    from beacon_distance671 import build
    from Workflow.resource_budget import reserve
    observe_stop_request()
    normal = game.lab / 'Automation/Evidence/DeskHint720/normal'
    pins = game.read(normal / 'acceptance-plan.json')['options']['baseline_sources']
    src = 'WayfarerRuntime/Private/WayfarerCavern613Audit.inl'
    expected = game.read(normal / 'static.json')['sourceHashes'].copy()
    expected[src] = game.digest(game.lab / 'Plugins/WayfarerRuntime/Source' / src)
    dest = out / 'berth-audit'
    if not (dest / 'build.json').exists():
        with reserve('build'):
            build(dest, 720, isolated_sources={k: game.lab / v for k, v in pins.items() if k != src})
    proof = game.read(dest / 'build.json')
    binary = dest / proof['binary']
    assert proof['hostRestored'] and proof['sourceHashes'] == expected and game.digest(binary) == proof['sha256']
    capture = dest / 'shipping720'
    if not (capture / 'phase-108.json').exists():
        game.capture('Cavern615', binary=binary, folder=capture, bundle_dir=bundle, height=720, base_version=720,
                     seed=game.lab/'Automation/Evidence/BerthContact641/terminal/shipping/720/crew-seed.json')
    report = game.read(capture / 'phase-108.json')
    m = report['presentationMetrics']
    assert report['passed'] and m['bridgeAtBerth'] and m['wallAtBerth'] and not m['rimAtBerth']
    assert m['berthRockPath'] == game.read(out/'review.json')['foundation'] + '.SM_W14_MotherRock'
    assert m['berthRockTriangles'] == 14272 and m['manualAndResume'] and m['reason'] == 'returned to hub'
    print(m['berthRockPath'], m['berthRockTriangles'], m['wallAtBerth'], m['reason'])


if __name__=='__main__':
    if sys.argv[1:] == ['audit-berth']:
        audit_berth()
    else:
        main()
