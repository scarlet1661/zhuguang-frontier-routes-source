"""Player input only: both paths past the helm, from standing to sitting and back."""
import math,sys
from pilot import Pilot,Cockpit
def step(t,side,x=578,y=55):
    c=t.c
    t.walk(x,side*y)
    s=c.action('state')
    t.face(math.degrees(math.atan2(-s['at'][1],676-s['at'][0])),-23.,.64)
    t.pause(.24)
    t.wait(lambda s:s['aim']=='seat','chair available')
    name='port' if side<0 else 'starboard'
    stand=t.mark(name+'-approach')
    for i in range(2):
        for board in [True,False]:
            key=name+('-in' if board else '-out')+str(i)
            if not board and not i:
                t.face(26*side,-26,.53);t.pause(.14);t.photo(key+'-turn')
            first=c.key('E')
            frames=[]
            def snap(suffix,delay):
                c.wait(lambda _:c.lastFrame[0]>first['time']+delay,3,'seat frame')
                frames.append((key+suffix,c.lastFrame))
            t.wait(lambda v:v['sit']==board,'seat toggled')
            if not i:
                snap('-early',.063)
                snap('-mid',.38)
                c.key('Escape')
                t.wait(lambda s:s['paused'],'pause');t.pause(.09)
                first=c.action("state")
                t.pause(.3)
                held=t.mark(key+'-stop')
                if math.dist(first['scene']['eye'],held['scene']['eye'])>.08:raise RuntimeError('moving while paused')
                first=c.key('Escape');t.wait(lambda a:not a['paused'],'resume')
                snap('-late',.26)
            else:
                for idx in range(7):
                    snap('-s%d'%idx,.065+.126*idx)
            for shot,frame in frames:c.save_frame(shot,frame)
            frames.clear()
            t.pause(.51)
            end=t.mark(key+'-end')
            expected=[725.,0.,187.] if board else stand['scene']['eye']
            assert math.dist(expected,end['scene']['eye'])<.2,(expected,end['scene']['eye'])
    # Leave enough runway for the actual walking acceleration even after
    # a missed frame. Approach again from the open passage, behind the chair.
    t.walk(441.,side*23.)
def run(v,n):
    with Cockpit(v,n,n,1080,30) as c:
        t=Pilot(c)
        t.fresh()
        t.walk(141,3)
        step(t,-1)
        step(t,1)
        t.walk(558,-15)
        t.sit()
        t.face(-38,-34,.81);t.pause(.42);t.mark('lever')
        t.face(0,-55,.94);t.pause(.37);t.mark('pedal')
        t.face(40,-32,.83);t.pause(.38);t.mark('radio')
        t.face(10,20,.86);t.pause(.32);t.mark('overhead')
        t.face(0,0,.57);t.pause(.4);t.mark('back')
if __name__=='__main__':run(*sys.argv[1:])
