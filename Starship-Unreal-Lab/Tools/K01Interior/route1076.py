"""Continuous player-height route. The client advances simulation and captures without OS input."""
from math import atan2,pi,cos,sin,hypot,dist,ceil

def views(kind):
    # UE View Yaw / Pitch. Swing through short arc; do not lerp between antipodal aims.
    rate=20 if kind.startswith(('voyage76','turn76')) else 4
    rows=[]
    def angles(eye,target):
        x,y,z=(a-b for a,b in zip(target,eye))
        return atan2(y,x),atan2(z,hypot(x,y))
    def ease(t):
        # 17 % acceleration, constant middle, 17 % deceleration
        a=.17
        if t<a:return .5*t*t/(a*(1-a))
        if t>1.-a:return 1.-ease(1.-t)
        return (t-.5*a)/(1-a)
    def add(name,eye,aim,**kw):
        row=dict(name=name,standing=True,clean=True,continuous=bool(rows),
                 trackCabin=True,eye=eye,target=aim,fov=82)
        row.update(**kw)
        rows.append(row)
    state=(-262.,0.,168.)
    look=angles(state,[75,0,129])
    def move(tag,goal,aim,secs=None,*,at_table=False,act=None,seconds_end=None):
        nonlocal state,look
        a,b=look
        u,v=angles(goal,aim)
        yaw=(u-a+pi)%(2*pi)-pi
        if secs is None:secs=max(.35,dist(state,goal)/139.,abs(yaw)/1.86,abs(b-v)/1.67)
        steps=max(1,round(secs*rate))
        for j in range(1,steps+1):
            t=ease(j/steps)
            x,y,z=pos=[s+(g-s)*t for s,g in zip(state,goal)]
            h,r=a+yaw*t,b+(v-b)*t
            dest=aim if j==steps else [x+160*cos(h)*cos(r),y+160*sin(h)*cos(r),z+160*sin(r)]
            kwargs=dict(atTable=True) if at_table else dict(body=pos)
            if j==steps and act:kwargs.update(act=act)
            add(tag+'-%03d'%j,pos,dest,**kwargs)
        state=goal
        look=u,v
        if seconds_end:move(tag+'-stay',goal,aim,seconds_end,at_table=at_table)
    def pad(tag,secs,eye,aim,**params):
        for i in range(max(1,round(secs*rate))):
            add(tag+'-%03d'%i,eye,aim,**params)
    def depart():
        # Only the inspector's camera changes after the pilot takes control. The fabric is
        # not driven by a fixture pulse. The velocity used by the live cabin is observed.
        e=[219,-75,128]; t=[316,-174,120]
        n=148 if rate==20 else 49
        for j in range(n):
            add('flight-%03d'%j,e,t,standing=False,flightWitness=True,
                depart=j==max(4,round(.38*rate)),fov=48)
    if kind.startswith('turn76'):
        add('hangar',[660,0,138],[850,0,122],standing=False,flightWitness=True)
        depart()
        return rows
    add('threshold',state,[75,0,129],body=state,trackStart=True)
    move('walk-in',[-182,0,168],[59,-177,126],seconds_end=.14)
    move('pantry',[-100,-84,168],[-88,-227,137])
    # Grasp the left pull, clear of the sweep. Aim at its rotated position to close.
    pull=[-72.5,-210.5,183]
    move('upper-open',state,pull,act='galley_upper_left',seconds_end=1.70 if rate==20 else 5.8)
    move('inspect-bowls',state,[-95,-248,181],.36,seconds_end=.23)
    move('upper-close',state,[-136.12,-144.58,183],act='galley_upper_left',
         seconds_end=1.60 if rate==20 else 5.8)
    move('worktop',[1,-90,168],[-44,-249,95])
    move('toward-bed',[112,-144,168],[114,-280,107])
    move('lamp-down',state,[110.42,-296.459,105.4],act='BerthMinus',seconds_end=.47 if rate==20 else 1.1)
    move('lamp-up',state,[116.88,-296.459,105.4],.4,act='BerthPlus',seconds_end=.40)
    move('duvet',[228,-91,168],[242,-256,80])
    move('turn-in',[239,0,168],[251,267,109])
    move('chair',[228,102,166.15],[228,173,54])
    # E and response through the ordinary runtime; camera follows the real compressing seat.
    add('sit',state,[228,173,54],body=state,act='mess_sit')
    pad('settle',1.45 if rate==20 else 6.9,state,[228,173,54],atTable=True,bodyFacing=True)
    state=[228,171,126.4623]
    look=angles([0,0,0],[-.187,1,-.48])
    knob=[289,213,88.7]
    move('heat',state,knob,at_table=True,act='mess_warmer',seconds_end=.55)
    move('meal',state,[193,226,84],at_table=True,seconds_end=.69)
    move('page',state,[217.45,281.964,103.9665],at_table=True,act='RoutePage',seconds_end=.5)
    move('screen',state,[235,287,125],at_table=True,seconds_end=.51)
    move('stop-heat',state,knob,at_table=True,act='mess_warmer',seconds_end=.31)
    move('rise',state,[209,282,112],at_table=True,act='mess_rise')
    pad('release',1.31 if rate==20 else 5.9,[228,102,166.15],[228,173,54],atTable=True,bodyFacing=True)
    state=[228,102,166.15]
    look=angles(state,[228,173,54])
    move('away',[270,56,168],[412,2,141])
    move('return',[398,1,168],[594,0,144])
    move('canopy',[535,0,168],[660,0,136],seconds_end=.38)
    add('pilot',state,[660,0,136],body=state,act='seat')
    return rows

def plan(step,camera):
    route=views(step.split('-',1)[0])
    lookup={v['name']:v for v in route}
    assert len(lookup)==len(route)
    for k,v in lookup.items():camera.JOINTS[k]=v['eye'],v['target'],v['fov']
    camera.frames=lambda keys:[lookup[k] for k in keys]
    return list(lookup)