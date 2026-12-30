"""One seated observer, second captain via existing loopback district gateways.
No manual market credits. The source trader buys and sells through the real queue.
"""
from contextlib import ExitStack
from pathlib import Path
from tempfile import TemporaryDirectory
import sys
import uuid
sys.path.insert(0,str(Path(__file__).resolve().parents[3]/"Server"))
from district_host import DistrictLane
from district_trial import pilots, H, store, SLOT
from arrivals_trial434 import Run, authorized, version, OUT
from commons_trial import seat, initial_renderer, Desk
from origin_play350 import checkend


def run(n,ticket,mode):
    authorized(ticket)
    assert n=="434" and mode=="receipt"
    tag,h=version(n)
    name="wharf"+n+"-"+uuid.uuid4().hex[:6]
    print(name,h,flush=True)
    Run.ticket=ticket
    with TemporaryDirectory(dir=OUT,prefix='intake434-')as directory, ExitStack()as stack:
        port,key,crew,advance,join,pulse,*_=pilots(stack,Path(directory).resolve(),'test-'+tag)
        join(2)
        peer,k,_=crew[2]
        # Make four real purchases and four sales; each movement completes
        # through the same market clock. One page must roll over.
        for i in range(4):
            for action in ('buy','sell'):
                authorized(ticket)
                pulse()
                stock=peer.board(k)['parts']
                peer.deal(k,action+'-desk-'+str(i),action,1,stock['revision'])
                advance(3)
        pulse()
        rows=peer.send(k,'quay/board',port=H,arrivals=dict(before=0,mine=True))['arrivals']
        assert len(rows['entries'])==3 and rows['earlier'] and all(x['mine']for x in rows['entries'])
        c=Run(tag,name,name,720,4,timeout=145,joint_port=port)
        assert c.user.resolve()==c.user and c.user.parent==OUT/'profiles' and not any(c.user.iterdir())
        assert initial_renderer(c.user)
        p=c.user/SLOT
        p.parent.mkdir(parents=True,exist_ok=True)
        assert p.resolve()==p and not p.exists()
        store(p,seat(None))
        f=c.user/'lane-pilot.key'
        with f.open('x',encoding='ascii') as fp:fp.write(key)
        stack.callback(f.unlink,missing_ok=True)
        info=dict(programme=h,tag=tag,profiles=2,human=0,peer=rows,seen={})
        authorized(ticket)
        with c:
            assert c.settings['programme']==h and not c.settings['screenCaptured'] and not c.settings['osInput']
            t=Desk(c)
            c.deferred['arrival.json']=info
            def read(label,check):
                def present(s):
                    return check((s.get('quay')or{}).get("arrivals",{}))
                import time
                end=time.monotonic()+12
                while True:
                    s=c.action('state','quay')
                    r=(s.get('quay')or{}).get('arrivals',{})
                    if present(s):
                        words=s["words"]+[x['text']for x in s['menu']if x['on']]
                        info['seen'][label]=dict(rows=r,words=words)
                        return ''.join(''.join(words).split())
                    if time.monotonic()>end:raise AssertionError((label,r.get('before'),s['words'][-9:]))
                    t.pause(.18)
            try:
                t.wait(lambda s:s['title'] and not s['cover'],'entry',60)
                t.pause(.9);t.press('继续游戏')
                t.wait(lambda s:s['started'] and not s['cover'] and s['sit'],'resume',38)
                t.pause(1.7)
                t.press("靠港")
                t.press("联营货栈")
                t.press("港口现货")
                t.press("入库回单")
                text=read("all",lambda r:not r.get("mine") and len(r.get("entries",[]))==3)
                assert "同行" in text and "更早" in text and "R4" in text,text[-210:]
                t.photo('local')
                t.press('更早')
                assert "R1" in read("old",lambda r:r.get("before")==rows['earlier'] and len(r.get("entries",[]))==1)
                t.press('我交给本港的货')
                assert '暂无入库回单' in read("empty",lambda r:r.get('mine') and r.get('entries')==[])
                t.press('返回货栈')
                assert any(b["text"].startswith("港口现货") for b in t.buttons())
                c.drain()
            except Exception:
                authorized(ticket)
                t.photo('failure')
                raise
            finally:
                for name434 in list(c.deferred):
                    if name434.startswith("state-"):del c.deferred[name434]
        authorized(ticket)
        checkend(c)
        print("OK",name,flush=True)


if __name__=="__main__":run(*sys.argv[1:])
