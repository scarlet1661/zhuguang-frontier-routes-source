"""T0013. A seated sweep at Haven in a private district. Two protocol pilots,
one real UE client. Capture only its internal render surface in memory.
No camera override, speed injection, game quality change or system input."""
import json
import math
import os
import re
import sqlite3
import sys
import time
import uuid
from bisect import bisect_left
from contextlib import closing
from hashlib import sha256

import numpy as np

from piers_trial import room, approach, engine, TRACK
from lamps_trial import CrewClient, Desk, initial_renderer, SLOT, store, OUT, load
from slot_trial333 import version
from rig import put, video_pixels


def gate(ticket):
    desk = OUT.parents[1]/'HarborDesk/desk.sqlite3'
    with closing(sqlite3.connect(desk.as_uri()+'?mode=ro', uri=True, timeout=3)) as db:
        assert db.execute("SELECT 1 FROM dispatch WHERE id=? AND active=1 AND phase='running'", (ticket,)).fetchone()
        assert db.execute("SELECT id FROM tasks WHERE state='W'").fetchall() == [('T0013',)]
    assert not (OUT.parents[1]/'stop-shipping-acceptance').exists()


class Buffer(CrewClient):
    """The ring reader publishes immutable frames. Bound the memory independently
    of frame rate and discard these copies when the measurements have been stored."""
    saving = False

    @property
    def lastFrame(self):
        return self.frame

    @lastFrame.setter
    def lastFrame(self, frame):
        self.frame = frame
        if self.saving:
            if len(self.window) >= 900:
                raise RuntimeError('Sweep memory cap')
            self.window.append(frame)


def setup(stack, tag, v, key, port, source, ticket, height):
    c = Buffer(v, tag, tag, height, 3, timeout=155, joint_port=port)
    assert not any(c.user.iterdir()) and c.user.resolve() == c.user
    assert initial_renderer(c.user)
    dest = c.user/SLOT
    assert dest.resolve() == dest
    dest.parent.mkdir(parents=True)
    store(dest, source)
    secret = c.user/'lane-pilot.key'
    with secret.open("x",encoding="ascii") as stream:
        stream.write(key)
    stack.callback(secret.unlink,missing_ok=True)
    gate(ticket)
    desk = Desk(stack.enter_context(c))
    assert not c.settings['osInput'] and not c.settings['screenCaptured']
    desk.wait(lambda s:not s["cover"] and s["title"],"entry",73)
    gate(ticket)
    desk.pause(.86)
    desk.press("继续游戏")
    desk.wait(lambda s:s["started"] and not s["cover"] and s["sit"],"seated",28)
    desk.pause(1.25)
    gate(ticket)
    return desk


# Normal look control, in degrees relative to the hull. Keep the eye on the
# same chair; both turns pass a mullion before the glass fills with daylight.
STOPS = ((0.,0.,-8.), (.60,0.,-8.), (2.13,51.,3.), (2.69,51.,3.),
         (4.28,0.,-8.), (4.84,0.,-8.), (6.56,-57.,4.), (7.08,-57.,4.),
         (8.80,0.,-8.), (9.55,0.,-8.))


def aim(t):
    for (a,x,y),(b,u,v) in zip(STOPS, STOPS[1:]):
        if t <= b:
            k = max(0.,(t-a)/(b-a))
            k = k*k*(3.-2.*k)
            return x+(u-x)*k, y+(v-y)*k
    return STOPS[-1][1:]


def pose(p, t):
    assert 0 <= t < TRACK[-1][0]
    z, speed, yaw = approach(t)
    response = p(z, speed=speed, yaw=yaw, thrust=engine(t), mode="auto")
    assert response['havenReturn']['phase'] == 'final'


# World-space instrument/strut probes. The eye is fixed relative to the helm,
# but the gaze moves. Project original 16:9 landmarks using each measured pose.
def project(x, y, yaw, pitch, w, h):
    f=960/math.tan(math.radians(47))
    def axes(degrees):
        a=math.radians(degrees)
        return math.sin(a),math.cos(a)
    right, up=(x-960)/f, (540-y)/f
    sn,cs=axes(-8)
    a,b=cs-up*sn, sn+up*cs
    sn,cs=axes(yaw)
    r,t=right*cs-a*sn, a*cs+right*sn
    sn,cs=axes(pitch)
    k=f/max(.01,t*cs+b*sn)
    return round((960+k*r)*w/1920), round((540-k*(b*cs-t*sn))*h/1080)


def probe(a, s):
    h,w=a.shape[:2]
    out={}
    def patch(name,l,t,r,b,world=False):
        if world:
            u=[project(x,y,s['yaw'],s['pitch'],w,h) for x in (l,r) for y in (t,b)]
            x1,y1=map(min,zip(*u))
            x2,y2=map(max,zip(*u))
        else:
            x1,y1=round(l*w/1920),round(t*h/1080)
            x2,y2=round(r*w/1920),round(b*h/1080)
        if x1<0 or x2>w or y1<0 or y2>h:
            return
        region=a[y1:y2,x1:x2,:3].astype(np.uint16)
        y=(region[:,:,0]*19+region[:,:,1]*183+region[:,:,2]*54)>>8
        if not y.size:return
        hist=np.bincount(y.ravel(),minlength=256)
        pc=np.searchsorted(np.cumsum(hist),np.array([.2,.5,.9,.975,.99])*y.size)
        edge=(np.abs(np.diff(y.astype(np.int16),axis=1))>80)
        # Counts distinguish faint trails from the sharp glyph core.
        out[name]=[int(i) for i in pc]+[int(hist[222:].sum()),int(hist[90:175].sum()),int(edge.sum())]
    patch('wheel',544,782,746,849,True)
    patch('bearing',889,768,1034,943,True)
    patch('spar',398,276,482,364,True)
    patch('rightSpar',1438,276,1522,364,True)
    patch('rate',42,89,157,130)
    patch('aim',164,89,284,129)
    patch('key',1730,91,1877,127)

    # At neutral gaze the left pillar runs from (270,200) to (517,490).
    # The outboard sampling boxes above can fall on black space; keep those
    # warnings, and follow the foreground rim at three heights independently.
    for name,left in (('pillarL',True),('pillarR',False)):
        for no,(x,y) in enumerate(((269,200),(371,320),(515,490))):
            if not left:x=1920-x
            patch(name+str(no),x-63,y-29,x+63,y+29,True)
    return out


def braking_glyphs(a, state):
    # Keep the two digit masks, not an entire screen or a recording. Only
    # during the short braking interval where both displays are in view.
    h,w=a.shape[:2]
    def bits(x,y,dx,dy):
        block=a[y:y+dy,x:x+dx,:3].astype(np.uint16)
        lum=(block[:,:,0]*19 + block[:,:,1]*183 + block[:,:,2]*54)>>8
        return [int(i) for i in lum.shape]+[np.packbits(lum>=151).tobytes().hex()]
    x,y=project(620,814,state['yaw'],state['pitch'],w,h)
    return dict(visor=bits(round(42*w/1920),round(90*h/1080),round(109*w/1920),round(38*h/1080)),
                panel=bits(x-round(149*w/1920),y-round(103*h/1080),round(268*w/1920),round(176*h/1080)))


def measure(c, trace, snaps, result, ticket):
    frames = c.window
    times = [s['time'] for s in trace]
    numbers = [f[1] for f in frames]
    assert numbers == list(range(numbers[0], numbers[-1]+1))
    out = []
    boxes = []
    brakes = []
    for i, (t, seq, w, h, layout, data) in enumerate(frames):
        if i % 50 == 0:
            gate(ticket)
        if not times[0] <= t <= times[-1]:
            continue
        state = trace[max(0,bisect_left(times,t)-1)]
        a = video_pixels(data,w,h,layout)
        # A small area of each 8x8 block for flash detection, dense patches
        # for the screen, side windows and traffic lights at the centred eye.
        rgb = a[::8,::8,:3].astype(np.uint16)
        y = (rgb[:,:,0]*19 + rgb[:,:,1]*183 + rgb[:,:,2]*54) >> 8
        row = [seq,round(t-times[0],5),state['frame'],round(state['yaw'],3),
               round(state['pitch'],3), round(state['speed'],3),round(float(y.mean()),2),
               round(float((y>=245).mean())*100,4),round(float(y[:h//16].mean()),2)]
        for x1,y1,x2,y2 in ((393,523,495,565),(565,535,698,625),
                            (171,245,315,314),(982,245,1128,314)):
            roi = a[y1*h//720:y2*h//720,x1*w//1280:x2*w//1280,:3].astype(np.uint16)
            luma = (roi[:,:,0]*19+roi[:,:,1]*183+roi[:,:,2]*54)>>8
            row.extend(int(x) for x in np.percentile(luma,[20,98,99.9]))
        out.append(row)
        boxes.append(dict(seq=seq,**probe(a,state)))
        if 5.48 <= row[1] <= 6.045 and -49.<state['yaw']<-13.:
            brakes.append(dict(seq=seq,**braking_glyphs(a,state)))
    # Recover the two low-contrast angles even if input and render rates differ.
    # Keep the least contrast frame for a human check as well.
    if brakes:
        store(c.target/'decel.json',brakes)
        for name,sec in (('slowing',5.62),('slower',5.87),('slow',6.01)):
            snaps[name]=times[0]+sec
    if boxes:
        for name, angle in (('rim44',-44.572), ('rim52',-51.828)):
            snaps[name]=min(trace,key=lambda v:abs(v['yaw']-angle))['time']
        strength=[max((v[4]-v[0] for k,v in row.items() if k.startswith('pillar')),default=0)
                  for row in boxes]
        snaps['weakrim']=out[strength.index(min(strength))][1]+times[0]
        result['minRim']=min(strength)
    def nearest(t):
        return min(frames, key=lambda f:abs(f[0]-t))
    for name, t in snaps.items():
        c.save_frame(name, nearest(t))
    result['frames'] = len(out)
    result['seq'] = [out[0][0],out[-1][0]]
    result['skip'] = c.vskip
    result['maxWhitePercent'] = max(i[7] for i in out)
    result['maxMeanStep'] = round(max(abs(b[6]-a[6]) for a,b in zip(out,out[1:])),2)
    result['maxSampleGap'] = round(max(b[1]-a[1] for a,b in zip(out,out[1:])),4)
    result['maxSpeed'] = max(i[5] for i in out)
    result['labels'] = dict(snaps)
    result['format'] = 'seq t tick yaw pitch speed mean whitePercent skyMean [P20 P98 P999]*4 speed direction left right. ROIs calibrated to centre only.'
    store(c.target/'luma.json',out)
    store(c.target/'readout.json',boxes)
    store(c.target/'sweep.json',result)
    print('sampled',result['frames'],'maxSpeed',result['maxSpeed'],'swing',result['maxMeanStep'],flush=True)


def trial(n, ticket, height):
    assert __debug__ and re.fullmatch('[0-9]{3}',n) and height in (720,1080)
    gate(ticket)
    v, game = version(n)
    tag = 'glare'+n+'-'+uuid.uuid4().hex[:6]
    print(tag,flush=True)
    with room(v) as (lane,source,k,port,left,right,stack):
        pin = sha256(source['payload'].encode()).hexdigest()
        assert pin == '2e0fa84c1e205a2093db8372f9d4b111f4ad9cbd8a8cf9106e85ac5fa7acbc28'
        t = setup(stack, tag, v, k, port, source, ticket, height)
        c = t.c
        def sample(label):
            s = c.action('state','quay')
            c.deferred.pop('state-%03d.json'%c.ask,None)
            v = s.get('visiting',{})
            if label:
                print(label,[round(s[i],2) for i in ('yaw','pitch','speed')],v.get('shown'),flush=True)
            return s, v
        s, vis = sample('start')
        deadline = time.monotonic()+12
        while not vis.get('hasPiers') or vis.get('home')!=2:
            assert time.monotonic()<deadline, list(vis)
            t.pause(.14)
            gate(ticket)
            s, vis = sample('')
        assert s['xyz']==[0,0,-215] and s['stage']=='rendezvous' and sum(s['slot'])==12
        assert s['sit'] and not s['outside'] and abs(s['yaw'])<.01 and abs(s['pitch']+8)<.01
        c.image('clear',time.perf_counter())
        first = time.monotonic()
        while True:
            age = time.monotonic()-first
            pose(left,age)
            pose(right,max(age-.25,0.))
            if age>=3.46:
                break
            gate(ticket)
            t.pause(.072)
        gate(ticket)
        c.window = []
        c.saving = True
        put(c.vm,36,60)
        evidence = dict(programme=game, source=pin, height=height, steps=STOPS, traffic=[], seated=True)
        trace = []
        start = time.monotonic()
        action = 0
        lastGate = lastTraffic = lastRead = -1
        labels = {}
        try:
            while True:
                now = time.monotonic()
                age = now-first
                elapsed = now-start
                if elapsed-lastGate>.42:
                    gate(ticket)
                    lastGate = elapsed
                if elapsed-lastTraffic>.056:
                    pose(left,age)
                    pose(right,age-.25)
                    lastTraffic = elapsed
                if action==0 and elapsed>.14:
                    c.action('down','W')
                    action=1
                if action==1 and elapsed>.48:
                    c.action('up','W')
                    action=2
                if action==2 and elapsed>5.38:
                    c.action('down','X')
                    action=3
                if action==3 and elapsed>6.18:
                    c.action('up','X')
                    action=4
                u,vv=aim(elapsed)
                a,b=c.latest['yaw'],c.latest['pitch']
                dx,dy=(u-a)/2.2,(vv-b)/2.2
                if max(abs(dx),abs(dy))>.003:
                    s=c.action('look',x=dx,y=dy)
                else:
                    t.pause(.018)
                    s=c.latest
                if elapsed-lastRead>.45:
                    s, vis = sample('')
                    evidence['traffic'].append([round(elapsed,3),vis.get('shown'),vis.get('sister1'),vis.get('sister2')])
                    lastRead=elapsed
                assert s['sit'] and not s['outside'] and not s['dock']
                trace.append({k:s[k] for k in ('time','frame','yaw','pitch','speed','heading','xyz')})
                for name,at in (('forward',.31),('across',1.17),('planet',2.41),('recover',3.88),
                                ('traffic',4.61),('opposite',6.82),('back',8.21),('aligned',9.19)):
                    if elapsed>=at and name not in labels:
                        labels[name]=s['time']
                        print(name,tuple(round(s[i],2) for i in ('yaw','pitch','speed')),vis.get('shown'),flush=True)
                if elapsed>=STOPS[-1][0]:
                    break
        finally:
            c.saving = False
            put(c.vm,36,2)
        gate(ticket)
        store(c.target/'movement.json',trace)
        try:
            measure(c,trace,labels,evidence,ticket)
        finally:
            c.window.clear()
        assert max(t['yaw'] for t in trace)>50 and min(t['yaw'] for t in trace)<-56
        assert abs(trace[-1]['yaw'])<.04 and abs(trace[-1]['pitch']+8)<.04
        assert any(v[1]==2 for v in evidence['traffic'])
        gate(ticket)
    e=load(c.target/'end.json')
    assert not e['closeTimeout'] and e['exit']==0 and e['ack']==e['requested']
    gate(ticket)


if __name__=='__main__':
    trial(sys.argv[1],sys.argv[2],int(sys.argv[3]))
