"""Observe stock appearing, transfer to the rack and return to park on the live workbench."""
from journey import Trip,Cockpit
import sys
class Watch(Trip):
    def mark(self,name,photo=True):
        s=super().mark(name,photo)
        if name=='try-c-load':
            for k in range(9):
                self.photo('fork%02d'%k);self.pause(.28)
            self.press('航行');self.c.key('V')
            for k in range(10):
                self.pause(.47)
                self.photo('work-orbit%02d'%k)
            self.c.key('V');self.pause(.35);self.press('作业')
        if name=='mid-load':
            self.wait(lambda a:not a['returning'],'return to stock',20)
            for k in range(15):
                self.photo('prep%02d'%k);self.pause(.28)
        if name=='reject1':
            start=self.wait(lambda a:a['cart'][0]>21 and a['pending']==12,'warehouse',20)['time']
            for k in range(49):
                a=self.wait(lambda a:a['time']-start>=k*.15,'warehouse operation')
                self.photo('rack%02d'%k)
                if a['pending']<12 and not a['returning'] and k>39:break
        return s
if __name__=='__main__':
    v,n=sys.argv[1:3]
    with Cockpit(v,n,n,1080,12) as c:Watch(c).first(True,True)
