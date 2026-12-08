"""Verify and photograph the fitted roof revision without rendering unrelated views again."""
import argparse
from functools import lru_cache
import itertools
import math
from pathlib import Path
import re
import sys

import numpy as np

from cockpit_r18_views import ANGLES, UPPER, HATCH, CAPTIONS, camera
from stage import LAB, OUT, EXE, CONFIG, staged_link, load, write, digest


ART = camera.helm.OUT
OLD, NEW = 'r18', 'r19'
NORMAL = OUT/'normal-r19'
DEST = LAB/'Builds/Wayfarer-Playable-1011-R19/Windows'
PARENT = OUT/'normal-r18'
GEOM = ART/'native-r19'
MANIFEST = ART/'craft-r19/assembly.json'
MEDIA = ART/'craft-r19'
SITE={'starboard-gaspers':([634,128,166],[678,221.25,157],55)}
CAPTIONS={**CAPTIONS,'starboard-gaspers':'右舷检修面与双风口'}

def select_revision(revision):
    global OLD,NEW,NORMAL,DEST,PARENT,GEOM,MANIFEST,MEDIA
    if revision not in ('r19','r20','r21','r22'):raise ValueError('Unexpected cockpit revision')
    OLD,NEW='r'+str(int(revision[1:])-1),revision
    NORMAL=OUT/('normal-'+NEW)
    folder='Wayfarer-Playable-1012' if NEW=='r22' else 'Wayfarer-Playable-1011-'+NEW.upper()
    DEST=LAB/'Builds'/folder/'Windows'
    PARENT=OUT/('normal-'+OLD)
    GEOM=ART/('native-'+NEW); MANIFEST=ART/('craft-'+NEW)/'assembly.json'; MEDIA=ART/('craft-'+NEW)
    revised_regions.cache_clear()

def verify_art():
    model = load(MANIFEST)
    old, new = (load(ART/('native-'+r)/'cooked.json') for r in (OLD,NEW))
    reload = load(GEOM/'reimport-verified.json')
    fit = load(GEOM/'installed-fit.json')
    if (model['baseSourceSHA256']!=old['source'] or model['sha256']!=new['source']
            or digest(Path(model['source']))!=new['source'] or old['glbSHA256']!=reload['originalGeometry']
            or not reload['passed'] or reload['edits']!=model['changes'] or reload['geometry']!=new['glbSHA256']
            or fit['compiledSourceGLB']!=new['glbSHA256'] or fit['intersections']
            or set(fit['addedParts'])!={r['object'] for r in model['changes'] if r['action']!='remove'}
            or min(fit['closestDoorSweptBoundsCm'].values())<=0):
        raise ValueError('The roof refinement does not match its editable model or installed fit')
    return model,new


def stage():
    model, cooked = verify_art()
    baseline = load(PARENT/'static.json')
    src = Path(baseline['root'])
    old_config = load(src/CONFIG)
    new_modules = load(GEOM/'runtime.json')['modules']
    edited = {r['module'] for r in model['changes']}
    if (len(new_modules)!=len(old_config['modules']) or
            any(b!=(dict(a,triangles=b['triangles']) if a['name'] in edited else a)
                for a,b in zip(old_config['modules'], new_modules))):
        raise ValueError('The scoped mesh correction changed a module attachment')
    config = GEOM/'shipping-flightdeck.json'
    camera.helm.write(config,dict(old_config,modules=new_modules))
    delta = {CONFIG:(config,digest(config))}
    for k, v in cooked['patch'].items():
        delta['WayfarerCandidate/Content/Paks/'+k]=(GEOM/'cooked_patch'/k,v['sha256'])
    if len(delta)!=4 or not delta.keys()<=baseline['hashes'].keys():
        raise ValueError('Unscoped program file update')
    hashes = {}
    for k,h in baseline['hashes'].items():
        origin,sha=delta.get(k,(src/k,h))
        staged_link(origin,DEST/k,sha); hashes[k]=sha
    version=1012 if NEW=='r22' else baseline['version']
    write(NORMAL/'static.json',dict(baseline,version=version,root=str(DEST),exe=str(DEST/EXE),launcher=str(DEST/'逐光.exe'),hashes=hashes))


@lru_cache(maxsize=1)
def revised_regions():
    """Get actual per-piece/material extents; a single rack also contains the remote pedal shaft."""
    sys.path.insert(0,str(LAB/'Tools/K01HelmIntegration/native'))
    from reimport_modules import Geometry
    model=load(MANIFEST)
    names={r['object'] for r in model['changes']}
    materials=set(model.get('finishMaterials',[]))
    sides=[]
    for version in (OLD,NEW):
        native=ART/('native-'+version)
        geo=Geometry(native)
        by_piece={}
        for obj in load(native/'source-map.json')['objects']:
            for key,start,count in obj['primitiveRanges']:
                if obj['object'] not in names and key not in materials:continue
                prim=geo.primitives[obj['module'],key]
                ix=geo.array(prim['indices']).reshape(-1,3)[start:start+count]
                attributes=prim['attributes']
                pos=geo.array(attributes['POSITION'])[ix]
                # Native UE axes from exported glTF; keep components with direct material response separate.
                xyz=pos[:,:,[0,2,1]]*100
                if key in materials:
                    by_piece[obj['object'],key]=xyz,None
                else:
                    raw=np.concatenate([geo.array(a)[ix] for _,a in sorted(attributes.items())],axis=-1)
                    raw=np.ascontiguousarray(raw).reshape(len(ix),-1).view(np.dtype((np.void,raw.shape[-1]*12))).ravel()
                    by_piece[obj['object'],key]=xyz,raw
        sides.append(by_piece)
    regions=[]
    for idx,side in enumerate(sides):
        for pair,(xyz,signature) in side.items():
            opposite=sides[1-idx].get(pair)
            if signature is not None and opposite is not None:
                other=opposite[1]
                if other is not None and other.dtype==signature.dtype:
                    xyz=xyz[~np.isin(signature,other)]
            if not len(xyz):continue
            # Spatial buckets keep separate old captive bolts from forming one cockpit-sized box.
            cells=np.floor(xyz.mean(axis=1)/15).astype(np.int32)
            _,ids=np.unique(cells,axis=0,return_inverse=True)
            for j in range(int(ids.max())+1):
                pts=xyz[ids==j].reshape(-1,3)
                regions.append(np.asarray(list(itertools.product(*zip(pts.min(0),pts.max(0))))))
    if not regions:raise ValueError('No revised visible surface bounds')
    return regions


def outside_frustum(box, sample):
    def vector(key):
        return np.array([float(x) for x in re.findall(r'[A-Z]=(-?[\d.]+)', sample[key])])
    eye=vector('eye')
    pitch,yaw,roll=np.radians(vector('rotation'))
    if abs(roll)>1e-4:raise ValueError('Unexpected camera roll')
    f=np.array([math.cos(pitch)*math.cos(yaw),math.cos(pitch)*math.sin(yaw),math.sin(pitch)])
    r=np.array([-math.sin(yaw),math.cos(yaw),0])
    u=np.cross(f,r)
    pts=box-eye; z=pts@f; x=pts@r; y=pts@u
    h=math.tan(math.radians(sample['fov'])/2)
    return max(float(np.min(gap)) for gap in (-z, x-z*h, -x-z*h, y-z*h*9/16, -y-z*h*9/16))>.1


def affected(height):
    if NEW=='r22':
        return (['heels-clean','starboard-screen-pillar','pilot-workspace-clean'] if height==1080
                else ['pilot-workspace-clean'])
    bounds=revised_regions()
    original=ART/'craft-r18/r18/haven'/str(height)
    captures=load(original/'phase-108.json')['presentationMetrics']['samples']
    names=[s['view'] for s in captures if not all(outside_frustum(b,s) for b in bounds)]
    if NEW=='r20' and height==1080:
        # The backrest, roof and entrance have already been photographed with their final finish.
        names=[v for v in names if v not in ('seat-back-clean','look-aft','look-roof','roof-hatch-clean')]
        names.extend(SITE)
    if NEW=='r21' and height==1080:
        last=load(ART/'craft-r20/shipping/haven/1080/phase-108.json')
        names=[s['view'] for s in last['presentationMetrics']['samples']]
        names.append('walk-in-clean')
    return names


def reference_site(revision):
    camera.JOINTS.update(SITE)
    camera.photograph(load(OUT/('normal-'+revision)/'static.json'), ART/('native-'+revision),
                      'haven',1080,list(SITE),MEDIA/('reference-'+revision))


def photos(height):
    changed=affected(height)
    if not changed:return
    camera.JOINTS.update({n:v for n,v in {**ANGLES,**UPPER,**HATCH,**SITE}.items() if v})
    camera.photograph(load(NORMAL/'static.json'),GEOM,'haven',height,changed,MEDIA/'shipping')


def cruise(version):
    source = NORMAL if version==NEW else OUT/'normal-r17'
    target = (ART/'craft-r19' if version=='r17' else MEDIA)/'cruise'/version
    result=camera.photograph(load(source/'static.json'),ART/('native-'+version),'outer_hub',720,
                             ['forward','departed'],target)
    frame=target/'720'
    raw=load(frame/'phase-108.json')['presentationMetrics']['samples']
    original,underway=raw
    if (original['dock']!='outer_hub' or not underway['seated'] or not underway['cruise'] or
            underway['dock'] or digest(frame/'departed.png')!=result['screenshots']['departed.png']):
        raise ValueError('Not the real transition from North Hub to cruise')
    return frame,underway


def compare_cruise():
    from PIL import Image, ImageDraw, ImageFont
    if NEW=='r21':
        previous=load(PARENT/'underway.json')
        samples=load(Path(previous['source'][1])/'phase-108.json')['presentationMetrics']['samples']
        if all(outside_frustum(b,s) for s in samples for b in revised_regions()):
            write(NORMAL/'underway.json',dict(previous,reusedFrom=OLD,changedGeometryOutOfBothViews=True,
                  finalGeometry=load(GEOM/'cooked.json')['glbSHA256']))
            return
    a,left=cruise('r17'); b,right=cruise(NEW)
    if any(left[k]!=right[k] for k in ('eye','rotation','fov','dock','cruise','seated')):
        raise ValueError('Cruise camera position differs')
    out=MEDIA/'review';out.mkdir(parents=True,exist_ok=True)
    board=Image.new('RGB',(1928,580),(24,29,33))
    for i,folder in enumerate((a,b)):
        with Image.open(folder/'departed.png') as im:board.paste(im.resize((960,540),Image.Resampling.LANCZOS),(i*968,39))
        ImageDraw.Draw(board).text((i*968+12,2),('R17 改前' if not i else NEW.upper()+' 改后')+' · 北辰补给站离港后',
                                  font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',24),fill='white')
    board.save(out/'underway-original-pilot-pair.jpg',quality=97,subsampling=0)
    write(NORMAL/'underway.json',dict(passed=True,view='departed',height=720,realDeparted=True,
            source=[str(a),str(b)],images=[digest(f/'departed.png') for f in (a,b)],matchedCamera=True,
            afterRawSHA256=digest(b/'phase-108.json'),beforeRawSHA256=digest(a/'phase-108.json')))


def compare():
    from PIL import Image, ImageDraw, ImageFont
    font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',24)
    final=MEDIA/'shipping/haven/1080'
    original=ART/('craft-'+OLD)/('r18' if OLD=='r18' else 'shipping')/'haven/1080'
    out=MEDIA/'review'; out.mkdir(exist_ok=True,parents=True)
    for name in affected(1080):
        if NEW=='r21' and name=='walk-in-clean':
            # One additional final-wide view was requested. It has no contemporary public baseline at this eye.
            continue
        before_site=name in SITE
        folders=(MEDIA/('reference-'+OLD)/'haven/1080' if before_site and OLD=='r19' else original, final)
        samples=[{s['view']:s for s in load(f/'phase-108.json')['presentationMetrics']['samples']} for f in folders]
        proof=[load(f/'player-camera.json') for f in folders]
        if any(samples[0][name][k]!=samples[1][name][k] for k in ('eye','rotation','fov','seated','dock','cruise')):
            raise ValueError('Cameras differ: '+name)
        board=Image.new('RGB',(1928,580),(24,29,33))
        for i,f in enumerate(folders):
            p=f/(name+'.png')
            if digest(p)!=proof[i]['screenshots'][p.name]:raise ValueError('Changed photo: '+name)
            with Image.open(p) as im:board.paste(im.resize((960,540),Image.Resampling.LANCZOS),(i*968,39))
            ImageDraw.Draw(board).text((i*968+12,2),(OLD.upper()+' 改前' if i==0 else NEW.upper()+' 改后')+' · '+CAPTIONS[name],font=font,fill='white')
        board.save(out/(name+'-pair.jpg'),quality=96,subsampling=0)
        if NEW=='r22':
            if name=='starboard-screen-pillar':
                crop=(420,880,700,1080)
                # R21 and R22 use the same frame, crop, enlargement and exposure.
                detail=Image.new('RGB',(1128,442),(24,29,33))
                for i,folder in enumerate(folders):
                    with Image.open(folder/(name+'.png')) as frame:
                        detail.paste(frame.crop(crop).resize((560,400),Image.Resampling.NEAREST),(i*568,42))
                    ImageDraw.Draw(detail).text((i*568+12,4),('R21 改前' if i==0 else 'R22 改后')+' · 脚踏板外缘',font=font,fill='white')
                detail.save(out/'pedal-edge-2x.png')
            continue  # The immediate R21 comparison above is also the public baseline.
        # The public-before panel is what the player has actually installed.
        group='r17-hatch-full' if name in HATCH else ('r17-upper' if name in UPPER else 'r17')
        before=ART/'craft-r20/reference-r17/haven/1080' if before_site else ART/'craft-r18'/group/'haven/1080'
        old=load(before/'player-camera.json')
        p=before/(name+'.png')
        original_sample=next(s for s in load(before/'phase-108.json')['presentationMetrics']['samples'] if s['view']==name)
        if (old['screenshots'][p.name]!=digest(p) or
                any(original_sample[k]!=samples[1][name][k] for k in ('eye','rotation','fov','seated','dock','cruise'))):
            raise ValueError('Published R17 camera does not match '+name)
        with Image.open(p) as im:board.paste(im.resize((960,540),Image.Resampling.LANCZOS),(0,39))
        draw=ImageDraw.Draw(board)
        draw.rectangle((0,0,960,38),fill=(24,29,33))
        draw.text((12,2),'R17 桌面改前 · '+CAPTIONS[name],font=font,fill='white')
        board.save(out/(name+'-desktop-pair.jpg'),quality=96,subsampling=0)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('action',choices=('stage','photos','compare','affected','cruise-before','cruise-after','site-before-r17','site-before-r19'))
    p.add_argument('--height',type=int,choices=(720,1080),default=1080)
    p.add_argument('--revision',choices=('r19','r20','r21','r22'),default='r19')
    args=p.parse_args()
    select_revision(args.revision)
    if args.action=='stage':stage()
    elif args.action=='photos':photos(args.height)
    elif args.action=='compare':compare()
    elif args.action=='cruise-before':cruise('r17')
    elif args.action=='cruise-after':compare_cruise()
    elif args.action.startswith('site-before-'):reference_site(args.action[-3:])
    else:print(affected(args.height))
