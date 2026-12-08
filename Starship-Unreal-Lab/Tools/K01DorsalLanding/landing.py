"""Form the fixed roof landing and seat the movable sage lid on its inner edge."""
from pathlib import Path
import os
import sys
import shutil
from collections import Counter
import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'K01DorsalLid'))
import refine as prev
from refine import KEY, RIM, game, geom, w, raking, acceptance_session
sys.path.insert(0,str(HERE.parent/'K01LowRidgeA1'))
from check_mesh import Roof

OUT=prev.OUT.parent/HERE.name
BASE=Path(game.read(prev.OUT/'selected-assets.json')['directory'])
AXIS=np.array([100.,-100.,100.])
DX=np.roll(RIM,-1,axis=0)-RIM
INWARD=np.column_stack((-DX[:,1],DX[:,0]))/np.linalg.norm(DX,axis=1)[:,None]
# Each corner of a parallel polygon travels along the intersection of its two
# offset lines. Preserve the station along each straight or chamfered side.
BISECTOR=np.array([np.linalg.solve([INWARD[i-1],INWARD[i]],[1.,1.]) for i in range(len(RIM))])
OLD=np.array([0.,.4,2.7,3.5,9.5,19.,58.])
NEW=np.array([0.,4.,20.,33.,34.65,36.5,58.])
RISE=np.array([-.35,.65,4.1,7.65,6.65,7.75,9.4])

def reposition(xy):
    dist=((xy[:,None,:]-RIM)*INWARD).sum(2)
    side=dist.argmin(1)
    d=dist[np.arange(len(xy)),side]
    source=RIM[side]+d[:,None]*BISECTOR[side]
    next_side=(side+1)%len(RIM)
    run=RIM[next_side]+d[:,None]*BISECTOR[next_side]-source
    u=((xy-source)*run).sum(1)/np.maximum((run*run).sum(1),1.e-12)
    dd=np.interp(d,OLD,NEW)-np.clip(d,0,OLD[-1])
    return xy+dd[:,None]*((1-u[:,None])*BISECTOR[side]+u[:,None]*BISECTOR[next_side]),d

def build():
    row=game.read(BASE/'recipe.json')['rows'][KEY]
    assert game.digest(Path(row['fbx']))==row['sha256']
    m=geom.f.batch_models(Path(row['fbx']),{KEY})[KEY]
    xyz=m['V']*AXIS+row['pivotCm']
    tri=m['corners'].reshape(-1,3)
    ctr=xyz[tri].mean(1)
    mat=m['mat']
    slots=m['slots']
    sage,graphite,substrate,hull=[slots.index(s) for s in ('K01_Sage','K01_Graphite','mat_0241','mat_0239')]
    mask=(prev.edge_distance(ctr[:,:2])>-.01)&(ctr[:,2]>343)&np.isin(mat,[sage,graphite])
    assert mask.sum()==2308
    blue=xyz[tri[mat==substrate]]
    assert len(blue)==3550 and np.all(blue.min((0,1))>=[-825.01,-360.01,284]) and np.all(blue.max((0,1))<=[-279.99,360.01,380])
    bare=Roof(dict(m,corners=tri[~mask].ravel(),sizes=m['sizes'][~mask],mat=mat[~mask]),row['pivotCm'])
    vi=np.unique(tri[mask])
    xy,d=reposition(xyz[vi,:2])
    movable=d<58.
    assert not np.intersect1d(vi[movable],tri[~mask]).size
    work=vi[movable]
    q=xy[movable]
    deck=np.array([bare.hit(x,y) for x,y in q])
    original=xyz[work]
    # Align to the measured skin. Fade back to the unmodified crown before
    # either latch pocket, including its recess and retention bar.
    t=np.clip((d[movable]-19.)/39.,0.,1.)
    t=t*t*(3.-2*t)
    heights=(1-t)*(deck+np.interp(d[movable],OLD,RISE))+t*original[:,2]
    verts=m['V'].copy()
    verts[work]=(np.column_stack((q,heights))-row['pivotCm'])/AXIS
    world=verts*AXIS+row['pivotCm']
    old_d=prev.edge_distance(xyz[tri[mask],:2].reshape(-1,2)).reshape(-1,3).mean(1)
    which=np.flatnonzero(mask)
    newmat=mat.copy()
    newmat[which[old_d<3.5]]=substrate
    newmat[which[(old_d>=3.5)&(old_d<9.5)]]=graphite
    active=mask & (np.isin(tri,work).any(1))
    patch=world[tri[active]]
    previous=xyz[tri[active]]
    before_cross=np.cross(previous[:,1]-previous[:,0],previous[:,2]-previous[:,0])
    cross=np.cross(patch[:,1]-patch[:,0],patch[:,2]-patch[:,0])
    assert np.all(np.linalg.norm(cross,axis=1)>1e-7)
    reversed_area=(before_cross[:,2]*cross[:,2]<0)&(abs(before_cross[:,2])>1e-4)
    assert not reversed_area.any(), (int(reversed_area.sum()),np.flatnonzero(active)[reversed_area][:12])
    # Form a continuous normal across the painted slope. Split the hard return
    # only at the seal and at the edge of the moving lid.
    updated=np.zeros_like(m['N'].reshape(-1,3,3)); updated[:]=m['N'].reshape(-1,3,3)
    normals=-(cross/np.linalg.norm(cross,axis=1)[:,None])*[1,-1,1]
    cls=np.where(newmat[active]==graphite,1,np.where(newmat[active]==sage,2,0))
    keys=np.column_stack((patch.reshape(-1,3).round(4),np.repeat(cls,3)))
    _,idx=np.unique(keys,axis=0,return_inverse=True)
    joint=np.zeros((idx.max()+1,3))
    u=np.roll(patch,-1,axis=1)-patch
    v=np.roll(patch,1,axis=1)-patch
    angle=np.arctan2(np.linalg.norm(np.cross(u,v),axis=2),(u*v).sum(2))
    np.add.at(joint,idx,(normals[:,None,:]*angle[:,:,None]).reshape(-1,3))
    joint/=np.linalg.norm(joint,axis=1)[:,None]
    outns=joint[idx].reshape(-1,3,3)
    stationary=~np.isin(tri[active],work)
    outns[stationary]=updated[active][stationary]
    updated[active]=outns
    doc=geom.fx.read(Path(row['fbx']))
    geo=next(t for t in doc['top'] if t.name=='Objects').one('Geometry')
    geo.one('Vertices').props[0]=geom.fx.array('d',verts.ravel())
    geo.one('LayerElementMaterial').one('Materials').props[0]=geom.fx.array('i',newmat)
    layer=geo.one('LayerElementNormal')
    ind=geom.fx.value(layer.one('NormalsIndex').props[0]).reshape(-1,3).copy()
    old=geom.fx.value(layer.one('Normals').props[0]).reshape(-1,3)
    ns,idx=np.unique(outns.reshape(-1,3),axis=0,return_inverse=True)
    ind[active]=len(old)+idx.reshape(-1,3)
    layer.one('NormalsIndex').props[0]=geom.fx.array('i',ind.ravel())
    layer.one('Normals').props[0]=geom.fx.array('d',np.vstack((old,ns)).ravel())
    target=OUT/'model'/(KEY+'.fbx')
    target.parent.mkdir(exist_ok=True,parents=True)
    target.write_bytes(geom.fx.write_bytes(doc))
    saved=geom.f.batch_models(target,{KEY})[KEY]
    assert np.array_equal(saved['V'],verts) and np.array_equal(saved['mat'],newmat)
    assert np.array_equal(saved['corners'],m['corners']) and np.array_equal(saved['N'].reshape(-1,3,3)[~active],updated[~active])
    assert all(np.array_equal(saved['UV'][k],a) for k,a in m['UV'].items())
    catch=(abs(ctr[:,0]+778)<15)&(abs(abs(ctr[:,1])-193)<11)&mask
    assert catch.sum()>90 and np.array_equal(world[tri[catch]],xyz[tri[catch]]) and np.array_equal(newmat[catch],mat[catch])
    # Check the inner face of the seat against the actual fixed roof and the
    # top two grades of the lip against their design height.
    ii=(abs(d[movable]-3.5)<.002)
    jj=(abs(d[movable]-9.5)<.002)
    lip=heights[ii]-deck[ii]; groove=heights[jj]-deck[jj]
    assert lip.min()>7.63 and groove.min()>6.63
    slots_after={**row['slotAssets'],'mat_0241':row['slotAssets']['mat_0239']}
    counts=dict(Counter(slots[i] for i in newmat))
    witnesses=(world[work[np.flatnonzero(ii)[::max(1,int(ii.sum()//2))][:2]]]-row['pivotCm']).tolist()
    game.write(OUT/'model/row.json',dict(row,fbx=str(target),parentFbx=row['sha256'],sha256=game.digest(target),crownWitness=witnesses,
        slotAssets=slots_after,sectionTriangles=counts))
    game.write(OUT/'geometry.json',dict(fixedSlopeRunCm=33.,sealWidthCm=1.65,sealDepthCm=1.,fixedSkinTriangles=len(blue),
        lidAssemblyTriangles=int(mask.sum()),reshapedTriangles=int(active.sum()),firstLipCm=[float(lip.min()),float(lip.max())],preservedLatchFaces=int(catch.sum())))
    print(game.read(OUT/'geometry.json'),flush=True)

def stage(out=OUT,base=BASE,here=HERE,layer='z'*178+'K01RoofLanding_167_P'):
    row=game.read(out/'model/row.json')
    native=prev.OUT/'native-import.py'
    mount=w.f.camera.stage(prior=base,out=out,here=here,layer=layer,
        ancestors=(*w.f.camera.mounted_parents(base),w.OUT.parent/'K01NoseSkid976/legacy-materials'),
        packages=[row['asset']],dependencies=sorted(set(row['slotAssets'].values())),extra_recipe={'rows':{KEY:row}},native_script=native)
    game.write(out/'selected-assets.json',dict(directory=str(mount),base=str(base)))

def capture(out=OUT,base=BASE,before=prev.OUT):
    mount=Path(game.read(out/'selected-assets.json')['directory'])
    raking.OUT=out
    raking.capture(mount,{k:raking.CASES[k] for k in ('top','stern')})
    for view,box in [('top',(300,272,683,605)),('stern',(332,251,688,392))]:
        pair=[Image.open(folder/'raking'/group.name/view/'ground.png').convert('RGB') for folder,group in [(before,base),(out,mount)]]
        for label,window,width in [('whole',None,720),('detail',box,600)]:
            imgs=[im.crop(window) for im in pair] if window else pair
            h=round(width*imgs[0].height/imgs[0].width)
            board=Image.new('RGB',(2*width+12,h+38),(24,29,30))
            draw=ImageDraw.Draw(board)
            font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',20)
            for j,img in enumerate(imgs):
                x=j*(width+12)
                draw.text((x+8,4),['改前','改后'][j],fill='white',font=font)
                board.paste(img.resize((width,h),Image.Resampling.LANCZOS),(x,38))
            board.save(out/(view+'-'+label+'.jpg'),quality=95,subsampling=0)

def install(out=OUT,before=prev.OUT):
    receipt=game.read(before/'isolated.json')
    root=Path(receipt['root'])
    assert root.resolve()==(w.f.prior.art.LAB/'Builds/Wayfarer-LaneBerths/Windows').resolve()
    paks=root/'WayfarerCandidate/Content/Paks'
    assert all(game.digest(paks/k)==v for k,v in receipt['bundle'].items())
    mount=Path(game.read(out/'selected-assets.json')['directory'])
    files=game.read(mount/'bundle/files.json')
    for k,v in files.items():
        assert Path(k).name==k and game.digest(mount/'bundle'/k)==v
        if not (paks/k).exists():os.link(mount/'bundle'/k,paks/k)
        assert game.digest(paks/k)==v
    game.write(out/'isolated.json',dict(root=str(root),mount=mount.name,bundle=files))

if __name__=='__main__':
    if sys.argv[1]=='model':build()
    else:
        if shell:=shutil.which('pwsh.exe'):os.environ.setdefault('WF_AUDIT_POWERSHELL',shell)
        raking.rig.art.use_host_shell()
        with raking.rig.art.background_scope(OUT,task='Review dorsal grille and access landing'),acceptance_session():
            {'stage':stage,'capture':capture,'install':install}[sys.argv[1]]()
