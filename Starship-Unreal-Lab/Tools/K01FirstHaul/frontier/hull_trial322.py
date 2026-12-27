"""T0010. Same synthetic parked pilot, regular inputs and in-game cameras.
The two runs separate the default departure from manually orbiting on the pad.
The observation channel cannot set the world transform, light, time or cargo.
"""
from dock_trial305 import Trial,Cockpit,OUT,SLOT,blake3,digest,open_save,load,store,menu
import json,sys,math,uuid,re

ORIGINAL='7aeb8ad0081dee3d6a1c5b4a96c1e974af5189a8f805c2a49566a72e7c945697'
def parked(c):
    origin=OUT/'tests/seed177/state-121.json'
    assert digest(origin)==ORIGINAL and origin.resolve()==origin
    a=load(origin)['data']
    assert a['state_schema']==9 and a['crew_view']['seated'] and a['destination']=='meadow'
    assert a['flight']['dock']=='haven' and a['credits']==1030
    raw=json.dumps(a,ensure_ascii=False,separators=(',',':'),allow_nan=False)
    path=c.user/SLOT
    assert not any(c.user.iterdir()) and path.resolve()==path and path.is_relative_to(c.user)
    path.parent.mkdir(parents=True)
    with path.open('x',encoding='utf8')as f:
        json.dump(dict(engine='unreal',version=9,payload=raw,blake3=blake3(raw.encode()).hexdigest()),f,ensure_ascii=False)
    c.deferred['origin.json']=dict(testHash=digest(path),sourceHash=ORIGINAL)

class Check(Trial):
    def view(self):
        s=self.c.action('state','look302')
        self.c.deferred.pop('state-%03d.json'%self.c.ask,None)
        return s
    def orbit(self,az,el):
        a=self.view()['look302']
        assert a['external'] and a['seated'] and a['flightCamera']
        x,y,z=a['arm']
        u=math.atan2(y,x);v=math.atan2(z,math.hypot(x,y))
        sign=-1 if a['flips'][2] else 1
        rate=.025*a['rates'][2]/100.
        self.turn(((u-math.radians(az)+math.pi)%(2*math.pi)-math.pi)/rate,(math.radians(el)-v)/(sign*rate),1.12)
        self.pause(.80)
        x,y,z=self.view()['look302']['arm']
        got=[math.degrees(math.atan2(y,x)),math.degrees(math.atan2(z,math.hypot(x,y)))]
        assert abs((got[0]-az+180)%360-180)<.2 and abs(got[1]-el)<.2,got
    def capture(self,key):
        s=self.view()
        v={n:s[n]for n in ['time','sit','outside','dock','stage','to','look302','slot','move','qPhase','speed','opening','lift','yaw','pitch','credits','at','xyz']}
        if 'skin323' in s:
            v['skin323']=s['skin323']
            if key=='seat':print(s['skin323'],flush=True)
        assert s['sit'] and not s['paused'] and s['started'] and not s['title']
        assert s['outside']==(key!='seat')
        self.c.deferred.setdefault('azimuth.json',{})[key]=v
        self.photo(key)
        print(key,v['dock'],v['qPhase'],v['speed'],v['opening'],v['lift'],flush=True)
        return s

def installed(status):
    # Expected numbers come from the signed hull and independent recut,
    # not from the trial. An empty/deferred index buffer is not a pass.
    stage,bar,tail=status.partition('|')
    if stage!='fitted' or bar!='|':return False
    row={}
    for pair in tail.split():
        key,eq,val=pair.partition('=')
        if not eq or key in row:return False
        row[key]=val
    signed={'root':1,'belt':1,'slots':17,'cpu':1,'lods':1,'access':63,
            'faces':429074,'glass':368,'leaf':337,'rim':394,'sill':80,'finishes':21}
    return (all(row.get(k)==str(v) for k,v in signed.items())
            and row.get('output','').isdecimal() and int(row['output'])>signed['faces'])

def cruise_match(t):
    """Compare the same default chase shot at the start of cruise.
    Score the unchanged probe and engine rims only. No rendering parameters,
    game clocks, transforms, image pixels or capture timestamps are modified.
    """
    from PIL import Image
    import numpy as np
    from rig import video_pixels
    old=OUT/'tests/skinleave321-3bbd14'
    key=old/'cruise.png'
    assert key.resolve()==key and digest(key)=='ae2621eab68a3b3bde3da6590f9f10b65e5ee629028133c527da3a62327320ff'
    assert load(old/'origin.json')==t.c.deferred['origin.json']
    ref=next(e['manifestTick'] for e in load(old/'events.json') if e.get('photo')=='cruise')
    near=min(load(old/'samples.json'),key=lambda v:abs(v['frame']-ref['frame']))
    assert abs(near['frame']-ref['frame'])<=1 and near['qPhase']=='cruise'
    # Pixel rectangles on the 1920x1080 reference, outside any new finish or blade.
    strips=((934,339,1037,417),(632,550,699,705),(694,662,848,753),
            (1255,655,1420,744),(1329,531,1427,563),(871,663,1191,710))
    def silhouette(pic):
        return np.concatenate([(pic[y:q,x:p,:3].astype(np.int16).sum(axis=2)<3*92).ravel() for x,y,p,q in strips])
    with Image.open(key) as im:
        mask=silhouette(np.asarray(im.convert('RGB')))
    c=t.c; retained=None; best=None; rows=[]
    s=t.view()
    while s['qClock']<2.8:
        assert s['qPhase']=='cruise' and s['outside'] and not s['paused']
        if s['qClock']>.55:
            frame=c.lastFrame
            stamp,seq,w,h,pixel,raw=frame
            label=c.liveLabel.get(seq)
            if label and (not rows or seq!=rows[-1]['seq']):
                at=min(c.metrics[-6:],key=lambda v:abs(v['frame']-label['frame']))
                assert (w,h)==(1920,1080)
                diff=float((mask!=silhouette(video_pixels(raw,w,h,pixel))).mean())
                row=dict(seq=seq,at=label['frame'],sample=at['frame'],clock=at['qClock'],speed=at['speed'],diff=diff)
                rows.append(row)
                if abs(at['qClock']-near['qClock'])<.32 and abs(row['at']-row['sample'])<=3:
                    score=diff+.02*abs(at['qClock']-near['qClock'])
                    if best is None or score<best:
                        best=score;retained=(row,frame)
        s=t.view()
    assert retained
    winner,picture=retained
    a=min((u for u in c.metrics if 'look302' in u),key=lambda u:abs(u['frame']-winner['at']))
    c.deferred['azimuth.json']={'cruise':{k:a[k]for k in ('frame','time','speed','qPhase','look302','skin323','stage','to','dock','move','yaw','pitch','qClock')}}
    c.deferred['matching.json']=dict(reference=dict(image=digest(key),frame=ref['frame'],clock=near['qClock'],sample=near['frame']),selected=winner,samples=rows,rectangles=strips)
    c.save_frame('cruise',picture)
    print('Matched default camera',winner,flush=True)

def run(ver,which):
    assert which in ('pad','leave','match') and re.fullmatch('crossing[0-9]{3,4}',ver)
    name='skin'+which+ver[8:]+'-'+uuid.uuid4().hex[:6]
    print(name,flush=True)
    c=Cockpit(ver,name,name,1080,24 if which=='match' else 5,timeout=120)
    parked(c)
    with c:
        t=Check(c)
        s=open_save(t)
        assert s['sit'] and not s['outside'] and s['dock']=='haven' and not s['move'] and s['credits']==1030 and not sum(s['slot'])
        if int(ver[8:])>=323:
            status=t.view().get('skin323','')
            print('fitting',status,flush=True)
            c.deferred['fit.json']=dict(detail=status,source=ORIGINAL)
            # If the cook rejects a part, do not take identical pictures or start flight.
            if not installed(status):
                raise AssertionError('Fitting did not mount; stopping here on the pad: '+status)
        if which=='pad':
            t.pause(.75)
            t.capture('seat')
            c.key('V')
            t.wait(lambda x:x['outside'],'outside')
            t.pause(.82)
            for key,az,el in [('freight',127,12),('dock',164,18),('grille',-151,38)]:
                t.orbit(az,el)
                item=t.capture(key)
                assert not item['move'] and item['dock']=='haven'
        else:
            assert s['to']=='meadow'
            c.key('C')
            t.wait(lambda x:x['move'],'leaving',10)
            t.pause(2.52)
            c.key('V')
            t.wait(lambda x:x['outside'],'outside')
            if which=='leave':
                t.pause(1.2)
                t.capture('away')
            t.wait(lambda x:x['qPhase']=='cruise','cruise',38)
            if which=='leave':
                t.pause(1.5)
                assert t.capture('cruise')['qPhase']=='cruise'
            else:
                cruise_match(t)
        for key in list(c.deferred):
            if key.startswith('state-'):del c.deferred[key]
    start=load(c.target/'start.json');end=load(c.target/'end.json')
    assert end['exit']==0 and not end['exception'] and not end['closeTimeout'] and end['normalWindowChecks'] and end['videoFrames']
    assert not start['screenCaptured'] and not start['osInput']
    expected=load(OUT/(ver+'-play/inputs.json'))
    a=load(OUT/(ver+'-fixture/inputs.json'))
    assert start['programme']==expected['gameSourceHash']==a['gameSourceHash']
    assert a['playerInputs']==expected['inputs']==expected['playerInputs'] and not expected['observer'] and a['observer']
    photos=load(c.target/'azimuth.json')
    store(c.target/'checked.json',dict(run=name,version=ver,mode=which,player=expected['exe'],source=start['programme'],
        images={x:digest(c.target/(x+'.png'))for x in photos},frames=end['videoFrames'],skipped=end['skipped']))
    print('checked',name,flush=True)
if __name__=='__main__':run(*sys.argv[1:])
