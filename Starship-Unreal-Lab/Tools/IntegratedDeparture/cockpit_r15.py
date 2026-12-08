"""Recreate only the corrected instrument seal and its affected ordinary player photos."""
import argparse
from pathlib import Path
import stage as base
from stage_r13 import make_plan
from cockpit_repair_views import DETAIL,FRONT,camera

OLD='r14';NEW='r15'
ART=base.helm.OUT
PRIOR=base.OUT/'normal-r14'
NEXT=base.OUT/'normal-r15'
DEST=base.LAB/'Builds/Wayfarer-Playable-1010-R15/Windows'


def angles():
    changes=base.load(ART/('craft-'+NEW)/'assembly.json')['changes']
    if NEW=='r17':
        if {r['object'] for r in changes}!={'Binnacle | moulded brow end return'}:
            raise ValueError('The signed left cap is the only R17 mesh edit')
        return ['demist-service-clean','port-brow-end']
    if NEW=='r16':
        names={r['object'] for r in changes}
        if 'Sidewall | folded deck return.005' not in names:
            raise ValueError('The identified port side return was not updated')
        return ['port-screen-pillar']+(['starboard-screen-pillar'] if 'Sidewall | folded deck return' in names else [])+['over-shoulder-clean']
    out=['demist-service-clean']
    for r in changes:
        if r['object']=='Binnacle | moulded brow end return':
            out.append('port-brow-end')
        if r['object']=='Binnacle | moulded brow end return.001':
            out.append('starboard-brow-end')
    return out


def stage():
    before=base.load(PRIOR/'static.json');src=Path(before['root']);orig=base.load(src/base.CONFIG)
    model=base.load(ART/('craft-'+NEW)/'assembly.json');oldcook=base.load(ART/('native-'+OLD)/'cooked.json')
    new=ART/('native-'+NEW);cook=base.load(new/'cooked.json');release=base.load(new/'reimport-verified.json')
    fit=base.load(new/'installed-fit.json')
    if (not release['passed'] or release['originalGeometry']!=oldcook['glbSHA256']
      or release['edits']!=model['changes'] or cook['source']!=model['sha256'] or base.digest(Path(model['source']))!=model['sha256']
      or release['geometry']!=fit['compiledSourceGLB'] or cook['glbSHA256']!=fit['compiledSourceGLB']
      or fit['intersections'] or min(fit['closestDoorSweptBoundsCm'].values())<=0
      or set(fit['addedParts'])!={r['object'] for r in model['changes']}):
        raise ValueError('Repaired seal differs from the source, native geometry or glass verification')
    base.helm.NATIVE=new;active=make_plan(base.helm)
    mods={r['module'] for r in model['changes']}
    if (len(active['modules'])!=len(orig['modules']) or dict(active,modules=orig['modules'])!=orig
        or any(z!=({**a,'triangles':z['triangles']} if a['name'] in mods else a) for a,z in zip(orig['modules'],active['modules']))):
        raise ValueError('Unrelated cockpit attachment changed')
    manifest=new/'shipping-flightdeck.json';base.helm.write(manifest,active)
    delta={base.CONFIG:(manifest,base.digest(manifest))}
    for filename,item in cook['patch'].items():
        delta['WayfarerCandidate/Content/Paks/'+filename]=(new/'cooked_patch'/filename,item['sha256'])
    if len(delta)!=4 or not delta.keys()<=before['hashes'].keys():raise ValueError('Unexpected program file selection')
    after={}
    for k,old in before['hashes'].items():
        p,h=delta.get(k,(src/k,old));base.staged_link(p,DEST/k,h);after[k]=h
    base.write(NEXT/'static.json',dict(before,root=str(DEST),hashes=after,exe=str(DEST/base.EXE),launcher=str(DEST/'逐光.exe')))


def photos():
    camera.JOINTS.update(DETAIL)
    camera.JOINTS.update({n:v for n,v in FRONT.items() if v})
    spec=base.load(NEXT/'static.json'); native=ART/('native-'+NEW); report=ART/('craft-'+NEW)/'shipping'
    camera.photograph(spec,native,'haven',1080,angles(),report)
    if NEW=='r16':
        camera.photograph(spec,native,'haven',720,['port-screen-pillar'],report)


def compare():
    from PIL import Image,ImageDraw,ImageFont
    root=ART/('craft-'+NEW);font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',24)
    prior=ART/('craft-r15/shipping/haven/1080' if NEW=='r17' else 'craft-r14/r14/haven/1080');new=root/'shipping/haven/1080'
    for state in angles():
        image=state+'.png'
        samples=[]
        for folder in (prior,new):
            receipt=base.load(folder/'player-camera.json')
            rows=base.load(folder/'phase-108.json')['presentationMetrics']['samples']
            s=next(a for a in rows if a['view']==state)
            samples.append(tuple(s[k] for k in ('eye','rotation','fov','seated','dock','cruise')))
            if base.digest(folder/image)!=receipt['screenshots'][image]: raise ValueError('Original photograph changed')
        if samples[0]!=samples[1]:raise ValueError('Pilot viewpoint differs')
        zoom={'demist-service-clean':(1550,565,1910,800),'port-screen-pillar':(1040,505,1400,775),
              'starboard-screen-pillar':(530,505,890,775)}.get(state)
        if state=='demist-service-clean' and NEW=='r17':zoom=(1510,840,1870,1075)
        board=Image.new('RGB',(1928,900 if zoom else 582),(23,28,32));draw=ImageDraw.Draw(board)
        for i,d in enumerate((prior,new)):
            before='R15' if NEW=='r17' else 'R14'
            x=i*964;draw.text((x+10,3),before+' 改前' if i==0 else NEW.upper()+' 改后',font=font,fill='white')
            with Image.open(d/image) as im:
                board.paste(im.resize((960,540),Image.Resampling.LANCZOS),(x,38))
                if zoom:board.paste(im.crop(zoom),(x+304,608))
        board.save(root/(state+'-shipping-pair.jpg'),quality=96,subsampling=0)


if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('action',choices=['stage','photos','compare'])
    a.add_argument('--revision',choices=['r15','r16','r17'],default='r15');args=a.parse_args()
    if args.revision!='r15':
        NEW=args.revision;OLD='r16' if NEW=='r17' else 'r15'
        PRIOR,NEXT=base.OUT/('normal-'+OLD),base.OUT/('normal-'+NEW)
        DEST=base.LAB/'Builds'/('Wayfarer-Playable-1010-'+NEW.upper())/'Windows'
    {'stage':stage,'photos':photos,'compare':compare}[args.action]()
