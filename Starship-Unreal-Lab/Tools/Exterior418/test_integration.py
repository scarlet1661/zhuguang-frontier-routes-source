"""Failure injection for MAIN417's four-file integration, using disposable files only."""
import contextlib
import hashlib
import importlib.util
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.dont_write_bytecode=True
LAB=Path(__file__).resolve().parents[2]
OUT=LAB/'Automation/Evidence/Exterior418'
sys.path.insert(0,str(LAB/'Tools/Exterior417'))
import stage_integration as integration


class IntegrationTests(unittest.TestCase):
    def setUp(self):
        OUT.mkdir(parents=True,exist_ok=True)
        self.tmp=tempfile.TemporaryDirectory(prefix='integration-check-',dir=OUT)
        self.root=Path(self.tmp.name).resolve()
        assert self.root.is_relative_to(OUT.resolve())
        self.stage=self.root/'staged';self.stage.mkdir()
        self.rows=[]
        for i,name in enumerate(integration.FILES):
            before=f'before-{i}'.encode();after=f'after-{i}'.encode()
            target=self.root/name;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(before)
            for lane,data in [('before',before),('after',after)]:
                p=self.stage/lane/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(data)
            self.rows.append(dict(path=name,beforeSha256=hashlib.sha256(before).hexdigest(),
                                  afterSha256=hashlib.sha256(after).hexdigest()))
        (self.stage/'patch.json').write_text(json.dumps(dict(candidateManifestSha256=integration.a.DIGEST,
                                                           files=self.rows)),encoding='utf-8')
        self.stack=contextlib.ExitStack()
        self.stack.enter_context(patch.object(integration,'STAGE',self.stage))
        self.stack.enter_context(patch.object(integration.a,'LAB',self.root))
        self.visual=self.stack.enter_context(patch.object(integration,'check_visual',return_value={'passed':True}))
        self.stack.enter_context(contextlib.redirect_stdout(io.StringIO()))

    def tearDown(self):
        self.stack.close();self.tmp.cleanup()

    def assert_lane(self,lane):
        for r in self.rows:
            self.assertEqual((self.root/r['path']).read_bytes(),(self.stage/lane/r['path']).read_bytes())

    def test_success_then_duplicate_apply_refused(self):
        integration.apply();self.assert_lane('after')
        self.assertEqual(integration.c.read(self.stage/'transaction.json')['state'],'committed')
        with self.assertRaises(ValueError):integration.apply()
        with self.assertRaises(ValueError):integration.recover()
        self.assert_lane('after')

    def test_second_source_write_failure_restores_all(self):
        real=integration.atomic_write;failed=False
        def write(p,data):
            nonlocal failed
            if p==self.root/self.rows[1]['path'] and not failed:
                failed=True;raise OSError('synthetic locked source')
            return real(p,data)
        with patch.object(integration,'atomic_write',side_effect=write):
            with self.assertRaises(OSError):integration.apply()
        self.assert_lane('before')
        self.assertFalse((self.stage/'applied.json').exists())
        self.assertEqual(integration.c.read(self.stage/'transaction.json')['state'],'rolled_back')
        integration.apply();self.assert_lane('after')

    def test_hard_interruption_recovers_using_journal(self):
        recipe=integration.validated_patch();integration.transaction_state(recipe,'applying')
        for r in self.rows[:2]:
            integration.atomic_write(self.root/r['path'],(self.stage/'after'/r['path']).read_bytes())
        with self.assertRaises(ValueError):integration.apply()
        integration.recover();self.assert_lane('before')

    def test_user_edit_blocks_recovery_without_overwriting_any_file(self):
        recipe=integration.validated_patch();integration.transaction_state(recipe,'applying')
        first=self.root/self.rows[0]['path'];first.write_bytes((self.stage/'after'/self.rows[0]['path']).read_bytes())
        edited=self.root/self.rows[1]['path'];edited.write_bytes(b'user-new-work')
        state={r['path']:(self.root/r['path']).read_bytes() for r in self.rows}
        with self.assertRaises(ValueError):integration.recover()
        self.assertEqual(state,{r['path']:(self.root/r['path']).read_bytes() for r in self.rows})

    def test_missing_visual_review_never_starts_mutation(self):
        self.visual.side_effect=FileNotFoundError('No reviewed original images')
        with self.assertRaises(FileNotFoundError):integration.apply()
        self.assert_lane('before');self.assertFalse((self.stage/'transaction.json').exists())

    def test_receipt_write_failure_rolls_back_sources(self):
        real=integration.atomic_write
        def write(p,data):
            if p==self.stage/'applied.json':raise OSError('synthetic receipt write failure')
            return real(p,data)
        with patch.object(integration,'atomic_write',side_effect=write):
            with self.assertRaises(OSError):integration.apply()
        self.assert_lane('before');self.assertFalse((self.stage/'applied.json').exists())

    def test_changed_staged_payload_refused_before_mutation(self):
        (self.stage/'after'/self.rows[-1]['path']).write_bytes(b'changed payload')
        with self.assertRaises(ValueError):integration.apply()
        self.assert_lane('before');self.assertFalse((self.stage/'transaction.json').exists())

    def test_interruption_after_commit_keeps_successful_integration(self):
        real=integration.atomic_write
        def write(p,data):
            real(p,data)
            if p==self.stage/'applied.json':raise KeyboardInterrupt('synthetic interruption after commit')
        with patch.object(integration,'atomic_write',side_effect=write):
            with self.assertRaises(KeyboardInterrupt):integration.apply()
        self.assert_lane('after')
        self.assertEqual(integration.c.read(self.stage/'transaction.json')['state'],'committed')
        with self.assertRaises(ValueError):integration.recover()


if __name__=='__main__':
    result=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(IntegrationTests))
    report=dict(passed=result.wasSuccessful(),tests=result.testsRun,syntheticFilesOnly=True,
        gpuStarted=False,engineStarted=False,temporaryDirectoriesRemaining=len(list(OUT.glob('integration-check-*'))),
        tools={str(p.relative_to(LAB)):integration.a.sha(p) for p in [Path(__file__),Path(integration.__file__)]})
    (OUT/'integration-tool-check.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),'utf-8')
    sys.exit(0 if result.wasSuccessful() else 1)
