"""Ship-frame switch furniture. A lever must sit inside its guard even at full throw."""
import re
import numpy as np
from bench_mill import solid,faces,M,measure
from bench_folds import loft,square

def press(a,b,y,z,w,h,r=.22,lip=.09):
    def ring(x,loss):
        P=square(y-w/2+loss,y+w/2-loss,z-h/2+loss,z+h/2-loss,r)
        return [[x,Y,Z]for Y,Z in P]
    return solid(loft([ring(a,0),ring(b-lip,0),ring(b,lip)]))

def barrel(y,w,x,z,r,n=20):
    return M.cylinder(w,r,r,n).rotate((-90,0,0)).translate((x,y-w/2,z))

def service(groups):
    zone='tool board starboard'
    rows=groups[zone]
    keep=[];stock={}
    def new(key,mat,m):
        t=faces(m.simplify(.0005))
        keep.append(('HAUL | controls | '+key,mat,t))
    for name,mat,t in rows:
        key=name.split(' | ')[-1]
        # No loose hanging wires next to a free jaw. Their clips, boots,
        # banana plugs and ties also leave with the removable test set.
        if re.match(r'^(test lead|lead |test tail |flex boot |polarity |plug (tip|ferrule) |breaker \d+ )',key):continue
        if key in ('back panel','knee back','rack back'):mat='mat_0028'
        if key=='power rail':mat='mat_0028'
        if re.fullmatch('power rail socket ..',key):mat='mat_0233'
        if key=='knee back':
            # Seal between both cassette backs at +/-37.4 cm without
            # touching the folded top or the 6 mm front service gap.
            assert np.allclose(abs(t[:,:,1]),32.6,atol=.01)
            t=t.copy()
            t[:,:,1]=np.copysign(37.33,t[:,:,1])
        stock[key]=len(keep)
        keep.append((name,mat,t))

    plate=keep[stock['breaker field']][2]
    x=float(plate[:,:,0].max())
    # One serviceable cassette, with a bottom release tongue on each line.
    frame=press(x,x+.41,31,202,57,24,.75,.14)
    for slot,y in enumerate([12.,19.6,27.2,40.,47.6],1):
        plug=press(x,x+1.65,y,202,7.22,21,.43,.16)
        frame-=plug
        gate=press(x+.62,x+2,y,203.4,4.4,8.8,.38)
        # The insulating pole masks the pivot axis but the clearance
        # exposes the roots under the toggle. Rounded nose clears rim.
        pin=barrel(y,5.45,x+1.21,203.42,1.05)
        paddle=press(-.34,.55,0,0,3.86,3.48,.24,.13)
        paddle=paddle.rotate((0,23,0)).translate((x+1.75,y,204.52))
        lever=pin+paddle
        assert lever.bounding_box()[3]<-944.61
        plug=(plug-gate)-lever
        slotname='paddle '+str(slot)
        # Locking feet engage a real undercut on the underside of each case.
        foot=press(x+1.24,x+1.92,y,193.54,3.65,1.25,.14,.05)
        plug-=foot
        new('breaker '+str(slot),'mat_0028',plug)
        new(slotname,'mat_0004',lever)
        new('clip '+str(slot),'mat_0238',foot)
    new('service tray','mat_0233',frame)
    # Dust exclusion flaps seat on a raised rim; the pair of contact pins
    # remains under each leaf. Leave room below for a gloved fingertip.
    for i,y in enumerate([-80.,-60.,-40.,-20.],1):
        root=-963.8
        base=press(root,root+.58,y,103.5,7.4,6.4,.58)
        bore=M.cylinder(1.,2.08,2.08,32).rotate((0,90,0)).translate((root-.05,y,103.5))
        base-=bore
        flap=press(root+.58,root+.93,y,103.3,6.7,5.45,.45)
        hinge=barrel(y,7.1,root+.86,106.03,.41)
        flap-=hinge
        base-=hinge
        edge=press(root+.87,root+1.26,y,100.92,3.18,.52,.08,.06)
        flap+=edge
        new('outlet seat '+str(i),'mat_0233',base)
        new('outlet hinge '+str(i),'mat_0238',hinge)
        new('outlet flap '+str(i),'mat_0003',flap)
    old={key.split(' | ')[-1]:t for key,m,t in rows}
    assert len(keep)==len(set(n for n,_,t in keep))
    # Guard, feed, sockets and housing stay at their original datums.
    for k in ('isolator dial','breaker guard 01','hanging rail 01','rack shelf 01','front leg 01'):
        assert np.array_equal(keep[stock[k]][2],old[k])
    groups[zone]=keep
    return groups

if __name__=='__main__':
    from bench_press import parts
    from bench_mill import machine
    groups=service(machine(parts()[0]))
    batch=groups['tool board starboard']
    print(len(batch),sum(len(t) for _,_,t in batch))
    overlaps=measure({k.split(' | ')[-1]:solid(t)for k,m,t in batch})
    if overlaps:raise ValueError(overlaps[:6])
