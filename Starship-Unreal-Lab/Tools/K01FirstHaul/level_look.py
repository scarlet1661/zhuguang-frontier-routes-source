"""Second 1080p run for before/after comparison only. Look up by hand in game,
retaining the eye, FOV, quality and exposure. Never move the ship or camera by API.
The unmodified default sitting posture is used separately for the main movie.
"""
from pilot import Pilot,Cockpit
import sys,math

def fly(build,tag):
    c=Cockpit(build,tag,tag,1080,22)
    with c:
        assert not c.settings['existing']
        t=Pilot(c)
        t.fresh()
        t.walk(574,-54);t.sit()
        t.face(0,0,.51);t.pause(.72)
        view=t.mark('horizon')
        assert abs(view['pitch'])<.001 and view['sit']
        t.orders(True)
        t.transfer(False)
        t.press('航行')
        t.face(0,0,.26);t.pause(.52)
        before=t.mark('ahead')
        assert not before['dock']=='' and abs(before['pitch'])<.001
        c.key('C')
        t.wait(lambda a:not a['dock'] and a['move'],'departure',14)
        start=c.latest['time']
        for n in (2,3,5,10,24,40):
            a=t.wait(lambda a:a['time']-start>=n,'outbound',23)
            t.photo('level'+str(n))
        # Trigger from the live ship position. Allow for GPU readback latency.
        for mark in (5120,3205,1964,1216,746,512,385,296,232,150):
            def reach(q):
                if q['scene'].get('local')!='relay':return False
                delta=math.hypot(*q['scene'].get('inBay',[1e9]))*.01-mark
                return delta<=q['speed']*.083
            s=t.wait(reach,'drawing abeam '+str(mark),55)
            assert s['sit'] and not s['outside'] and abs(s['pitch'])<.001
            t.photo('range'+str(mark))
        t.wait(lambda a:a['docking'],'door',12)
        t.photo('entry')
        t.wait(lambda a:a['dock']=='relay' and not a['docking'],'berth',47)
        t.pause(1.2);end=t.mark('aligned')
        assert end['slot']==t.volume and end['credits']==0 and end['sit']
if __name__=='__main__':
    fly(*sys.argv[1:])
