"""A stationary receiving line from the cut rock to an open ore skip, in site metres."""
import os
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw
from dispatch_stack684 import game, observe_stop_request, same_view
from site_checks import hits
from transfer659_sight import site, mine_rows
from Workflow.resource_budget import reserve

ev = game.lab/'Automation/Evidence'
out = ev/'Workface694'
asset = '/Game/World428/Workface694/SM_WorkfaceTransfer'


def prepare_mesh(open_bunker=False):
    original = game.read(ev/'Pickup675/receiver/spec.json')
    swatches = {c['name']:c for c in game.read(ev/'Pickup675/material/spec.json')['chips']}
    faces = list(original['faces'])
    scene,_,_ = site()
    floor = scene['foundation574/rock00']
    sys.path.insert(0,str(game.lab/'Tools/Outer561'))
    from review import unpack
    stone = unpack(game.lab.parent/'Starship-Interior/artifacts/gameplay-art/ART-WORLD-13-belt-mine-rocks-v1/candidate-rocks-p0/fbx/SM_W04_Mine_Boulder.fbx')
    st = stone['tris']
    area = np.linalg.norm(np.cross(st[:,1]-st[:,0],st[:,2]-st[:,0]),axis=1)
    islands = stone['uv'][np.argsort(area)[-12:]].copy()
    islands[:,:,1] = 1-islands[:,:,1]
    def polygon(part, pts, normal, finish):
        for i in range(1,len(pts)-1):
            tri = np.array([pts[0],pts[i],pts[i+1]],dtype=float)
            product = np.cross(tri[1]-tri[0],tri[2]-tri[0])@normal
            assert abs(product)>1e-9
            if product<0: tri=tri[[0,2,1]]
            chip=swatches.get(finish,{'slot':2,'centreUV':[.5,.5]})
            row=dict(part=part,finish=finish,points=tri.tolist(),slot=chip['slot'],uv=chip['centreUV'])
            if finish=='ore':row['uvCorners']=islands[len(faces)%len(islands)].tolist()
            faces.append(row)
    def ring(x,y,rx,ry,z):
        p=np.array([[x-rx,y-ry,z],[x+rx,y-ry,z],[x+rx,y+ry,z],[x-rx,y+ry,z]])
        return p
    def walls(part,low,high,finish,inward=False):
        for i in range(4):
            j=(i+1)%4
            normal=high[[i,j]].mean(0)-high.mean(0)
            normal[2]=0
            polygon(part,[low[i],low[j],high[j],high[i]],normal*(-1 if inward else 1),finish)
    def closed(part,lower,upper,finish):
        walls(part,lower,upper,finish)
        polygon(part,lower,[0,0,-1],finish)
        polygon(part,upper,[0,0,1],finish)
    feet=[]
    def ground(x,y):
        ray=hits(floor,np.array([x,y,0]),np.array([0.,0.,-1.]))
        assert ray.size
        return -min(ray)
    def shoe(x,y,rx,ry,top):
        lower=ring(x,y,rx,ry,0)
        lower[:,2]=[ground(a,b)-.08 for a,b,_ in lower]
        assert top>lower[:,2].max()
        closed('bearings',lower,ring(x,y,rx,ry,top),'dark')
        feet.append(lower.tolist())

    x0,x1=-172.5,-150.
    def belt_z(x):return -2.8+(x-x0)*5.7/(x1-x0)
    def rail(y,half,h0,h1,part,finish):
        shape=ring((x0+x1)/2,y,(x1-x0)/2,half,0)
        shape[:,2]=belt_z(shape[:,0])
        closed(part,shape+[0,0,h0],shape+[0,0,h1],finish)
    rail(107,1.30,-.55,0,'belt','dark')
    for sign in (-1,1):
        rail(107+sign*1.41,.11,-.67,.21,'stringer','shellplain')
    assert belt_z(-169.68)+.21 < -1.7
    for x in (-166.,-159.,-154.):
        for y in (105.95,108.05):
            shoe(x,y,.24,.24,belt_z(x)-.51)
    # Open steel skip. The conveyor head lies inside the rim in plan.
    cx,cy=-149.,107.
    if open_bunker:
        # Spill is retained at the back; the loader enters from the low front (-Y).
        # Extend the apron far enough to contain the natural runout of a 5.8 m heap.
        footprint=ring(cx,cy,6.8,7.8,0)
        footprint[:,2]=[ground(x,y)-.09 for x,y,_ in footprint]
        slab=footprint.copy()
        slab[:,2]=footprint[:,2].max()+.28
        closed('bunkerApron',footprint,slab,'metal')
        base=slab[0,2]
        for x,y,rx,ry,height in [(cx,cy+7.58,6.8,.22,3.5),(cx-6.58,cy,.22,7.35,2.5),
                                  (cx+6.58,cy+3.8,.22,3.55,2.5)]:
            closed('skipShell',ring(x,y,rx,ry,base),ring(x,y,rx,ry,base+height),'shellplain')
        # Continuous asymmetric heap with a shallow toe at the open end. Use the
        # installed loose-rock atlas from the mine, without painting in illumination.
        crest=np.array([x1,cy+.05,1.57])
        angles=np.arange(12)*np.pi/6
        toe=np.array([[cx+6.18*np.cos(a),cy+7.24*np.sin(a),base+.025] for a in angles])
        middle=crest+(toe-crest)*.56
        middle[:,2]+=[-.04,.18,-.12,.13,-.22,.11,-.15,.03,-.13,.15,-.08,.16]
        for i in range(12):
            j=(i+1)%12
            polygon('skipOre',[toe[i],toe[j],middle[j],middle[i]],[0,0,1],'ore')
            polygon('skipOre',[middle[i],middle[j],crest],[0,0,1],'ore')
        drop=belt_z(x1)-crest[2]
    else:
        drop=make_skip(cx,cy,ground,shoe,belt_z,x1,ring,walls,polygon)
    add_belt_ore(belt_z,polygon)
    assert mine_rows('Foreground665')==mine_rows('ServiceLamp691')
    out.mkdir(parents=True,exist_ok=True)
    game.write(out/'spec.json',dict(asset=asset,materials=original['materials']+['/Game/World428/Finish568/MI_W13_RockLoose'],
                faces=faces,reusedReceiverFaces=len(original['faces']),bearingFeet=feet,
                dropToCrownM=round(float(drop),2),protectedBerthYMaxM=60.))
    print('triangles',len(faces),'discharge clearance',drop)


def make_skip(cx,cy,ground,shoe,belt_z,x1,ring,walls,polygon):
    bottom=max(ground(x,y) for x,y,_ in ring(cx,cy,2.5,2.,0))+.42
    for x in (cx-1.7,cx+1.7):
        shoe(x,cy,.38,1.55,bottom+.02)
    lower=ring(cx,cy,2.5,2.,bottom)
    outer=ring(cx,cy,3.2,2.5,.9)
    inner=ring(cx,cy,3.02,2.32,.9)
    bed=ring(cx,cy,2.28,1.78,bottom+.20)
    walls('skipShell',lower,outer,'shellplain')
    walls('skipLining',bed,inner,'metal',True)
    polygon('skipFloor',lower,[0,0,-1],'dark')
    polygon('skipFloor',bed,[0,0,1],'metal')
    for i in range(4):
        j=(i+1)%4
        polygon('skipRim',[outer[i],outer[j],inner[j],inner[i]],[0,0,1],'wear')
    # A continuous bed of broken ore meets the lining below its lip. An off-centre
    # crown lands under the discharge. Triangles share their complete boundary.
    level=.18
    edge=bed+(inner-bed)*(level-bed[0,2])/(inner[0,2]-bed[0,2])
    mid=ring(cx-.23,cy+.11,1.62,1.12,.82)
    mid[:,2]+=[-.11,.15,-.09,.03]
    crown=np.array([-150.,107.,1.47])
    for i in range(4):
        j=(i+1)%4
        polygon('skipOre',[edge[i],edge[j],mid[j],mid[i]],[0,0,1],'ore')
        polygon('skipOre',[mid[i],mid[j],crown],[0,0,1],'ore')
    return belt_z(x1)-crown[2]


def add_belt_ore(belt_z,polygon):
    # Several arrested packets sit on the inclined carrying surface, leaving
    # stretches of exposed belt at the throat and discharge.
    for i,(x,y,rx,ry,h) in enumerate([(-168.1,106.8,.84,.58,.66),(-166.6,107.4,.55,.39,.43),
            (-162.5,107.15,.76,.68,.72),(-160.6,106.7,.64,.45,.47),(-154.5,107.1,.83,.61,.69),
            (-152.7,106.65,.59,.42,.50)]):
        angles=np.arange(5)*np.pi*.4+.37*i
        p=np.column_stack([x+rx*np.cos(angles),y+ry*np.sin(angles),np.zeros(5)])
        p[:,2]=belt_z(p[:,0])
        q=p.copy()
        q[:,:2]=p[:,:2]*.53+.47*np.array([x+.09,y-.06])
        q[:,2]+=h*np.array([.66,.88,.78,1.,.74])
        for j in range(5):
            k=(j+1)%5
            n=p[[j,k]].mean(0)-p.mean(0); n[2]=0
            polygon('beltOre',[p[j],p[k],q[k],q[j]],n,'ore')
        polygon('beltOre',q,[0,0,1],'ore')


def cook():
    spec=game.read(out/'spec.json')
    for phase in ('create','reopen'):
        if (out/(phase+'.json')).exists():continue
        game.guard.idle(game.host)
        args=[str(game.engine/'UnrealEditor-Cmd.exe'),game.project,'-run=pythonscript',
              '-script='+str(Path(__file__).with_name('pickup_material_asset.py')),*game.guard.FLAGS]
        with reserve('texture'):
            game.run_tool(args,game.host,phase,out,dict(os.environ,WF676_LAB=str(game.lab),
                WF676_PHASE=phase,WF694_TRANSFER='2' if out.name=='open-bunker' else '1',WAYFARER_COMMANDLET='1'))
    info=game.read(out/'reopen.json')
    assert info==game.read(out/'create.json') and spec['asset']==info['asset']==asset
    assert info['boundsCm'][0][1]>6000.
    game.write(out/'asset.json',info)
    packed=game.read(ev/'Foreground665/normal/packaged-world/review.json')['actual']
    table=game.read(Path(packed['path']))
    assert game.digest(Path(packed['path']))==packed['sha256']
    table['pieces'].append(dict(id='belt_mine/workface694',site='belt_mine',asset=asset,
        locationUeCm=[0,0,0],xAxisUe=[0,-1,0],yAxisUe=[1,0,0],zAxisUe=[0,0,1],
        scale=1,forcedLod=1,boundsUeCm=info['boundsCm']))
    table['instances']=len(table['pieces'])
    if not (out/'bundle/files.json').exists():
        cook_dir='Workface694OpenCook' if out.name=='open-bunker' else 'Workface694Cook'
        game.bundle(out,Path(asset[6:]),cook_dir,assembly=table)
    assert table==game.read(out/'bundle/assembly.json')


def measure_materials(h):
    from beacon664_compare import ue_basis, xyz
    folder = out/'shipping'/str(h)
    record = game.read(folder/'comparison.json')
    path = folder/'berth-wide.png'
    assert game.digest(path) == record['images'][str(path)]
    shots = game.read(folder/'captures.json')['samples']
    shot = next(s for s in shots if s['file'] == path.name)
    eye = xyz(shot['siteCameraCm']) / 100
    basis = ue_basis(xyz(shot['rotation'])) @ ue_basis(xyz(shot['siteRoot'].split('|')[1])).T
    frame = np.asarray(Image.open(path).convert('RGB'))
    w = frame.shape[1]
    focal = w/2/np.tan(np.deg2rad(shot['fov']/2))
    depth = np.full((h, w), np.inf)
    owner = np.full((h, w), -1, dtype=int)
    faces = game.read(out/'spec.json')['faces']
    for index, face in enumerate(faces):
        pts = np.array(face['points'])
        normal = np.cross(pts[1]-pts[0], pts[2]-pts[0])
        if (eye-pts[0]) @ normal <= 0:
            continue
        q = (pts-eye) @ basis.T
        assert q[:,0].min() > 0
        uv = [w/2,h/2] + q[:,1:] / q[:,:1] * [focal,-focal]
        x,y = np.maximum(0,np.floor(uv.min(0)).astype(int))
        X,Y = np.minimum([w,h],np.ceil(uv.max(0)).astype(int))
        yy,xx = np.mgrid[y:Y,x:X]
        rays = basis[0]+(xx[...,None]+.5-w/2)*basis[1]/focal-(yy[...,None]+.5-h/2)*basis[2]/focal
        t = ((pts[0]-eye) @ normal)/(rays @ normal)
        p = eye+rays*t[...,None]-pts[0]
        u = np.cross(p,pts[2]-pts[0]) @ normal / (normal@normal)
        v = np.cross(pts[1]-pts[0],p) @ normal / (normal@normal)
        z = depth[y:Y,x:X]
        take = (u>=0)&(v>=0)&(u+v<=1)&(t>0)&(t<z)
        z[take] = t[take]
        owner[y:Y,x:X][take] = index
    luma = frame @ [.2126,.7152,.0722]
    groups = {}
    for part in ('beltOre','belt','stringer','skipOre','skipShell','skipRim'):
        ids = [i for i,f in enumerate(faces) if f['part']==part]
        mask = np.isin(owner,ids)
        if not mask.any():
            groups[part] = dict(projectedPx=0)
            continue
        y,x = np.where(mask)
        groups[part] = dict(projectedPx=len(x),boundsPx=[int(x.min()),int(y.min()),int(x.max()),int(y.max())],
                            medianLuma=round(float(np.median(luma[mask])),2))
    game.write(folder/'materials.json',dict(image=record['images'][str(path)],groups=groups,
               method='Nearest front-facing equipment surface at pixel centre; luma from Shipping frame. Does not subtract external occluders or model temporal AA.'))


def compare(h):
    base=ev/'Foreground665'
    folder=out/'shipping'/str(h)
    binary=Path(game.read(base/'normal/static.json')['exe'])
    assert game.digest(binary)==game.read(base/'desktop-installation.json')['executableSha256']
    game.capture('Cavern615',binary=binary,folder=folder,height=h,bundle_dir=out/'bundle',base_version=665)
    folders=[base/'terminal/shipping'/str(h),ev/'Pickup675/receiver'/str(h),folder]
    pictures=[]
    images={}
    for root in folders:
        report=game.read(root/'phase-108.json')
        assert report['actualPackagedClient'] and report['passed']
        shot=next(x for x in report['presentationMetrics']['samples'] if x['file']=='berth-wide.png')
        if pictures:same_view(first,shot)
        else:first=shot
        image=root/shot['file']
        index=(game.read(root/'originals.json') if root==folders[0] else game.read(root/'captures.json')['images'])
        assert game.digest(image)==index[image.name]
        images[str(image)]=index[image.name]
        pictures.append(Image.open(image).convert('RGB'))
    crop=tuple(round(x*h/720) for x in (685,135,898,238))
    w=crop[2]-crop[0];t=crop[3]-crop[1]
    board=Image.new('RGB',(3*w+12,t+26),'#192128')
    pen=ImageDraw.Draw(board)
    for i,(label,pic) in enumerate(zip(('Released','Receiver only','Receiving line'),pictures)):
        board.paste(pic.crop(crop),((w+6)*i,26))
        pen.text(((w+6)*i+4,5),label,fill='white')
    board.save(folder/'comparison.png')
    diff=np.max(abs(np.asarray(pictures[2].crop(crop),int)-np.asarray(pictures[1].crop(crop),int)),2)
    game.write(folder/'comparison.json',dict(images=images,crop=crop,samePoseAndExposure=True,
                    above12VsReceiver=int((diff>12).sum())))
    measure_materials(h)


if __name__=='__main__':
    observe_stop_request()
    action=sys.argv[1]
    revision='--open-bunker' in sys.argv[2:]
    if revision:
        out=out/'open-bunker'
        asset='/Game/World428/Workface694/SM_OpenBunkerTransfer'
    if action=='mesh':prepare_mesh(revision)
    elif action=='cook':cook()
    elif action in ('720','1080'):compare(int(action))
    else:raise ValueError(action)
