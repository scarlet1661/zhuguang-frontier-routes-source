"""Player aim, genuine E actions, press hold and release, all in the private client."""
def plan(camera):
    shots={}
    def shot(k,eye,aim,fov,index,press=False,dt=0,**more):
        camera.JOINTS[k]=(eye,aim,fov)
        shots[k]=dict(probeKey=index,pressKey=press,framesPress=dt,**more)
    bed=[117,-160,155]
    lamp=[113.6,-296,117]
    dim=[110.42,-296.459,105.4]
    bright=[116.88,-296.459,105.4]
    shot('bed-full',bed,lamp,44,3,opticsLamp='bed')
    shot('bed-hold',bed,dim,44,3,True,5)
    shot('bed-return',bed,dim,44,3,False,14)
    for i in range(3):shot('bed-dim%d'%i,bed,dim,44,3,True,22)
    shot('bed-low',bed,lamp,44,3)
    for i in range(4):shot('bed-up%d'%i,bed,bright,44,4,True,22)
    shot('bed-restored',bed,lamp,44,4)
    # The real plate, screen and berth buttons face opposite sides of the hull.
    # A grazing ray and a point on the gap must not actuate the wrong key.
    e=[228,171,126.46]
    t=lambda x:[x,281.964,103.9665]
    shot('desk-gap',e,t(215.625),35,1)
    shot('desk-home',e,t(217.45),80,1)
    shot('desk-down',e,t(217.45),80,1,True,5)
    shot('desk-hover',e,t(217.45),80,1,False,15)
    # Facing starboard: port on the display is the positive X end of the panel.
    from build import CLIENT
    minus,plus=(213.8,221.1) if CLIENT.name in ('client1074','client1076') else (221.1,213.8)
    shot('desk-dimmer',e,t(minus),75,0,True,22)
    shot('desk-bright',e,t(plus),75,2,True,22)
    shot('desk-repeat',e,t(217.45),80,1,True,22)
    near=[213.,245.,111.]
    shot('cap-up',near,t(217.45),31,1)
    shot('cap-down',near,t(217.45),31,1,True,5)
    shot('cap-back',near,t(217.45),31,1,False,17)
    shot('cap-off',near,t(217.45),31,1,True,22)
    shot('seat-entry',[228,102,168],[228,173,54],76,0,chairTick=0,guestView=True)
    shot('seat-ready',e,[214,304,120],76,0,chairTick=92,guestView=True)
    shot('seat-page',e,t(217.45),76,1,True,22,seatedPress=True)
    for k,press in [('seat-stove',False),('seat-warm',True),('seat-stop',True)]:
        shot(k,e,[289,213,88.7],70,0,press,24,seatedPress=True)
    shot('seat-page-restore',e,t(217.45),76,1,True,22,seatedPress=True)
    shot('seat-home',e,[208,293,121],76,0,False,25,seatedPress=True)
    shot('seat-risen',[228,102,168],[228,173,54],76,0,chairTick=220,guestView=True)
    original=camera.frames
    def frames(names):
        items=original(names)
        for f in items:f.update(shots[f['name']])
        return items
    camera.frames=frames
    return list(shots)
