"""Two editions, same new K01 entry. Synthetic input inside the offscreen client.
No OS input, clipboard, shell, upload, profile reuse or stand-in report writer.
"""
from look_trial import Test,Cockpit,OUT,digest,load,store
from contextlib import closing
from pathlib import Path
from PIL import Image
import json,re,sqlite3,sys,time,uuid

def gate(ticket):
    if not __debug__:raise RuntimeError("Assertions required")
    with closing(sqlite3.connect((OUT.parents[1]/'HarborDesk/desk.sqlite3').as_uri()+'?mode=ro',uri=True,timeout=2)) as db:
        assert db.execute("SELECT 1 FROM dispatch WHERE active=1 AND phase='running' AND id=?",(ticket,)).fetchone()
        assert db.execute("SELECT id FROM tasks WHERE state='W'").fetchall()==[('T0083',)]
    assert not (OUT.parents[1]/'stop-shipping-acceptance').exists()


class FieldClient(Cockpit):
    def launch(self):
        if not self.synthetic:return super().launch()
        # Launcher convention only, in this test's short-lived private tree.
        # The real executable, files, reports, and checks remain unchanged.
        import rig
        from contextlib import contextmanager
        from unittest.mock import patch
        real_instance=rig.instance
        @contextmanager
        def labelled(*args,**kwargs):
            with real_instance(*args,**kwargs)as (root,listing):
                assert root.parent.resolve()==OUT.resolve() and root.name.startswith('run-') and root.resolve()==root
                f=root/'Zhuguang.version'
                expected=(self.synthetic+'\r\n').encode('ascii')
                gate(self.batch)
                with f.open('xb')as handle:handle.write(expected)
                try:
                    self.sidecar=digest(f)
                    yield root,listing
                finally:
                    assert f.resolve()==f and f.stat().st_nlink==1 and f.read_bytes()==expected
                    f.unlink()
        with patch.object(rig,'instance',labelled):return super().launch()
    def check(self):
        if time.monotonic()>getattr(self,"next_gate",0):
            try:gate(self.batch)
            except BaseException:
                if self.p is not None and self.p.poll() is None:self.owned.stop()
                raise
            self.next_gate=time.monotonic()+.5
        return super().check()


NOTE='左侧货箱边缘闪烁'
def readback(path,tag,synthetic,final=False):
    assert path.resolve()==path and path.stat().st_nlink==1
    raw=path.read_text('utf-8-sig')
    info=json.loads(raw)
    assert set(info)=={'schema','engine','engineVersion','gameVersion','releaseVersion','channel','mode',
        'recentActions','reportId','createdLocal','description','location','playerFeetUnityMetres','camera',
        'marker','candidates','candidateNotice','runtime','containsSaveOrAccount','uploaded','screenshotAvailable',
        'headless'}|({'cropPx'}if 'cropPx'in info else set())
    assert info['engine']=='unreal' and info['schema']==2 and info['engineVersion'].startswith('5.9.')
    assert info['gameVersion']==tag and info['channel']==('playtest' if synthetic else 'local') and info['releaseVersion']==synthetic
    assert info['mode']=='solo' and info['location']=='启明港' and info['runtime']['dock']=='haven'
    assert not(info['containsSaveOrAccount'] or info['uploaded'] or info['headless'])
    assert info['description']==(NOTE if final else '')
    assert 0<len(info['recentActions'])<=6 and set(info['recentActions'])<=set(
        'pause resume external stop close flashlight travel interact workbench'.split())
    assert re.fullmatch(r'BUG-\d{8}-\d{6}-[a-f0-9]{8}',info['reportId'])
    assert info['reportId']==path.parent.name
    assert all(set(c)=={'meshKey','boundsMinCm','boundsMaxCm'} and re.fullmatch('[0-9A-F]{8}',c['meshKey'])
               for c in info['candidates'])
    assert set(info['runtime'])==set('dock destination speed cruise cargoBusy external seated panelOpen title paused shipMetres'.split())
    assert set(info['camera'])=={'positionCm','rotationDegrees','fov'} and len(info['camera']['positionCm'])==3
    assert not any(s in raw.casefold() for s in ['\\','/','profile','username','credential','token','privatekey',
        'password','accountid','savegame','campaign','journal','balance','credits','127.0.0','@','api_key'])
    return info

def visible(c):
    return [b['text'] for b in c.latest.get('menu',[]) if b['on']]

def run(n,batch,mode):
    assert re.fullmatch('[0-9]{3,4}',n) and mode in ('local','tight')
    gate(batch)
    tag='crossing'+n
    a,b=[load(OUT/(tag+f'-{k}')/'inputs.json') for k in ('play','fixture')]
    assert len(a['inputs'])==488 and a['inputs']==b['playerInputs']
    assert a['gameSourceHash']==b['gameSourceHash']==load(OUT/'ue59'/(tag+'-staged.json'))['source']
    rid='field'+n+'-'+uuid.uuid4().hex[:6]
    print(rid,a['gameSourceHash'],flush=True)
    assert not (OUT/'profiles'/rid).exists()
    fresh=FieldClient(tag,rid,rid,720 if mode=='tight' else 1080,6,timeout=180)
    fresh.batch=batch
    fresh.synthetic='0.0.'+n if mode=='tight' else ''
    proof=dict(tag=tag,source=a['gameSourceHash'],exe=a['exe'],run=rid)
    with fresh as c:
        try:
            assert not c.settings['osInput'] and not c.settings['screenCaptured']
            if fresh.synthetic:proof.update(testOnlyVersion=fresh.synthetic,sidecar=fresh.sidecar)
            f=Test(c)
            f.fresh()
            c.key('V');f.pause(.5);c.key('V');f.pause(.72)
            pos=f.state()
            assert not pos['sit'] and pos['dock']=='haven'
            home=c.user/'Saved'/'BugReports'
            def books():
                return set(home.glob('BUG-*')) if home.is_dir() else set()
            def shot(label):
                now=f.state()['time'];c.image(label,now+.22)
            def press(label):
                f.press(label,.28)
            def open_form():
                old=books()
                c.key('F8')
                f.pause(.66)
                f.wait(lambda s:any(b['on'] and b['text'].startswith('保存到本机') for b in s['menu']),'preview',9)
                folder,=books()-old
                assert folder.resolve()==folder and folder.parent==home
                info=readback(folder/'report.json',tag,fresh.synthetic)
                assert info['screenshotAvailable'] and (folder/'screenshot.png').is_file()
                assert '无图' in visible(c)
                print('report',info['gameVersion'],info['mode'],info['recentActions'],info['location'],flush=True)
                return folder
            def type_note():
                c.action('state','note413')
                f.pause(.25)
            def save(folder):
                press('保存到本机')
                assert any('复制定位' in t for t in visible(c)),visible(c)
                return readback(folder/'report.json',tag,fresh.synthetic,True)
            assert not books()
            folder=open_form();shot('preview')
            press('保存到本机')
            assert '保存到本机' in visible(c)
            c.key('Escape');f.pause(.45)
            assert not books() and '保存到本机' not in visible(c)
            proof.update(cancel=True,emptyRejected=True)
            if int(n)>=415:
                draft=open_form()
                fp=digest(draft/'report.json')
                for label in ('fieldMail415','fieldPath415','fieldAuth415'):
                    c.action('state',label);f.pause(.2)
                    press('保存到本机')
                    assert '保存到本机' in visible(c) and digest(draft/'report.json')==fp
                    assert c.action('state','reject415')['privacy415'] is True,label
                press('取消')
                assert not books()
                proof.update(privacyRejects=3)
            folder=open_form()
            raw=folder/'screenshot.png'
            h=digest(raw)
            with Image.open(raw) as im:
                im.load();w,t=im.size
                assert im.mode in ('RGB','RGBA') and w==c.width and t==c.height
                assert any(hi-lo>80 for lo,hi in im.getextrema()[:3])
                original={(i,j):im.getpixel((i,j))[:3] for i in range(w//4,w-w//4,23)
                            for j in range(t//4,t-t//4,13)}
            type_note()
            press('中央');shot('crop')
            d=save(folder)
            assert d['cropPx']==[w//4,t//4,w-2*(w//4),t-2*(t//4)] and d['screenshotAvailable']
            assert {p.name for p in folder.iterdir()}=={'report.json','screenshot.png'}
            assert digest(raw)!=h
            with Image.open(raw)as im:
                im.load()
                assert im.size==tuple(d['cropPx'][2:])
                assert all(im.getpixel((x-w//4,y-t//4))[:3]==color for (x,y),color in original.items())
            shot('stored')
            proof.update(full=[w,t],pixelSamples=len(original),crop=d['cropPx'],changed=True,
                         location=d['location'],view=d['camera'],steps=d['recentActions'],
                         image=digest(raw),metadata=digest(folder/'report.json'),report=d)
            press('关闭')
            only=open_form();type_note();press('无图');brief=save(only)
            assert not brief['screenshotAvailable'] and set(p.name for p in only.iterdir())=={'report.json'}
            proof.update(omitted=True,textHash=digest(only/'report.json'))
            press('关闭')
            # The same offscreen widget handles the physical player and the
            # test user's pointer. Verify capture, cancel, and source pixels.
            def point(kind,x,y):
                state=c.action('state','cut414',gesture=kind,sx=x,sy=y)
                event=state.get('cut414',{})
                assert event.get('shown') and event.get('hit') and event.get('handled'),(kind,event)
                assert event['user']==event['eventUser']
                assert event['before']==(kind!='down') and event['held']==(kind in ('down','move')),event
                proof.setdefault('gesture',[]).append(dict(op=kind,**event))
                return [event[k] for k in ('x','y','width','height')]

            def drag():
                point('down',.875,.75)
                point('move',.125,.25)
                return point('up',.125,.25)
            custom=open_form()
            cframe=custom/'screenshot.png'
            with Image.open(cframe) as im:
                assert im.size==(w,t)
                pixels={(i,j):im.getpixel((i,j))[:3] for i in range(w//8,7*w//8,19)
                        for j in range(t//4,3*t//4,11)}
            type_note()
            point('down',.07,.11);point('move',.8,.71)
            assert point('lost',.4,.4)==[0,0,0,0]
            point('down',.4,.4)
            assert point('up',.41,.41)==[0,0,0,0]
            press('中央')
            assert drag()==[5*w//16,3*t//8,3*w//8,t//4]
            f.pause(.25);press('全图')
            expected=[w//8,t//4,3*w//4,t//2]
            assert drag()==expected
            f.pause(.32);shot('dragged')
            d2=save(custom)
            assert d2['cropPx']==expected and d2['screenshotAvailable']
            assert {p.name for p in custom.iterdir()}=={'report.json','screenshot.png'}
            with Image.open(cframe) as im:
                assert im.size==tuple(expected[2:])
                assert all(im.getpixel((x-w//8,y-t//4))[:3]==color for (x,y),color in pixels.items())
            proof.update(dragged=d2['cropPx'],dragSamples=len(pixels),dragImage=digest(cframe),dragReport=digest(custom/'report.json'))
            press('关闭')
            folder3=open_form();press('取消')
            assert not folder3.exists() and books()=={folder,only,custom}
            assert all('上传' not in p['value'] for p in c.timeline if 'op'in p)
            proof['cancelButton']=True
            # Prevent exactly one JSON write inside this fresh synthetic
            # report. The image will have changed while the metadata has not.
            retry=open_form()
            type_note()
            source=retry/'screenshot.png'
            with Image.open(source) as im:
                right={(i,j):im.getpixel((i,j))[:3] for i in range(w//2,w,23) for j in range(0,t,17)}
            press('中央')
            barrier=retry/'report.json.pending'
            gate(batch)
            assert not barrier.exists() and barrier.parent.resolve()==retry
            originalHash=digest(retry/'report.json')
            barrier.mkdir()
            try:
                press('保存到本机')
                assert '保存到本机' in visible(c),visible(c)
                assert digest(retry/'report.json')==originalHash
                with Image.open(source)as im:assert im.size==(w//2,t//2)
            finally:
                barrier.rmdir()
            press('右侧')
            retryResult=save(retry)
            with Image.open(source)as im:
                same=(im.size==(w-w//2,t) and all(
                    im.getpixel((i-w//2,j))[:3]==v for (i,j),v in right.items()))
            assert {q.name for q in retry.iterdir()}=={'report.json','screenshot.png'}
            outcome=dict(request=[w//2,0,w-w//2,t],saved=retryResult.get('cropPx'),matched=same,
                samples=len(right),image=digest(source),metadata=digest(retry/'report.json'))
            proof['retry']=outcome
            print('retry',outcome,flush=True)
            press('关闭')
            print('saved',d['cropPx'],len(original),'cancelled, text only',flush=True)
        except BaseException:
            print('last',visible(c)[:18],flush=True)
            if c.lastFrame[1]:c.save_frame('failure',c.lastFrame)
            raise
        finally:c.deferred.clear()
    gate(batch)
    end=load(c.target/'end.json')
    assert end['normalWindowChecks']>0 and not end['exception']and end['exit']==0 and end['requested']==end['ack'] and not end['closeTimeout']
    assert digest(folder/'report.json')==proof['metadata'] and digest(only/'report.json')==proof['textHash']
    assert digest(custom/'report.json')==proof['dragReport'] and digest(cframe)==proof['dragImage']
    store(c.target/'result.json',proof)
    assert same and outcome['saved']==outcome['request'],outcome
    print(rid,end['ack'],proof['steps'],flush=True)

if __name__=='__main__':run(*sys.argv[1:])
