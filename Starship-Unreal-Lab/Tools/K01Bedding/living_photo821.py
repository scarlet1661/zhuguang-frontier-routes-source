"""Photograph the installed MAIN821 K-01 on an independent profile and unmodified cooked content."""
from pathlib import Path
import os
import shutil

from galley_upper_client import use_host_shell
from meal_step_runtime_build import observe
from service_wall_b3_client import background_scope
from wall_client import LAB, SEED, game

NORMAL = LAB / 'Automation/Evidence/VesselSwitch821/normal'
OUT = LAB / 'Automation/Evidence/K01LivingPhotos821'
SOURCE = LAB / 'Plugins/WayfarerRuntime/Source'
NAMES = ['01-living-aisle.png', '02-galley.png', '03-appliances-open.png', '04-fridge.png',
         '05-hob-oven.png', '06-dining.png', '07-serving.png', '08-berth.png',
         '09-pillow.png', '10-ceiling.png']


def observer_client(folder=OUT/'photography', snippet=None):
    from Build516.benchmark import H
    baseline = game.read(NORMAL/'static.json')
    installed = game.read(NORMAL/'installed.json')
    assert installed['version']==baseline['version']==821 and installed['hashes']==baseline['hashes']
    assert game.digest(Path(installed['target'])/game.exe)==baseline['hashes'][game.exe.as_posix()]
    wanted = baseline['sourceHashes'].copy()
    overrides = game.read(NORMAL/'acceptance-plan.json')['options']['baseline_sources']
    pins = {k: LAB/v for k,v in overrides.items()}
    assert all(game.digest(pins.get(k,SOURCE/k)) == sha for k,sha in wanted.items())
    audit = observe.OWNER
    marker = '    if(FParse::Param(FCommandLine::Get(),TEXT("WayfarerDistribution725"))){'
    original = pins.get(audit,SOURCE/audit).read_text(encoding='utf-8')
    assert original.count(marker)==1
    if snippet is None:
        snippet = Path(__file__).with_name('living_photo821.inl').read_text(encoding='utf-8')
    patched = folder/Path(audit).name
    patched.parent.mkdir(parents=True,exist_ok=True)
    source = original.replace(marker,snippet+'\n'+marker).encode('utf-8')
    if not patched.exists() or patched.read_bytes() != source:
        patched.write_bytes(source)
    wanted[audit] = game.digest(patched)
    pins[audit] = patched
    if not (folder/'build.json').is_file() or game.read(folder/'build.json')['sourceHashes']!=wanted:
        observe.exterior.observe_stop_request()
        with observe.exterior.reserve('build'):
            game.guard.idle(H)
            observe.build(folder,809,isolated_sources=pins)
    record = game.read(folder/'build.json')
    exe = folder/record['binary']
    assert record['hostRestored'] and record['sourceHashes']==wanted and game.digest(exe)==record['sha256']
    return exe


def shoot():
    exe = observer_client()
    photos = OUT/'tour/1080'
    def check(metrics):
        assert metrics['passed'] and metrics['normalEntry'] and metrics['normalSessionUnchanged']
        assert [s['file'] for s in metrics['samples']]==NAMES
    observe.exterior.observe_stop_request()
    game.capture('Distribution725', binary=exe, folder=photos, height=1080, seed=SEED,
                 base_version=821, base_content_only=True, fixed_step=True,
                 expected_images=NAMES, distribution_check=check)
    phase = game.read(photos/'phase-110.json')
    check(phase['presentationMetrics'])
    assert phase['actualPackagedClient'] and not any(phase[k] for k in ('personalSaveAccessed','nativeWindow','osInput'))
    safety = game.read(photos/'client-safety.json')
    assert safety['exitCode']==safety['windows']==safety['endpoints']==0
    game.write(OUT/'photo-source.json',dict(version=821, ordinaryExecutable=game.read(NORMAL/'plan.json')['normalExecutableSHA'],
               isolatedCameraExecutable=game.digest(exe), changedSource=observe.OWNER, additionalAssets=[],
               installedManifest=game.digest(NORMAL/'installed.json'), photos=game.digest(photos/'captures.json')))
    print(photos,flush=True)


if __name__=='__main__':
    if shell:=shutil.which('pwsh.exe'):
        os.environ.setdefault('WF_AUDIT_POWERSHELL',shell)
    use_host_shell()
    OUT.mkdir(parents=True,exist_ok=True)
    with background_scope(OUT,task='MAIN821 living quarters photography'):
        shoot()
