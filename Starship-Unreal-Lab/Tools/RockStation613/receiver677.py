"""Solid receiving sheets and four original bearings for the MAIN675 assembly."""
import os
from pathlib import Path
import sys
import numpy as np
from PIL import Image, ImageDraw
from pickup_material676 import base, e, game, observe_stop_request, reserve
from mouth624_review import same_view

out=e/'Pickup675/receiver'
asset='/Game/World428/Receiver677/SM_WorkfaceReceiver'


def prepare():
    out.mkdir(exist_ok=True,parents=True)
    study=game.read(e/'FeedPocket629/study.json')
    spec=game.read(e/'Pickup675/material/spec.json')
    swatches={c['name']:c for c in spec['chips']}
    faces=[]
    def quad(points, exterior, finish):
        verts=np.array(points)
        for ids in ([0,1,2],[0,2,3]):
            tri=verts[ids]
            n=np.cross(tri[1]-tri[0],tri[2]-tri[0])
            if n@exterior<0:
                tri=tri[[0,2,1]]
                n=-n
            assert n@exterior>0
            chip=swatches[finish]
            faces.append(dict(points=tri.tolist(),slot=chip['slot'],uv=chip['centreUV'],finish=finish,part=part))
    def ring(x,y,w,d,z):
        return np.array([[x+sx*w/2,y+sy*d/2,z] for sx,sy in ((-1,-1),(1,-1),(1,1),(-1,1))])
    def sides(lo,hi,sign,finish):
        for i in range(4):
            j=(i+1)%4
            direction=(lo[i]+lo[j])/2-lo.mean(0)
            quad([lo[i],lo[j],hi[j],hi[i]],direction*sign,finish)
    # Keep the original throat and mouth; 12 cm goes outward on every side.
    low=ring(-171,107,2.4,2,-1.7)
    high=ring(-171,107,8,5,1.4)
    outerlow=ring(-171,107,2.64,2.24,-1.7)
    outerhigh=ring(-171,107,8.24,5.24,1.4)
    part='innerBowl'
    sides(low,high,-1,'metal')
    part='outerBowl'
    sides(outerlow,outerhigh,1,'shellplain')
    part='rim'
    for inside,outside,z in ((high,outerhigh,1),(low,outerlow,-1)):
        for i in range(4):
            j=(i+1)%4
            quad([inside[i],inside[j],outside[j],outside[i]],[0,0,z],'metal')
    # Two cross sections of one U channel. There are no coincident side/bottom plates.
    def section(end):
        left,right=np.array(end)
        return np.array([left,right,right+[0,0,.65],right+[.12,0,.65],
                         right+[.12,0,-.12],left+[-.12,0,-.12],left+[-.12,0,.65],left+[0,0,.65]])
    part='chute'
    upper,lower=section(study['lip']),section(study['sill'])
    for i,(x,z,finish) in enumerate(((0,1,'metal'),(-1,0,'wear'),(0,1,'metal'),(1,0,'shellplain'),
                                      (0,-1,'shellplain'),(-1,0,'shellplain'),(0,1,'metal'),(1,0,'wear'))):
        j=(i+1)%8
        quad([upper[i],upper[j],lower[j],lower[i]],[x,0,z],finish)
    for end,sign in ((upper,1),(lower,-1)):
        # Triangulate end caps with all eight boundary vertices (avoid T junctions).
        for ids in ((0,1,4,5),(1,2,3,4),(5,6,7,0)):
            quad(end[list(ids)],[0,sign,0],'shellplain')
    part='legs'
    for x,y,z in study['feet'][:4]:
        top=-1.7+3.1*(3-1.2)/(4-1.2)
        a,b=ring(x,y,.45,.45,z-.12),ring(x,y,.45,.45,top)
        sides(a,b,1,'dark')
        quad(a,[0,0,-1],'dark')
        quad(b,[0,0,1],'dark')
    from collections import Counter
    edges=Counter()
    for f in faces:
        pts=[tuple(np.round(p,6)) for p in f['points']]
        edges.update((pts[i],pts[(i+1)%3]) for i in range(3))
    assert all(n==1 and edges[b,a]==1 for (a,b),n in edges.items()),'open or overlapping edge'
    lines=['# Station metres, +Z up. W11 atlas UVs use OBJ bottom-up V.','mtllib receiver.mtl']
    (out/'receiver.mtl').write_text(''.join('newmtl '+p.rsplit('/',1)[1]+'\n# '+p+'\n\n' for p in spec['materials']),'ascii')
    for i,f in enumerate(faces):
        lines+=['g '+f['part']+'_'+f['finish'],'usemtl '+spec['materials'][f['slot']].rsplit('/',1)[1]]
        lines+=['v %.6f %.6f %.6f'%tuple(p) for p in f['points']]
        uc,vc=f['uv']
        lines+=['vt %.8f %.8f'%(uc+du,1-vc-dv) for du,dv in ((-.004,-.004),(.004,-.004),(.004,.004))]
        lines+=['f '+' '.join(f'{j}/{j}' for j in range(3*i+1,3*i+4))]
    (out/'receiver.obj').write_text('\n'.join(lines)+'\n','ascii')
    game.write(out/'spec.json',dict(asset=asset,materials=spec['materials'],faces=faces,source=study['lip'],
                                    objSHA=game.digest(out/'receiver.obj')))


def cook():
    game.guard.idle(game.host)
    for phase in ('create','reopen'):
        if (out/(phase+'.json')).exists():continue
        script=Path(__file__).with_name('pickup_material_asset.py')
        args=[str(game.engine/'UnrealEditor-Cmd.exe'),game.project,'-run=pythonscript','-script='+str(script),*game.guard.FLAGS]
        with reserve('texture'):
            game.run_tool(args,game.host,phase,out,dict(os.environ,WF676_LAB=str(game.lab),WF676_PHASE=phase,WF677_RECEIVER='1',WAYFARER_COMMANDLET='1'))
    rec=game.read(out/'reopen.json')
    assert rec==game.read(out/'create.json')
    game.write(out/'asset.json',rec)
    actual=game.read(base/'normal/packaged-world/review.json')['actual']
    assert game.digest(Path(actual['path']))==actual['sha256']
    table=game.read(Path(actual['path']))
    table['pieces'].append(dict(site='belt_mine',id='belt_mine/receiverStudy677',asset=asset,forcedLod=1,scale=1,
        locationUeCm=[0,0,0],xAxisUe=[0,-1,0],yAxisUe=[1,0,0],zAxisUe=[0,0,1],boundsUeCm=rec['boundsCm']))
    table['instances']=len(table['pieces'])
    if not (out/'bundle/files.json').exists():game.bundle(out,Path(asset[6:]),'Receiver677Cook',assembly=table)


def capture(h):
    binary=Path(game.read(base/'normal/static.json')['exe'])
    assert game.digest(binary)==game.read(base/'desktop-installation.json')['executableSha256']
    game.capture('Cavern615',binary=binary,folder=out/str(h),height=h,bundle_dir=out/'bundle',base_version=665)


def review(h):
    folders=[base/f'terminal/shipping/{h}',out/str(h)]
    shots=[];images=[];hashes=[]
    for folder in folders:
        shot=next(s for s in game.read(folder/'phase-108.json')['presentationMetrics']['samples'] if s['file']=='berth-wide.png')
        path=folder/shot['file']
        index=game.read(folder/'captures.json')['images'] if folder==folders[1] else game.read(folder/'originals.json')
        assert game.digest(path)==index[path.name]
        shots.append(shot);hashes.append(index[path.name]);images.append(Image.open(path).convert('RGB'))
    same_view(*shots)
    box=tuple(round(v*h/720) for v in (686,117,896,258))
    crops=[im.crop(box) for im in images]
    w,height=crops[0].size
    board=Image.new('RGB',(w*2+6,height+22),'#192128')
    draw=ImageDraw.Draw(board)
    for i,im in enumerate(crops):
        board.paste(im,((w+6)*i,22));draw.text(((w+6)*i+3,4),['Installed','Receiving hopper'][i]+' | '+str(h)+'p',fill='white')
    board.save(out/f'comparison-{h}.png')
    delta=np.max(np.abs(np.asarray(crops[0],dtype=int)-np.asarray(crops[1],dtype=int)),axis=2)
    from beacon664_compare import xyz,ue_basis
    shot=shots[-1]
    eye=xyz(shot['siteCameraCm'])/100
    basis=ue_basis(xyz(shot['rotation']))@ue_basis(xyz(shot['siteRoot'].split('|')[1])).T
    width=images[-1].width
    focal=width/2/np.tan(np.deg2rad(shot['fov']/2))
    yy,xx=np.mgrid[box[1]:box[3],box[0]:box[2]]
    rays=basis[0]+(xx[...,None]+.5-width/2)*basis[1]/focal-(yy[...,None]+.5-h/2)*basis[2]/focal
    depth=np.full(xx.shape,np.inf)
    owner=np.full(xx.shape,'',dtype='U20')
    part=np.full(xx.shape,'',dtype='U12')
    for f in game.read(out/'spec.json')['faces']:
        a,b,c=np.asarray(f['points'])
        n=np.cross(b-a,c-a)
        det=rays@n
        t=np.divide((a-eye)@n,det,out=np.full_like(det,-1),where=det < -1e-9)
        point=eye+rays*t[...,None]-a
        u=np.cross(point,c-a)@n/(n@n);v=np.cross(b-a,point)@n/(n@n)
        take=(t>0)&(t<depth)&(u>=0)&(v>=0)&(u+v<=1)
        depth[take]=t[take]
        owner[take]=f['finish']
        part[take]=f['part']
    luminance=[np.asarray(im)@[.2126,.7152,.0722] for im in crops]
    groups={}
    for label in ('shellplain','metal','wear','dark'):
        region=owner==label
        inside=region.copy()
        for axis in (0,1):
            inside &=np.roll(region,1,axis)&np.roll(region,-1,axis)
        if inside.any():
            groups[label]=dict(interiorPx=int(inside.sum()),medians=[round(float(np.median(y[inside])),1) for y in luminance],
                               changedOver8=int((inside&(delta>8)).sum()))
    # Intersect sight rays with the open throat. Nearer sheet depth hides the exit.
    throatT=(-1.7-eye[2])/rays[...,2]
    throatPoints=eye+rays*throatT[...,None]
    throat=(throatT>0)&(abs(throatPoints[...,0]+171)<1.2)&(abs(throatPoints[...,1]-107)<1.)
    visibleParts={p:int((part==p).sum()) for p in ('innerBowl','outerBowl','rim','chute','legs')}
    game.write(out/str(h)/'review.json',dict(sourceSHAs=hashes,box=box,changedOver8=int((delta>8).sum()),
        projectedMaterialInteriors=groups,modelFirstSurfacePx=visibleParts,throatProjectedPx=int(throat.sum()),
        throatClearOfReceiverPx=int((throat&(depth>=throatT)).sum()),sameViewAndExposure=True))


if __name__=='__main__':
    observe_stop_request()
    action=sys.argv[1]
    if action in ('prepare','cook'):globals()[action]()
    elif action=='capture':capture(int(sys.argv[2]))
    elif action=='review':review(int(sys.argv[2]))
