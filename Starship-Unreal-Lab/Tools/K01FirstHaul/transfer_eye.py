"""Watch the working carriage at floor height from behind the active transfer path."""
from pilot import Pilot, Cockpit, sys
class Observer(Pilot):
    def mark(self,name,photo=True):
        s=super().mark(name,photo)
        if name=='by-the-lift' and s['pending']==12:
            for i,(axis,limit) in enumerate([(0,2.1),(2,-.8),(2,-2.6),(2,-3.7)]):
                self.wait(lambda a:a['pending']!=12 or a['cart'][axis]<limit,'pallet',10)
                self.photo('axle-%d'%i)
            self.pause(.5)
            self.photo('front')
        if name=='load-two':
            self.wait(lambda a:a['cart'][0]<.1 and a['cart'][2]<-.55,'second tray',18)
            self.photo('side')
            self.pause(.37);self.photo('side2')
            self.pause(.65);self.photo('side3')
        if name=='through-hold':
            self.photo('return-hold')
        return s
if __name__=='__main__':
    v,n=sys.argv[1:3]
    with Cockpit(v,n,n,1080,11) as c:Observer(c).regular()
