"""Compare E711-03 with the already cooked box-UV feeder using the same isolated client."""
import os
import shutil
from pathlib import Path

import feeder711 as feeder
from candidate_review import game, observe_stop_request
from Workflow.resource_budget import reserve

base=feeder.out
out=base/'uv'
baseline_sha='bf5a149c04504e6d6afff63dd8f0a3d364981905525711b563928cac945cd95d'
mesh=game.host/'Content'/(feeder.asset[6:]+'.uasset')


def cook():
    package=feeder.family/'uv-north-wall-feeder-p0'
    spec=game.read(base/'input.json')
    uvfile=package/'data/uv0.json'
    deliver=game.read(feeder.family/'handoff-main711-e03-feeder-uv.json')['deliver']
    assert deliver['sha256sums']==game.digest(package/'SHA256SUMS.txt')
    assert game.digest(uvfile)==deliver['uv0']['sha256']
    spec.update(uv0=dict(path=str(uvfile),sha256=deliver['uv0']['sha256']),hostBaselineSHA=baseline_sha)
    game.write(out/'input.json',spec)
    game.guard.idle(game.host)
    assert mesh.stat().st_nlink==1 and game.digest(mesh)==baseline_sha
    backup=out/'box-uv.uasset'
    if not backup.exists():shutil.copy2(mesh,backup)
    assert game.digest(backup)==baseline_sha
    try:
        for phase in ('create','reopen'):
            script=Path(feeder.__file__).with_name('bin_bridge_asset.py')
            with reserve('texture'):
                game.run_tool([str(game.engine/'UnrealEditor-Cmd.exe'),game.project,'-run=pythonscript','-script='+str(script),*game.guard.FLAGS],
                              game.host,phase,out,dict(os.environ,WF637_LAB=str(game.lab),WF637_PHASE=phase,WF711_FEEDER='1',WF711_ATLAS='1',WAYFARER_COMMANDLET='1'))
            assert game.read(out/(phase+'.json'))==game.read(base/'asset.json')
        game.write(out/'asset.json',game.read(out/'reopen.json'))
        shutil.copy2(mesh,out/'atlas.uasset')
        game.bundle(out,Path(feeder.asset[6:]),'Feeder711AtlasCook',assembly=game.read(base/'assembly-candidate.json'))
    finally:
        game.guard.idle(game.host)
        if game.digest(mesh)!=baseline_sha:
            restore=mesh.with_suffix('.restore')
            shutil.copy2(backup,restore)
            os.replace(restore,mesh)
        assert game.digest(mesh)==baseline_sha


def main():
    observe_stop_request()
    out.mkdir(exist_ok=True)
    if not (out/'bundle/files.json').exists():cook()
    info=game.read(base/'build.json')
    binary=base/info['binary']
    assert info['testOnly'] and game.digest(binary)==info['sha256']
    for height in (720,1080):
        folder=out/str(height)
        if not (folder/'captures.json').exists():
            game.capture('Cavern615',folder=folder,bundle_dir=out/'bundle',binary=binary,height=height,base_version=701)
        before,after=(game.read(d/str(height)/'captures.json') for d in (base,out))
        assert before['clientSha256']==after['clientSha256']==info['sha256']
        name='berth-wide.png'
        rows=[next(s for s in r['samples'] if s['file']==name) for r in (before,after)]
        assert all(rows[0][k]==rows[1][k] for k in ('siteCameraCm','rotation','siteRoot','phase','fov','exposure'))
        assert all(game.digest(d/str(height)/name)==r['images'][name] for d,r in ((base,before),(out,after)))
    import feeder711_edges
    feeder711_edges.main(out)
    comparison()


def comparison():
    from PIL import Image, ImageDraw, ImageFont
    import numpy as np
    board=Image.new('RGB',(664,272),(25,28,30))
    pen=ImageDraw.Draw(board)
    font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',15)
    measurements={}
    old_edges,new_edges=(game.read(folder/'edge-readback.json')['measurements'] for folder in (base,out))
    for row,height in enumerate((720,1080)):
        box=tuple(round(v*height/720) for v in (715,144,925,222))
        frames=[]
        for col,(folder,label) in enumerate(((base,'原灰模'),(out,'分部件取样'))):
            xy=(8+328*col,4+118*row)
            pen.text(xy,f'{height}p　{label}',font=font,fill='white')
            with Image.open(folder/str(height)/'berth-wide.png') as image:
                board.paste(image.crop(box),(xy[0],xy[1]+26))
                frames.append(np.array(image.convert('RGB'),dtype=np.int16))
        diff=np.abs(frames[1]-frames[0]).max(2)
        rects={}
        for name,coords in {'machine':(754,158,865,214),'nearbyRock':(862,163,903,210)}.items():
            x,y,X,Y=(round(v*height/720) for v in coords)
            a=diff[y:Y,x:X]
            rects[name]=dict(pixels=a.size,changedOver6=int((a>6).sum()))
        old,new=(r[str(height)] for r in (old_edges,new_edges))
        assert (old['sha'],new['sha'])==tuple(game.digest(d/str(height)/'berth-wide.png') for d in (base,out))
        measurements[height]=dict(before=old,after=new,comparedRegions=rects)
    board.save(out/'uv-crops.png')
    game.write(out/'comparison.json',dict(sameCameraAndExposure=True,measurements=measurements))


if __name__=='__main__':main()
