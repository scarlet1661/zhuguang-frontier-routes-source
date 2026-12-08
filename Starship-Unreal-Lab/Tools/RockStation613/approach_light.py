"""Identify shadows on the excavated cavern from the actual player camera and prepared belt meshes."""
import sys
import numpy as np
from PIL import Image, ImageFilter
from candidate_review import game
from launch_channel import folder
from north_drift import ue_basis, xyz
sys.path.insert(0,str(game.lab/'Tools/Surface577'))
from trace_approach_shadows import cast_parallel, geometry
from compare_rock_relief import sample_region
sys.path.insert(0,str(game.lab/'Tools/Outer561'))
from review import unpack

out=folder/'approach-light'
table_path=game.lab/'Content/World428/Data/environment571.json'
rois={'upper':(45,60,212,438),'lower':(262,432,625,670)}

def caster(row,models):
    basis=np.array([row[k+'AxisUe'] for k in 'xyz'])
    return models[row['mesh']]@basis*row['scale']+row['locationUeCm']

def trace(points,tris,d):
    side=np.cross(d,[0.,0.,1.])
    side/=np.linalg.norm(side)
    axes=np.stack((side,np.cross(d,side),d))
    p=points@axes.T;t=tris@axes.T
    finite=np.isfinite(p[...,0])
    if not finite.any():return np.zeros(finite.shape,dtype=bool)
    lo,hi=p[finite].min(0),p[finite].max(0)
    keep=((t.max(1)[:,:2]>=lo[:2])&(t.min(1)[:,:2]<=hi[:2])).all(1)&(t.max(1)[:,2]>lo[2])
    return cast_parallel(points,tris[keep],d)&finite

def inputs():
    table=game.read(table_path)
    models={}
    for key,entry in table['assets'].items():
        path=game.lab.parent/entry['source']
        assert game.digest(path)==entry['sourceSHA']
        models[key]=geometry(path)['triangles'][:,:,[1,0,2]]
    return table,models

def run():
    out.mkdir(exist_ok=True)
    frame=folder/'720/approach-near.png'
    cap=game.read(frame.parent/'captures.json')
    assert cap['images'][frame.name]==game.digest(frame)
    sc=next(s for s in cap['samples'] if s['file']==frame.name)
    pos,rot,scale=sc['siteRoot'].split('|')
    root=ue_basis(xyz(rot))
    eye=xyz(sc['siteCameraCm']); basis=ue_basis(xyz(sc['rotation']))@root.T
    assert np.allclose((xyz(sc['camera'])-xyz(pos))@root.T,eye,atol=.01,rtol=0)
    lights=game.read(game.lab/'Automation/Evidence/Surface577/scene-lights-native/read.json')['lights']
    fill=next(i for i in lights if i['actor']=='DirectionalLight_1')
    dirs={'fill':-ue_basis(fill['rotation'])[0]@root.T,
          'star':np.array(game.read(game.lab/'Automation/Evidence/Environment571/sky-reference.json')['siteDirectionToStar'])}
    raw=folder/'SM_W14_MotherRock.fbx'
    assert game.digest(raw)==game.read(folder/'launch-reopen.json')['fbxSHA']
    source=unpack(raw);mother={'triangles':source['tris'],'normals':source['normals']}
    table,models=inputs()
    image=Image.open(frame).convert('RGB')
    focal=640/np.tan(np.deg2rad(sc['fov']/2))
    board=image.copy();result={}
    for key,rect in rois.items():
        x,y,X,Y=rect
        depth,_=sample_region(mother,eye,basis,focal,rect,dirs['star'])
        yy,xx=np.mgrid[y:Y,x:X]
        rays=basis[0]+(xx[...,None]+.5-640)/focal*basis[1]-(yy[...,None]+.5-360)/focal*basis[2]
        with np.errstate(invalid='ignore'):
            p=eye+rays*depth[...,None]
        p[~np.isfinite(depth)]=np.nan
        np.savez_compressed(out/(key+'.npz'),points=p[::6,::6],frame=cap['images'][frame.name])
        result[key]={}
        for row in table['instances']:
            mesh=caster(row,models)
            for kind,d in dirs.items():
                if not trace(p[::6,::6],mesh,d).any():continue
                mask=trace(p,mesh,d)
                name=kind+'-'+row['id']
                m=Image.fromarray(np.uint8(mask)*255)
                m.save(out/(key+'-'+name+'.png'))
                edge=np.asarray(m.filter(ImageFilter.MaxFilter(5)))>np.asarray(m.filter(ImageFilter.MinFilter(5)))
                board.paste('#e69459' if kind=='fill' else '#65cef1',rect,Image.fromarray(edge))
                yp,xp=np.nonzero(mask)
                result[key][name]=dict(pixels=len(xp),bounds=[int(x+xp.min()),int(y+yp.min()),int(x+xp.max()),int(y+yp.max())])
    board.save(out/'predicted.png')
    game.write(out/'projection.json',dict(original=cap['images'][frame.name],receiver=game.digest(raw),
        table=game.digest(table_path),directions={k:v.tolist() for k,v in dirs.items()},regions=rois,projections=result))
    print(result)

if __name__=='__main__': run()
