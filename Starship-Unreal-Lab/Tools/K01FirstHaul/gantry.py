"""Read both faces of the airlock at the player eye, using only walking and looking."""
from pilot import Cockpit,Pilot
import sys
def check(t):
    t.fresh()
    c=t.c
    t.walk(4,26)
    def look(n,y,p):
        t.face(y,p);t.pause(.44);t.mark(n)
    look("inner",90,-5)
    t.walk(0,190)
    look("frame",90,18)
    t.walk(0,354)
    look("lip",90,53)
    t.walk(0,508)
    look("mouth",-90,8)
    look("upper",-90,32)
    look("below",8,-30)
    t.walk(78,503)
    look("post",-125,27)
    look("stair",0,-25)
    t.walk(14,502)
    t.walk(0,343)
    t.walk(0,17)
    look("inside",-82,-5)
    assert c.latest['dock']=='haven' and not c.latest['move'] and not c.latest['sit']
if __name__=='__main__':
    v,name=sys.argv[1:3]
    with Cockpit(v,name,name,1080,14) as c:check(Pilot(c))
