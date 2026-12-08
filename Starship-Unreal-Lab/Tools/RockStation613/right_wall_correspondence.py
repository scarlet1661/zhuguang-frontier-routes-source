"""Locate the right-wall marks in both actual approach cameras. Refers to site-space geometry."""
from itertools import product
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from drift_cut_review import E, W, out, read, scene, sha, write

folder=out/'right-wall'
ref=E/'BinFold715/normal/shipping/720'
seeds={'approach-far':[(868,145),(868,162),(868,178)],
       'approach-near':[(920,405),(1018,355),(1105,318)]}


def main():
    basis=read(E/'Bench706/north-wall710-review.json')['basis']
    rock=scene.loadfbx(basis['foundation574/rock00']['file'],basis['foundation574/rock00']['sha256'])
    rim=W.parent/'ART-WORLD-14-belt-environment-v1/candidate-rim-p0'
    history=read(rim/'data/build-report.json')
    model=rim/history['candidate']['fbx']
    assert np.array_equal(rock,scene.loadfbx(model,history['candidate']['sha256']))
    src=E/'RockStation613/author-p0/launch-channel/SM_W14_MotherRock.fbx'
    original=scene.loadfbx(src,history['source']['sha256'])
    tree=scene.K.read(str(model))
    geometry=next(n for n in tree['top'] if n.name=='Objects').one('Geometry')
    raw=np.asarray(scene.K.value(geometry.one('PolygonVertexIndex').props[0])).reshape(-1,3)
    assert (raw[:,-1]<0).all() and (raw[:,:2]>=0).all()
    corners=np.where(raw<0,-1-raw,raw)
    names={v['id']:history['beds']['blocks'][v['block']]['name'] for v in history['beds']['vertices']}
    with np.load(E/'Mouth620/bench/site.npz') as bag:
        obstacles=[bag[k] for k in bag if k!='foundation574/rock00']
    obstacles.append(scene.loadfbx(basis['north-wall624']['file'],basis['north-wall624']['sha256']))
    cameras=scene.cameras()
    images={name:Image.open(ref/(name+'.png')).convert('RGB') for name in seeds}
    owner={}
    measures={}
    for name,cam in cameras.items():
        depth,which,face=scene.raster(cam,[rock,*obstacles])
        owner[name]=face.copy()
        owner[name][which!=0]=-1
        f=640/np.tan(np.deg2rad(cam['fov']/2))
        other=next(n for n in seeds if n!=name)
        rows=[]
        for i,(x,y) in enumerate(seeds[name],1):
            assert which[y,x]==0
            v=cam['basis'][0]+((x+.5-640)*cam['basis'][1]-(y+.5-360)*cam['basis'][2])/f
            p=cam['eye']+depth[y,x]*v
            reproj,z=scene.proj(cam,p)
            assert np.allclose(reproj,[x+.5,y+.5]) and z>0
            uv,z2=scene.proj(cameras[other],p)
            n=int(face[y,x])
            rows.append(dict(id=i,pixel=[x,y],triangle=n,siteM=p.tolist(),
                original619UndercutBlocks=sorted({names[v] for v in corners[n] if v in names}),
                matchesPre619Triangle=n<len(original) and bool(np.array_equal(original[n],rock[n])),
                projectsIntoOtherView=uv.tolist(),insideOtherFrame=bool(z2>0 and 0<=uv[0]<1280 and 0<=uv[1]<720)))
        measures[name]=rows
    font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',16)
    for name,rows in measures.items():
        other=next(n for n in seeds if n!=name)
        draw=ImageDraw.Draw(images[name])
        for r in rows:
            x,y=r['pixel']
            draw.ellipse((x-3,y-3,x+3,y+3),outline='yellow',width=1)
            draw.text((x+7,y-8),('F' if name.endswith('far') else 'N')+str(r['id']),fill='yellow',font=font,stroke_width=1,stroke_fill='black')
            if r['insideOtherFrame']:
                u,v=np.floor(r['projectsIntoOtherView']).astype(int)
                r['otherPixelOwnerTriangle']=int(owner[other][v,u])
        images[name].save(folder/(name+'-points.png'))
    distances=[np.linalg.norm(np.array(a['siteM'])-b['siteM']) for a,b in product(*measures.values())]
    write(folder/'cross-view.json',dict(samples=measures,minSampleSeparationM=float(min(distances)),
        sourceImages={n:sha(ref/(n+'.png')) for n in seeds},sourceRock=basis['foundation574/rock00'],
        scope='Distance refers to six sampled hits, not minimum separation of complete features. Projection does not imply visibility.'))
    print(measures,min(distances))


if __name__=='__main__':main()
