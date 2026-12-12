"""Use a temporary inbox and a fake transport, never the player's chats."""
import os,sys,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parent))
import desktop_inbox as d
from desktop_inbox import orders,w


class Inbox(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        root=Path(t.name)
        for module,key,val in [(w,'OUT',root),(w,'ART',root),(w,'ROOT',root),(d,'BOX',root/'desktop'),(orders,'QUOTA',root/'quota.json')]:
            self.enterContext(patch.object(module,key,val))
        d.BOX.mkdir()
        (d.BOX/'enabled').touch()
        self.src=root/'ZG-seat.json'
        w.write(self.src,dict(id=self.src.stem,steps=[dict(provider='claude',prompt='seat',checks=[dict(kind='json',path='receipt.json',fields={'ok':True})])]))
        self.peer={'status':'idle','pid':123,'messagingSocketPath':r'\\.\pipe\LOCAL\cc-msg-test'}
        self.enterContext(patch.dict(os.environ,{d.SOCKET:self.peer['messagingSocketPath'],d.TOKEN:'fixture'}))
        self.enterContext(patch.object(d,'target',return_value=(self.peer,w.FABLE)))
        self.send=self.enterContext(patch.object(d,'send'))

    def test_queue_then_finish(self):
        with patch.object(orders,'claude_run',side_effect=AssertionError):
            orders.enqueue(self.src)
            orders.dispatch_personal(self.src)
            d.pump(d.next_job(),dict(self.peer,status='busy'),w.FABLE)
            self.send.assert_not_called()
            d.pump(d.next_job(),self.peer,w.FABLE)
            d.pump(d.next_job(),self.peer,w.FABLE)
            self.send.assert_called_once()
            self.assertEqual(d.next_job()['phase'],'desktop-sent')
            d.acknowledge(self.src.stem)
            self.assertEqual(d.next_job()['phase'],'desktop-working')
            with self.assertRaises(ValueError):d.finish('ZG-seat','ok')
            w.write(w.ART/'receipt.json',{'ok':True})
            d.finish('ZG-seat','交付了')
            self.assertIsNone(d.next_job())
            self.assertEqual(d.enqueue(self.src),'complete')
            self.assertEqual(w.read(w.OUT/'orders/ZG-seat/status.json')['phase'],'complete')

    def test_dns_resume_after_ack_only_once(self):
        from datetime import datetime,timezone,timedelta
        d.enqueue(self.src)
        d.pump(d.next_job(),self.peer,w.FABLE)
        d.acknowledge(self.src.stem)
        row=d.next_job()
        d.queue('ZG-follow','review','next')
        self.enterContext(patch.object(Path,'home',return_value=w.OUT))
        name=''.join(c if c.isascii() and c.isalnum() else '-' for c in str(w.LAB))
        log=w.OUT/'.claude/projects'/name/(d.SESSION+'.jsonl')
        log.parent.mkdir(parents=True)
        line=dict(type='assistant',sessionId=d.SESSION,isApiErrorMessage=True,uuid='dns',
                  timestamp=(datetime.now(timezone.utc)+timedelta(seconds=1)).isoformat(),
                  message=dict(model='<synthetic>',content=[dict(text='offline (ENOTFOUND)')]))
        log.write_text(d.json.dumps(line),encoding='utf8')
        self.enterContext(patch.object(d,'listening',return_value=True))
        with patch('socket.create_connection') as tcp:
            self.assertIsNone(d.resume_dns(row,dict(self.peer,status='busy')))
            self.assertIsNone(d.resume_dns(dict(row,phase='desktop-sent'),self.peer))
            self.assertIsNone(d.resume_dns(dict(row,ackAt=line['timestamp']),self.peer))
            tcp.assert_not_called()
            self.assertEqual(d.resume_dns(row,self.peer),self.src.stem)
            d.pump(d.next_job(),self.peer,w.FABLE)
            d.acknowledge(self.src.stem)
            self.assertIsNone(d.resume_dns(d.next_job(),self.peer))
            self.assertIsNone(d.resume_dns(row,self.peer))
        self.assertEqual(self.send.call_count,2)
        self.assertIn('仅补未完成步骤',self.send.call_args.args[1])

    def test_session_registration_precedes_idle_status(self):
        d.enqueue(self.src)
        d.pump(d.next_job(),{'pid':123},w.FABLE)
        self.send.assert_not_called()
        self.assertEqual(d.next_job()['phase'],'desktop-queued')
        d.pump(d.next_job(),self.peer,w.FABLE)
        self.send.assert_called_once()

    def test_handoff_requires_ack_and_verified_receipt(self):
        d.enqueue(self.src)
        d.queue('ZG-views','review','same view')
        d.pump(d.next_job(),self.peer,w.FABLE)
        d.acknowledge(self.src.stem)
        with self.assertRaises(ValueError):d.finish(self.src.stem,'没有清单')
        d.pump(d.next_job(),self.peer,w.FABLE)
        self.send.assert_called_once()
        w.write(w.ART/'receipt.json',{'ok':True})
        d.finish(self.src.stem,'清单已齐')
        self.assertEqual(d.next_job()['ticket'],'ZG-views')
        d.pump(d.next_job(),self.peer,w.FABLE)
        d.pump(d.next_job(),self.peer,w.FABLE)
        self.assertEqual(self.send.call_count,2)
        self.assertIn('ZG-views',self.send.call_args.args[1])
        d.acknowledge('ZG-views')
        d.finish('ZG-views','实际审图回复')
        self.assertIsNone(d.next_job())

    def test_resume_partial(self):
        journal=w.OUT/'orders/ZG-seat/status.json'
        w.write(journal,dict(phase='needs-review',orderHash=orders.digest(self.src),before={'receipt.json':None}))
        with self.assertRaises(ValueError):d.enqueue(self.src)
        d.enqueue(self.src,True)
        self.assertIn('只补缺项',d.message(d.next_job()))
        d.pump(d.next_job(),self.peer,w.FABLE)
        d.finish('ZG-seat','交付中断',True)
        self.assertEqual(w.read(journal)['phase'],'needs-review')
        self.assertIsNone(d.next_job())

    def test_wrong_desktop_or_permission(self):
        d.enqueue(self.src)
        with self.assertRaises(ValueError):d.pump(d.next_job(),dict(self.peer,messagingSocketPath='other'),w.FABLE)
        self.send.assert_not_called()
        self.assertEqual(d.next_job()['phase'],'desktop-queued')
        with patch.dict(os.environ,{d.TOKEN:''}),self.assertRaises(ValueError):d.pump(d.next_job(),self.peer,w.FABLE)

    def test_changed_image_or_duplicate(self):
        p=w.ROOT/'view.jpg'
        p.write_bytes(b'1')
        d.queue('ZG-art','review','look',images={'view.jpg':orders.digest(p)})
        with self.assertRaises(ValueError):d.queue('ZG-art','review','different')
        p.write_bytes(b'2')
        d.pump(d.next_job(),self.peer,w.FABLE)
        self.send.assert_not_called()
        self.assertIsNone(d.next_job())

    def test_reboot_only_after_ack_and_proven_exit(self):
        d.enqueue(self.src)
        d.pump(d.next_job(),self.peer,w.FABLE)
        new=dict(self.peer,pid=456)
        with patch.object(d,'session_alive',return_value=False):
            d.pump(d.next_job(),new,w.FABLE)
        self.send.assert_called_once()
        d.acknowledge(self.src.stem)
        with patch.object(d,'session_alive',return_value=True):
            d.pump(d.next_job(),new,w.FABLE)
        self.send.assert_called_once()
        with patch.object(d,'session_alive',return_value=False):
            d.pump(d.next_job(),new,w.FABLE)
            d.pump(d.next_job(),new,w.FABLE)
        self.assertIn('断点续办',self.send.call_args.args[1])
        self.assertEqual(self.send.call_count,2)
        self.assertEqual(d.next_job()['interrupted']['pid'],123)

    @unittest.skipUnless(os.name=='nt','Windows process registration')
    def test_reused_pid_is_not_the_earlier_desktop(self):
        import time
        pid=os.getpid()
        old=dict(sessionId=d.SESSION,pid=pid,startedAt=1600000000000)
        self.assertFalse(d.session_alive(pid,old))
        self.assertTrue(d.session_alive(pid,dict(old,startedAt=time.time()*1000)))
        with patch.object(d,'REGISTRY',w.OUT):
            w.write(w.OUT/(str(pid)+'.json'),old)
            self.assertTrue(d.can_resume(dict(phase='desktop-working',pid=pid),self.peer))
            self.assertFalse(d.can_resume(dict(phase='desktop-sent',pid=pid),self.peer))

    def test_failed_write_never_retried(self):
        d.enqueue(self.src)
        self.send.side_effect=OSError('test')
        with self.assertRaises(OSError):d.pump(d.next_job(),self.peer,w.FABLE)
        d.pump(d.next_job(),self.peer,w.FABLE)
        self.send.assert_called_once()
        self.assertEqual(d.next_job()['phase'],'desktop-sending')

