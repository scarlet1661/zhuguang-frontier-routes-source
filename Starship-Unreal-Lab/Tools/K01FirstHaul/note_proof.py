"""Remote availability and captain's log at actual physical hand-off."""
import sys
from flight_marker import Pilot,Cockpit,open_save,OUT,ident,SLOT,digest
def check(version,name,load=''):
    box=Cockpit(version,ident(name),name,720,4,timeout=161)
    if load:
        source=OUT/'profiles'/ident(load)/SLOT
        target=box.user/SLOT
        assert source.resolve()==source and target.resolve().is_relative_to(OUT/'profiles'/name)
        sha=digest(source)
        target.parent.mkdir(exist_ok=True,parents=True)
        with target.open('xb')as f:f.write(source.read_bytes())
        assert digest(target)==sha
        box.deferred['restore.json']=dict(source=load,sha256=sha)
    with box as c:
        t=Pilot(c)
        refined=int(version.removeprefix('crossing'))>=142
        if not load:
            t.fresh()
            t.walk(574,-54)
            t.sit()
            t.press('航线与船务')
            initial=t.mark('chart')
            t.press('其他委托')
            choices=t.mark('others')
            assert any(b['text'].startswith('合作社收成回运') for b in t.buttons())
            if refined:
                menus=[b['text'] for b in t.buttons() if b['text'].startswith('合作社收成回运')]
                assert len(menus)==1 and '待送泵件' in menus[0]
                t.press('翻页')
                for j in (2,3):
                    page=t.mark('other-'+str(j))
                    assert any(x['text'].startswith('翻页   '+str(j)+' / 3') for x in t.buttons())
                    t.press('翻页')
            t.press('合作社收成回运')
            viewed=t.mark('preview')
            if refined:assert '合作社收成回运待送泵件' in [b['text'] for b in t.buttons()]
            assert viewed['data']['order_key']=='relief' and viewed['dock']=='haven' and not viewed['credits']
            t.press('返回')
            t.press('本港委托')
            t.press('异地机会')
            away=t.mark('away')
            if refined:assert '预计净收入' not in away['words'] and '910' not in away['words']
            t.press('本港委托')
            t.press('温室循环泵补给')
            t.press('接取委托')
            a=t.mark('selected')
            if refined:assert '待装货' not in a['words']
            assert a['data']['order_key']=='greenhouse' and a['stage']=='loading'
            t.press('一键装货')
            t.wait(lambda s:s['busy'] and s['pending']==8,'launch')
            t.press('航行')
        else:
            open_save(t)
            z=t.mark('readback')
            assert z['credits']==1130 and not z['busy']
            if z['sit'] and any(b['text'].startswith('F1航行') for b in t.buttons()):t.press('航行')
        if c.latest['sit']:
            c.key('E')
            t.wait(lambda s:not s['sit'],'exit')
            t.pause(.84)
        c.key('J');t.pause(.52)
        before=t.mark('log-pre')
        assert any(x['text'].startswith('返回') for x in before['menu'] if x['on'])
        if not load:
            assert '货物已固定' not in before['words'] and before['words'].count('开始装货')==1
            assert before['busy'] and not sum(before['slot']) and before['pending']==8
            t.wait(lambda s:not s['busy'],'commit',65)
            t.pause(.7)
            after=t.mark('log-end')
            assert after['pending']==0 and sum(after['slot'])==8 and after['data']['journal']==before['data']['journal']
            assert after['words'].count('货物已固定')==1 and after['words'].count('开始装货')==1
            if refined:
                assert after['words'].count('接取「温室循环泵补给」')==1
                assert not any(s.startswith('已选择') or '可一键装货' in s for s in after['words'])
        elif refined:
            rows=' '.join(before['words'])
            assert rows.count('1130')==rows.count('BR-001')==1
            assert '实收' in rows and '装载并' not in rows and '已载入存档' not in rows
        t.press('返回')
        again=c.action('state')
        assert not again['sit'] and again['data']['journal']==before['data']['journal']
    if load:assert digest(source)==sha
if __name__=='__main__':check(*sys.argv[1:])
