"""Cook the local forming sample with the released asset identity in the isolated host."""
import os
import shutil
from pathlib import Path

from candidate_review import game, observe_stop_request
from Workflow.resource_budget import reserve
from bin_shell_bead import out


def cook():
    evidence=game.lab/'Automation/Evidence'
    source=game.read(out/'admission.json')
    assert game.digest(Path(source['fbx']))==source['sha256']
    stock=game.read(evidence/'OreBin611/asset-installation.json')
    formal=Path(stock['privateAsset'])
    asset=game.host/formal.relative_to(game.lab)
    assert asset.stat().st_nlink==1 and game.digest(asset)==game.digest(formal)==stock['assetSHA256']
    release=game.read(evidence/'YardBoom701/normal-r2/packaged-world/review.json')['actual']
    assert game.digest(Path(release['path']))==release['sha256']
    table=game.read(Path(release['path']))
    backup=out/'host-original.uasset'
    game.guard.idle(game.host)
    assert not backup.exists()
    (out/'native').mkdir(exist_ok=True)
    # os.rename fails if the destination already exists on Windows. Restore even on failed cook.
    asset.rename(backup)
    try:
        for phase in ('create','reopen'):
            env=dict(os.environ,WF611_LAB=str(game.lab),WF611_PHASE=phase,WF711_BIN_BEAD='1',WAYFARER_COMMANDLET='1')
            script=game.lab/'Tools/OreBin611/native.py'
            with reserve('texture'):
                game.run_tool([str(game.engine/'UnrealEditor-Cmd.exe'),game.project,'-run=pythonscript',
                               '-script='+str(script),*game.guard.FLAGS],game.host,phase,out,env)
        native=game.read(out/'native/reopen.json')
        assert native['passed'] and native==game.read(out/'native/create.json')
        game.write(out/'asset.json',dict(asset=native['asset'],meshInput=source['sha256']))
        shutil.copy2(asset,out/'formed.uasset')
        game.bundle(out,Path(native['asset'][6:]),'Feeder711BinShellCook',assembly=table)
    finally:
        assert game.digest(backup)==stock['assetSHA256']
        os.replace(backup,asset)
        assert game.digest(asset)==game.digest(formal)==stock['assetSHA256']


def main():
    observe_stop_request()
    if not (out/'bundle/files.json').exists():cook()
    release=game.read(game.lab/'Automation/Evidence/YardBoom701/normal-r2/static.json')
    binary=Path(release['exe'])
    assert game.digest(binary)==release['hashes'][game.exe.as_posix()]
    for h in (720,1080):
        folder=out/str(h)
        if not (folder/'captures.json').exists():
            game.capture('Cavern615',binary=binary,folder=folder,bundle_dir=out/'bundle',height=h,base_version=701)
        base=game.lab/f'Automation/Evidence/Bench706/baseline/{h}'
        receipts=[game.read(d/'captures.json') for d in (base,folder)]
        frames=[next(s for s in r['samples'] if s['file']=='berth-wide.png') for r in receipts]
        assert all(frames[0][key]==frames[1][key] for key in ('siteCameraCm','rotation','siteRoot','exposure','fov'))
        assert receipts[0]['clientSha256']==receipts[1]['clientSha256']==game.digest(binary)
        assert all(game.digest(d/'berth-wide.png')==r['images']['berth-wide.png'] for d,r in zip((base,folder),receipts))
    compare()


def compare():
    import numpy as np
    from PIL import Image, ImageDraw, ImageFont
    evidence=game.lab/'Automation/Evidence'
    result={}
    for height in (720,1080):
        baseline=evidence/f'Bench706/baseline/{height}/berth-wide.png'
        trial=out/str(height)/'berth-wide.png'
        original,formed=(Image.open(p).convert('RGB') for p in (baseline,trial))
        # Right-hand sector, clear of the cage ladder, below the roof edge.
        box=tuple(round(x*height/720) for x in (964,535,1279,713))
        crops=[im.crop(box) for im in (original,formed)]
        board=Image.new('RGB',(crops[0].width*2+18,crops[0].height+32),'#20282b')
        text=ImageDraw.Draw(board);font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',16)
        for i,(im,title) in enumerate(zip(crops,('现装仓壁','压筋样件'))):
            x=6+i*(im.width+6);board.paste(im,(x,28));text.text((x,4),title,font=font,fill='white')
        board.save(out/f'pair-{height}.png')
        difference=np.array(crops[1].convert('L'),dtype=int)-np.array(crops[0].convert('L'),dtype=int)
        result[height]=dict(baselineSHA=game.digest(baseline),candidateSHA=game.digest(trial),crop=box,
            brighterOver12=int((difference>12).sum()),darkerOver12=int((difference< -12).sum()))
    game.write(out/'comparison.json',result)

if __name__=='__main__':
    main()
