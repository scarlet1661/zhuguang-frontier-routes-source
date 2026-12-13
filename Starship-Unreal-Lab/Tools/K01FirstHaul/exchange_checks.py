"""Cross-check physical handoffs, instruments and state-dependent windows from a single game."""
from isolate import OUT, load, store, digest
from PIL import Image
import sys
import numpy as np

def handover(run):
    # Measure the two silhouettes independently of the code positioning the symbols.
    root=OUT/'tests'/run
    assert root.resolve().parent==OUT/'tests'
    photos=[e for e in load(root/'events.json') if 'photo' in e]
    frames={e['photo']:e for e in photos}
    # A four-leg run used to overwrite the return inserts with the other
    # port's photos. Do not splice those frames onto the first unloading.
    from collections import Counter
    repeated={key for key,count in Counter(e['photo'] for e in photos).items() if count>1}
    legacy={f'to-park-{i}' for i in range(6)}
    if repeated:
        assert repeated==legacy and 'crop-returning' in frames
        for key in repeated:
            pair=[e for e in photos if e['photo']==key]
            assert len(pair)==2 and frames['returning']['time']<pair[0]['time']<frames['finished']['time']
            assert frames['crop-returning']['time']<pair[1]['time']<frames['crop-finished']['time']
    states=load(root/'samples.json')
    assert load(root/'end.json')['exit']==0
    points={}
    def at(name):
        p=root/(name+'.png')
        v=frames[name]
        assert digest(p)==v['hash']
        # Do not compare a rendered backbuffer with a future inventory update.
        if 'manifestTick' in v:
            exact=v['manifestTick']
            s=dict(frame=exact['frame'],time=exact['time'],stock=[exact['stock']],cart=[exact['along']],
                   busy=exact['busy'],carrying=exact['freight'])
            assert not s['carrying'] or exact['engaged'] and s['busy']
            # Where sampled, state and render thread must agree at that tick.
            for witness in states:
                if witness['frame']==s['frame']:
                    assert (s['stock'][0],s['busy'],s['carrying'])==(witness['stock'][0],witness['busy'],witness['freight'])
        else:
            s=next(a for a in reversed(states) if a['time']<=v['time'])
        assert 0<=v['time']-s['time']<.16
        with Image.open(p) as im:
            assert im.size==(1920,1080)
            pane=np.array(im.convert('RGB').crop((966,565,1078,890)))
        y,x=np.nonzero(pane[:,30:82].min(2)>192)
        amber=(pane[:,:,0]>180)&(pane[:,:,1]>86)&(pane[:,:,2]<125)
        _,mark=np.nonzero(amber)
        assert len(y)>60 and abs(np.median(x)-23)<6
        assert s['carrying']==(len(mark)>85),name
        show=round(float(np.median(mark))+966,1) if len(mark)>85 else None
        points[name]=dict(widestRow=int(np.bincount(y).max()),bodyY=round(float(np.median(y))+565,1),loadX=show,
                          cart=round(s['cart'][0],3),atRest=not s['busy'],stock=s['stock'][0],sha256=v['hash'],
                          sampleBeforeMs=round(1000*(v['time']-s['time']),2),frame=s['frame'])
        return points[name]
    a,b=at('rover-pickup'),at('rover-aisle')
    assert 18<=b['loadX']-a['loadX']<=26 and abs(b['loadX']-1019)<4
    put=[at('placing')]+[at('to-rack-%d'%n) for n in range(5)]
    keep=[p['loadX'] for p in put if p['loadX'] is not None]
    assert len(keep)>=3 and keep[0]-keep[-1]>=18
    assert all(l>=r-1 for l,r in zip(keep,keep[1:]))
    assert all(p['stock']==(8 if p['loadX'] is None else 0) for p in put)
    def run_back(prefix,insert):
        trip=[at(prefix+'returning')]+[at(insert+'to-park-%d'%n) for n in range(6)]+[at(prefix+'finished')]
        assert all(x['stock']==8 and x['loadX'] is None for x in trip)
        assert trip[0]['cart']==25.5 and not trip[0]['atRest'] and trip[-1]['cart']==28 and trip[-1]['atRest']
        assert all(l['frame']<r['frame'] and l['cart']<=r['cart'] for l,r in zip(trip,trip[1:]))
        # The redesigned indicator is a 27 px trolley in motion and a
        # 12 px check when parked. Measuring a check as if it were a
        # moving chassis falsely reports that the trolley rolled back.
        if trip[-1]['widestRow']<18:
            stopped=False
            for v in trip:
                if v['atRest']:
                    assert v['cart']==28. and 8<=v['widestRow']<=15 and abs(v['bodyY']-840.)<=1
                    stopped=True
                else:
                    assert not stopped and 25<=v['widestRow']<=29
                    expect=774.+28.*(v['cart']-25.5)
                    assert abs(v['bodyY']-expect)<=1.5, (v,expect)
            same=[v for v in trip if not v['atRest']]
        else:same=trip
        assert all(l['bodyY']<=r['bodyY']+1 for l,r in zip(same,same[1:]))
        middle=[p for p in trip if not p['atRest'] and 25.66<p['cart']<27.94]
        assert middle and all(trip[0]['bodyY']<p['bodyY']<trip[-1]['bodyY'] for p in middle)
        return trip
    if repeated:
        print('legacy four legs: both endpoints, continuous inserts only for the second port')
        assert at('returning')['stock']==8 and at('finished')['atRest']
        trip=run_back('crop-','')
    else:
        trip=run_back('','')
        if 'crop-returning' in frames:run_back('crop-','crop-')
    store(root/'cart-return.json',dict(run=run,samples=points))
    print('fork',keep,'return',[(p['cart'],p['bodyY']) for p in trip])

def measure(run):
    root=OUT/'tests'/run
    assert root.resolve().parent==OUT/'tests'
    begin=load(root/'start.json')
    assert not begin['osInput'] and not begin['screenCaptured'] and load(root/'end.json')['exit']==0
    samples=load(root/'samples.json')
    photos={v['photo']:v for v in load(root/'events.json') if 'photo' in v}
    order=load(root/'order.json')
    def shot(name):
        p=photos[name]
        src=root/(name+'.png')
        assert digest(src)==p['hash']
        s=min(samples,key=lambda x:abs(x['time']-p['time']))
        assert abs(s['time']-p['time'])<.16
        with Image.open(src) as image:
            assert image.size==(1920,1080)
            return np.array(image.convert('RGB')),s
    def grey(a,rect):
        x,y,w,h=rect
        return round(float((a[y:h,x:w]@np.array([.299,.587,.114])).mean()),2)
    regions={'ridge3':[518,380,663,391],'below3':[605,449,663,483],
             'nextRoof':[490,395,627,415],'nextRoom':[569,454,593,476],'hangar':[855,420,1070,578]}
    measure=[]
    for key,tag in [('before','shortage'),('after','recovered')]:
        f,s=shot(key+'-works-near')
        travel=order['first-'+key+'-works']
        assert travel['frontier']['phase']==tag and s['scene']['local']=='meadow'
        assert s['at'][:2]==[725,0] and s['yaw']==0 and s['pitch']==0 and s['speed']==32
        measure.append(dict(rangeM=s['scene']['inBay'][0]/100.,phase=tag,light={k:grey(f,v) for k,v in regions.items()}))
    a,b=measure
    assert 251<a['rangeM']<256 and abs(a['rangeM']-b['rangeM'])<1.65
    ratio={k:round(b['light'][k]/a['light'][k],3) for k in regions}
    assert all(abs(ratio[t]-1)<.09 for t in ['nextRoof','nextRoom','hangar']),ratio
    assert ratio['ridge3']>=2 and ratio['below3']>=1.75,ratio
    # In the same physical images read white body pixels, without using
    # the rendering function or its 3D-to-widget mapping as the oracle.
    points={}
    for n in ('rover-pickup','rover-aisle','rover-lift','rover-berth','placing','returning','finished'):
        a,s=shot(n)
        pane=a[565:890,996:1048]
        y,x=np.nonzero(pane.min(2)>192)
        assert len(y)>60 and abs(np.median(x)-23)<6
        loadMark=int(((pane[:,:,0]>180)&(pane[:,:,1]>86)&(pane[:,:,2]<125)).sum())
        assert s['carrying']==(loadMark>85)
        if n in ('placing','returning','finished'):
            assert s['credits']==1030 and not any(s['slot'])
            assert s['stock'][0]==(0 if n=='placing' else 8)
            assert s['busy']==(n!='finished')
        points[n]=dict(railY=round(float(np.median(y))+565,1),cartX=s['cart'][0],
                       visible=s['cartVisible'],loaded=s['carrying'],orangePixels=loadMark,
                       slot=s['slot'],stock=s['stock'],balance=s['credits'])
    p=list(points.values())
    assert all(x['cartX']>y['cartX'] and x['railY']-y['railY']>=25 for x,y in zip(p[:3],p[1:4])),points
    assert abs(p[4]['railY']-p[5]['railY'])<=3 and p[6]['railY']>p[5]['railY']+50
    assert not p[6]['visible'] and p[5]['visible']
    note=dict(run=run,program=begin['programme'],windows=measure,relativeLuma=ratio,
              regions=regions,rover=points,rawShots={n:photos[n]['hash'] for n in [*points,'before-works-near','after-works-near']})
    store(root/'exchange.json',note)
    print([round(x['rangeM'],3) for x in measure],ratio,[v['railY'] for v in p])
if __name__=='__main__':
    if len(sys.argv)==3 and sys.argv[2]=='--return-only':handover(sys.argv[1])
    else:
        measure(sys.argv[1])
        if (OUT/'tests'/sys.argv[1]/'to-park-0.png').exists():handover(sys.argv[1])
