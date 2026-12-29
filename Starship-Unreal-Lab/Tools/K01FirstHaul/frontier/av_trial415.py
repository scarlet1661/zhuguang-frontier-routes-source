"""T0084. One dock, three real cargo transfers. No commands sent to the desktop."""
import json,re,sqlite3,sys,time,uuid
from contextlib import closing
from slot_trial333 import WATER, Dealer, board, SLOT, version, OUT, enabled
from flight_marker import digest, store
from rig import Cockpit, put, now
from native_movie import NativeMovie

def authorized(ticket):
    if not __debug__:raise RuntimeError('Verification requires assertions')
    with closing(sqlite3.connect((OUT.parents[1]/'HarborDesk/desk.sqlite3').as_uri()+'?mode=ro',uri=True,timeout=2)) as db:
        assert db.execute("select 1 from dispatch where id=? and active=1 and phase='running'",(ticket,)).fetchone()
        assert db.execute("select id from tasks where state='W'").fetchall()==[('T0084',)]
    assert not (OUT.parents[1]/'stop-shipping-acceptance').exists()

class Run(Cockpit):
    def check(self):
        if now()>=getattr(self,'gate_at',0):
            try:authorized(self.ticket)
            except BaseException:
                if self.p is not None and self.p.poll() is None:self.owned.stop()
                raise
            self.gate_at=now()+.6
        super().check()

def trial(n,ticket,mode):
    authorized(ticket)
    mode,_,seed=mode.partition(':')
    assert mode in ('bare','live','startup')
    if mode=='startup':assert re.fullmatch('sync'+n+'-bare-[0-9a-f]{6}',seed)
    v,h=version(n)
    run='sync'+n+'-'+mode+'-'+uuid.uuid4().hex[:6]
    print(run,h,flush=True)
    raw,mark,money=WATER
    assert digest(raw)==mark and raw.resolve()==raw
    live=mode=='live'
    c=Run(v,run,run,720,1 if live else 0,timeout=230)
    c.ticket=ticket
    assert c.user.parent==OUT/'profiles' and not any(c.user.iterdir())
    slot=c.user/SLOT
    assert slot.resolve()==slot
    slot.parent.mkdir(parents=True)
    with slot.open('xb') as f:f.write(raw.read_bytes())
    assert digest(slot)==mark and slot.stat().st_nlink==1
    log=dict(seed=mark,programme=h,mode=mode,run=run,realPlayers=0,grade='offscreen')
    if mode=='startup':
        # Warm only the isolated profile pipeline cache, never import config or a played save.
        old=load_end(OUT/'tests'/seed)
        meta=json.loads((OUT/'tests'/seed/'sync-load.json').read_bytes())
        assert old['exit']==0 and meta['programme']==h and meta['seed']==mark and meta['mode']=='bare'
        name='Saved/WayfarerCandidate_PCD3D_SM6.upipelinecache'
        source=OUT/'profiles'/seed/name
        assert source.resolve()==source and 0<source.stat().st_size<32*1024**2
        with (c.user/name).open('xb') as f:f.write(source.read_bytes())
        assert digest(source)==digest(c.user/name)
        log.update(cache=digest(source),prior=seed,cacheBytes=source.stat().st_size)
    c.deferred['sync-load.json']=log
    def state():
        a=c.action('state')
        c.deferred.pop('state-%03d.json'%c.ask,None)
        return a
    def turn(a):
        return [a['time'],a['frame'],a['pending'],sum(a['slot']),a['busy'],a['carrying'],a['sound'][3],a['sound'][4]]
    authorized(ticket)
    with c:
        if live:put(c.vm,36,0)
        try:
            assert not c.settings['osInput'] and not c.settings['screenCaptured'] and h==c.settings['programme']
            d=Dealer(c);board(c,d)
            first=state()
            assert first['dock']=='haven' and first['sit'] and not first['busy']
            assert first['credits']==money and sum(first['slot'])==0
            log.update(spawn=c.start,board=now()-c.start,seen=first['time'],firstHUD=c.stamps[0][0])
            print('board',round(log['board'],2),first['credits'],flush=True)
            if mode=='startup':return
            d.press('工程配件')
            c.key('Down');d.pause(.4)
            assert '净水' in state()['words']
            d.press('最多');d.press('买入')
            quote=state()
            assert '确认买入' in enabled(quote) and not quote['busy'] and '1,031' in quote['words']
            if live:put(c.vm,36,48)
            d.pause(.75)
            if live:
                c.encoder=NativeMovie(c.target,30,labels=c.liveLabel)
                c.live=True
            d.pause(1.5)
            log['quote']=state()['time']
            d.press('确认买入',.21)
            b=state()
            print('assign',turn(b),flush=True)
            assert b['busy'] and b['pending']==24 and b['credits']==money-1031
            log['ordered']=turn(b)
            changes=[]
            deadline=now()+140
            while True:
                c.check()
                a=c.latest
                p=turn(a)
                assert p[2]+p[3]==24 and a['credits']==money-1031,p
                if not changes or p[2:]!=changes[-1][2:]:
                    changes.append(p)
                    if len(changes)>1 and p[2]!=changes[-2][2]:print('transfer',p,flush=True)
                if not a['busy']:break
                if now()>deadline:raise TimeoutError('cart')
                time.sleep(.02)
            d.pause(1.7)
            final=state()
            assert [q[3]for i,q in enumerate(changes) if i==0 or q[3]!=changes[i-1][3]]==[0,8,16,24]
            assert not final['busy'] and not final['pending'] and sum(final['slot'])==24 and final['credits']==money-1031
            assert final['sound'][3:5]==[3,1],final['sound']
            log.update(changes=changes,parked=turn(final),totalSlot=final['slot'])
            print('park',turn(final),flush=True)
        finally:
            c.live=False
            put(c.vm,36,0)
            for key in list(c.deferred):
                if key.startswith('state-'):del c.deferred[key]
    authorized(ticket)
    end=load_end(c.target)
    assert end['requested']==end['ack'] and not end['skipped'] and not end['closeTimeout']
    if not live:assert end['videoFrames']==0
    assert digest(raw)==mark
    print('tested',run,end['ack'],flush=True)

def load_end(path):return json.loads((path/'end.json').read_bytes())
if __name__=='__main__':trial(*sys.argv[1:])
