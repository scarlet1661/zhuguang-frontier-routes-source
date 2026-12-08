"""Build only the normal Shipping executable, reusing the MAIN668 cooked assets."""
import os
import shutil
import sys
from pathlib import Path

lab=Path(__file__).resolve().parents[2]
evidence=lab/'Automation/Evidence'
out=evidence/'Beacon671/r2'


def build(destination=out, base_version=668, *, isolated_sources=None, include_symbols=False):
    sys.path.insert(0,str(lab/'Tools'))
    from Build516 import benchmark as b
    from Workflow.resource_budget import check_ubt_trace_access
    assert not (lab/'Automation/stop-shipping-acceptance').exists()
    out=destination
    out.mkdir(parents=True,exist_ok=True)
    b.release.OUT=out/'build'
    b.release.DEST=out/'unused-package'
    project=b.H/'WayfarerCandidate.uproject'
    args=[str(b.DOTNET),str(b.ENGINE/'Binaries/DotNET/UnrealBuildTool/UnrealBuildTool.dll'),
          'WayfarerCandidate','Win64','Shipping','-Project='+str(project),'-NoHotReload','-NoXGE','-NoUBA',
          '-MaxParallelActions=8','-log='+str(out/'ubt.log')]
    check_ubt_trace_access(args)
    with b.release.staged_inputs(base_version, isolated_sources=isolated_sources) as sources:
        assert b.g.hidden(args,b.H,dict(os.environ,DOTNET_CLI_TELEMETRY_OPTOUT='1'),'shipping',out)==0
        exe=b.H/'Binaries/Win64/WayfarerCandidate-Win64-Shipping.exe'
        shutil.copy2(exe,out/exe.name)
        if include_symbols:
            pdb=exe.with_suffix('.pdb')
            shutil.copy2(pdb,out/pdb.name)
    b.release.write(out/'build.json',dict(binary=exe.name,sha256=b.release.sha(out/exe.name),
        baseContent=base_version,sourceHashes=sources,ordinarySources=True,hostRestored=True))


def capture(height,scale):
    from review666 import game,seed
    from candidate_review import observe_stop_request
    observe_stop_request()
    record=game.read(out/'build.json')
    binary=out/record['binary']
    assert record['hostRestored'] and game.digest(binary)==record['sha256']
    game.capture('Beacon666',folder=out/f'scale{scale}-{height}',height=height,base_version=668,
                 binary=binary,base_content_only=True,seed=seed,view_distance_scale=scale)


def review(height,scale):
    from review666 import game
    from beacon666_compare import main
    folder=out/f'scale{scale}-{height}'
    main(height,folder)
    receipt=game.read(folder/'captures.json')
    assert receipt['clientSha256']==game.read(out/'build.json')['sha256']
    original=game.read(evidence/f'Beacon666/terminal/shipping/{height}/lamp-review.json')
    measured=game.read(folder/'lamp-review.json')
    assert len(measured)==len(original)==6
    shot=game.read(folder/'phase-108.json')['presentationMetrics']['samples']
    previous=game.read(evidence/f'Beacon666/terminal/shipping/{height}/phase-108.json')['presentationMetrics']['samples']
    for a,b in zip(shot,previous,strict=True):
        assert all(a[k]==b[k] for k in ('file','siteCameraCm','siteRoot','rotation','fov','exposure'))
    for row,base in zip(measured,original,strict=True):
        assert (row['frame'],row['lamp'])==(base['frame'],base['lamp'])
        stock,actual=row['orangePixels']
        if row['frame']=='mouth.png':
            assert 0<actual<stock and abs(actual-base['orangePixels'][1])<=max(4,stock*.025),row
        else:
            assert abs(actual-stock)<=2,row
    game.write(folder/'distance-review.json',dict(passed=True,scale=scale,height=height,
        executableSHA=receipt['clientSha256'],observations=measured))
    if height==720 and scale==10:
        from PIL import Image,ImageDraw,ImageFont
        board=Image.new('RGB',(615,190),'#182129')
        draw=ImageDraw.Draw(board)
        font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',16)
        for i,label in enumerate(('高视距修正前','高视距修正后','同机位原灯')):
            draw.text((85+i*178,8),label,font=font,fill='white')
        prior=evidence/'Beacon666/scale10-720'
        for y,frame in ((45,'approach-near.png'),(120,'approach-far.png')):
            patch=next(row['rect'] for row in measured if row['frame']==frame and row['lamp'].endswith('05'))
            draw.text((5,y+8),'734 m' if y==45 else '2.04 km',font=font,fill='white')
            for i,path in enumerate((prior/frame,folder/frame,folder/frame.replace('.png','-stock.png'))):
                with Image.open(path) as im:
                    crop=im.crop(patch)
                    board.paste(crop.resize((3*crop.width,3*crop.height),Image.Resampling.NEAREST),(85+i*178,y))
        board.save(folder/'distance-comparison.png')


if __name__=='__main__':
    if sys.argv[1]=='build':build()
    elif sys.argv[1]=='review':review(int(sys.argv[2]),float(sys.argv[3]))
    else:capture(int(sys.argv[1]),float(sys.argv[2]))
