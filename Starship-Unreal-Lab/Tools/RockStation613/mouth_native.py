"""Mount only the temporary gray mouth on the released MAIN619 voyage."""
import os
import sys
from pathlib import Path

import numpy as np
from candidate_review import game,observe_stop_request
from candidate_space import sweep_poses,xyz
from continuous_mouth import DATA,EV,work,released
from Workflow.resource_budget import reserve

asset='/Game/World428/Mouth620/SM_NorthMouthBench'


def prepare(work=work,asset=asset,variant='bench'):
    v,f=[],[]
    for line in (work/'NorthMouth.obj').read_text('ascii').splitlines():
        words=line.split()
        if words[0]=='v':
            v.append([float(n)*100 for n in words[1:]])
        if words[0]=='f':
            f.append([int(n)-1 for n in words[1:]])
    assert len(f)==game.read(work/'geometry.json')['triangles']
    game.write(work/'shape.json',dict(asset=asset,material='/Engine/BasicShapes/BasicShapeMaterial',
        siteVerticesCm=v,outwardTriangles=f))
    swept={}
    for label,src in [('K01',released/'phase-108.json'),('C03',EV/'RockStation614/snowowl/720/phase-108.json')]:
        d=game.read(src)['presentationMetrics']
        r=sweep_poses(np.asarray(v)[f],d['track'],[xyz(d[k]) for k in ('hullMin','hullMax')])
        assert all(r['segments'].values()) and not r['startsInside'] and not r['conservativeBoxHits']
        swept[label]=dict(source=game.digest(src),**r)
    game.write(work/'ship-clearance.json',swept)
    if not (work/'asset.json').exists():
        args=[str(game.engine/'UnrealEditor-Cmd.exe'),game.project,'-run=pythonscript',
              '-script='+str(Path(__file__).with_name('extraction_asset.py')),*game.guard.FLAGS]
        game.guard.idle(game.host)
        with reserve('texture'):
            game.run_tool(args,game.host,'gray-import',work,dict(os.environ,WF_CAVERN613_LAB=str(game.lab),
                WF_MOUTH620='1' if variant=='bench' else variant,WAYFARER_COMMANDLET='1'))
    info=game.read(work/'asset.json')
    assert game.digest(work/'shape.json')==info['sourceSHA'] and info['collisionTrianglesEnabled'] is False
    receipt=game.read(EV/'Gantry618/desktop-installation.json')
    assert game.digest(DATA)==receipt['installedAssemblySHA']
    table=game.read(DATA)
    table['pieces'].append(dict(id='belt_mine/mouth620/gray',site='belt_mine',asset=asset,forcedLod=1,scale=1,
        locationUeCm=[0,0,0],xAxisUe=[0,-1,0],yAxisUe=[1,0,0],zAxisUe=[0,0,1],boundsUeCm=info['boundsCm']))
    table['instances']=len(table['pieces'])
    if not (work/'bundle/files.json').exists():
        cook={'bench':'Mouth620BenchCook','fracture':'Rim621FractureCook','gallery':'Mouth622GalleryCook'}
        game.bundle(work,Path(asset[6:]),cook[variant],assembly=table)


if __name__=='__main__':
    observe_stop_request()
    variant=sys.argv[2].removeprefix('--') if len(sys.argv)>2 else 'bench'
    if variant=='fracture':
        work=EV/'Rim621/fracture'
        asset='/Game/World428/Mouth621/SM_NorthMouthFracture'
    elif variant=='gallery':
        work=EV/'Transfer622/clear'
        asset='/Game/World428/Mouth622/SM_NorthMouthGallery'
        assert game.read(work/'gallery-clearance.json')['intersectionAfterM3']==0
    else:
        assert variant=='bench'
    if sys.argv[1]=='prepare':
        prepare(work,asset,variant)
    else:
        height=int(sys.argv[1])
        binary=Path(game.read(EV/'Gantry618/normal/static.json')['exe'])
        game.capture('Cavern615',binary=binary,folder=work/str(height),bundle_dir=work/'bundle',height=height,base_version=619)
