"""Focused screen proof. Drive rendered buttons only, in a private throwaway new file.
The wide proof stops after the return to standby, far short of a cargo run.
"""
import sys
from pilot import Pilot,Cockpit
from haven_pass import Visitor, APRON, RETURN
def proof(v,n,pixels,diagnostic=False):
    with Cockpit(v,n,n,pixels,4,timeout=211) as c:
        gangway=n.startswith(('steps','folio'))
        t=Visitor(c) if gangway else Pilot(c)
        assert not c.settings['existing']
        if c.latest.get('cover') and c.lastFrame[0]>0.:c.save_frame('opening',c.lastFrame)
        t.wait(lambda s:s['title'] and not s['cover'],'first leaf',77)
        t.pause(.54)
        t.mark('title')
        edition=n.startswith('folio')
        if not gangway or edition:
            t.press('设置')
            t.photo('settings')
            t.press('返回')
        t.press('开始游戏')
        t.wait(lambda s:s['started'] and not s['cover'] and not s['title'],'leave',23)
        t.pause(1.21)
        a=t.mark('start')
        assert a['stage']=='available' and a['dock']=='haven' and not a['sit'] and not a['credits']
        chart=int(v.removeprefix("crossing"))>=138 and gangway
        if chart:
            c.key('M');t.pause(.54)
            nav=t.mark('cabin')
            t.press('返回')
            assert t.c.action('state')['at']==nav['at']
            c.key('Escape');t.pause(.37)
            t.mark('pause')
            t.press('继续游戏')
        if gangway:
            t.walk(3,178)
            t.look('door',90,-17)
            t.local(APRON[:2]+[['down',0,-32]]+APRON[2:4]+[
                [208,965],['profile',-87,3]]+([['valance',-114,-12]] if edition or chart else []))
            if chart:
                c.key('M');t.pause(.5);t.mark('shore');t.press('返回')
            t.local([[550,880],[537,465],['foot',180,22],
                [531,430],[4,431,21],[3,120],['inside',-90,-10]])
            t.walk(137,3)
        t.walk(574,-54)
        t.sit()
        t.press('本港委托')
        t.mark('jobs')
        t.press('温室循环泵补给')
        t.mark('pumps')
        t.press('边境补给')
        t.press('F1航行')
        t.pause(.65)
        t.press('航线与船务')
        t.mark('chart')
        c.key('Escape')
        t.pause(.56)
        if edition:return
        if diagnostic:
            a=t.mark('ready')
            assert a['stage']=='available' and a['dock']=='haven' and not sum(a['slot']) and a['sit']
            c.key('C')
            t.wait(lambda s:s['move'] and not s['dock'],'undock',19)
            t.pause(4.44)
            t.photo('out')
            t.wait(lambda s:s['qPhase']=='orbital_arrive','port render profile',91)
            t.pause(2.92)
            a=t.mark('arrival')
            assert a['credits']==0 and a['qPhase']=='orbital_arrive'
        else:
            t.press('本港委托')
            t.press('接取委托')
            a=t.mark('accepted')
            assert a['stage']=='loading' and a['data']['order_key']=='relief'
            t.press('一键装货')
            t.wait(lambda s:s['busy'] and not s['sending'],'forks')
            t.pause(.76);c.key('C');t.pause(.45)
            a=t.mark('forks')
            assert a['pending']==12 and not sum(a['slot'])
            if gangway:
                t.wait(lambda s:s['pending']<12,'first drawn pallet',47)
                t.pause(.19)
                t.photo('hand')
                t.pause(.59)
                m=t.mark('secure')
                assert m['slot'][0]==8 and m['pending']==4 and m['busy']
                t.wait(lambda s:s['returning'] and s['pending']==0,'return to depot',45)
                c.key('C');t.pause(.56)
                a=t.mark('homeward')
                assert a['busy'] and a['dock'] and not a['move']
                t.wait(lambda s:not s['busy'],'cart home',24)
                t.pause(.39)
                a=t.mark('stowed')
                assert a['slot']==t.volume and a['pending']==0 and not a['credits']
                if int(v.removeprefix('crossing'))>=140:
                    t.press('航行',.41);c.key('E')
                    t.wait(lambda s:not s['sit'],'stand')
                    t.pause(.73);c.key('J');t.pause(.59)
                    log=t.mark('log-open')
                    assert any(x['text'].startswith('返回') for x in log['menu'] if x['on'])
                    t.press('返回')
                    again=t.c.action('state')
                    assert not again['sit'] and not again['busy'] and again['data']['journal']==log['data']['journal']
if __name__=='__main__':proof(*sys.argv[1:3],int(sys.argv[3]),'--cost' in sys.argv)
