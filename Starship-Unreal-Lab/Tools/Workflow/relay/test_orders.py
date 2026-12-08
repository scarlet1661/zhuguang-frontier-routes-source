import sys
import tempfile
import unittest
import json
from types import SimpleNamespace
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parent))
import orders
from orders import w


class WorkOrders(unittest.TestCase):
    def test_gemini_listener_accepts_work_during_long_personal_order(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            inbox = root/'approved'
            inbox.mkdir()
            agent_order = inbox/'ZG-waiting.json'
            art_order = inbox/'ZG-render.json'
            w.write(agent_order, {'steps':[{'provider':'gemini'}]})
            w.write(art_order, {'steps':[{'provider':'claude'}]})
            with (root/'orders.lock').open('a+b') as lock:
                orders.msvcrt.locking(lock.fileno(), orders.msvcrt.LK_NBLCK, 1)
                with patch.object(w, 'OUT', root), patch.object(orders, 'INBOX', inbox), \
                        patch.object(orders, 'service_order') as dispatch, \
                        patch.object(orders.time, 'sleep', side_effect=InterruptedError):
                    with self.assertRaises(InterruptedError):
                        orders.serve_gemini()
                dispatch.assert_called_once_with(agent_order)

    def test_personal_without_listener_uses_auto_review_once(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder)
            src=root/'ZG-wheel.json'
            check=dict(kind='json',path='wheel.json',fields={'fbx':8})
            w.write(src,dict(id=src.stem,steps=[dict(provider='claude',autoReview=True,prompt='export',checks=[check])]))
            def export(prompt,model,auto_review=False):
                self.assertTrue(auto_review)
                w.write(root/'wheel.json',{'fbx':8})
                return dict(error=False,session=w.CSESSION,model=model,answer='ZG-wheel.1 DONE')
            with patch.object(w,'OUT',root),patch.object(w,'ART',root),patch.object(orders,'INBOX',root/'approved'),patch.object(orders,'QUOTA',root/'quota'),patch.object(orders,'claude_run',side_effect=export) as run:
                orders.dispatch_personal(src)
                orders.dispatch_personal(src)
                self.assertEqual(run.call_count,1)
                self.assertEqual(w.read(root/'orders/ZG-wheel/status.json')['phase'],'complete')

    def test_gemini_dispatch_then_only_new_matching_receipt(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder)
            case=root/'ZG-gem.json'
            transcript=root/'transcript'
            transcript.write_text('old history\n')
            (root/'gemini-overages-never.confirmed').touch()
            step=dict(provider='gemini',prompt='produce artifact',checks=[
                dict(path='measured.json',kind='json',fields={'ok':True})])
            w.write(case,dict(id=case.stem,steps=[step]))
            with patch.object(w,'OUT',root),patch.object(orders,'GEMDIR',root),patch.object(orders,'QUOTA',root/'quota'),patch.object(w,'TRANSCRIPT',transcript),patch.object(w,'idle',return_value=True),patch.object(w,'probe'),patch.object(w,'agentapi',return_value=SimpleNamespace(stdout='{}',returncode=0)) as send:
                orders.tick(case)
                orders.tick(case)
                with transcript.open('a',encoding='utf-8') as f:
                    for obj in [dict(type='USER_INPUT',content='ZG-gem.1 DONE or CHOICE'),
                                dict(type='PLANNER_RESPONSE',source='MODEL',content='ZG-gem.1 DONE',model=w.G_MODEL)]:
                        f.write(json.dumps(obj)+'\n')
                w.write(root/'measured.json',{'ok':True})
                orders.tick(case)
                orders.tick(case)
                send.assert_called_once()
                self.assertEqual(w.read(root/'orders'/case.stem/'status.json')['phase'],'complete')

    def test_approved_delivery_gates_next_step_and_duplicate_poll(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder)
            package=root/'produced.json'
            case=root/'ZG-accept.json'
            step=dict(provider='claude',prompt='produce artifact',checks=[
                dict(path='produced.json',kind='json',fields={'ok':True})])
            w.write(case,dict(id=case.stem,steps=[step,{**step,'playerChoice':True}]))
            def produce(msg,model):
                num=len(calls)+1
                calls.append(num)
                w.write(package,{'ok':True,'seq':num})
                return dict(error=False,model=w.FABLE,session=w.CSESSION,answer=f'{case.stem}.{num} DONE')
            calls=[]
            with patch.object(w,'OUT',root),patch.object(w,'ART',root),patch.object(orders,'QUOTA',root/'quota'),patch.object(orders,'claude_run',produce),patch.object(orders,'notify') as notify:
                orders.tick(case)
                orders.tick(case)
                orders.tick(case)
                self.assertEqual(calls,[1,2])
                self.assertEqual(w.read(root/'orders'/case.stem/'status.json')['phase'],'awaiting-player')
                notify.assert_called_once()

    def test_unrelated_path_old_artifact_and_unchanged_manifest(self):
        with tempfile.TemporaryDirectory() as folder,patch.object(w,'ART',Path(folder)):
            p=Path(folder)/'item.json'
            w.write(p,{'ok':True})
            step=dict(provider='claude',checks=[dict(path=p.name,kind='json',fields={'ok':True})])
            with self.assertRaisesRegex(ValueError,'unchanged'):
                orders.verify(step,orders.hashes(step))
            with self.assertRaisesRegex(ValueError,'outside'):
                orders.artifact('claude','../LongWang-Recovery/file')

    def test_model_budget_windows(self):
        with patch('time.time',return_value=100):
            self.assertEqual(w.limit_action(w.FABLE,'seven_day_fable',120)[1]['opusUntil'],120)
            self.assertEqual(w.limit_action(w.OPUS,'five_hour',120)[0],'claude-quota')
            self.assertEqual(w.limit_action(w.G_MODEL,'quota',120)[0],'gemini-quota')
            self.assertEqual(w.deadline('Quota exhausted. Retry in 2h 4m'),7540)
            self.assertEqual(w.limit_action(w.G_MODEL,'quota',None)[0],'needs-quota-time')
            self.assertIsNone(w.deadline('ordinary network failure'))


if __name__=='__main__': unittest.main()
