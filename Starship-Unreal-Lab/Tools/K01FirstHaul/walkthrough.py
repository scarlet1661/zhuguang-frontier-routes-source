"""Isolated player-entry surface review. All actions are real menu buttons
or game-local key events from the observer, without direct save/state edits."""
from pilot import Cockpit,Pilot
import sys

def audit(v,n):
    c=Cockpit(v,n,n,1080,18)
    with c:
        p=Pilot(c)
        def snap(t,delay=.51):
            p.pause(delay)
            a=p.mark(t)
            menu=[b['text'] for b in a['menu'] if b['on']]
            c.deferred.setdefault('choices.json',{})[t]=dict(menu=menu,
                words=a['words'],view=a['screen'],busy=a['busy'],dock=a['dock'])
            print(t, ','.join(x[:18] for x in menu[:10]),flush=True)
        def inspect(label,name):
            q=[b for b in p.buttons() if b['text'].startswith(label)]
            if len(q)==1:
                p.press(label,.31)
                snap(name)
                return True
            print('no unique button',label,len(q))
            return False
        p.fresh()
        p.seat()
        p.press('本港委托')
        snap('local')
        for label,pic in zip(('异地机会','交易 ','升级 ','船员 ','账本 ','补给 ','船坞 ','委托加工','委托 ','本港委托'),('away','market','upgrades','crew','books','stores','yard','making','missions','local-again')):
            inspect(label,pic)
        inspect('作业','operations')
        inspect('维修','repairs')
        inspect('航行','back')
        c.key('V')
        snap('whole-ship',1.36)
        c.key('V')
        p.pause(.73)
        c.key('M')
        snap('navigation',1.25)
        c.key('M')
        p.pause(.78)
        snap('nav-dismissed')
        if any(b["text"].startswith("航线与船务") for b in p.buttons()):
            inspect('航线与船务','more')
        return 0
if __name__=='__main__':
    audit(*sys.argv[1:3])
