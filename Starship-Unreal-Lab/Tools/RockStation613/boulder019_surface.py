"""Identify the loose boulder at the mine entrance and project its base colour alone."""
from pathlib import Path
import sys

import numpy as np
from PIL import Image, ImageDraw
from shoulder_transit import art, evidence, lab, scene
sys.path.insert(0,str(lab/'Tools'))
from Workflow.builds import digest, load, write


def sample(texture, uv):
    height,width=texture.shape[:2]
    xy=uv*[width,height]-.5
    lo=np.floor(xy).astype(int)
    x,y=lo.T
    a,b=(xy-lo).T
    return sum(texture[(y+dy)%height,(x+dx)%width]*weight[:,None]
               for dx,dy,weight in ((0,0,(1-a)*(1-b)),(1,0,a*(1-b)),(0,1,(1-a)*b),(1,1,a*b)))


def main():
    output=evidence/'DriftCut719/boulder019'
    output.mkdir(exist_ok=True)
    row,=[r for r in load(lab/'Content/World428/Data/assembly.json')['pieces'] if r['id']=='belt_mine/019']
    native_file=evidence/'Rock568/native-main/reload.json'
    stone,=[p for p in load(native_file)['parts'] if p['asset'].endswith('/SM_W04_Mine_Boulder')]
    assert row['asset'].endswith('/Placed/SM_W04_Mine_Boulder') and not row.get('visualAsset') and stone['triangles']==80
    section,=stone['sections']
    faces=np.asarray(section['indices']).reshape(-1,3)
    xyz=np.asarray(section['vertices'])[:,[1,0,2]]*[-1,1,1]
    axes=np.asarray([row[k+'AxisUe'] for k in 'xyz'])
    triangles=((xyz@axes*row['scale']+row['locationUeCm'])/100)[faces]
    cam=scene.cameras()['approach-near']
    frame=Path(cam['image'])
    assert digest(frame)==load(evidence/'DriftCut719/right-wall/cross-view.json')['sourceImages']['approach-near']
    photo=np.asarray(Image.open(frame).convert('RGB'))
    depth,_,face=scene.raster(cam,[triangles])
    yy,xx=np.where(face>=0)
    ids=face[yy,xx]
    f=640/np.tan(np.deg2rad(cam['fov']/2))
    rays=cam['basis'][0]+((xx+.5-640)[:,None]*cam['basis'][1]-(yy+.5-360)[:,None]*cam['basis'][2])/f
    hits=cam['eye']+rays*depth[yy,xx,None]
    edges=triangles[ids,1:]-triangles[ids,:1]
    gr=edges@edges.transpose(0,2,1)
    bary=np.linalg.solve(gr,(edges@(hits-triangles[ids,0])[:,:,None])).squeeze(-1)
    assert np.min(bary)>-1e-5 and np.max(bary.sum(1))<1.00001
    uv=np.asarray(section['uv'])[faces[ids]]
    coords=uv[:,0]+np.einsum('ij,ijk->ik',bary,uv[:,1:]-uv[:,:1])
    bc=art/'ART-WORLD-13-belt-mine-rocks-v1/candidate-rocks-p0/textures/T_W13_BeltRock_BC.png'
    texture=np.asarray(Image.open(bc).convert('RGB')).astype(float)
    rgb=sample(texture,coords)
    neutral=np.full_like(photo,32)
    neutral[yy,xx]=np.uint8(np.rint(rgb))
    rect=(int(xx.min())-8,int(yy.min())-5,int(xx.max())+9,int(yy.max())+6)
    before=Image.fromarray(photo).crop(rect)
    after=Image.fromarray(neutral).crop(rect)
    board=Image.new('RGB',(before.width*2+5,before.height),(60,60,60))
    board.paste(before,(0,0));board.paste(after,(before.width+5,0))
    board.save(output/'shipping-and-basecolor-native.png')
    marked=Image.fromarray(photo)
    ImageDraw.Draw(marked).rectangle(rect,outline='#ffd989')
    marked.save(output/'approach-near-locator.png')
    lum=np.array([.2126,.7152,.0722])
    image_lum=photo@lum
    base_lum=neutral@lum
    # Compare differences within a single triangle to exclude jumps at model edges.
    gradients=[]
    for dy,dx in [(0,1),(1,0)]:
        y,x=yy+dy,xx+dx
        keep=face[y,x]==ids
        gradients.extend(zip((image_lum[y,x]-image_lum[yy,xx])[keep],(base_lum[y,x]-base_lum[yy,xx])[keep]))
    correlation=float(np.corrcoef(np.array(gradients).T)[0,1])
    result=dict(instance=row['id'],visual=stone['asset'],nativeSource=str(native_file),nativeSha=digest(native_file),
        texture=str(bc),textureSHA=digest(bc),frameSHA=digest(frame),triangles=len(faces),projectedPixels=len(xx),
        bounds=[int(xx.min()),int(yy.min()),int(xx.max()),int(yy.max())],forwardDepthAt505_177M=float(depth[177,505]),
        withinTrianglePixelPairs=len(gradients),lumaGradientCorrelation=correlation,
        images='Left: Shipping. Right: unlit bilinear base-colour projection from native UV0; no normal map, mip filtering, shadows or exposure. Correlation is descriptive and does not attribute a percentage of the final lighting.')
    write(output/'material-source.json',result)
    print(result)


if __name__=='__main__':
    main()
