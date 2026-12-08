"""One isolated eave support at the foreground bin, in bin-local metres."""
import os
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont
import dispatch_stack684 as study
from Workflow.resource_budget import reserve

game = study.game
out = study.ev/'BinCollar689'
asset = '/Game/World428/BinCollar689/SM_OreBinEave'


def build():
    source = game.read(study.ev/'Pickup675/material/spec.json')
    chips = {item['name']: item for item in source['chips']}
    faces = []

    def polygon(points, outward, finish):
        poly = np.array(points)
        for j in range(1, len(poly)-1):
            tri = poly[[0,j,j+1]]
            dot = np.cross(tri[1]-tri[0], tri[2]-tri[0]) @ outward
            assert abs(dot)>1e-7
            if dot<0:
                tri = tri[[0,2,1]]
            chip = chips[finish]
            faces.append(dict(points=tri.round(6).tolist(), slot=chip['slot'], uv=chip['centreUV'], part=finish))

    angles = np.arange(13)*np.pi/6
    ring = np.column_stack([np.cos(angles), np.sin(angles)])
    for a,b in zip(ring[:-1],ring[1:]):
        centre = (a+b)/2
        radial = centre/np.linalg.norm(centre)
        along = (b-a)/np.linalg.norm(b-a)
        def edge(radius,z):
            return [np.r_[a*radius,z],np.r_[b*radius,z]]
        # The upper return tucks under the existing roof overhang. The inner
        # edges extend 2 cm into the cylindrical wall, closing the junction.
        for ri,zi,ro,zo,nz,nr,finish in (
            (9.98,28.0,10.28,27.93,1,0,'metal'),
            (10.28,27.93,10.28,27.68,0,1,'shellplain'),
            (10.28,27.68,9.98,27.68,-1,0,'dark')):
            pts = edge(ri,zi)+edge(ro,zo)[::-1]
            polygon(pts,np.r_[radial*nr,nz],finish)
        # Triangular webs meet the flange underside and the actual flat wall
        # face (the apothem of this twelve-sided bin, not the corner radius).
        def gusset(t):
            return [np.r_[centre*10 + radial*d + along*t,z] for d,z in
                    ((-.02,26.93),(-.02,27.685),(.25,27.685))]
        p,q = np.array(gusset(-.07)),np.array(gusset(.07))
        polygon(p,np.r_[-along,0],'metal')
        polygon(q,np.r_[along,0],'metal')
        for i in range(3):
            j = (i+1)%3
            corners = [p[i],q[i],q[j],p[j]]
            polygon(corners,np.mean(corners,axis=0)-(p.mean(0)+q.mean(0))/2,'metal')
    return dict(asset=asset, materials=source['materials'],faces=faces)


def prepare():
    out.mkdir(exist_ok=True)
    spec = build()
    game.write(out/'spec.json',spec)
    script = Path(__file__).with_name('pickup_material_asset.py')
    for phase in ('create','reopen'):
        if (out/(phase+'.json')).exists():
            continue
        game.guard.idle(game.host)
        args=[str(game.engine/'UnrealEditor-Cmd.exe'),game.project,'-run=pythonscript','-script='+str(script),*game.guard.FLAGS]
        with reserve('texture'):
            game.run_tool(args,game.host,phase,out,dict(os.environ,WF676_LAB=str(game.lab),WF676_PHASE=phase,WF689_COLLAR='1',WAYFARER_COMMANDLET='1'))
    info=game.read(out/'reopen.json')
    assert info==game.read(out/'create.json')
    game.write(out/'asset.json',info)
    packed=game.read(study.base/'normal/packaged-world/review.json')['actual']
    assert game.digest(Path(packed['path']))==packed['sha256']
    table=game.read(Path(packed['path']))
    binrow=next(r for r in table['pieces'] if r['id']=='belt_mine/011')
    assert binrow['locationUeCm']==[7000,-9000,-215]
    loc=binrow['locationUeCm']
    bounds=np.array(info['boundsCm'])+loc
    row=dict(id='belt_mine/binCollar689',site='belt_mine',asset=asset,forcedLod=1,scale=1,
             xAxisUe=[0,-1,0],yAxisUe=[1,0,0],zAxisUe=[0,0,1],locationUeCm=loc,boundsUeCm=bounds.tolist())
    table['pieces'].append(row)
    table['instances']=len(table['pieces'])
    if not (out/'bundle/files.json').exists():
        game.bundle(out,Path(asset[6:]),'BinCollar689Cook',assembly=table)
    assert game.read(out/'bundle/assembly.json')==table


def compare(h):
    folder=out/'shipping'/str(h)
    refs=game.read(folder/'comparison.json')['images']['berth-wide.png']
    paths=[study.base/f'terminal/shipping/{h}/berth-wide.png',folder/'berth-wide.png']
    assert [game.digest(path) for path in paths]==refs
    pics=[Image.open(path).convert('RGB') for path in paths]
    rect=tuple(round(v*h/720) for v in (757,469,1280,686))
    tiles=[pic.crop(rect) for pic in pics]
    w,t=tiles[0].size
    board=Image.new('RGB',(w*2+12,t+34),'#182024')
    pen=ImageDraw.Draw(board)
    font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',17)
    for i,(pic,label) in enumerate(zip(tiles,('现装矿仓','隔离样段 · 环梁与托片'))):
        x=4+i*(w+4)
        board.paste(pic,(x,30))
        pen.text((x,4),label,font=font,fill='white')
    board.save(folder/'native-pair.png')
    diff=np.max(abs(np.asarray(tiles[0],dtype=int)-np.asarray(tiles[1],dtype=int)),axis=2)
    game.write(folder/'review-numbers.json',dict(srcSHA=refs,crop=rect,cropPixelsAbove12=int((diff>12).sum()),faces=len(build()['faces'])))


if __name__=='__main__':
    study.observe_stop_request()
    study.out,study.bundle=out,out/'bundle'
    if sys.argv[1]=='prepare':
        prepare()
    else:
        h=int(sys.argv[1])
        assert h in (720,1080)
        study.capture(h)
        compare(h)
