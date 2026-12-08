"""Measure the isolated change in the player's frame and against both recorded ship hulls."""
import sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from extraction_face import out, released, game, folder, unpack
from candidate_space import sweep_poses
from north_drift import source_file,triangles,xyz
from drift_views import render
from views import equipment


def projected():
    s=game.read(out/'shape.json')
    points=np.asarray(s['siteVerticesCm'])
    patch=points[np.asarray(s['outwardTriangles'])]
    clear={}
    inputs={'K01':released/'terminal/shipping/720/phase-108.json',
            'C03':game.lab/'Automation/Evidence/RockStation614/snowowl/720/phase-108.json'}
    for ship,src in inputs.items():
        report=game.read(src)['presentationMetrics']
        sweep=sweep_poses(patch,report['track'],[xyz(report[k]) for k in ('hullMin','hullMax')])
        assert all(sweep['segments'].values()) and not sweep['startsInside'] and not sweep['conservativeBoxHits']
        clear[ship]=dict(source=str(src),sha256=game.digest(src),sweep=sweep)
    game.write(out/'recorded-clearance.json',clear)
    cam=game.read(inputs['K01'])['presentationMetrics']['samples'][-1]
    assert cam['file']=='berth-wide.png'
    geometry={'shell':unpack(folder/'SM_W14_MotherRock.fbx')['tris'][:,:,[1,0,2]]/100}
    for row in game.read(released/'assembly-candidate.json')['pieces']:
        if row['site']!='belt_mine' or '/foundation' in row['id']:continue
        name=row['id'].split('belt_mine/')[-1]
        if name in ('006','007'):
            p=folder.parent/'rock-joint'/('Visual-'+row['asset'].split('/')[-1]+'.json')
            geometry[name]=np.asarray(game.read(p))/100
        else:geometry[name]=triangles(row,source_file(row))
    geometry['berth']=next(t for n,t,c in equipment() if n=='berth')
    geometry['cut']=patch/100
    _,ids=render(geometry,cam,face_ids_for='cut')
    mask=Image.fromarray((ids>0).astype('uint8')*255)
    assert mask.getbbox()
    mask.save(out/'predicted-bench-mask-720.png')
    game.write(out/'projected.json',dict(pixels=int(np.count_nonzero(ids)),boundsPx=mask.getbbox(),
        description='Site mesh projection with equipment and rock occlusion, before HUD and vessel. Not a GPU visibility query.'))


def compare(height):
    n=out/str(height)
    root=released/f'terminal/shipping/{height}'
    assert game.read(out/'bundle/files.json')
    r=game.read(n/'phase-108.json')['presentationMetrics']
    assert all(r[k] for k in ('passed','arrived','photoSurface','manualAndResume')) and r['reason']=='returned to hub'
    assert game.read(n/'captures.json')['clientSha256']==game.read(released/'normal/plan.json')['normalExecutableSHA']
    pair=[next(v for v in q['samples'] if v['file']=='berth-wide.png') for q in
          [game.read(root/'phase-108.json')['presentationMetrics'],r]]
    assert pair[0]['fov']==pair[1]['fov'] and pair[0]['exposure']==pair[1]['exposure']
    assert np.allclose(xyz(pair[0]['siteCameraCm']),xyz(pair[1]['siteCameraCm']),rtol=0,atol=.02)
    assert np.allclose(xyz(pair[0]['rotation']),xyz(pair[1]['rotation']),rtol=0,atol=.001)
    old,new=[Image.open(p/'berth-wide.png').convert('RGB') for p in (root,n)]
    assert old.size==new.size==(height*16//9,height)
    mask=Image.open(out/'predicted-bench-mask-720.png').resize(old.size,Image.Resampling.NEAREST)
    area=np.asarray(mask)>0
    a,b=[np.asarray(im,dtype=np.float32) for im in (old,new)]
    delta=np.abs(a-b).max(2)
    x,y,X,Y=mask.getbbox()
    stats=dict(height=height,baseline=game.digest(root/'berth-wide.png'),candidate=game.digest(n/'berth-wide.png'),
        rect=[x,y,X,Y],predictedPixels=int(area.sum()),over6in=int((delta[area]>6).sum()),
        over12in=int((delta[area]>12).sum()),over12outside=int((delta[~area]>12).sum()),
        medianMaxChannelDelta=float(np.median(delta[area])),p90=float(np.percentile(delta[area],90)))
    game.write(n/'comparison.json',stats)
    font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',25)
    w,h=old.size; head=45
    board=Image.new('RGB',(w*2,h+head),'#161d25')
    pen=ImageDraw.Draw(board)
    for i,(im,title) in enumerate([(old,'现装平直工作面'),(new,'隔离样段 · 保留上下两层采切面')]):
        board.paste(im,(i*w,head))
        pen.text((i*w+12,5),title,font=font,fill='#faf3e8')
    board.save(n/'berth-compare.jpg',quality=94)
    print(stats)

if __name__=='__main__':
    if sys.argv[1]=='scope':projected()
    else:compare(int(sys.argv[1]))
