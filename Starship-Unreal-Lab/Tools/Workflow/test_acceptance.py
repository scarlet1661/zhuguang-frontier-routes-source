"""CPU-only policy regression, using a temporary synthetic project; never runs Unreal."""
import copy
import ast
import json
import struct
import sys
import tempfile
import types
import unittest
from unittest import mock
from pathlib import Path
import plan
import acceptance as gate
from builds import LAB, digest, write

class Routing(unittest.TestCase):
    def test_760_cabin_fronts_identity(self):
        manifest=Path('Automation/Evidence/K01CabinLockers760/bundle/files.json')
        original=(LAB/manifest).read_bytes()
        expected={'WayfarerCandidate/Content/Paks/'+k:v for k,v in json.loads(original).items()}
        self.assertEqual(plan.cabin_lockers_bundle_760(LAB),expected)
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp)
            file=root/manifest
            file.parent.mkdir(parents=True)
            other=json.loads(original)
            other[next(k for k in other if k.endswith('.ucas'))]='f'*64
            file.write_text(json.dumps(other),encoding='utf-8')
            with self.assertRaises(ValueError):plan.cabin_lockers_bundle_760(root)

    def test_758_final_pilot_seat_identity(self):
        manifest = Path('Automation/Evidence/K01PilotSeatStudy/open-frame-b2/shoulder-fit/one-package/bundle/files.json')
        files = json.loads((LAB/manifest).read_bytes())
        self.assertEqual(plan.pilot_seat_bundle_758(LAB),
                         {'WayfarerCandidate/Content/Paks/'+name: sha for name,sha in files.items()})
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            path = root/manifest
            path.parent.mkdir(parents=True)
            files[next(name for name in files if name.endswith('.ucas'))] = '0'*64
            path.write_text(json.dumps(files), encoding='utf-8')
            with self.assertRaises(ValueError):
                plan.pilot_seat_bundle_758(root)

    def test_755_upper_curtain_identity(self):
        folder = Path('Automation/Evidence/K01BunkCurtainStudy/strap-a')
        names = {'WayfarerCandidate/Content/Paks/zzzzzzzK01BunkCurtain755UpperFall_755_P'+suffix
                 for suffix in ('.pak','.utoc','.ucas')}
        self.assertEqual(set(plan.curtain_bundle_755(LAB)), names)
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            manifest = root/folder/'upper-fall/bundle/files.json'
            manifest.parent.mkdir(parents=True)
            manifest.write_bytes((LAB/folder/'mid-tie/bundle/files.json').read_bytes())
            with self.assertRaises(ValueError):
                plan.curtain_bundle_755(root)

    def test_752_cowl_satin_identity(self):
        # Both iterations contain a working nose. Only the photographed satin finish was accepted.
        directory = Path('Automation/Evidence/NoseCowl752')
        expected = {'WayfarerCandidate/Content/Paks/zzzzzzC03NoseCowl752Satin_752_P'+ext
                    for ext in ('.pak','.utoc','.ucas')}
        self.assertEqual(set(plan.cowl_bundle_752(LAB)), expected)
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            manifest = root/directory/'satin/bundle/files.json'
            manifest.parent.mkdir(parents=True)
            manifest.write_bytes((LAB/directory/'bundle/files.json').read_bytes())
            with self.assertRaises(ValueError):
                plan.cowl_bundle_752(root)

    def test_real_build_install_and_zip_call_gate_before_work(self):
        # Run the real entry function bodies with only OS/build work stubbed.
        # Each must reach the policy gate before cooking, replacing or archiving.
        class StopAtGate(Exception):pass
        reached=[]
        def stop(*args):reached.append(True);raise StopAtGate()
        fake=types.ModuleType('Workflow.acceptance');fake.freeze=stop;fake.verify=stop
        parent=types.ModuleType('Workflow');parent.__path__=[];parent.acceptance=fake
        def function(rel,name,namespace):
            tree=ast.parse((LAB/rel).read_text('utf-8-sig'))
            node=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name==name)
            exec(compile(ast.Module(body=[node],type_ignores=[]),rel,'exec'),namespace)
            return namespace[name]
        guard=types.SimpleNamespace(normal_token=lambda _:True,kernel=types.SimpleNamespace(GetCurrentProcess=lambda:0))
        with mock.patch.dict(sys.modules,{'Workflow':parent,'Workflow.acceptance':fake,'acceptance':fake}),mock.patch.object(sys,'path',sys.path.copy()):
            build=function('Tools/UI298/release.py','build',dict(playable=types.SimpleNamespace(guard=guard),
                DEST=types.SimpleNamespace(exists=lambda:False),OUT=Path('synthetic')))
            with self.assertRaises(StopAtGate):build(999)
            install=function('Tools/Flight275/playable.py','install',dict(paths=lambda:None,idle=lambda:None,
                sys=sys,LAB=LAB,OUT=Path('synthetic'),write=lambda *a:None))
            with self.assertRaises(StopAtGate):install(998,999)
            package=function('Tools/Workflow/share.py','package',dict(Path=Path,BUILDS=Path('synthetic'),
                safe=lambda p,r:p,load=lambda p:dict(root='synthetic',purpose='standalone-playable-preview',testOnly=False,version=999)))
            with self.assertRaises(StopAtGate):package(Path('synthetic/static.json'),999)
        self.assertEqual(len(reached),3)

    def test_local_ui_release(self):
        p=plan.select(['Private/WayfarerPracticeHUD393.inl'],True,surfaces=3)
        self.assertEqual(set(p['requiredChecks']),{'focused-native','affected-client-720','affected-client-1080','normal-entry'})
        self.assertEqual(p['captureBudget'],{'720':9,'1080':9})
        self.assertNotIn('cross-process-freight',p['suites'])

    def test_documents_and_workflow(self):
        for name in ('Docs/验收.md','Docs/ArtContracts/test.json','Tools/Workflow/plan.py'):
            p=plan.select([name]);self.assertFalse(p['gameBuildRequired'])
            self.assertTrue(all(v=='cpu' for v in p['requiredChecks'].values()))
            self.assertEqual(sum(p['captureBudget'].values()),0)

    def test_transactions(self):
        p=plan.select(['WayfarerEconomy.cpp'],True)
        self.assertIn('transaction-recovery',p['requiredChecks'])
        self.assertNotIn('flight-handoff',p['requiredChecks'])

    def test_navigation(self):
        p=plan.select(['WayfarerFlight.cpp'],True)
        self.assertIn('flight-handoff',p['requiredChecks'])
        self.assertNotIn('cross-process-freight',p['requiredChecks'])
        self.assertEqual(plan.classify('Content/Meshes/SM_Test.uasset'),'navigation')
        self.assertEqual(plan.classify('Content/Materials/MI_Test.uasset'),'visual')

    def test_full_for_core_unknown_and_milestone(self):
        for name in ('WayfarerSaveStore.cpp','WayfarerDomain.cpp','Content/Unknown.uasset','Config/Runtime.txt','unknown.cpp'):
            self.assertIn('cross-process-freight',plan.select([name],True)['requiredChecks'])
        self.assertTrue(plan.select(['WayfarerPracticeHUD.inl'],milestone=True)['fullRegression'])

    def test_union_and_additive_impacts(self):
        p=plan.select(['WayfarerHUD.cpp','WayfarerEconomy.cpp'],impacts=['navigation'])
        self.assertTrue({'transaction-recovery','flight-handoff','affected-client-720'}<=set(p['requiredChecks']))
        self.assertTrue(plan.select(['unknown.cpp'],impacts=['ui'])['fullRegression'])

    def test_no_duplicate_stability(self):
        self.assertEqual(plan.stability_commands(['WayfarerSaveStore.cpp'],True),['Tools/Run-Headless.ps1 -Task VerifyClient'])
        self.assertEqual(plan.stability_commands(['WayfarerPracticeHUD.inl'],True),[])

    def test_bad_requests(self):
        for fn in (lambda:plan.select([],True),lambda:plan.select(['HUD.cpp'],True,True),
                   lambda:plan.select(['HUD.cpp'],surfaces=5),lambda:plan.select(['HUD.cpp'],impacts=['skip'])):
            with self.assertRaises(ValueError):fn()

class ReleaseGate(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory(prefix='policy-test-',dir=LAB/'Automation/Evidence/Review394')
        self.root=Path(self.temp.name);self.out=self.root/'Automation/Evidence/test'
        self.out.mkdir(parents=True);(self.root/'Config').mkdir()
        self.src=self.root/plan.SOURCE/'WayfarerRuntime/Private/WayfarerHUD.cpp'
        self.src.parent.mkdir(parents=True);self.src.write_text('old',encoding='utf8')
        self.base=self.out/'base.json';write(self.base,{'sourceHashes':plan.source_hashes(self.root)})
        self.src.write_text('new',encoding='utf8')
        self.p=plan.create([self.src],task='MAIN999',publish=True,baseline=self.base,
            scope_review='Synthetic UI change; no assets, config or save changes.',root=self.root)
        write(self.out/'acceptance-plan.json',self.p)
        self.captures=[{'height':h,'state':'running'} for h in (720,1080)]
        write(self.out/'capture-plan.json',self.captures);gate.freeze(self.out,999,self.root)
        self.exe=self.root/'Builds/test/client.exe';self.exe.parent.mkdir(parents=True);self.exe.write_bytes(b'SYNTHETIC-NOT-EXECUTABLE')
        self.sha=digest(self.exe)
        write(self.out/'static.json',{'version':999,'sourceHashes':self.p['sourceHashes'],'exe':str(self.exe)})
        write(self.out/'plan.json',dict(version=999,hostRestored=True,testOnly=False,normalExecutableSHA=self.sha,
            acceptancePlanSHA256=digest(self.out/'acceptance-plan.json')))
        self.a={'planSHA256':digest(self.out/'acceptance-plan.json'),'checks':{},'visualReview':str(self.out/'visual.json')}
        for name,kind in self.p['requiredChecks'].items():
            h=720 if name.endswith('720') else 1080
            receipt=self.out/(name+'.json')
            r=dict(passed=True,casePassed=True,sourceHashes=self.p['sourceHashes'],sha256=self.sha,pid=None,
                personalSaveAccessed=False,osInput=False,nativeWindows=0,resolution=[1280 if h==720 else 1920,h],output=str(self.out/f'raw{h}'))
            write(receipt,r)
            self.a['checks'][name]={'receipt':str(receipt),'sha256':digest(receipt),'assertions':['/casePassed']}
        self.images=[]
        for h in (720,1080):
            img=self.out/f'raw{h}/frame.png';img.parent.mkdir()
            # Only header/dimension gate is being tested; not a rendered screenshot.
            img.write_bytes(b'\x89PNG\r\n\x1a\n'+b'\0'*8+struct.pack('>II',1280 if h==720 else 1920,h))
            self.images.append(dict(height=h,state='running',path=str(img),sha256=digest(img),
                sourceReceipt=str(self.out/f'affected-client-{h}.json')))
        write(self.out/'visual.json',dict(passed=True,sha256=self.sha,images=self.images))
        self.save_acceptance()

    def tearDown(self):self.temp.cleanup()
    def save_acceptance(self):write(self.out/'acceptance.json',self.a)
    def verify(self):return gate.verify(self.out,999,self.root)
    def change_receipt(self,name,changes):
        p=Path(self.a['checks'][name]['receipt']);r=json.loads(p.read_text('utf8'));r.update(changes);write(p,r)
        self.a['checks'][name]['sha256']=digest(p);self.save_acceptance()

    def test_complete_and_reuse(self):
        self.assertEqual(self.verify(),self.verify())
        self.assertEqual(self.verify()['captures'],2)

    def test_missing_check(self):
        del self.a['checks']['normal-entry'];self.save_acceptance()
        with self.assertRaises(ValueError):self.verify()

    def test_old_client(self):
        self.change_receipt('normal-entry',{'sha256':'old'})
        with self.assertRaises(ValueError):self.verify()

    def test_unfinished_run(self):
        self.change_receipt('normal-entry',{'pid':42})
        with self.assertRaises(ValueError):self.verify()

    def test_unsafe_run(self):
        self.change_receipt('normal-entry',{'osInput':True})
        with self.assertRaises(ValueError):self.verify()

    def test_failed_assertion(self):
        self.change_receipt('normal-entry',{'casePassed':False})
        with self.assertRaises(ValueError):self.verify()

    def test_source_changed(self):
        self.src.write_text('later',encoding='utf8')
        with self.assertRaises(ValueError):self.verify()

    def test_policy_tampered(self):
        p=copy.deepcopy(self.p);del p['requiredChecks']['normal-entry'];write(self.out/'acceptance-plan.json',p)
        with self.assertRaises(ValueError):self.verify()

    def test_image_changed(self):
        Path(self.images[0]['path']).write_bytes(b'changed')
        with self.assertRaises(ValueError):self.verify()

    def test_too_many_captures(self):
        write(self.out/'capture-plan.json',[{'height':720,'state':str(i)} for i in range(4)])
        with self.assertRaises(ValueError):gate.validate_plan(self.out,999,self.root)

    def test_unreviewed_extra_capture(self):
        (self.out/'raw720/extra.png').write_bytes(b'extra')
        with self.assertRaises(ValueError):self.verify()

    def test_reuse_one_run_for_two_checks(self):
        self.a['checks']['normal-entry']=copy.deepcopy(self.a['checks']['affected-client-1080'])
        self.save_acceptance()
        self.assertEqual(self.verify()['uniqueReceipts'],3)

    def test_unlisted_source(self):
        extra=self.src.with_name('WayfarerSaveStore.cpp');extra.write_text('changed',encoding='utf8')
        with self.assertRaises(ValueError):
            plan.create([self.src],task='MAIN999',publish=True,baseline=self.base,scope_review='UI',root=self.root)

    def test_missing_file_and_protected_path(self):
        for n in ('absent.cpp','PlayerData/anything'):
            with self.assertRaises(ValueError):plan.create([n],task='MAIN999',root=self.root)

if __name__=='__main__':
    suite=unittest.defaultTestLoader.loadTestsFromModule(__import__(__name__))
    result=unittest.TextTestRunner(verbosity=2).run(suite)
    write(LAB/'Automation/Evidence/Review394/policy-tests.json',dict(passed=result.wasSuccessful(),
        tests=result.testsRun,failures=len(result.failures),errors=len(result.errors),
        syntheticOnly=True,unrealRun=False,gpuRun=False,personalSaveAccessed=False))
    raise SystemExit(0 if result.wasSuccessful() else 1)
