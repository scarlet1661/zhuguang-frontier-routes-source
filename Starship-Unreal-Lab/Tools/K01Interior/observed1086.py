"""H19–H26 release candidate inspection. Validate stored samples, including moving actuators."""
import json,sys,hashlib
from pathlib import Path
from accept1038 import root,take,read,sha,base
from PIL import Image,ImageDraw,ImageFont
import numpy as np
lab=Path(__file__).resolve().parents[2]
fh=root.with_name('K01FirstHaul')
program=read(fh/'H86-private.json')
zone=program['zones'][1]
folder=root/zone
work=root/'review/H25-H26'
report={}
def save(name,content):
    name.write_text(json.dumps(content,ensure_ascii=False,indent=1)+'\n','utf8')
def sample(tag):
    p,cam,exe,frames=take(tag,zone)
    assert exe==program['client']
    m=read(p/'mounted.json')
    assert m['observed']==m['requested']=={'M02R2':15,zone:96,'C02':26}
    assert m['after']==program['mounted']
    pm=read(p/'phase-108.json')['presentationMetrics']
    assert pm['modules']==58 and pm['interiorModules']==137 and not pm['missing']
    report[tag]=dict(frames=len(frames),capture=sha(p/'player-camera.json'),runtime=sha(p/'phase-108.json'))
    return p,cam,frames

def art():
    met=read(folder/'changes.json')
    b=read(folder/'joints1079.json')
    k=read(folder/'plunger-sweep.json')
    packs=read(folder/'cooked.json')
    creators=read(folder/'creator-intake.json')
    collision=read(folder/'contact-sites.json')
    assert len(creators)==17 and all(not r['missing'] and not r['changed'] for r in creators.values())
    assert sha(folder/met['model'])==b['model']==k['source']==met['modelSHA256']
    assert all(sha(folder/'pack'/p)==d for p,d in packs['files'].items())
    assert sha(folder/'K01-helm.glb')==packs['glb']
    assert not b['crossings'] and b['pairs']==549
    assert all(not v['hits'] and v['netJambCm']>1.8 and v['samples']==96 for v in b['sweep'].values()) and len(b['sweep'])==2
    assert len(k['items'])==5 and all(v['tests']==25 and not v['hits'] for v in k['items'].values())
    sweep=read(folder/'sweep.json')
    assert len(sweep)==5 and sum(d['poses'] for d in sweep.values())==440 and all(not v['hits'] for v in sweep.values())
    assert collision==read(folder.with_name(zone[:-3])/'contact-sites.json')
    assert all(('H24 | Receiving pocket' in a['a'] or 'H22 | Undercarriage retained' in a['a']) for a in collision if a['through'])
    record=dict(exe=program['client'],mounted=program['mounted'],model=met['modelSHA256'],snapshot=read(folder/'drive.json'),
                sourceBundles=len(creators),verifiedSourceFiles=sum(c['count'] for c in creators.values()),
                selectedGlb=packs['glb'],materials=len(read(folder/'cook-map-copies.json')['files']),
                joints=b['pairs'],doorSweeps=192,doorMinCm=min(t['netJambCm'] for t in b['sweep'].values()),
                kitchenSweeps=440,keysSwept=125,contacts=len(collision),retainedStaticIntersections=sum(bool(a['through']) for a in collision),
                retainedDetails='contact-sites.json',scope='Isolated Shipping. Fixed viewpoints use a synthetic occupied cargo seed. No install.')
    record['packBytes']=sum((folder/'pack'/p).stat().st_size for p in packs['files'])
    record['oldPackBytes']=sum((root/base/'pack'/p).stat().st_size for p in read(root/base/'cooked.json')['files'])
    return record

def actuators():
    _,_,one=sample('appliancestroke186')
    _,_,two=sample('appliancestroke286')
    source={**one,**two}
    assert len(source)==90
    bounds={}
    for name,angle,lamp,stop in [('cold','cold','cold',88),('oven','oven','oven',87),('sink','sink','sink',88),('upper','upperL','left',86),('right','upperR','right',86)]:
        ends={}
        for cycle in ['out','back']:
            rows=[source[f'{name}-{cycle}-{t:02d}'] for t in [5,14,27,39,47,56,67,74,83]]
            a=[u[angle+'Deg'] for u in rows]
            g=[u[lamp+'Lamp'] for u in rows]
            op=cycle=='out'
            assert all((r-l)*(1 if op else -1)>=-.001 for l,r in zip(a,a[1:]))
            # Sample the middle of each distinct motion, not clock 39 on every leaf.
            # 27 ticks for overheads and sink; 39 for the slower insulated and drop-front doors.
            mid=3 if name in ('cold','oven') else 2
            assert 0<a[0]<stop and abs(a[-1]-(stop if op else 0))<.002 and .32<a[mid]/stop<.70
            duration={'cold':1.14,'oven':1.23,'upper':.82,'right':.82,'sink':.92}[name]*(1 if op else 1.09)
            assert all(abs(angleVal-(stop if op else 0))<.003 if t>=duration*60 else 0<angleVal<stop for t,angleVal in zip([5,14,27,39,47,56,67,74,83],a))
            rate=abs(a[2]-a[1])/13
            assert rate>abs(a[0]-(0 if op else stop))/5 and rate>abs(a[-2]-a[-1])/9
            assert (max(g)>0 and g[-1]==(max(g) if op else 0))
            assert all(u[o+'Lamp']==0 for u in rows for o in ['cold','oven','sink','left','right'] if o!=lamp)
            ends[cycle]=dict(deg=[round(v,3) for v in a],lamps=[round(v,4) for v in g])
        bounds[name]=ends
    return bounds

def compare():
    prev,oldcams,previous,_=take('tour',base)
    this,cams,_=sample('tour20D86')
    assert cams==oldcams and len(cams)==18
    rows=[('from-hold',(153,230,620,877),'进门左侧的几块软靠接进了舱壁，帘子后面仍保留自然阴影。'),
          ('galley',(175,163,1415,896),'吊柜下方的白斑收住了。高柜、水槽和炉面能看清各自的反光。'),
          ('berth',(395,568,1735,1001),'被子顺着床沿垂下，枕头压住床单，床头留下取放书本的位置。'),
          ('from-helm',(10,302,530,849),'回看气闸，观察窗可以透过玻璃看见另一侧，两扇门各有密封边。')]
    page=Image.new('RGB',(1616,62+len(rows)*504),'#111c22')
    draw=ImageDraw.Draw(page)
    f=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',23)
    title=ImageFont.truetype('C:/Windows/Fonts/msyhbd.ttc',26)
    for i,(k,rect,caption) in enumerate(rows):
        y=62+504*i
        for j,(p,head) in enumerate([(prev,'改前     H18K'),(this,'改后     86A')]):
            x=5+j*806
            if i==0:draw.text((x+8,11),head+'    /    隔离客户端实拍',font=title,fill='#e8f0e8')
            with Image.open(p/(k+'.png')) as im:frame=im.convert('RGB').resize((800,450),Image.Resampling.LANCZOS)
            ImageDraw.Draw(frame).rectangle(tuple(round(v/2.4) for v in rect),outline='#f6be54',width=2)
            page.paste(frame,(x,y))
        draw.text((13,y+458),caption,font=f,fill='white')
    page.save(work/'hab86.jpg',quality=95,subsampling=0)
    return dict(samePose=len(cams),before=previous,board=sha(work/'hab86.jpg'))
def analyse():
    rec=art()
    rec['room']=compare()
    rec['actuators']=actuators()
    for tag in ['keys74h','passage81h','iris79h','field82g']:sample(tag)
    p=root/f'keys74h-M02R2-{zone}-C02'/'haven/1080'
    d=read(p/'switches.json')
    assert d['passed'] and d['client']==program['client'] and d['phase']==sha(p/'phase-108.json')
    assert len(d['checks'])==41 and all(d['checks'].values())
    rec['switches']=len(d['checks'])
    if '--all' in sys.argv:
        for t in ['voyage76','turn76final']:
            p,_,_=sample(t)
            motion=read(p/'route-evidence.json')
            assert motion['blocks']==0 and sha(work/motion['mp4']['filename'])==motion['mp4']['sha256']
            rec[t]=motion
        _,_,c=sample('controls886')
        assert tuple(c[k][col] for k,col in [('mode2','modeIndex'),('heat2','heatIndex'),('back0','modeIndex'),('back0','heatIndex')])==(2,2,0,0)
        p,_,controls=sample('travel86')
        assert [round(d['keyMm'],2) for d in controls.values()]==[0,1.18,0,0]
        rec['travelMm']=[d['keyMm'] for d in controls.values()]
        # Centroid of the only three-stroke light pipe. The two rest readings must coincide.
        xs=[]
        for name in controls:
            with Image.open(p/(name+'.png')) as im:
                red=np.asarray(im.convert('RGB'))[477:598,902:1004,0]
                sampleX=np.nonzero(red>105)[1]
                assert 1200<len(sampleX)<2400
                xs.append(round(902+float(sampleX.mean()),3))
        assert 6.0<xs[1]-xs[0]<9.0 and max(abs(x-xs[0]) for x in xs[2:])<.45
        rec['obliqueLegendPx']=xs
    review=lab/'Automation/WorkRelay/desktop/jobs/ZG-K01-HAB-1086-MERGED-REVIEW.json'
    reviewData=read(review)
    assert reviewData['phase']=='complete' and reviewData['answer']
    rec.update(claudeReview=review.stem,replySHA256=hashlib.sha256(reviewData['answer'].encode()).hexdigest(),observations=report)
    save(folder/'observed86.json',rec)
    print(rec['verifiedSourceFiles'],rec['packBytes'],rec['oldPackBytes'],sum(r['frames']for r in report.values()),len(report))
if __name__=='__main__':analyse()
