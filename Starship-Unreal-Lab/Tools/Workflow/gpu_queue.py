"""Durable GPU work. One worker; renderers keep their full preflight and in-flight guards."""
import argparse, contextlib, hashlib, json, msvcrt, sqlite3, sys, tempfile, time
from pathlib import Path
from builds import EV, LAB, OUT, digest, load, write
from resource_budget import acceptance_session
DB=LAB/'Automation/workflow-gpu.sqlite'
# Each workbench lane is bound to one reviewed runner and its expected client phases.
CLIENT_LANES={
    'detail513':(513,EV/'Detail513/normal-concurrent','../Detail513/capture_concurrent.py','client',[108]),
    'interstellar492':(492,EV/'Interstellar492/normal','../Interstellar492/capture.py','journey',[125,126,127]),
    'variants396':(396,EV/'Review396/normal','../Review396/capture.py','terminal',[115]),
    'input393':(393,EV/'Review393/normal','../Review393/publish.py','terminal',[114,112]),
    'flight393':(393,EV/'Review393/normal','../Review393/publish.py','flight',[28,29]),
    'freight393':(393,EV/'Review393/normal','../Review393/publish.py','flow',[0,1,2,3]),
    'input390':(390,EV/'Review390/normal','../Review390/publish.py','terminal',[114,112]),
    'flight390':(390,EV/'Review390/normal','../Review390/publish.py','flight',[28,29]),
    'freight390':(390,EV/'Review390/normal','../Review390/publish.py','flow',[0,1,2,3]),
    'focus389':(389,EV/'Review389/normal','../Review389/publish.py','terminal',[113,112]),
    'flight389':(389,EV/'Review389/normal','../Review389/publish.py','flight',[28,29]),
    'freight389':(389,EV/'Review389/normal','../Review389/publish.py','flow',[0,1,2,3]),
    'motion388':(388,EV/'Review388/normal','../Review388/publish.py','terminal',[113,112]),
    'flight388':(388,EV/'Review388/normal','../Review388/publish.py','flight',[28,29]),
    'freight388':(388,EV/'Review388/normal','../Review388/publish.py','flow',[0,1,2,3]),
    'hud387':(387,EV/'Review387/normal','../Review387/publish.py','terminal',[112]),
    'flight387':(387,EV/'Review387/normal','../Review387/publish.py','flight',[28,29]),
    'freight387':(387,EV/'Review387/normal','../Review387/publish.py','flow',[0,1,2,3]),
    'patrol386':(386,EV/'Review386/normal','../Review386/publish.py','terminal',[111]),
    'flight386':(386,EV/'Review386/normal','../Review386/publish.py','flight',[28,29]),
    'freight386':(386,EV/'Review386/normal','../Review386/publish.py','flow',[0,1,2,3]),
    'practice385':(385,EV/'Review385/normal','../Review385/publish.py','terminal',[111]),
    'flight385':(385,EV/'Review385/normal','../Review385/publish.py','flight',[28,29]),
    'freight385':(385,EV/'Review385/normal','../Review385/publish.py','flow',[0,1,2,3]),
    'straps384':(384,EV/'Review384/normal','../Review384/publish.py','terminal',[110]),
    'flight384':(384,EV/'Review384/normal','../Review384/publish.py','flight',[28,29]),
    'freight384':(384,EV/'Review384/normal','../Review384/publish.py','flow',[0,1,2,3]),
    'delivery360':(360,EV/'Delivery360/normal','delivery360.py','delivery',[102,100,101]),
    'relay-ledger357':(357,EV/'Orders357/normal-r7','orders357.py','relayledger',[93]),
    'meadow-ledger357':(357,EV/'Orders357/normal-r7','orders357.py','meadowledger',[94,95]),
    'relay-ledger':(354,EV/'Ledger354/normal','ledger354.py','relayledger',[93]),
    'meadow-ledger':(354,EV/'Ledger354/normal','ledger354.py','meadowledger',[94,95]),
    'partial-sale':(350,EV/'Partial350/normal','partial350.py','partial',[91,92]),
    'factory-parts':(349,EV/'Parts349/normal',('ledger346.py','--parts'),'parts',[89,90]),
    'yard-preview':(341,EV/'Yard341/normal-r2','yard341.py','yard',[80]),
    'medical-keep':(315,EV/'Medical315-release-r2/normal','medical315.py','keep',[66,67]),
    'medical-thermal':(315,EV/'Medical315-release-r2/normal','medical315.py','thermal',[66,67]),
    'medical-reliable':(315,EV/'Medical315-release-r2/normal','medical315.py','reliable',[66,67]),
    'business':(314,EV/'Flight314/normal','flight314.py','business',[64,65]),
    'quantum':(314,EV/'Flight314/normal','flight314.py','flight',[28,29]),
    'workbench':(300,EV/'Workbench300-release-r2/normal','release.py','workbench',[48,49]),
    'departure':(310,EV/'Departure310/final/normal','depart310.py','return',[61,62,63]),
}
def connect(path):
    c=sqlite3.connect(path,timeout=10,isolation_level=None);c.row_factory=sqlite3.Row
    c.execute('create table if not exists jobs (id integer primary key, lane text, version int, hash text, status text, note text, unique(lane,version,hash))')
    return c
def enqueue(c,lane,v,h):
    c.execute('begin immediate')
    try:
        same=c.execute('select id from jobs where lane=? and version=? and hash=?',(lane,v,h)).fetchone()
        if same: c.commit();return same[0]
        latest=c.execute("select max(version) from jobs where lane=?",(lane,)).fetchone()[0]
        stale=latest is not None and latest>v
        if not stale:c.execute("update jobs set status='superseded' where lane=? and version<=? and status='pending'",(lane,v))
        i=c.execute('insert into jobs(lane,version,hash,status) values(?,?,?,?)',(lane,v,h,'superseded' if stale else 'pending')).lastrowid
        c.commit();return i
    except BaseException:c.rollback();raise
@contextlib.contextmanager
def worker(path):
    with open(str(path)+'.worker','a+b') as f:
        f.seek(0,2)
        if not f.tell():f.write(b'1');f.flush()
        f.seek(0)
        try:msvcrt.locking(f.fileno(),msvcrt.LK_NBLCK,1)
        except OSError:yield False;return
        try:yield True
        finally:f.seek(0);msvcrt.locking(f.fileno(),msvcrt.LK_UNLCK,1)
def nextjob(c,allowed,dispatch,only_id=None):
    # Orphaned 'running' work needs explicit reconciliation, never automatic duplication.
    c.execute("update jobs set status='review',note='worker exited before receipt' where status='running'")
    c.execute('begin immediate')
    try:
        j=c.execute("select * from jobs where status='pending' and (? is null or id=?) order by id limit 1",(only_id,only_id)).fetchone()
        if not j:c.commit();return 'empty'
        if not allowed():c.commit();return 'busy'
        c.execute("update jobs set status='running' where id=?",(j['id'],));c.commit()
    except BaseException:c.rollback();raise
    try:
        output=dispatch(dict(j))
    except Exception as e:
        s=str(e)
        blocked=any(x in s.lower() for x in ('player active','external gpu workload','external gpu load returned','gpu did not stay','stop requested','awaiting same-build checkpoint'))
        c.execute("update jobs set status=?,note=? where id=?",('pending' if blocked else 'failed',s,j['id']))
        if not blocked:raise
        return 'busy'
    c.execute("update jobs set status='passed',note=? where id=?",(str(output),j['id']))
    return 'passed'
def idle():
    # 2026-11-14 user authorization: necessary GPU work may coexist with games.
    # Renderers still enforce normal tokens, independent saves, no OS windows,
    # no input/network, process ownership, and this explicit stop request.
    return not (LAB/'Automation/stop-shipping-acceptance').exists()
def patrol_receipt_complete(receipt, client_hash, height):
    """A sample count alone cannot certify a completed client run."""
    if not receipt.is_file() or not (receipt.parent/'phase-80.json').is_file():return False
    r=load(receipt);p=load(receipt.parent/'phase-80.json')
    samples=p.get('presentationMetrics',{}).get('samples',[])
    expected={f'patrol-{epoch}-{view}-{style}.png' for epoch in (0,1)
              for view in ('seat','chase') for style in ('A','B','C','D')}
    expected.update(f'patrol-{epoch}-stock-C.png' for epoch in (0,1))
    expected.update(f'patrol-{epoch}-{view}-C.png' for epoch in (2,3) for view in ('seat','chase','stock'))
    return (r.get('client')==client_hash and r.get('size')==height and r.get('samples')==24
            and r.get('windows')==0 and p.get('passed') is True
            and p.get('personalSaveAccessed') is False and p.get('osInput') is False
            and p.get('nativeWindow') is False and len(samples)==24
            and {s.get('file') for s in samples}==expected
            and all((receipt.parent/n).is_file() and (receipt.parent/n).stat().st_size>1024 for n in expected))

@acceptance_session()
def dispatch(j):
    import share
    lane=j['lane'].split('/')[0]
    if lane=='cargo-straps383':
        import importlib.util
        height=int(j['lane'].split('/')[-1]);root=EV/'Review383/cargo-shipping'
        assert j['version']==383 and height in (720,1080) and j['lane']==f'cargo-straps383/{height}'
        build=load(root/'build.json')
        assert build['testOnly'] and build['hostRestored'] and not build['installed'] and build['sha']==j['hash']
        spec=importlib.util.spec_from_file_location('cargo383_capture',LAB/'Tools/Review383/cargo_capture.py')
        tool=importlib.util.module_from_spec(spec);spec.loader.exec_module(tool)
        result=tool.capture(height)
        if result.get('deferred'):raise RuntimeError('Player active or external GPU workload; deferred')
        assert tool.accepted(root/str(height),j['hash'],height)
        return root/str(height)
    if lane=='material374':
        import importlib.util
        height=int(j['lane'].split('/')[-1]);root=EV/'Review374/shipping'
        assert j['version']==374 and height in (720,1080) and j['lane']==f'material374/{height}'
        build=load(root/'build.json')
        assert build['testOnly'] and build['hostRestored'] and not build['installed'] and build['sha']==j['hash']
        spec=importlib.util.spec_from_file_location('review374_capture',LAB/'Tools/Review374/capture.py')
        tool=importlib.util.module_from_spec(spec);spec.loader.exec_module(tool)
        result=tool.capture(height)
        if result.get('deferred'):raise RuntimeError('Player active or external GPU workload; deferred')
        assert tool.accepted(root/str(height),j['hash'],height)
        return root/str(height)
    if lane=='repair-finish':
        import importlib.util
        height=int(j['lane'].split('/')[-1]);root=EV/'Session370/shipping'
        assert j['version']==370 and height in (720,1080)
        build=load(root/'build.json')
        assert build['testOnly'] and build['hostRestored'] and not build['installed'] and build['sha']==j['hash']
        spec=importlib.util.spec_from_file_location('session370_capture',LAB/'Tools/Session370/capture.py')
        tool=importlib.util.module_from_spec(spec);spec.loader.exec_module(tool)
        result=tool.capture(height)
        if result.get('deferred'):raise RuntimeError('Player active or external GPU workload; deferred')
        assert tool.accepted(root/str(height),j['hash'],height)
        return root/str(height)
    if lane=='crew-entry':
        import importlib.util
        height=int(j['lane'].split('/')[-1]);root=EV/'Crew368/shipping'
        assert j['version']==368 and height in (720,1080)
        build=load(root/'build.json')
        assert build['testOnly'] and build['hostRestored'] and not build['installed'] and build['sha']==j['hash']
        spec=importlib.util.spec_from_file_location('crew368_capture',LAB/'Tools/Crew368/capture.py')
        tool=importlib.util.module_from_spec(spec);spec.loader.exec_module(tool)
        result=tool.capture(height)
        if result.get('deferred'):raise RuntimeError('Player active or external GPU workload; deferred')
        assert tool.accepted(root/str(height),j['hash'],height)
        return root/str(height)
    if lane=='return-orders':
        import subprocess
        height=int(j['lane'].split('/')[-1]);root=EV/'Orders357'
        assert j['version']==357 and height in (720,1080)
        static=load(root/'normal-r7/static.json')
        assert static['version']==357 and not static['testOnly'] and digest(Path(static['exe']))==j['hash']
        for branch in ('meadow_return','relief'):
            p=subprocess.run([sys.executable,'-B','-X','utf8',str(LAB/'Tools/Orders357/accept.py'),str(height),branch],
                capture_output=True,encoding='utf8',errors='replace',creationflags=subprocess.CREATE_NO_WINDOW)
            if p.returncode:raise RuntimeError((p.stderr or p.stdout)[-2400:])
            folder=root/f'shipping-r7/{height}/{branch}';r=load(folder/'status.json')
            assert r['passed'] and r['sha256']==j['hash'] and r['pid'] is None and not r['nativeWindows'] and not r['osInput']
            assert all(digest(folder/n)==h for n,h in load(folder/'originals.json').items())
        return root/f'shipping-r7/{height}'
    if lane=='meadow-orders':
        import subprocess
        height=int(j['lane'].split('/')[-1]);root=EV/'Orders355/shipping'
        assert j['version']==355 and height in (720,1080)
        build=load(root/'build.json')
        assert build['testOnly'] and build['hostRestored'] and build['sha']==j['hash']
        receipt=root/str(height)
        def accepted_orders():
            for order in ('meadow_return','relief'):
                folder=receipt/order
                if not all((folder/n).is_file() for n in ('measured.json','originals.json','phase-94.json')):return False
                r=load(folder/'measured.json');images=load(folder/'originals.json')
                names={'nx-taken.png','nx-loading.png','nx-ready.png','nx-departed.png'}
                if order=='meadow_return':names|={'nx-orders-a.png','nx-orders-b.png'}
                if not (r.get('client')==j['hash'] and r.get('size')==height and r.get('samples')==len(names) and r.get('windows')==0
                    and r.get('seedSha256')=='3bc190267522d27623d08ceeb99f7d46ea766968f7835b73d5b88dadf5e2c9f6'
                    and load(folder/'phase-94.json')['passed'] and set(images)==names
                    and all((folder/name).is_file() and digest(folder/name)==h for name,h in images.items())):return False
            return True
        if not accepted_orders():
            p=subprocess.run([sys.executable,'-B','-X','utf8',str(LAB/'Tools/Orders355/shipping.py'),str(height)],
                capture_output=True,encoding='utf8',errors='replace',creationflags=subprocess.CREATE_NO_WINDOW)
            if p.returncode:raise RuntimeError((p.stderr or p.stdout)[-1800:])
        assert accepted_orders(),'Missing same-build order-page captures'
        return receipt
    if lane=='freight-stopover':
        import subprocess
        height=int(j['lane'].split('/')[-1])
        assert j['version'] in (340,341) and height in (720,1080)
        yard=j['version']==341
        root=EV/('Yard341/shipping' if yard else 'Return340/shipping')
        assert load(root/'build.json')['sha']==j['hash']
        fixture=load(EV/'Return340/development.json')
        frames=('choice','haven','resumed','stopover-order')
        if yard:frames+=('yard-inspect','yard-quote','yard-own')
        journey=LAB/fixture['journey']
        assert journey.resolve().is_relative_to(EV) and digest(journey)==fixture['sha256']
        receipt=root/str(height)/'measured.json'
        def accepted():
            r=load(receipt) if receipt.exists() else {}
            return (r.get('client')==j['hash'] and r.get('size')==height and r.get('samples')==len(frames) and
                    r.get('seedSha256')==fixture['seedSha256'] and r.get('windows')==0 and
                    load(receipt.parent/'phase-80.json')['passed'] and all((receipt.parent/f'return-{frame}.png').is_file()
                    for frame in frames))
        if not accepted():
            p=subprocess.run([sys.executable,'-B','-X','utf8',str(LAB/'Tools/Emergency338/shipping.py'),
                              str(height),'--yard' if yard else '--stopover','--journey',str(journey)],capture_output=True,
                             encoding='utf-8',errors='replace',creationflags=subprocess.CREATE_NO_WINDOW)
            if p.returncode:raise RuntimeError((p.stderr or p.stdout)[-1800:])
        assert accepted(),'Missing same-build stopover captures and Development save identity'
        return receipt
    if lane in ('patrol-recognition','emergency-return'):
        import subprocess
        height=int(j['lane'].split('/')[-1])
        emergency=lane=='emergency-return'
        version,root,runner,count=(339,EV/'Emergency339/shipping','Emergency338/shipping.py',3) if emergency else (334,EV/'Patrol334','Patrol334/flight_audit.py',24)
        if not emergency and j['version']==383:
            version,root,runner=383,EV/'Review383/comparison','Review383/patrol.py'
        assert j['version']==version and height in (720,1080) and j['lane']==f'{lane}/{height}'
        assert load(root/'build.json')['testOnly'] and load(root/'build.json')['sha']==j['hash']
        receipt=root/str(height)/'measured.json'
        def measured():
            if not emergency:return patrol_receipt_complete(receipt,j['hash'],height)
            r=load(receipt) if receipt.exists() else {}
            return (r.get('client')==j['hash'] and r.get('size')==height and r.get('samples')==count
                    and r.get('windows')==0 and (receipt.parent/'phase-80.json').is_file()
                    and load(receipt.parent/'phase-80.json').get('passed')
                    and (not emergency or all((receipt.parent/f'return-{frame}.png').is_file() for frame in ('choice','haven','resumed'))))
        if not measured():
            p=subprocess.run([sys.executable,'-B','-X','utf8',str(LAB/'Tools'/runner),str(height)],
                             capture_output=True,encoding='utf-8',errors='replace',creationflags=subprocess.CREATE_NO_WINDOW)
            if p.returncode:raise RuntimeError((p.stderr or p.stdout)[-1800:])
        assert measured(),'Missing same-build flight captures'
        return receipt
    if lane in CLIENT_LANES:
        import subprocess
        version,root,runner,mode_prefix,phases=CLIENT_LANES[lane]
        height=int(j['lane'].split('/')[-1])
        assert j['version']==version and height in (720,1080) and j['lane']==f'{lane}/{height}'
        mode=f'{mode_prefix}{height}'
        static=load(root/'static.json')
        assert not static['testOnly'] and static['version']==version and digest(Path(static['exe']))==j['hash']
        receipt=root/(mode+'.json')
        def accepted():
            r=load(receipt) if receipt.exists() else {}
            return r.get('passed') and r.get('sha256')==j['hash'] and r.get('phases')==phases and not r['personalSaveAccessed'] and r['pid'] is None
        if not accepted():
            if lane=='interstellar492':
                sys.path.insert(0,str(LAB/'Tools'))
                from Interstellar492.capture import run
                if run(height).get('deferred'):raise RuntimeError('Player active or external GPU workload; deferred')
                assert accepted(),f'Missing completed {mode} receipt'
                return load(receipt)['output']
            script,*args=(runner,) if isinstance(runner,str) else runner
            proc=subprocess.run([sys.executable,'-B','-X','utf8',str(LAB/'Tools/UI298'/script),*args,mode],capture_output=True,encoding='utf-8',errors='replace',creationflags=subprocess.CREATE_NO_WINDOW)
            if proc.returncode:raise RuntimeError((proc.stderr or proc.stdout)[-1800:])
        assert accepted(),f'Missing completed {mode} receipt'
        return load(receipt)['output']
    if j['lane'].startswith('motion-commission/'):
        import subprocess
        view=j['lane'].split('/')[1];assert view in ('cockpit','external') and j['lane']==f'motion-commission/{view}/1080'
        version=j['version'];assert version in (291,292)
        root=EV/f'Flight{version}-20261101/shipping';ready=load(root/'ready.json')
        assert ready['task']==f'MAIN{version}' and ready['testOnly'] and j['hash']==ready['exeSHA']
        if view=='external' and not (root/'midflight/receipt.json').exists():raise RuntimeError('Awaiting same-build checkpoint from cockpit')
        p=root/f'{view}-1080-brake/shipping-1080.json'
        proc=subprocess.run([sys.executable,'-B','-X','utf8',str(LAB/f'Tools/Flight{version}/probe.py'),view],capture_output=True,encoding='utf-8',errors='replace',creationflags=subprocess.CREATE_NO_WINDOW)
        if proc.returncode:raise RuntimeError((proc.stderr or proc.stdout)[-1800:])
        if 'GPU deferred' in proc.stdout:raise RuntimeError('Player active; client deferred')
        r=load(p);assert r['passed'] and r['task']==f'MAIN{version}' and r['lockedView']==view and r['state']=='captured'
        subprocess.run([sys.executable,'-B','-X','utf8',str(LAB/'Tools/Flight291/review.py'),f'MAIN{version}'],check=True,creationflags=subprocess.CREATE_NO_WINDOW)
        return r['output']
    if j['lane'].startswith('dock-timing/'):
        import subprocess
        view=j['lane'].split('/')[1]
        assert view in ('cockpit','external') and j['lane']==f'dock-timing/{view}/1080'
        ready=load(OUT/'shipping/ready.json')
        assert ready['testOnly'] and ready['exeSHA']==j['hash'] and ready['task']==f"MAIN{j['version']}"
        receipt=OUT/'shipping/timing.json'
        prev=receipt.stat().st_mtime_ns if receipt.exists() else 0
        subprocess.run([sys.executable,'-B',str(LAB/'Tools/Flight287/shipping_probe.py'),'--timing','render',view,'1080','brake','replay'],check=True,creationflags=subprocess.CREATE_NO_WINDOW)
        if receipt.stat().st_mtime_ns==prev:raise RuntimeError('Player active or run deferred; no new timing receipt')
        r=load(receipt);assert r['passed'] and r['view']==view and r['resolution']==[1920,1080] and r['rawCaptures']==0
        return r['timingOutput']
    summary=load(OUT/f"share-{j['version']}.json")
    assert summary['archiveSHA']==j['hash']
    h=int(j['lane'].split('/')[-1]);assert j['lane']==f'share-flight/{h}' and h in (720,1080)
    receipt=share.smoke(h,j['version']);return receipt['output']
def adopt(c,version,height):
    """Index an already completed run of this exact archive, never a sibling candidate."""
    from share import QA
    summary=load(OUT/f'share-{version}.json')
    assert digest(Path(summary['zip']))==summary['archiveSHA']
    static=load(Path(summary['sourceReceipt']))
    qa=QA if version==288 else OUT/f'share-qa-{version}'
    unpack=load(qa/'static.json')
    expected={k:v for k,v in static['hashes'].items() if not k.endswith('.pdb') and not k.startswith('Manifest_Debug')}
    assert expected==unpack['hashes'] and unpack['version']==static['version']==version and static['testOnly'] is False
    r=load(qa/f'flight{height}.json');out=Path(r['output'])
    assert out.resolve().parent==(EV/'ShippingAcceptance').resolve() and r==load(out/'status.json')
    exe=Path(r['exe']);assert exe==Path(unpack['exe']) and r['sha256']==expected[exe.relative_to(Path(unpack['root'])).as_posix()]
    assert r['passed'] and r['phases']==[28,29] and r['resolution']==[height*16//9,height] and not r['personalSaveAccessed']
    assert r['pid'] is None and not r['osInput'] and r['nativeWindows']==0
    for phase in (28,29):
        p=load(out/f'phase-{phase}.json');assert p['passed'] and p['actualPackagedClient']
    i=enqueue(c,f'share-flight/{height}',version,summary['archiveSHA'])
    c.execute("update jobs set status='passed',note=? where id=? and status in ('pending','review','failed')",(str(out),i))
    return i
def check():
    with tempfile.TemporaryDirectory() as d:
        p=Path(d)/'test.db'; c=connect(p)
        i=enqueue(c,'test',1,'a');assert enqueue(c,'test',1,'a')==i
        j=enqueue(c,'test',2,'b');enqueue(c,'test',0,'z')
        with worker(p) as a, worker(p) as b:
            assert a and not b and nextjob(c,lambda:False,None)=='busy'
            def newer(row):enqueue(c,'test',3,'c');assert row['id']==j;return 'ok'
            assert nextjob(c,lambda:True,newer)=='passed'
            assert nextjob(c,lambda:True,lambda _: 'second')=='passed'
            assert nextjob(c,lambda:True,None)=='empty'
        c.execute("update jobs set status='running' where id=?",(j,))
        assert nextjob(c,lambda:True,None)=='empty'
        states=[r[0] for r in c.execute('select status from jobs order by id')]
        assert states==['superseded','review','superseded','passed'];c.close()
        write(OUT/'gpu-queue-check.json',dict(passed=True,dedup=True,busyDeferred=True,concurrentWorkerBlocked=True,newVersionWhileRunning=True,orphanHeld=True))
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('action',choices=['submit','adopt','drain','status','check','retry'])
    a.add_argument('--version',type=int);a.add_argument('--height',type=int,choices=[720,1080]);a.add_argument('--id',type=int)
    a.add_argument('--lane',choices=['share-flight','dock-timing','motion-commission','patrol-recognition','emergency-return','freight-stopover','meadow-orders','return-orders','crew-entry','repair-finish','material374','cargo-straps383',*CLIENT_LANES],default='share-flight');a.add_argument('--view',choices=['cockpit','external'],default='cockpit')
    a.add_argument('--wait',action='store_true');a.add_argument('--idle-budget-sec',type=int,default=900);opts=a.parse_args()
    if not 1<=opts.idle_budget_sec<=3600:a.error('idle budget 1..3600 seconds')
    if opts.action=='check':check();sys.exit()
    c=connect(DB)
    if opts.action=='submit':
        assert opts.version and opts.height
        if opts.lane in CLIENT_LANES:
            version,root,*_=CLIENT_LANES[opts.lane]
            assert opts.version==version
            r=load(root/'plan.json')
            assert r['task']==f'MAIN{version}' and r['hostRestored'] and not r['testOnly']
            lane=f'{opts.lane}/{opts.height}';h=r['normalExecutableSHA']
        elif opts.lane=='cargo-straps383':
            assert opts.version==383 and opts.height in (720,1080)
            r=load(EV/'Review383/cargo-shipping/build.json')
            assert r['testOnly'] and r['hostRestored'] and not r['installed']
            lane=f'cargo-straps383/{opts.height}';h=r['sha']
        elif opts.lane=='material374':
            assert opts.version==374 and opts.height in (720,1080)
            r=load(EV/'Review374/shipping/build.json')
            assert r['testOnly'] and r['hostRestored'] and not r['installed']
            lane=f'material374/{opts.height}';h=r['sha']
        elif opts.lane=='return-orders':
            assert opts.version==357
            r=load(EV/'Orders357/normal-r7/plan.json')
            assert r['hostRestored'] and not r['testOnly']
            lane=f'return-orders/{opts.height}';h=r['normalExecutableSHA']
        elif opts.lane=='repair-finish':
            assert opts.version==370 and opts.height in (720,1080)
            r=load(EV/'Session370/shipping/build.json')
            assert r['testOnly'] and r['hostRestored'] and not r['installed']
            lane=f'repair-finish/{opts.height}';h=r['sha']
        elif opts.lane=='crew-entry':
            assert opts.version==368 and opts.height in (720,1080)
            r=load(EV/'Crew368/shipping/build.json')
            assert r['testOnly'] and r['hostRestored'] and not r['installed']
            lane=f'crew-entry/{opts.height}';h=r['sha']
        elif opts.lane=='meadow-orders':
            assert opts.version==355
            r=load(EV/'Orders355/shipping/build.json')
            assert r['testOnly'] and r['hostRestored'] and not r['installed']
            lane=f'{opts.lane}/{opts.height}';h=r['sha']
        elif opts.lane=='freight-stopover':
            assert opts.version in (340,341)
            r=load(EV/('Yard341/shipping' if opts.version==341 else 'Return340/shipping')/'build.json')
            assert r['testOnly'] and r['hostRestored'] and not r['installed']
            lane=f'{opts.lane}/{opts.height}';h=r['sha']
        elif opts.lane in ('patrol-recognition','emergency-return'):
            version,root=(339,EV/'Emergency339/shipping') if opts.lane=='emergency-return' else (334,EV/'Patrol334')
            if opts.lane=='patrol-recognition' and opts.version==383:
                version,root=383,EV/'Review383/comparison'
            assert opts.version==version
            r=load(root/'build.json')
            assert r['testOnly'] and r['hostRestored'] and not r['installed']
            lane=f'{opts.lane}/{opts.height}';h=r['sha']
        elif opts.lane=='motion-commission':
            assert opts.version in (291,292) and opts.height==1080
            r=load(EV/f'Flight{opts.version}-20261101/shipping/ready.json')
            assert r['task']==f'MAIN{opts.version}' and r['testOnly']
            lane=f'motion-commission/{opts.view}/1080';h=r['exeSHA']
        elif opts.lane=='dock-timing':
            r=load(OUT/'shipping/ready.json')
            assert opts.height==1080 and r['task']==f'MAIN{opts.version}' and r['testOnly']
            lane=f'dock-timing/{opts.view}/1080';h=r['exeSHA']
        else:
            lane=f'share-flight/{opts.height}';h=load(OUT/f'share-{opts.version}.json')['archiveSHA']
        print(enqueue(c,lane,opts.version,h))
    elif opts.action=='adopt':print(adopt(c,opts.version,opts.height))
    elif opts.action=='status':print(json.dumps([dict(j) for j in c.execute('select * from jobs')],ensure_ascii=False))
    elif opts.action=='retry':
        assert opts.id
        if not c.execute("update jobs set status='pending' where id=? and status in ('failed','review') and not exists(select 1 from jobs n where n.lane=jobs.lane and n.id>jobs.id and n.version>=jobs.version)",(opts.id,)).rowcount:raise SystemExit('Not retryable')
    else:
        with worker(DB) as locked:
            if not locked:sys.exit('A worker is already running')
            idle_since=time.monotonic()
            while True:
                r=nextjob(c,idle,dispatch,opts.id);print(r,flush=True)
                if r=='empty' or (r=='busy' and not opts.wait):break
                if r=='busy':
                    left=opts.idle_budget_sec-(time.monotonic()-idle_since)
                    if left<=0:print('Idle budget reached; jobs remain queued.',flush=True);break
                    time.sleep(min(30,left))
                else:idle_since=time.monotonic()
