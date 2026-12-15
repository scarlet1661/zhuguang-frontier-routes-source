"""Exercise the cooperative on one ordinary campaign; no destination, cargo or time mutation."""
from journey import *
def open_save(t):
    c=t.c
    assert c.settings["existing"]
    t.wait(lambda s:not s['cover'] and s['title'],'continue',65)
    t.pause(.68)
    t.press('继续游戏')
    t.wait(lambda s:s['started'] and not s['title'],'resume',12)
    t.pause(1.2)
    return t.mark('reloaded')
def cycle(s,number,port,food):
    e=s['data']['economy']
    assert e['market']['last_port']==port and e['market']['cycle']==number
    p=e['frontier']
    assert p['player_units']==p['delivered']==8 and p['repair_cycle']==1 and p['opened']==0
    assert p['phase']==('restoring' if number==1 else 'recovered')
    assert e['stocks']['meadow']['food']==food
    assert s['credits']==1030 and number<6
    assert [x['order'] for x in e['ledger'] if x['kind']=='contract']==['greenhouse']
    assert [x['cycle'] for x in e['ledger'] if x['kind']=='market_tick']==list(range(1,number+1))
def enabled(s,tag):
    return any(w['on'] and w['text'].startswith(tag) for w in s['menu'])
def harvest(c,fresh=False,observer=None):
    from room_check import Room
    t=(observer or (Room if fresh else Trip))(c,'greenhouse')
    if fresh:
        t.first(True)
        s=c.action("state")
    else:
        s=open_save(t)
        if s['stage']=='settled':
            # Continue a real signed bill. Never sign again on resume.
            cycle(s,1,'meadow',2)
            assert s['sit'] and not s['busy'] and not sum(s['slot']) and not s['pending']
            assert s['stock']==t.volume and s['credits']==t.fee
            t.bill(s)
            t.press('作业')
            t.mark('restored-receipt')
            s=t.refresh()
        else:
            assert s['stage']=='available'
            t.press('本港委托')
    cycle(s,1,'meadow',2)
    controls=c.action('state','market')['fixedMarket']
    assert not controls['sameDock'] and controls['afterSame']['phase']=='restoring' and controls['afterSame']['cycle']==1
    assert controls['afterSame']['playerUnits']==8 and not controls['afterSame']['externalUnits'] and controls['afterSame']['foodStock']==2
    assert controls['1']['phase']=='recovered' and controls['missing']['foodStock']==7 and '库存不足' in controls['oneShort']
    store(c.target/'market-controls.json',controls)
    cycle(c.action('state'),1,'meadow',2)
    t.press("合作社收成回运")
    locked=t.mark('installing')
    assert not enabled(locked,'接取委托')
    t.press('航行')
    stop=t.mark('bound-for-home')
    assert stop['to']=='haven' and stop['dock']=='meadow'
    c.key('C')
    t.wait(lambda x:x['move'],'depart empty',8)
    t.pause(.38);c.key('X')
    t.wait(lambda x:not x['move'] and not x['dock'],'manual control',6)
    t.pause(.64);t.mark('manual')
    t.pause(1.92)    # allow the boarding ramp to stow before the first manual thrust
    t.go('W',1.12);t.pause(.24)
    manual=t.mark('manual-advance')
    assert manual['speed']>2. and not manual['move']
    c.key('C')
    t.wait(lambda x:x['move'],'auto again')
    t.wait(lambda x:x['dock']=='haven' and not x['docking'],'other dock',155)
    t.pause(1.84)
    cycle(t.mark('other-port'),2,'haven',10)
    t.press('本港委托')
    t.press('异地机会')
    from crossing import iteration
    current=iteration(c.version)>=170
    # The condensed list now has one shared route action. Pick the card
    # explicitly and verify both the pending target and the committed route.
    if current:t.press('合作社收成回运')
    remote=t.mark('recovered-remote')
    label='查看航线' if current else '查看航线 · 麦穗站'
    assert enabled(remote,label) and not enabled(remote,"接取委托")
    if current:assert remote['dock']=='haven' and not sum(remote['slot']) and remote['stage']=='available'
    t.press(label)
    st=t.mark('preview')
    assert st['to']=='relay' and st['stage']=='available'
    t.press('设为目的地',.82)
    dest=t.mark("selected")
    assert dest["to"]=="meadow" and dest["dock"]=="haven"
    if current:assert dest['stage']=='available' and not sum(dest['slot']) and dest['credits']==1030
    t.press('空船启航' if current else '启航 · C')
    t.wait(lambda a:a["move"],"returning")
    t.pause(2.52)
    c.key('V');t.pause(1.2)
    t.mark('hull-away')
    t.wait(lambda a:a["qPhase"]=="cruise","quantum",22)
    t.pause(1.5);t.mark('cruise-hull')
    c.key("V");t.pause(1.)
    t.mark("cruise")
    c.key('Escape');t.pause(.72)
    freeze=t.mark('paused')
    assert freeze['paused']
    t.pause(1.5)
    held=t.mark('paused-check',False)
    assert held['qEdge']==freeze['qEdge'] and held['xyz']==freeze['xyz']
    c.key('Escape');t.pause(1.25)
    continued=t.mark('resume-cruise')
    assert continued['qEdge']==freeze['qEdge'] and not continued['paused']
    take_back(t,c)
def take_back(t,c):
    t.wait(lambda a:a.get("qPhase")=="orbital_arrive","return approach",80)
    for seconds in (11.,14.,15.,16.,17.,18.,19.25):
        t.wait(lambda a:a.get("qClock",0.)>=seconds and a.get("qPhase")=="orbital_arrive","second approach",24)
        t.photo("back-%04d"%round(seconds*100))
    t.terminal_view('after-works')
    t.station_match('after-works')
    t.wait(lambda a:a["docking"],"turning in",36)
    t.photo("return-entry")
    t.wait(lambda a:a['dock']=="meadow" and not a['docking'],"return visit",127)
    t.pause(2.1)
    cycle(t.mark('revisit'),3,'meadow',18)
    t.press('本港委托')
    t.press("合作社收成回运")
    offer=t.mark("harvest-offer")
    assert enabled(offer,'接取委托')
    t.press('接取委托')
    start=t.mark("harvest-reserved")
    cycle(start,3,"meadow",10)
    assert start["stage"]=="loading" and start["data"]["order_key"]=="meadow_return"
    t.record={'first-'+k:v for k,v in t.record.items()}
    t.opening=1030;t.route='meadow_return';t.fee=910
    t.transfer(False)
    t.fly('haven','crop-')
    t.transfer(True)
    end=c.action('state')
    e=end['data']['economy']
    assert e['frontier']['player_units']==e['frontier']['delivered']==8
    assert e['market']['cycle']==4
    if getattr(t,'serviced_filters',False):
        assert e['stocks']['meadow']['food']==8
        assert e['dispatch']['nursery']['sparesUsed']==2 and e['dispatch']['nursery']['harvest']==20
    else:
        assert e['stocks']['meadow']['food']==18
    assert [x['delta'] for x in e['ledger'] if x['kind']=='contract']==[1030,910]
    assert end['credits']==1940
    t.refresh('crop-')
    t.press('异地机会')
    if enabled(c.action("state"),"合作社收成回运"):
        t.press("合作社收成回运")
        assert not enabled(t.mark("after-crop"),'接取委托')
    else:
        assert not any(w['on'] and '合作社收成回运' in w['text'] for w in t.mark("after-crop")['menu'])
        assert c.action("state","market")["fixedMarket"]["afterSame"]["chain"]=="completed"
    t.pause(1.6)
if __name__=='__main__':
    v,n,p=sys.argv[1:4]
    with Cockpit(v,n,p,int(sys.argv[4]) if len(sys.argv)>4 else 720,6) as c:
        if '--revisit' in sys.argv:
            t=Trip(c,'greenhouse')
            s=open_save(t)
            if not s['move']: c.key("C")
            take_back(t,c)
        else:
            harvest(c,'--fresh' in sys.argv)
