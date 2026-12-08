"""Two original ore skips on the previously measured loading spots, in station metres."""
import os
import sys
from pathlib import Path
import numpy as np
import dispatch_stack684 as study
from Workflow.resource_budget import reserve

game=study.game
out=study.out/'skips'
asset='/Game/World428/Dispatch684/SM_DispatchSkips'


def model():
    old=game.read(study.ev/'Pickup675/material/spec.json')
    chips={c['name']:c for c in old['chips']}
    materials=old['materials']+['/Game/World428/Finish568/MI_W13_RockMass']
    faces=[]
    def polygon(points,normal,finish):
        points=np.array(points,dtype=float)
        for i in range(1,len(points)-1):
            tri=points[[0,i,i+1]]
            dot=np.cross(tri[1]-tri[0],tri[2]-tri[0])@normal
            assert abs(dot)>1e-8
            if dot<0:
                tri=tri[[0,2,1]]
            chip=chips.get(finish,{'slot':2,'centreUV':[.47,.42]})
            faces.append(dict(points=tri.round(6).tolist(),slot=chip['slot'],uv=chip['centreUV'],part=finish))

    def rectangle(x,y,z,a,b):
        return np.array([[x+sx*a,y+sy*b,z] for sx,sy in ((-1,-1),(1,-1),(1,1),(-1,1))])

    def sides(bottom,top,finish,sign=1):
        for i in range(4):
            j=(i+1)%4
            n=top[[i,j]].mean(0)-top.mean(0)
            polygon([bottom[i],bottom[j],top[j],top[i]],n*sign,finish)

    def runner(x,y):
        a=rectangle(x,y,0,2.10,.135)
        b=rectangle(x,y,.30,2.10,.135)
        sides(a,b,'dark')
        polygon(a,[0,0,-1],'dark');polygon(b,[0,0,1],'metal')

    for x in (-4.5,4.5):
        # Sloping cheeks carry the load down to the pair of longitudinal shoes.
        bottom=rectangle(x,0,.3,2.08,.83)
        top=rectangle(x,0,1.91,2.88,1.20)
        foot=rectangle(x,0,.46,1.96,.70)
        lip=rectangle(x,0,1.91,2.72,1.05)
        sides(bottom,top,'shellplain');sides(foot,lip,'metal',-1)
        polygon(bottom,[0,0,-1],'dark');polygon(foot,[0,0,1],'dark')
        # A folded rim has a readable underside and protects all four top edges.
        outer=rectangle(x,0,1.91,3.02,1.27)
        high=outer.copy(); high[:,2]=2.10
        inner=lip.copy(); inner[:,2]=2.10
        sides(outer,high,'dark');sides(lip,inner,'metal',-1)
        for i in range(4):
            j=(i+1)%4
            polygon([outer[i],outer[j],top[j],top[i]],[0,0,-1],'dark')
            polygon([high[i],high[j],inner[j],inner[i]],[0,0,1],'metal')
        for y in (-.61,.61):
            runner(x,y)

    # Fixed broken blocks lie in the loaded (western) skip. All points below the lip
    # are inside its sloping cavity, and every block has a base on the inner floor.
    for index,(dx,dy,a,b,height) in enumerate([(-1.20,-.15,.66,.40,2.31),(.19,.24,.70,.40,2.57),(1.34,-.27,.54,.34,2.20),(-.07,-.46,.53,.19,1.75)]):
        points=[]
        for level,(scale,z) in enumerate(((.67,.46),(1.,height-.49),(.54,height))):
            for j in range(6):
                angle=2*np.pi*j/6+.21*level+.37*index
                points.append([-4.5+dx+a*scale*np.cos(angle),dy+b*scale*np.sin(angle),z-(.11*((j+index)%3) if level else 0)])
        points=np.array(points)
        rings=points.reshape(3,6,3)
        for lower,upper in zip(rings[:-1],rings[1:]):
            for i in range(6):
                j=(i+1)%6
                normal=upper[[i,j]].mean(0)-upper.mean(0)
                normal[2]=0
                polygon([lower[i],lower[j],upper[j],upper[i]],normal,'ore')
        polygon(rings[0],[0,0,-1],'ore')
        polygon(rings[-1],[0,0,1],'ore')
    return dict(asset=asset,materials=materials,faces=faces)


def prepare():
    out.mkdir(exist_ok=True)
    spec=model()
    game.write(out/'spec.json',spec)
    game.guard.idle(game.host)
    script=Path(__file__).with_name('pickup_material_asset.py')
    for phase in ('create','reopen'):
        if (out/(phase+'.json')).exists():continue
        env=dict(os.environ,WF676_LAB=str(game.lab),WF676_PHASE=phase,WF684_SKIP='1',WAYFARER_COMMANDLET='1')
        args=[str(game.engine/'UnrealEditor-Cmd.exe'),game.project,'-run=pythonscript','-script='+str(script),*game.guard.FLAGS]
        with reserve('texture'):
            game.run_tool(args,game.host,phase,out,env)
    rec=game.read(out/'reopen.json')
    assert rec==game.read(out/'create.json') and len(rec['materials'])==3
    game.write(out/'asset.json',rec)
    layout=game.read(study.out/'layout.json')
    packed=game.read(study.base/'normal/packaged-world/review.json')['actual']
    assert layout['baseline']==game.digest(Path(packed['path']))==packed['sha256']
    table=game.read(Path(packed['path']))
    loc=np.array([-1950,6350,-205])
    for f in spec['faces']:
        pts=np.array(f['points'])*100+loc
        assert any(np.all(pts>=np.array(r['row']['boundsUeCm'][0])-.001) and
                   np.all(pts<=np.array(r['row']['boundsUeCm'][1])+.001)
                   for r in layout['added'] if r['row']['boundsUeCm'][0][2]==-205)
    table['pieces'].append(dict(id='belt_mine/dispatchSkips684',site='belt_mine',asset=asset,forcedLod=1,scale=1,
        xAxisUe=[0,-1,0],yAxisUe=[1,0,0],zAxisUe=[0,0,1],locationUeCm=loc.tolist(),boundsUeCm=(np.array(rec['boundsCm'])+loc).tolist()))
    table['instances']=len(table['pieces'])
    if not (out/'bundle/files.json').exists():
        game.bundle(out,Path(asset[6:]),'Dispatch684Cook',assembly=table)
    save_layout()


def save_layout():
    spec=game.read(out/'spec.json')
    points=np.array([p for face in spec['faces'] for p in face['points']])
    loc=np.array([-1950,6350,-205])
    rows=[]
    for keep in (points[:,0]<0,points[:,0]>0):
        v=points[keep]*100+loc
        rows.append(dict(row=dict(boundsUeCm=[v.min(0).tolist(),v.max(0).tolist()])))
    game.write(out/'layout.json',dict(label='隔离试摆 · 满斗与空斗',added=rows))


def features(height):
    from PIL import Image
    folder=out/'shipping'/str(height)
    name='berth-wide.png'
    shots=game.read(folder/'phase-108.json')['presentationMetrics']['samples']
    shot=next(s for s in shots if s['file']==name)
    faces=game.read(out/'spec.json')['faces']
    face_types=[]
    for face in faces:
        pts=np.array(face['points'])
        label=face['part']
        if label=='dark' and np.allclose(pts[:,2],.46):
            label='inner floor'
        face_types.append(('full/' if pts[:,0].mean()<0 else 'empty/')+label)
    tri=np.array([f['points'] for f in faces])+[-19.5,63.5,-2.05]
    eye=study.xyz(shot['siteCameraCm'])/100
    axes=study.ue_basis(study.xyz(shot['rotation']))@study.ue_basis(study.xyz(shot['siteRoot'].split('|')[1])).T
    front=(tri-eye)@axes.T
    w=height*16//9
    f=w*.5/np.tan(np.deg2rad(shot['fov']/2))
    pix=[w/2,height/2]+front[:,:,1:]*[1,-1]/front[:,:,:1]*f
    x0,y0=np.floor(pix.min((0,1))).astype(int)
    x1,y1=np.ceil(pix.max((0,1))).astype(int)
    y,x=np.mgrid[y0:y1,x0:x1]
    owner=np.full(x.shape,-1)
    z=np.full(x.shape,np.inf)
    for i,(p,q,r) in enumerate(pix):
        bx,by=q-p;cx,cy=r-p
        denom=bx*cy-by*cx
        if abs(denom)<.000001:continue
        u=((x+.5-p[0])*cy-(y+.5-p[1])*cx)/denom
        v=(bx*(y+.5-p[1])-by*(x+.5-p[0]))/denom
        a,b,c=front[i,:,0]
        depth=1/((1-u-v)/a+u/b+v/c)
        hit=(u>=0)&(v>=0)&(u+v<=1)&(depth<z)
        z[hit]=depth[hit];owner[hit]=i
    pair=[np.asarray(Image.open(p).convert('RGB'),dtype=float)[y,x] for p in (study.base/f'terminal/shipping/{height}'/name, folder/name)]
    change=np.max(abs(pair[1]-pair[0]),axis=2)>12
    results={}
    for label in sorted(set(face_types)):
        selected=np.isin(owner,[i for i,k in enumerate(face_types) if k==label])
        results[label]=dict(projectedPixels=int(selected.sum()),changedPixels=int((selected&change).sum()))
    game.write(folder/'features.json',dict(scope='Nearest skip triangles at pixel centres; other scene occluders excluded. Changed pixels compare ordinary frames at the same pose.',features=results))
    print(results)


if __name__=='__main__':
    study.observe_stop_request()
    if sys.argv[1]=='prepare':
        prepare()
    else:
        study.out,study.bundle=out,out/'bundle'
        if sys.argv[1]=='compare':
            save_layout()
            study.compare(int(sys.argv[2]))
            features(int(sys.argv[2]))
        else:
            study.capture(int(sys.argv[1]))
