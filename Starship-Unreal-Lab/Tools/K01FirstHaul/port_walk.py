"""Stand, verify the former travel button has no authority, leave by the actual gangway and walk back."""
from pilot import Cockpit, Pilot
import sys

def out(t):
    c=t.c
    t.fresh()
    t.walk(140,3)
    t.walk(567,-53)
    t.sit()
    t.face(40,-32,.92);t.pause(.34);t.mark('radio')
    t.face(12,-35,.55);t.pause(.31);t.mark('clamp')
    t.face(-26,-26,.62);t.pause(.33)
    a=t.mark('turned')
    button,=[e for e in a['menu'] if '空船启航' in e['text']]
    t0=c.key('E')['time']
    c.key('C')
    b=c.action('state')
    candidate=[e for e in b['menu'] if '空船启航' in e['text']]
    # Deliberately try the prior widget during its release frame, even if
    # regular Slate pointer hit-testing has already turned off.
    if candidate:
        c.action('click',button['text'],index=candidate[0]['i'])
    frames=[]
    for i,delay in enumerate((.06,.12,.18,.26,.41,.62,.81,.98)):
        c.wait(lambda _:c.lastFrame[0]>t0+delay,2,'turn-out')
        frames.append(c.lastFrame)
    for i,frame in enumerate(frames):c.save_frame('leave%d'%i,frame)
    s=t.mark('stand')
    assert not s['sit'] and not s['outside'] and s['dock']=='haven' and not s['move'] and not s['credits']
    c.deferred['release.json']=dict(issued=t0,attemptedFormerButton=bool(candidate),times=[round(i[0]-t0,4) for i in frames],remainedMoored=True)
    t.face(175,-5,1.31);t.pause(.28);t.mark('back')
    t.walk(102,-9,-5)
    t.face(111,-6,.64);t.pause(.34);t.mark('from-table')
    t.walk(4,27)
    t.face(90,-5);t.pause(.58);t.mark('cross')
    if '--trace' in sys.argv:
        hit=c.action('state','overhead');c.deferred['pick.json']={k:hit[k] for k in ('candidates','rays')}
        t.face(90,13,.4);t.pause(.28);t.mark('above')
        t.face(74,7,.47);t.pause(.3);t.mark('off-centre')
    t.walk(3,195)
    t.face(90,-7);t.pause(.83);t.mark('threshold')
    t.walk(3,349)
    t.pause(.4);t.mark('landing')
    t.face(41,-32,.65);t.pause(.48);t.mark('step')
    t.face(1,-28,.96);t.pause(.35);t.mark('along')
    t.face(-90,-9);t.pause(.42);t.mark('return')
    t.walk(1,0)
    t.face(-18,-7);t.pause(.38);t.mark('way-in')
    t.walk(566,-54)
    t.sit()
    final=t.mark('helm')
    assert final['sit'] and final['dock']=='haven' and final['stage']=='available'
if __name__=='__main__':
    tag,run=sys.argv[1:3]
    with Cockpit(tag,run,run,1080,30) as c:out(Pilot(c))
