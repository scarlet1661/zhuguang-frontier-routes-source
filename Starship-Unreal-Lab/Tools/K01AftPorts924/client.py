"""Mount the two aft outlets over MAIN923 and check the actual lateral flight response."""
from pathlib import Path
import os
import shutil
import sys
import re
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from K01PortFire923 import client as previous
art,game,gear=previous.art,previous.game,previous.gear
OUT=art.EVIDENCE/HERE.name
MODEL=OUT/'model'
OBS=OUT/'observer'
BASE=previous.base.OUT
PRIOR=game.read(previous.OUT/'playable.json')
def stage():
    check=game.read(MODEL/'clearance.json')
    assert len(check)==2 and all(row['blocked']==0 and not row['neighbourMeshIntersections'] for row in check.values())
    mount=gear.mount(BASE)
    assert game.digest(mount/'files.json')==PRIOR['bundleSha256']
    with art.background_scope(OUT,task='Import, reopen and cook the two recessed aft shoulder outlets'):
        gear.base.client.stage_rows(game.read(MODEL/'manifest.json')['parts'],MODEL,OUT,mount,'z'*89+'K01AftPort924_88_P',canopy=True)

def build():
    lamp=gear.base.lamp
    src=art.LAB/'Plugins/WayfarerRuntime/Source'
    hashes=game.read(previous.OBS/'build.json')['sourceHashes'].copy()
    pins={k:art.LAB/v for k,v in game.read(art.NORMAL/'acceptance-plan.json')['options']['baseline_sources'].items()}
    pins['WayfarerRuntime/Private/WayfarerMechanisms.cpp']=gear.OUT/'observer/WayfarerMechanisms.cpp'
    pins['WayfarerRuntime/Private/WayfarerExteriorPresentation411.h']=art.EVIDENCE/'K01Cowl834/observer/WayfarerExteriorPresentation411.h'
    for k in hashes:
        override=previous.OBS/Path(k).name
        if override.is_file():pins[k]=override
    assert all(game.digest(pins.get(k,src/k))==sha for k,sha in hashes.items())
    owner='WayfarerRuntime/Private/WayfarerFlightVisuals.cpp'
    code=pins[owner].read_text('utf8')
    stations=game.read(MODEL/'stations.json')
    assert stations[:-2]==game.read(BASE/'client-model-r1/stations.json')
    def vector(t):return 'FVector('+','.join(f'{n:.6f}' for n in t)+')'
    addition=',\n'.join('        {TEXT("'+p['name']+'"),'+vector(p['exit'])+','+vector(p['axis'])+'}' for p in stations[-2:])
    marker='\n    };\n    if (ManeuverMeshes.IsEmpty())'
    code=previous.once(code,marker,',\n'+addition+marker)
    OBS.mkdir(parents=True,exist_ok=True)
    path=OBS/Path(owner).name;path.write_bytes(code.encode('utf8'))
    pins[owner]=path;hashes[owner]=game.digest(path)
    if not (OBS/'build.json').exists() or game.read(OBS/'build.json')['sourceHashes']!=hashes:
        with art.background_scope(OUT,task='Compile the K01 aft outlet positions into the existing Shipping flight renderer'):
            game.guard.idle(lamp.basis.H)
            with art.exterior.reserve('build'):lamp.basis.observe.build(OBS,809,isolated_sources=pins)
    assert game.read(OBS/'build.json')['sourceHashes']==hashes

def capture(mode):
    binary=OBS/game.read(OBS/'build.json')['binary']
    assets=gear.mount(OUT)
    is_close=mode=='detail'
    height=720 if mode=='film' else 1080
    still=mode!='film'
    os.environ['WF_PORT923_STILLS']='1' if still else '0'
    if is_close:
        for name,sign in [('LEFT',1),('RIGHT',-1)]:
            prefix='WF_PORT923_'+name
            # Aft three-quarter sightline across the bell, bay and recessed orifice.
            os.environ[prefix+'_CAM']=f'X=-1330 Y={sign*1350} Z=235'
            os.environ[prefix+'_AIM']=f'X=-966 Y={sign*626} Z=160'
            os.environ[prefix+'_FOV']='42'
    else:
        for name in ('LEFT','RIGHT'):
            for suffix in ('CAM','AIM','FOV'):os.environ.pop('WF_PORT923_'+name+'_'+suffix,None)
    frames=(0,9,16) if still else range(17)
    directions=previous.DIRECTIONS
    files=[f'{d}-{f:02d}.png' for d in directions for f in frames]
    before=Path(game.read(previous.OUT/f'result-{height}.json')['directory'])
    old={s['file']:s for s in game.read(before/'phase-110.json')['presentationMetrics']['samples']}
    def validate(m):
        assert m['passed'] and m['normalEntry'] and m['normalSessionUnchanged']
        assert [s['file'] for s in m['samples']]==files
        for row in m['samples']:
            n=row['file'];r=old[n]
            expected=set(r['active'])
            if 'side-port' in expected:expected.add('aft-side-port')
            if 'side-starboard' in expected:expected.add('aft-side-starboard')
            assert set(row['active'])==expected and len(row['active'])==len(expected),(row,expected)
            keys=['shiftCm','vpHeight','stop']
            if not is_close:keys+=['camera','rotation']
            assert all(row[k]==r[k] for k in keys),(mode,n)
    folder=OUT/'shipping'/assets.parent.name/mode
    if not (folder/'captures.json').exists():
        with art.background_scope(OUT,task='Photograph both new aft outlets under manual translation in the isolated Shipping client'):
            game.capture('Distribution725',binary=binary,folder=folder,bundle_dir=assets,seed=art.SEED,base_version=821,
                         height=height,fixed_step=True,expected_images=files,distribution_check=validate,
                         shipping_symbols=Path(PRIOR['executable']).with_suffix('.pdb'))
    report=game.read(folder/'phase-110.json')
    assert report['actualPackagedClient'] and not report['personalSaveAccessed']
    validate(report['presentationMetrics'])
    game.write(OUT/f'{mode}.json',dict(directory=str(folder),before=str(before),binary=game.digest(binary)))
def playable():
    binary=OBS/game.read(OBS/'build.json')['binary']
    for mode in ('film','still','detail'):assert game.read(OUT/(mode+'.json'))['binary']==game.digest(binary)
    art.prepare_playable(binary,output=OUT,build_name='K01-AftPorts924-'+game.digest(binary)[:12],release_manifest=art.NORMAL/'static.json',
                         overlay=gear.mount(OUT),shipping_symbols=Path(PRIOR['executable']).with_suffix('.pdb'))
    row=game.read(OUT/'playable.json');launcher=Path(row['workingDirectory'])/'逐光.exe'
    if not launcher.exists():shutil.copy2(PRIOR['launcher'],launcher)
    assert game.digest(launcher)==PRIOR['launcherSha256']
    game.write(OUT/'playable.json',dict(row,launcher=str(launcher),launcherSha256=PRIOR['launcherSha256'],installedOnDesktop=False))
if __name__=='__main__':
    gear.base.setup()
    for op in sys.argv[1:]:
        if op in ('stage','build','playable'):globals()[op]()
        elif op in ('film','still','detail'):capture(op)
        else:raise ValueError(op)

