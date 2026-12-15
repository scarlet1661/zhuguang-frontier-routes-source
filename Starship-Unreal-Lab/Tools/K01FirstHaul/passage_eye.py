"""One isolated shot list: renovated entry, station sightlines, emergence.
No game-state requests other than actual walking and ship controls. Use
for a station or handover change only. It does not play a cargo mission.
"""
from haven_pass import Visitor, Cockpit, APRON, RETURN, sys
def collective(t):
    c=t.c
    t.fresh()
    t.walk(3,178)
    t.look('door',90,-17)
    t.local([x for x in APRON if not isinstance(x[0],str) or x[0] in ('ship','stairs')]+[
      [-9130,-1140,15],['hall',180,0],[-11810,-1140],[-11730,122],[-11068,125],
      ['cargoeye',0,-6],['corner',-120,-9],[-11724,135],[-12093,-1140],['ramp',0,-4]
    ]+[x for x in RETURN[5:] if not isinstance(x[0],str)]+[['inside',-90,-10]])
    t.walk(137,3)
    t.walk(574,-54)
    t.sit()
    assert not sum(c.latest['slot']) and not c.latest['busy']
    c.key('V')
    t.pause(.86)
    if c.latest['outside']:
        t.mark('mooring')
        c.key('V')
        t.wait(lambda s:s['sit'] and not s['outside'],'return to seat',8)
        t.pause(.84)
    c.key('C')
    t.wait(lambda a:a['move'] and not a['dock'],'depart',18)
    base=c.latest['time']
    for seconds in (2,4.5,8,12,17):
        t.wait(lambda a:a['time']>=base+seconds,'clear',20)
        t.photo('launch'+str(seconds).replace('.','-'))
    t.wait(lambda a:a['qPhase']=='cruise','entry',55)
    t.wait(lambda a:a['qClock']>7,'drift',16)
    t.photo('cruise')
    t.wait(lambda a:a['qPhase']=='exit','exit',30)
    t.photo('emerge')
    t.wait(lambda a:a['qPhase']=='orbital_arrive','acquire',10)
    for i in (.5,4.,7.,9.,10.,11.,12.,14.,16.,18.,19.):
        if t.wait(lambda a:a['qClock']>=i or a['qPhase']!='orbital_arrive','approach',9)['qPhase']!='orbital_arrive':break
        t.photo('orbit%d'%int(i*10))
    t.wait(lambda a:a['docking'],'cross',38)
    t.photo('berth')
    t.pause(2.5)
    t.mark('cross')
    assert not sum(c.latest['slot']) and c.latest['credits']==0

if __name__=='__main__':
    v,n=sys.argv[1:3]
    with Cockpit(v,n,n,1080,5,timeout=285) as client:
        collective(Visitor(client))
