"""Sample the current, curved approach twice during harvest's normal four legs.
The two passes differ in load and market conditions. No action or physics overrides.
"""
from harvest import harvest,Cockpit,sys,put
from room_check import Room

class Arc(Room):
    def terminal_view(self,label):
        # Slower turn onto final. Start the unchanged precision test at 450 m.
        self.wait(lambda a:a['scene'].get('local')=='meadow' and
            0<a['scene'].get('inBay',[1e8])[0]<=45000,'meadow threshold',26)
        super().terminal_view(label)
    def photo(self,name):
        super().photo(name)
        if name not in ('entry','return-entry'):return
        c=self.c
        prefix='return-' if name.startswith('return-') else ''
        put(c.vm,36,42)
        try:
            for deg in (120,92,86,72,42):
                a=self.wait(lambda s:s['docking'] and abs((s['heading']+180)%360-180)<=deg+.5,'swing '+str(deg),14)
                assert a['flightPort']=='meadow' or a['scene']['local']=='meadow'
                c.image(prefix+'turn'+str(deg),a['time'])
        finally:
            put(c.vm,36,c.fps)
if __name__=='__main__':
    if not __debug__:raise RuntimeError('assertions required')
    v,n=sys.argv[1:]
    with Cockpit(v,n,n,1080,8) as c:
        assert not c.settings['existing']
        harvest(c,True,Arc)
