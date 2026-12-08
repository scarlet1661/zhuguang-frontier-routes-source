"""CPU normal-only comparison, reusing the actual arrival rays and triangle IDs."""
import sys
from pathlib import Path
import numpy as np
from PIL import Image
from foreground660_sample import lab, out, unpack, read

sys.path.insert(0,str(lab/'Tools/Foundation574'))
from check_views import xyz, ue_basis

def preview():
    src=read(out.parent/'Rim621/admission.json')
    old=unpack(Path(src['fbx']))
    new=unpack(out/'SM_MineRock_Foreground.fbx')
    shot=read(out/'source.json')['shot']
    rays=np.load(out/'near-faces.npz')
    faces=rays['faces']
    offset=rays['starts'][list(rays['keys']).index('foundation574/rock00')]
    yy,xx=np.where(faces>=0)
    ids=faces[yy,xx]-offset
    site=np.load(out.parent/'Rim621/candidate-rim.npy')
    # Verify corresponding FBX and site-space corners before interpolating shading.
    raw=old['tris'][::53].reshape(-1,3)
    xform=np.linalg.lstsq(np.column_stack((raw,np.ones(len(raw)))),site[::53].reshape(-1,3),rcond=None)[0]
    assert np.max(np.abs(old['tris']@xform[:3]+xform[3]-site))<.002
    basis=ue_basis(xyz(shot['rotation']))@ue_basis(xyz(shot['siteRoot'].split('|')[1])).T
    eye=xyz(shot['siteCameraCm'])/100
    focal=640/np.tan(np.deg2rad(shot['fov']/2))
    x0,_,y0,_=rays['roi']
    dirs=basis[0]+((xx+x0+.5-640)[:,None]*basis[1]-(yy+y0+.5-360)[:,None]*basis[2])/focal
    a,b,c=np.moveaxis(site[ids],1,0)
    ab,ac=b-a,c-a
    p=np.cross(dirs,ac)
    den=(ab*p).sum(1)
    u=((eye-a)*p).sum(1)/den
    v=(dirs*np.cross(eye-a,ab)).sum(1)/den
    assert u.min()>-.002 and v.min()>-.002 and (u+v).max()<1.002
    weights=np.column_stack((1-u-v,u,v))
    # One neutral directional light in site space. This panel shows shading only.
    normal_transform=np.linalg.inv(xform[:3]).T
    light=np.array([.5,-.8,.65]);light/=np.linalg.norm(light)
    for name,mesh in [('before',old),('after',new)]:
        n=np.einsum('ij,ijk->ik',weights,mesh['normals'][ids])@normal_transform
        n/=np.linalg.norm(n,axis=1)[:,None]
        value=np.rint(24+205*np.maximum(n@light,0))
        frame=np.full(faces.shape,18,dtype=np.uint8)
        frame[yy,xx]=value
        Image.fromarray(frame).save(out/('cpu-shading-'+name+'.png'))

if __name__=='__main__':
    preview()
