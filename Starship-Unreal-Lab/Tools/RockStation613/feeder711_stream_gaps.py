"""Check if gaps between falling stones survive projection by sampling the actual mesh."""
import numpy as np
from PIL import Image,ImageDraw

from feeder711 import family,out
from feeder711_edges import project_parts
from left_face699 import ue_basis,xyz
from playable_study import read,write


def hits(tris, eye, rays):
    # Distances along a short line of sight samples, both face windings included.
    a,b,c=tris.transpose((1,0,2))
    e=b-a; f=c-a
    p=np.cross(rays[:,None,:],f)
    det=(p*e).sum(2)
    inv=np.divide(1.,det,out=np.zeros_like(det),where=np.abs(det)>1e-9)
    orig=eye-a
    u=(p*orig).sum(2)*inv
    q=np.cross(orig,e)
    v=(rays@q.T)*inv
    t=(q*f).sum(1)*inv
    return np.where((u>=0)&(v>=0)&(u+v<=1)&(t>0),t,np.inf).min(1)


def main():
    spec=read(family/'motion-stream-fall-p0/data/unreal-stream-fall.json')
    path=spec['trajectory']; cycle=spec['cycle']
    lip=np.array(path['lipUeCm'])/100
    velocity=np.array(path['dirUnit'])*path['v0CmPerSec']/100
    gravity=np.array([0,0,-path['gravityCmPerSec2']/100])
    t=np.linspace(0,.82,83)
    trail=lip+t[:,None]*velocity+.5*t[:,None]**2*gravity
    shot=next(s for s in read(out/'uv/720/captures.json')['samples'] if s['file']=='berth-wide.png')
    eye=xyz(shot['siteCameraCm'])/100
    axes=ue_basis(xyz(shot['rotation']))@ue_basis(xyz(shot['siteRoot'].split('|')[1])).T
    focus=640/np.tan(np.deg2rad(shot['fov']/2))
    c=(trail-eye)@axes.T
    px=np.array([640.,360.])+focus*c[:,1:]*[1,-1]/c[:,0,None]
    rays=trail-eye
    rays/=np.linalg.norm(rays,axis=1)[:,None]
    scene=project_parts()
    stream=scene.pop('stream').reshape(-1,8,3,3)
    fixed=hits(np.concatenate(list(scene.values())),eye,rays)
    coverage=[]
    for frame in range(90):
        nearest=np.full(len(t),np.inf)
        for lump,record in zip(stream,spec['lumps'],strict=True):
            tau=(frame/30-record['releaseTimeSec'])%cycle['periodSec']
            if tau>cycle['tauEndSec']:continue
            centre=np.array(record['startUeCm'])/100+tau*velocity+.5*tau*tau*gravity
            displaced=lump+(centre-np.array(record['restCentreUeCm'])/100)
            nearest=np.minimum(nearest,hits(displaced,eye,rays))
        coverage.append(np.where(nearest<fixed,2,np.where(fixed<=np.linalg.norm(trail-eye,axis=1),0,1)))
    matrix=np.array(coverage)
    rgb=np.array([[37,43,50],[175,192,199],[180,115,48]],dtype='uint8')[matrix]
    folder=out/'uv/split/client-r2'
    chart=Image.new('RGB',(447,225),'#182027')
    chart.paste(Image.fromarray(rgb).resize((415,150),Image.Resampling.NEAREST),(16,30))
    d=ImageDraw.Draw(chart)
    d.text((16,8),'Lip                  projected trajectory                  bin',fill='white')
    d.text((16,186),'90 time samples | ochre: ore | pale: open | dark: feeder',fill='white')
    d.text((16,202),'CPU centreline rays; graph enlarged for inspection',fill='white')
    chart.save(folder/'arc-occupancy.png')
    result={}
    for name,sel in [('upper',t<.3),('middle',(t>=.3)&(t<.6)),('lower',t>=.6)]:
        part=matrix[:,sel]
        result[name]=dict(oreFraction=float((part==2).mean()),gapFraction=float((part==1).mean()),
                          fixedFraction=float((part==0).mean()),spanPx=float(np.linalg.norm(np.diff(px[sel],axis=0),axis=1).sum()))
    write(folder/'arc-occupancy.json',dict(segments=result,display='720p original projection',
        method='90 phases; 83 probes at 0.01 s intervals on ballistic centreline; ore and fixed feeder triangles. No lighting, antialiasing, or background rock depth in this diagnostic.'))
    print(result)


if __name__=='__main__':main()
