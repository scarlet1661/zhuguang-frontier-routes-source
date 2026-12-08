"""Compare the existing 264-face roof-edge rail as a separate visual piece in MAIN723."""
import os
import sys
from pathlib import Path

from PIL import Image

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'UI298'))
import release
from candidate_review import game, observe_stop_request
from mouth624_review import same_view
from Workflow.resource_budget import reserve


def main():
    observe_stop_request()
    ev=game.lab/'Automation/Evidence'
    src=ev/'BinBridge637/ladder-exit-rail'
    out=src/'private'
    out.mkdir(exist_ok=True)
    asset='/Game/World428/RoofRail/SM_ExitRails'
    args=[str(game.engine/'UnrealEditor-Cmd.exe'),game.project,'-run=pythonscript',
          '-script='+str(Path(__file__).with_name('bin_bridge_asset.py')),*game.guard.FLAGS]
    for phase in ('create','reopen'):
        if not (out/(phase+'.json')).exists():
            with reserve('texture'):
                game.guard.idle(game.host)
                game.run_tool(args,game.host,phase,out,dict(os.environ,WF637_LAB=str(game.lab),
                              WF637_PHASE=phase,WF_ROOF_RAIL_ONLY='1',WAYFARER_COMMANDLET='1'))
    mesh=game.read(out/'reopen.json')
    assert mesh==game.read(out/'create.json') and mesh['asset']==asset and mesh['counts']==[264]
    assert mesh['objSHA']==game.digest(src/'bin011-exit-rails.obj')
    assert not mesh['collisionTriangles'] and mesh['simpleColliders']==0
    assert mesh['materials']==game.read(ev/'Access698/mine/reopen.json')['materials']
    game.write(out/'asset.json',dict(mesh,cookSinglePackageNoRefs=True))
    assembly=game.read(game.lab/'Content/World428/Data/assembly.json')
    ladder,=[r for r in assembly['pieces'] if r['id']=='belt_mine/ladder691']
    assert ladder['locationUeCm']==[0,0,0] and ladder['scale']==1
    rail=dict(ladder,id='belt_mine/roofExitRails',asset=asset,boundsUeCm=mesh['boundsCm'])
    assembly['pieces'].append(rail)
    assembly['instances']=len(assembly['pieces'])
    if not (out/'bundle/files.json').exists():
        game.bundle(out,Path(asset[6:]),'RoofRailPrivateCook',assembly=assembly,container_name='RoofExitRails_7_P')
    assert game.read(out/'bundle/assembly.json')==assembly
    refs=[]
    seed=ev/'BerthContact641/terminal/shipping/720/crew-seed.json'
    for name in ('stock','rails'):
        target=out/name
        if not (target/'captures.json').exists():
            game.capture('Cavern615',folder=target,height=720,base_version=723,seed=seed,
                         bundle_dir=out/'bundle' if name=='rails' else None,base_content_only=name=='stock')
        phase=game.read(target/'phase-108.json')
        assert phase['actualPackagedClient'] and phase['passed'] and not phase['personalSaveAccessed']
        assert phase['presentationMetrics']['reason']=='returned to hub'
        refs.append(next(r for r in phase['presentationMetrics']['samples'] if r['file']=='berth-wide.png'))
    same_view(*refs)
    box=(815,426,1072,565)
    board=Image.new('RGB',(2*(box[2]-box[0]),box[3]-box[1]))
    for i,name in enumerate(('stock','rails')):
        img=out/name/'berth-wide.png'
        assert game.digest(img)==game.read(img.parent/'captures.json')['images'][img.name]
        with Image.open(img) as im:
            board.paste(im.crop(box),(i*(box[2]-box[0]),0))
    board.save(out/'paired-720.png')
    print(out/'paired-720.png')


if __name__=='__main__':
    main()
