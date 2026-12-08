"""Project the portion of the mine link that misses the crew cabin, at the released player camera."""
import numpy as np
from PIL import Image,ImageDraw,ImageFont
from extraction_face import game,released,folder,unpack
from north_drift import source_file,triangles
from drift_views import render
from views import equipment


def halve(poly,axis,limit):
    inside,outside=[],[]
    for a,b in zip(poly,np.roll(poly,-1,axis=0)):
        da,db=a[axis]-limit,b[axis]-limit
        if da*db<0:
            pt=a+(b-a)*(da/(da-db))
            inside.append(pt);outside.append(pt)
        if db<=0:inside.append(b)
        if db>=0:outside.append(b)
    return inside,outside


def fan(poly):
    return [[poly[0],a,b] for a,b in zip(poly[1:],poly[2:])]


def released_site():
    model=unpack(folder/'SM_W14_MotherRock.fbx')
    geom={'mother':model['tris'][:,:,[1,0,2]]/100}
    rows=game.read(released/'assembly-candidate.json')['pieces']
    for r in rows:
        if r['site']!='belt_mine' or '/foundation' in r['id']:continue
        k=r['id'].split('/')[-1]
        if k in ('006','007'):
            p=folder.parent/'rock-joint'/('Visual-'+r['asset'].split('/')[-1]+'.json')
            geom[k]=np.asarray(game.read(p))/100
        else:
            geom[k]=triangles(r,source_file(r))
    geom['berth']=next(t for n,t,c in equipment() if n=='berth')
    return rows,geom


if __name__=='__main__':
    out=game.lab/'Automation/Evidence/CrewModule617/link'
    out.mkdir(parents=True,exist_ok=True)
    rows,geom=released_site()
    # The body, rather than the offset tank, defines the corner of the cabin.
    module=next(r for r in rows if r['id']=='belt_mine/reuse00')
    fbx=source_file(module)
    names=[]
    for line in (fbx.parent.parent/'obj'/(fbx.stem+'.obj')).read_text('utf8').splitlines():
        if line.startswith('g '):group=line[2:].strip()
        if line.startswith('f '):names.append(group)
    wall=geom['reuse00'][np.asarray(names)=='body'].reshape(-1,3)
    x,y=wall[:,0].max(),wall[:,1].min()
    # Split at the actual corner; masking whole long truss faces would overstate the defect.
    missed=[];retained=[]
    for tri in geom['reuse03']:
        end,rest=halve(tri,0,x)
        retained.extend(fan(rest))
        if end:
            free,landed=halve(end,1,y)
            missed.extend(fan(free));retained.extend(fan(landed))
    geom['reuse03']=np.array(retained)
    geom['free-tip']=np.array(missed)
    points=geom['free-tip'].reshape(-1,3)
    data=dict(wallCornerSiteM=[x,y],spanBeyondWallM=float(y-points[:,1].min()),
              longitudinalOverlapM=float(x-points[:,0].min()),source=game.digest(fbx),views={})
    font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',19)
    captures=released/'terminal/shipping/720'
    for cam in game.read(captures/'phase-108.json')['presentationMetrics']['samples']:
        src=captures/cam['file']
        _,ids=render(geom,cam,face_ids_for='free-tip')
        mask=Image.fromarray(np.uint8(ids>0)*255)
        box=mask.getbbox()
        im=Image.open(src).convert('RGB')
        visible=int(np.count_nonzero(ids))
        data['views'][cam['file']]=dict(image=game.digest(src),upperBoundPixels=visible,box=box)
        if box and cam['file']=='berth-wide.png':
            draw=ImageDraw.Draw(im)
            draw.rectangle((box[0]-4,box[1]-4,box[2]+4,box[3]+4),outline='#ffd26e',width=2)
            draw.line([(box[2]+5,box[3]+4),(box[2]+50,box[3]+30),(box[2]+166,box[3]+30)],fill='#ffd26e',width=2)
            draw.text((box[2]+52,box[3]+6),'连廊伸出舱壁处',font=font,fill='#ffe4a3',stroke_width=1,stroke_fill='#181820')
            im.save(out/'berth-location.jpg',quality=92)
            mask.save(out/'projected-pixels.png')
    data['limits']='CPU projection at the native camera including site geometry. HUD, ships and distant belt stones are omitted; counts are upper bounds.'
    game.write(out/'visibility.json',data)
    print(data)
