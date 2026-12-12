"""Deterministic lookup for the existing W01 catalogue. Angles are in system space."""
from pathlib import Path
import json, hashlib
import numpy as np
from PIL import Image

SOURCE=(Path(__file__).resolve().parents[3]/'Starship-Interior/artifacts/gameplay-art'/
        'ART-WORLD-01-system-foundation-v1/staging-p0/data/starfield-catalog.json')
DIGEST='c3b07e309d44f401969b93f487f68fdd4a55d37f8ea1ac53df0ec06de17d4ec0'
RES=256
PAD=.005
def arm(data):
    # Unresolved distant light in catalogue coordinates, no screen noise or clock.
    rng=np.random.default_rng(data['seed'])
    u=np.arange(1024)[None,:]/1024.
    z=(np.arange(256)[:,None]+.5)/256.-.5
    def lowpass(w,h):
        a=rng.normal(size=(h+1,w))
        i=np.floor(u*w).astype(int);j=np.floor((z+.5)*h).astype(int)
        x=u*w-i;y=(z+.5)*h-j
        x=x*x*(3-2*x);y=y*y*(3-2*y)
        p=i+1;p[p==w]=0
        return (1-y)*((1-x)*a[j,i]+x*a[j,p])+y*((1-x)*a[j+1,i]+x*a[j+1,p])
    depth=lowpass(8,4)*.46+lowpass(28,9)*.32+lowpass(64,20)*.16
    edges=sum(lowpass(24*(2**i),7*(2**i))*(.64**i) for i in range(6))
    groups=lowpass(17,5)*.38+lowpass(45,14)*.21
    latitude=z*1.35
    spread=np.radians(data['bandSigmaDeg'])
    rise=latitude+.037*depth
    core=np.exp(-.5*(rise/spread)**2)
    clusters=np.exp(-.5*((latitude+depth*.07)/(.52*spread))**2)*np.clip(1+groups+.15*edges,.18,2.5)
    rift=np.exp(-.5*((latitude+.029*edges+.056*depth)/(.137*spread))**2)
    light=np.clip((core*(.54+.13*depth+.10*edges)+.46*clusters)*(1.-.56*rift),0,2.3)
    light*=1-np.clip((np.abs(z)-.45)*20,0,1)
    # Square-root encoding preserves the faintest gradients through an eight-bit lookup.
    chroma=np.clip(.16*depth+.16*edges,-.43,.43)
    rgb=light[:,:,None]*np.stack([.85+chroma*.5,.88+chroma*.13,1.-chroma*.26],axis=-1)
    return np.rint(np.sqrt(rgb.clip(0,3)/3.)*255).astype(np.uint8)

def prepare(out):
    raw=SOURCE.read_bytes()
    assert hashlib.sha256(raw).hexdigest()==DIGEST
    data=json.loads(raw)
    stars=data['stars']
    assert len(stars)==9600 and data['galacticPole']==[.279962,.549926,.786894]
    pts=np.array([s['d'] for s in stars])
    pts/=np.linalg.norm(pts,axis=1)[:,None]
    # 6 faces in a 3 by 2 array. Duplicate edge coverage, not the energy:
    # precisely one face and one cell are used for any given pixel.
    cells={}
    for i,p in enumerate(pts):
        for k in range(3):
            b=abs(p[k])
            if b<.54:continue
            uv=p[[(k+1)%3,(k+2)%3]]/b
            centre=RES*.5*(1+uv)
            extra=RES*.5*PAD/(b*(b-PAD))
            lo=np.floor(centre-extra).astype(int).clip(0,RES)
            hi=np.floor(centre+extra).astype(int).clip(-1,RES-1)
            for y in range(lo[1],hi[1]+1):
                for x in range(lo[0],hi[0]+1):
                    cells.setdefault((x+k*RES,y+int(p[k]<0)*RES),[]).append((i,*uv))
    atlas=np.zeros((1024,1024,4),dtype=np.uint8)
    records=atlas[512:768].reshape(-1,8)
    cursor=0
    unique=set()
    for (x,y),near in cells.items():
        assert len(near)<=4 and cursor+len(near)<=len(records)
        atlas[y,x]=[cursor&255,cursor>>8&255,cursor>>16,len(near)]
        for i,u,v in near:
            unique.add(i)
            # Store a small overrun for the footprint on the neighbouring face.
            uv=np.rint((np.array([u,v])/2.0625+.5)*65535).astype('<u2')
            assert max(abs((uv.astype(float)/65535-.5)*2.0625-[u,v]))<1.59e-5
            records[cursor,:4]=uv.view('u1')
            records[cursor,4:7]=np.rint(np.array(stars[i]['rgb'])*255)
            records[cursor,7]=round(stars[i]['m']/7*255)
            cursor+=1
    band=arm(data)
    atlas[768:,:,:3]=band
    atlas[768:,:,3]=255
    assert len(unique)==len(stars)
    Image.fromarray(atlas).save(out/'T_W01_Angular.png')
    assert np.array_equal(np.asarray(Image.open(out/'T_W01_Angular.png')),atlas)
    return dict(catalog= DIGEST,stars=len(stars),paddingRadians=PAD,entries=cursor,
                maxInCell=max(map(len,cells.values())),bytes=atlas.nbytes)
