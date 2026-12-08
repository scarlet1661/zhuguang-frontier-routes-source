"""One isolated medium-scale surface pass on the lit cavern. Keep the photographic microdetail."""
import os
import shutil
import sys
from pathlib import Path

import numpy as np
from PIL import Image
from light_probe import integrated
from launch_channel import folder
from candidate_review import game, observe_stop_request
from Workflow.resource_budget import reserve

out=game.lab/'Automation/Evidence/RockStation614/surface'
original=game.host/'Content/World428/RockStation613/MI_CavernNatural.uasset'
private='/Game/World428/RockStation614'
photo=False

def make_map():
    out.mkdir(exist_ok=True,parents=True)
    size=512
    yy,xx=np.mgrid[:size,:size]/size
    rng=np.random.default_rng(614)
    freqs=np.fft.fftfreq(size)*size
    def noise(band):
        coeff=np.fft.fft2(rng.normal(size=(size,size)))
        smooth=np.exp(-.5*(freqs[:,None]**2+freqs[None,:]**2)/band**2)
        field=np.fft.ifft2(coeff*smooth).real
        return (field-field.mean())/field.std()
    # Across a 190 m tile the beds pinch out and reappear. No fixed dark mortar or baked sunlight.
    broad=noise(2.8)
    fault=noise(8.)
    shift_x=np.tanh(.72*noise(6.5)+.23*noise(16.))
    shift_y=np.tanh(.72*noise(7.)+.23*noise(18.))
    phase=2*np.pi*(3*yy+xx)+.95*broad+.32*fault
    lenses=np.tanh(1.8*(np.sin(phase)+.85*noise(3.7)))
    value=.50+.12*lenses+.065*broad+.038*fault+.017*noise(27)
    if photo:
        # Use measured, de-lit rock albedo for the mid-scale geology. Keep the original photo grain layers.
        family=game.lab.parent/'Starship-Interior/artifacts/gameplay-art/ART-WORLD-14-belt-environment-v1/candidate-material-rebuild-p0'
        path=family/'textures/T_W14_RockPhoto_BC.png'
        hashes=(family/'SHA256SUMS.txt').read_text('utf-8-sig')
        assert game.digest(path) in hashes
        with Image.open(path) as pic:
            src=np.asarray(pic.convert('L').resize((512,512),Image.Resampling.LANCZOS),float)
        def lookup(a,b):
            u=np.mod(a,1)*512;v=np.mod(b,1)*512
            i=u.astype(int);j=v.astype(int);du=u-i;dv=v-j
            return (1-du)*((1-dv)*src[j,i]+dv*src[(j+1)%512,i])+du*((1-dv)*src[j,(i+1)%512]+dv*src[(j+1)%512,(i+1)%512])
        rock=.78*lookup(3*xx+yy+.09*shift_x,-xx+3*yy+.09*shift_y)+.22*lookup(2*xx-4*yy+.31,4*xx+2*yy+.18)
        radius=freqs[:,None]**2+freqs[None,:]**2
        ft=np.fft.fft2(rock)
        def blur(pixels):return np.fft.ifft2(ft*np.exp(-2*np.pi**2*pixels**2/size**2*radius)).real
        fractured=blur(.85)-blur(23)
        value=.5+.12*np.tanh(fractured/(fractured.std()*1.10))+.018*lenses+.014*broad
    pixels=np.stack([.5+.47*shift_x,.5+.47*shift_y,np.clip(value,.16,.84)],axis=2)
    Image.fromarray(np.uint8(np.round(pixels*255))).save(out/('T_CavernFabricPhoto.png' if photo else 'T_CavernFabric.png'))
    plan={'seed':614,'tileMetres':190,'dimension':size,'channels':['photo phase X','photo phase Y','rock bed tone'],'sourceSHA':game.digest(folder/'SM_W14_MotherRock.fbx'),
          'baseline':str(integrated/'review.json'),'regions1080':{'frontWall':[134,366,344,592],'frontApron':[1480,790,1780,1000]},
          'acceptance':'Full normal approach: quiet, interrupted bedding; fewer regular pebble rows; no broad obvious tile grid, streaky smears, or a seam across differently oriented planes. Check berth lighting and fixed camera. Reject if it just blurs the grain.'}
    if photo:plan.update(photographicMidscale={'source':str(path),'sha256':game.digest(path),'mainPeriodMetres':190/np.sqrt(10),'secondaryPeriodMetres':190/np.sqrt(20)})
    game.write(out/'plan.json',plan)

def editor(phase):
    game.guard.idle(game.host)
    script=Path(__file__).with_name('rock_fabric_asset.py')
    args=[str(game.engine/'UnrealEditor-Cmd.exe'),game.project,'-run=pythonscript','-script='+str(script),*game.guard.FLAGS]
    env=dict(os.environ,WF_CAVERN613_LAB=str(game.lab),WF_CAVERN_PHASE=phase,WF_CAVERN_FABRIC_PHOTO=str(int(photo)),WAYFARER_COMMANDLET='1')
    with reserve('texture'):
        game.run_tool(args,game.host,phase,out,env)

def prepare():
    make_map()
    # Only the already-isolated host slot is staged for cook. Refuse to overwrite a previous recovery copy.
    backup=out/'baseline-host-MI_CavernNatural.uasset'
    if backup.exists():
        assert game.digest(original)==game.digest(backup), 'Private host instance differs from its saved baseline; inspect before staging.'
    else:shutil.copyfile(original,backup)
    try:
        editor('stage')
        editor('reopen')
        info=game.read(folder/'asset.json')
        game.write(out/'asset.json',info)
        table=game.read(folder/'bundle/assembly.json')
        cuts=game.read(folder.parent/'rock-joint/check-join.json')
        suffix='Photo' if photo else ''
        game.bundle(out,Path(info['asset'][6:]),'RockStation614Fabric'+suffix+'Cook',assembly=table,extra_assets=[
            *(row['asset'] for row in cuts.values()),private+'/M_CavernFabric'+suffix,private+'/T_CavernFabric'+suffix])
    finally:
        if game.digest(original)!=game.digest(backup):shutil.copyfile(backup,original)
    assert game.digest(original)==game.digest(backup)
    assert (folder/'bundle/assembly.json').read_bytes()==(out/'bundle/assembly.json').read_bytes()
    game.write(out/'restore.json',{'hostRestored':True,'hostInstanceSHA':game.digest(original),'assemblyIdentical':True,'testOnly':True})

def capture(height):
    binary=integrated/'build'/game.exe.name
    assert game.digest(binary)==game.read(integrated/'build/build.json')['sha']
    assert game.read(out/'restore.json')['hostRestored']
    game.capture('Cavern613',binary=binary,folder=out/str(height),bundle_dir=out/'bundle',height=height)

if __name__=='__main__':
    observe_stop_request()
    if '--photo' in sys.argv:
        photo=True
        out=out/'photo'
    {'prepare':prepare,'720':lambda:capture(720),'1080':lambda:capture(1080)}[sys.argv[1]]()
