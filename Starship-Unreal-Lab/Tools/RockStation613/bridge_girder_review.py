"""Review the trial girder in a private asset-only patch for the MAIN713 binary."""
from pathlib import Path
import os
import shutil
import sys

if __name__=='__main__' and sys.argv[1:]==['observer']:
    sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'UI298'))
    import release  # Build host and editor tooling both contain a module named shipping.

from candidate_review import game, observe_stop_request
from Workflow.resource_budget import reserve

base=game.lab/'Automation/Evidence/BinBridge637'
out=base/'girder-profile'
slot=Path('World428/BinBridge637/SM_OreBinAccessBridgeEnds')
reference=game.lab/'Automation/Evidence/Notch713/normal'


def prepare():
    target=game.host/'Content'/slot.with_suffix('.uasset')
    installed=game.lab/'Content'/slot.with_suffix('.uasset')
    baseline=game.read(base/'ends/release-input.json')['meshSHA']
    assert target.stat().st_nlink==1 and game.digest(installed)==game.digest(target)==baseline
    game.guard.idle(game.host)
    candidate=out/target.name
    try:
        if candidate.exists():
            assert game.digest(candidate)==game.read(out/'candidate-file.json')['sha256']
            shutil.copy2(candidate,target)
        else:
            for phase in ('create','reopen'):
                args=[str(game.engine/'UnrealEditor-Cmd.exe'),game.project,'-run=pythonscript',
                      '-script='+str(Path(__file__).with_name('bin_bridge_asset.py')),*game.guard.FLAGS]
                with reserve('texture'):
                    game.run_tool(args,game.host,phase,out,dict(os.environ,WF637_LAB=str(game.lab),
                                  WF637_FINISH='ends',WF_BRIDGE_PROFILE='1',WF637_PHASE=phase,WAYFARER_COMMANDLET='1'))
                report=game.read(out/(phase+'.json'))
                original=game.read(base/'ends/reopen.json')
                for key in ('asset','boundsCm','materials','simpleColliders','collisionTriangles'):
                    assert report[key]==original[key], key
                assert report['counts']==[60,360,48] and report['objSHA']==game.digest(out/'bridge-profile.obj')
            shutil.copy2(target,candidate)
            game.write(out/'candidate-file.json',dict(sha256=game.digest(candidate),baselineSHA=baseline))
        game.write(out/'asset.json',game.read(out/'reopen.json'))
        if not (out/'bundle/files.json').exists():
            game.bundle(out,slot,'BinGirder713Cook',assets_only=True)
    finally:
        assert game.digest(installed)==baseline
        if game.digest(target)!=baseline:
            shutil.copy2(installed,target)
        assert game.digest(target)==baseline


def compile_observer():
    from notch713_release import archived
    from beacon_distance671 import build
    from Workflow import plan
    key='WayfarerRuntime/Private/WayfarerCavern613Audit.inl'
    folder=out/'observer'
    folder.mkdir(exist_ok=True)
    pinned=archived()
    original=game.lab/plan.SOURCE/key
    expected=game.read(reference/'static.json')['sourceHashes'].copy()
    assert game.digest(original)==expected[key]
    raw=original.read_bytes()
    target=b'GetNumTriangles()==420;'
    assert raw.count(target)==1
    candidate=folder/original.name
    candidate.write_bytes(raw.replace(target,b'GetNumTriangles()==468;'))
    pinned[key]=candidate
    expected[key]=game.digest(candidate)
    with reserve('build'):
        build(folder,713,isolated_sources=pinned)
    assert game.read(folder/'build.json')['sourceHashes']==expected


def capture(height):
    from PIL import Image
    import numpy as np
    root=out/'observer'/str(height)
    build=game.read(out/'observer/build.json')
    binary=out/'observer'/build['binary']
    assert build['hostRestored'] and game.digest(binary)==build['sha256']
    if not (root/'phase-108.json').exists():
        game.capture('Cavern615',binary=binary,folder=root,
                     bundle_dir=out/'bundle',height=height,base_version=713)
    old=reference/'shipping'/str(height)
    name='berth-wide.png'
    ref,trial=(game.read(d/'captures.json') for d in (old,root))
    assert ref['clientSha256']==game.read(reference/'acceptance-verified.json')['exeSHA256']
    assert trial['clientSha256']==build['sha256']
    for data,folder in ((ref,old),(trial,root)):
        assert game.digest(folder/name)==data['images'][name]
    a,b=(next(s for s in r['samples'] if s['file']==name) for r in (ref,trial))
    assert all(a[k]==b[k] for k in ('siteRoot','fov','exposure','phase','external','seated','body'))
    pose_delta={}
    for key,axes,precision in [('camera','XYZ',3),('siteCameraCm','XYZ',3),('rotation','PYR',6)]:
        def ticks(sample):
            parts=[field.split('=') for field in sample[key].split()]
            assert ''.join(axis for axis,_ in parts)==axes
            return [round(float(value)*10**precision) for _,value in parts]
        drift=max(abs(x-y) for x,y in zip(ticks(a),ticks(b)))
        assert drift<=1,(key,drift)  # One last printed digit, cm or degrees.
        pose_delta[key]=drift*10**(-precision)
    rect=game.read(out/'screen.json')['views'][str(height)]['crop']
    imgs=[Image.open(p/name).convert('RGB') for p in (old,root)]
    rgb=[np.asarray(i,dtype=np.int16) for i in imgs]
    diff=np.abs(rgb[1]-rgb[0]).max(2)
    x,y,X,Y=rect
    roi=diff[y:Y,x:X]
    control=diff[round(305*height/720):round(349*height/720),round(150*height/720):round(480*height/720)]
    game.write(root/'comparison.json',dict(originalSHA=ref['images'][name],candidateSHA=trial['images'][name],
               originalExe=ref['clientSha256'],observerExe=trial['clientSha256'],sameCameraAndExposure=True,poseDelta=pose_delta,rect=rect,
               midspanPixelsOver8=int((roi>8).sum()),controlPixelsOver8=int((control>8).sum())))
    board=Image.new('RGB',(X-x,2*(Y-y)+2))
    for n,img in enumerate(imgs): board.paste(img.crop(rect),(0,n*(Y-y+2)))
    board.save(root/'midspan-native-pixels.png')
    print(game.read(root/'comparison.json'))


if __name__=='__main__':
    observe_stop_request()
    if sys.argv[1]=='prepare':prepare()
    elif sys.argv[1]=='observer':compile_observer()
    else:capture(int(sys.argv[1]))
