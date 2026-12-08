"""Lower the middle dorsal pressing into its existing roof flange; units are ship cm."""
from pathlib import Path
import os
import sys
import shutil
import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'K01HullFinish'))
import geometry as geom
import raking
from raking import game, w
from Workflow.resource_budget import acceptance_session

OUT = raking.OUT.parent / HERE.name
BASE = Path(game.read(raking.OUT / 'selected-assets.json')['directory'])
KEY = 'part_02484'
RIM = np.array([[-804,-275],[-461,-275],[-413,-236],[-413,236],
                [-461,275],[-804,275],[-852,236],[-852,-236]], dtype=float)


def edge_distance(xy):
    direction = np.roll(RIM, -1, axis=0) - RIM
    inward = np.column_stack((-direction[:,1], direction[:,0])) / np.linalg.norm(direction,axis=1)[:,None]
    return ((xy[:,None,:]-RIM)*inward).sum(2).min(1)


def build():
    OUT.mkdir(parents=True, exist_ok=True)
    row = geom.sources()[KEY]
    mesh = geom.f.batch_models(Path(row['fbx']), {KEY})[KEY]
    scale = np.array([100.,-100.,100.])
    xyz = mesh['V']*scale+row['pivotCm']
    faces = mesh['corners'].reshape(-1,3)
    ctr = xyz[faces].mean(1)
    slots = np.array(mesh['slots'])[mesh['mat']]
    mask = (edge_distance(ctr[:,:2]) > -.01) & (ctr[:,2]>343) & np.isin(slots,['K01_Sage','K01_Graphite'])
    selected = np.flatnonzero(mask)
    assert len(selected)==2308 and np.all(np.diff(selected)==1)
    vertices = np.unique(faces[mask])
    assert not np.intersect1d(vertices,faces[~mask]).size
    xyz_selected = xyz[vertices]
    d = edge_distance(xyz_selected[:,:2])
    assert d.min()>-.005
    original_rise = 23.-.018*abs(xyz_selected[:,1])
    # Same plan outline, locked seating edge and two original 5.6 cm-deep catch
    # pockets. Ease down the near-vertical hem and spread the last part of the
    # fold over the existing crown triangles, without adding an overlapping sheet.
    old_stations = [0,.4,2.7,3.5,9.5,19.]
    old_profile = np.interp(d, old_stations,[0,.15,.26,.35,.76,1.])
    relief = np.interp(d,[0,.4,2.7,3.5,9.5,19.,32.],[0,.45,1.25,1.7,4.9,8.2,9.4])
    dz = relief-original_rise*old_profile
    new_v = mesh['V'].copy()
    new_v[vertices,2] += dz/100.
    after = new_v*scale+row['pivotCm']
    low = (d<.05)
    assert abs(dz[low]).max()<.002 and dz.min()>-15
    for yy in [-193.,193.]:
        latch = (abs(xyz_selected[:,0]+778)<14.1)&(abs(xyz_selected[:,1]-yy)<10.1)
        assert latch.sum()>12
    # Check clearance on the installed underlying roof, including the two catch
    # bottoms. Use vertical triangle intersections, independent of the fold formula.
    from importlib.util import spec_from_file_location, module_from_spec
    spec=spec_from_file_location('stock_lookup',HERE.parent/'K01LowRidgeA1/check_mesh.py')
    lookup=module_from_spec(spec);spec.loader.exec_module(lookup)
    # Exclude just this lid, then sample the remainder of the installed mesh.
    bare = dict(mesh,corners=faces[~mask].ravel(),sizes=mesh['sizes'][~mask],mat=mesh['mat'][~mask])
    deck=lookup.Roof(bare,row['pivotCm'])
    pts=after[faces[mask]]
    centers = pts.mean(1)
    qs=np.vstack([after[vertices],centers,(pts[:,0]+pts[:,1])/2,(pts[:,1]+pts[:,2])/2,(pts[:,2]+pts[:,0])/2])
    ds=edge_distance(qs[:,:2])
    qs=qs[ds>5.]
    bottom=np.array([deck.hit(x,y) for x,y,_ in qs])
    gap=qs[:,2]-bottom
    catch=(abs(qs[:,0]+778)<14.1)&(abs(abs(qs[:,1])-193)<10.1)
    assert gap.min()>0.25 and gap[catch].min()>2, (gap.min(),gap[catch].min())
    # Carry every split or shared shading normal through the deformation.
    # Average rotation only for corners that had the same position and normal.
    def unit(v):return v/np.linalg.norm(v,axis=-1,keepdims=True)
    def normals(v):
        t=v[faces[mask]]
        return unit(np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]))
    a,b=normals(mesh['V']),normals(new_v)
    axis=np.cross(a,b)[:,None,:]
    original=mesh['N'].reshape(-1,3,3)[mask]
    rotated=original+np.cross(axis,original)+np.cross(axis,np.cross(axis,original))/(1+(a*b).sum(1)[:,None,None])
    keys=np.column_stack((mesh['V'][faces[mask].ravel()],original.reshape(-1,3))).round(7)
    _,ids=np.unique(keys,axis=0,return_inverse=True)
    summed=np.zeros((ids.max()+1,3))
    np.add.at(summed,ids,rotated.reshape(-1,3))
    shades=unit(summed)
    doc=geom.fx.read(Path(row['fbx']))
    geo=next(t for t in doc['top'] if t.name=='Objects').one('Geometry')
    geo.one('Vertices').props[0]=geom.fx.array('d',new_v.ravel())
    layer=geo.one('LayerElementNormal')
    index=geom.fx.value(layer.one('NormalsIndex').props[0]).reshape(-1,3).copy()
    old=geom.fx.value(layer.one('Normals').props[0]).reshape(-1,3)
    index[mask]=len(old)+ids.reshape(-1,3)
    layer.one('NormalsIndex').props[0]=geom.fx.array('i',index.ravel())
    layer.one('Normals').props[0]=geom.fx.array('d',np.vstack((old,shades)).ravel())
    dst=OUT/'model'/(KEY+'.fbx')
    dst.parent.mkdir(exist_ok=True)
    dst.write_bytes(geom.fx.write_bytes(doc))
    saved=geom.f.batch_models(dst,{KEY})[KEY]
    assert np.array_equal(saved['V'],new_v) and np.array_equal(saved['N'].reshape(-1,3,3)[~mask],mesh['N'].reshape(-1,3,3)[~mask])
    assert all(np.array_equal(saved[k],mesh[k]) for k in ('mat','sizes','corners'))
    assert all(np.array_equal(saved['UV'][k],uv) for k,uv in mesh['UV'].items())
    witness=[(after[vertices[i]]-row['pivotCm']).tolist() for i in [np.argmin(dz),np.argmin(abs(d-9.5))]]
    game.write(OUT/'model/row.json',dict(row,fbx=str(dst),sha256=game.digest(dst),parentFbx=row['sha256'],crownWitness=witness))
    stats=dict(panelTriangles=int(mask.sum()),outerDimensionsCm=[439,550],peakLoweringCm=float(-dz.min()),crownAboveDeckDesignCm=9.4,
               pocketDepthCm=5.6,minSampledPocketBackClearanceCm=float(gap[catch].min()),clearanceSamples=len(qs))
    game.write(OUT/'geometry.json',stats)
    print(stats,flush=True)


def stage():
    row=game.read(OUT/'model/row.json')
    text=(w.OUT/'native-planes.py').read_text('utf8').replace('sections={};errors=[1e9]*3',
        'points=row["orientationWitnessesLocalCm"]+row["crownWitness"];sections={};errors=[1e9]*len(points)').replace('enumerate(row["orientationWitnessesLocalCm"])','enumerate(points)')
    native=OUT/'native-import.py'
    native.write_text(text,encoding='utf8')
    mount=w.f.camera.stage(prior=BASE,out=OUT,here=HERE,layer='z'*177+'K01RoofPress_166_P',
        ancestors=(*w.f.camera.mounted_parents(BASE),w.OUT.parent/'K01NoseSkid976/legacy-materials'),packages=[row['asset']],
        dependencies=sorted(set(row['slotAssets'].values())),extra_recipe={'rows':{KEY:row}},native_script=native)
    game.write(OUT/'selected-assets.json',dict(directory=str(mount),base=str(BASE)))
    print(mount,flush=True)


def capture():
    mount=Path(game.read(OUT/'selected-assets.json')['directory'])
    baseline=raking.OUT
    raking.OUT=OUT
    raking.capture(mount,{k:raking.CASES[k] for k in ['top','stern']})
    for key,box in [('top',(300,275,655,605)),('stern',(343,258,672,382))]:
        images=[Image.open(root/'raking'/group.name/key/'ground.png').convert('RGB') for root,group in [(baseline,BASE),(OUT,mount)]]
        for suffix,crop in [('whole',None)]+([('detail',box)] if box else []):
            pair=[i.crop(crop) for i in images] if crop else images
            size=(600,round(600*pair[0].height/pair[0].width)) if crop else (720,405)
            board=Image.new('RGB',(2*size[0]+12,size[1]+39),(24,29,30))
            draw=ImageDraw.Draw(board);font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',20)
            for j,im in enumerate(pair):
                x=j*(size[0]+12)
                draw.text((x+8,5),('改前','改后')[j],fill='white',font=font)
                board.paste(im.resize(size,Image.Resampling.LANCZOS),(x,39))
            board.save(OUT/(key+'-'+suffix+'.jpg'),quality=95,subsampling=0)


def install():
    prev=game.read(w.OUT.parent/'K01HullGeometry/isolated.json')
    root=Path(prev['root'])
    assert root.resolve()==(w.f.prior.art.LAB/'Builds/Wayfarer-LaneBerths/Windows').resolve()
    dest=root/'WayfarerCandidate/Content/Paks'
    mount=Path(game.read(OUT/'selected-assets.json')['directory'])
    previous_pair=game.read(w.OUT.parent/'K01HullGeometry/selected-assets.json')
    required={**game.read(Path(previous_pair['base'])/'bundle/files.json'), **prev['bundle']}
    assert all(game.digest(dest/k)==v for k,v in required.items())
    bundle=game.read(mount/'bundle/files.json')
    for k,v in bundle.items():
        assert Path(k).name==k and game.digest(mount/'bundle'/k)==v
        if not (dest/k).exists():os.link(mount/'bundle'/k,dest/k)
        assert game.digest(dest/k)==v
    game.write(OUT/'isolated.json',dict(root=str(root),mount=mount.name,bundle=bundle))


if __name__=='__main__':
    if sys.argv[1]=='model':build()
    else:
        if shell:=shutil.which('pwsh.exe'):os.environ.setdefault('WF_AUDIT_POWERSHELL',shell)
        raking.rig.art.use_host_shell()
        with raking.rig.art.background_scope(OUT,task='K01 dorsal lid verification'),acceptance_session():
            {'stage':stage,'capture':capture,'install':install}[sys.argv[1]]()
