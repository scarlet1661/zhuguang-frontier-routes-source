"""Isolated face of the unfinished cut at the blind end of the north drift."""
import os
import sys
from pathlib import Path

import numpy as np
from candidate_review import game, observe_stop_request
from launch_channel import folder, unpack
from Workflow.resource_budget import reserve

out = game.lab / 'Automation/Evidence/CutFace616'
released = game.lab / 'Automation/Evidence/Cavern615'
asset = '/Game/World428/CutFace616/SM_ExtractionBench'


def prepare():
    out.mkdir(parents=True, exist_ok=True)
    source = folder / 'SM_W14_MotherRock.fbx'
    assert game.digest(source) == game.read(released/'assets/verified.json')['fbx']
    model = unpack(source)
    rock = model['tris'][:, :, [1, 0, 2]] / 100
    wall = (model['slots'] == 1) & (abs(rock[:, :, 1] - 194).max(1) < .002)
    assert wall.sum() == 16
    # Five sections along the extraction face. A low, long bench terminates beside
    # the unworked western shoulder. The sole and back extend into existing rock.
    sections = [
        (-119.9, 191.1, 4.8, 192.4, 13.0),
        (-115.0, 184.4, 7.6, 189.8, 19.8),
        (-111.0, 184.2, 8.0, 190.1, 19.4),
        (-104.2, 185.7, 8.6, 192.5, 15.3),
        (-95.6, 189.2, 8.4, 193.0, 10.5),
    ]
    vertices, faces = [], []
    for x, toe, bench, upper, crown in sections:
        # This is the remaining solid rock. The horizontal cut broadens on its
        # east end while the upper remnant dwindles. No repeated stairs.
        vertices.extend([[x,194.4,-1.45], [x,toe,-1.45], [x,toe+.55,bench-.65],
                         [x,toe+1.1,bench], [x,upper,bench+.25], [x,upper+.45,crown-.55],
                         [x,upper+.9,crown], [x,194.4,crown+.12]])
    width = 8
    for i in range(len(sections)-1):
        for j in range(width):
            a=i*width+j; b=i*width+(j+1)%width
            faces.extend([[a,b,a+width],[b,b+width,a+width]])
    # Each cap is a stepped polygon. A fan from the bottom back crosses the
    # inset shelf; tessellate the two cross-section slabs separately.
    for side in (0,(len(sections)-1)*width):
        profile=np.array(vertices[side:side+width])[:,1:]
        # Ear clipping preserves the inward corner at the top of the first bench.
        active=list(range(width))
        def turn(a,b,c):
            ab=profile[b]-profile[a]; ac=profile[c]-profile[a]
            return float(ab[0]*ac[1]-ab[1]*ac[0])
        while len(active)>2:
            for i,b in enumerate(active):
                a,c=active[i-1],active[(i+1)%len(active)]
                if turn(a,b,c)>=-1e-8:continue
                if any(max(turn(a,b,p),turn(b,c,p),turn(c,a,p))<=1e-8 for p in active if p not in (a,b,c)):continue
                cap=[side+a,side+b,side+c]
                faces.append(cap[::-1] if side==0 else cap)
                active.pop(i)
                break
            else:raise ValueError('Invalid end profile')
    v=np.asarray(vertices); f=np.asarray(faces)
    edges=np.concatenate([f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]])
    assert sorted(map(tuple,edges))==sorted(map(tuple,edges[:,::-1]))
    tri=v[f]; volume=np.sum(tri[:,0]*np.cross(tri[:,1],tri[:,2]))/6
    if volume<0:f=f[:,::-1]
    assert abs(volume)>1000 and v[:,1].min()>180
    # Verify the back and sole actually touch the frozen working face and floor.
    from site_checks import hits
    contact=[]
    for x,toe,bench,upper,crown in sections:
        back=hits(rock,[x,193.,bench/2],np.array([0.,1.,0.]))
        back_y=193.+min(back)
        floors=[2-min(hits(rock,[x,y,2],np.array([0.,0.,-1.]))) for y in (toe,(toe+194)/2,193.8)]
        assert 193.99<back_y<194.01 and min(floors)>-1.45 and max(floors)<1
        contact.append([x,round(float(194.4-back_y),3),round(float(min(floors)+1.45),3)])
    game.write(out/'shape.json',dict(base=game.digest(source),asset=asset,siteVerticesCm=(v*100).round(4).tolist(),
               outwardTriangles=f.tolist(),material='/Game/World428/RockStation613/MI_CavernCut',
               volumeM3=abs(float(volume)),contactXBackFloorM=contact,wallFaceIds=np.flatnonzero(wall).tolist()))


def cook():
    native=out/'asset.json'
    if not native.exists():
        game.guard.idle(game.host)
        with reserve('texture'):
            game.run_tool([str(game.engine/'UnrealEditor-Cmd.exe'),game.project,'-run=pythonscript',
                '-script='+str(Path(__file__).with_name('extraction_asset.py')),*game.guard.FLAGS],
                game.host,'import',out,dict(os.environ,WF_CAVERN613_LAB=str(game.lab),WAYFARER_COMMANDLET='1'))
    table=game.read(released/'assembly-candidate.json')
    assert len(table['pieces'])==table['instances'] and not any(p['asset']==asset for p in table['pieces'])
    row=dict(id='belt_mine/extraction616/bench',site='belt_mine',asset=asset,forcedLod=1,scale=1,
        locationUeCm=[0,0,0],xAxisUe=[0,-1,0],yAxisUe=[1,0,0],zAxisUe=[0,0,1],
        boundsUeCm=game.read(native)['boundsCm'])
    table['pieces'].append(row)
    table['instances']=len(table['pieces'])
    game.bundle(out,Path(asset[6:]),'CutFace616Cook',assembly=table)


if __name__=='__main__':
    observe_stop_request()
    action=sys.argv[1]
    if action=='prepare':prepare()
    elif action=='cook':cook()
    else:
        height=int(action)
        game.capture('Cavern615',binary=Path(game.read(released/'normal/static.json')['exe']),
                     folder=out/str(height),bundle_dir=out/'bundle',height=height,base_version=615)
