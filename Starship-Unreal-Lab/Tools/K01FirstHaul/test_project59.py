"""The UE 5.9 build entry against compilers that stop halfway, lie or fail. Under a minute, no engine, no real work root.

A stand-in takes the place of UnrealBuildTool: the real child process, command line, log and receipt code run,
only the program it "links" is small. That program carries what a real one carries: its version number, the
observer mark, and here also the fingerprint of the 488 sources it was made from.
"""
import contextlib, hashlib, io, json, os, sys, tempfile, unittest
from pathlib import Path
from unittest.mock import patch
sys.path.append(str(Path(__file__).resolve().parent))
import project59 as entry

STAND_IN = r'''
import hashlib,json,os,sys
from pathlib import Path
log=next(a[5:] for a in sys.argv if a.startswith('-log='))
host=Path(next(a[9:] for a in sys.argv if a.startswith('-Project='))).parent
how=(host/'how.txt').read_text()
with (host/'starts.txt').open('a') as f:f.write(how+'\n')
def say(*lines):
    for l in lines:print(l,flush=True)
say('Log file: '+log)
Path(log).write_text('Log started\n')
if how=='stopped while waiting':os._exit(0)
src=host/'Plugins/WayfarerRuntime/Source'
exe=host/'Binaries/Win64/WayfarerCandidate-Win64-Shipping.exe'
exe.parent.mkdir(parents=True,exist_ok=True)
say('Building WayfarerCandidate...','[1/3] Compile [x64] WayfarerClientHUD.cpp [NoUba]')
if how=='stopped while compiling':os._exit(0)
if how=='compile error':
    say('error C2065','','Result: Failed (OtherCompilationError)');sys.exit(6)
number,observer=json.loads((src/'WayfarerRuntime.cpp').read_text())
if how=='wrong twin':observer=not observer
if how=='wrong version':number='crossing%d'%(int(number[8:])-1)
if how=='source edited meanwhile':(src/'f001.cpp').write_text('edited')
if how!='links nothing':
    names=sorted(p.name for p in src.iterdir())
    made=hashlib.sha256(b''.join((src/n).read_bytes() for n in names)).hexdigest()
    exe.write_bytes(b'\0'*(2**24)+(number+'\0'+('FirstHaulTest\0' if observer else '')).encode('utf-16le')+made.encode())
say('[2/3] Link [x64] '+exe.name+' [NoUba]')
if how=='stopped after the link':os._exit(0)
exe.with_suffix('.target').write_text(json.dumps(dict(Configuration='Shipping',Platform='Win64',
    Version=dict(MajorVersion=5,MinorVersion=9,PatchVersion=0,Changelist=1))))
say('[3/3] WriteMetadata '+exe.stem+'.target [NoUba]','Output binary: '+str(exe),'','Result: Succeeded')
'''
SPEC = dict(root='engine', version=dict(MajorVersion=5, MinorVersion=9, PatchVersion=0, Changelist=1), tools={})
NAME = Path(entry.EXE).name
UNFINISHED = ('stopped while waiting', 'stopped while compiling', 'stopped after the link')


def sha(data):
    return hashlib.sha256(data).hexdigest()


class Entry(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory(prefix='build59-', ignore_cleanup_errors=True)
        self.addCleanup(folder.cleanup)
        work = Path(folder.name).resolve()
        self.host, self.out = work / 'ZGFirstHaul59', work / 'evidence'
        self.source, self.how, self.text = self.host / entry.PLUGIN / 'Source', 'normal', 'first'
        self.source.mkdir(parents=True)
        (work / 'UnrealBuildTool.dll').write_text(STAND_IN, 'utf8')
        entry.store(self.out / 'H86-private.json', dict(hashes={entry.EXE: ''}))
        tools = dict(dotnet=Path(sys.executable), ubt=work / 'UnrealBuildTool.dll')
        changes = dict(TEMP=work, HOST=self.host, OUT=self.out, REL=self.out / 'ue59', PROJECT=self.host / 'WayfarerCandidate.uproject',
                       prepare=self.prepare, discover=lambda: (tools, SPEC), ordinary=lambda: None,
                       public_compile=lambda: ('-CompilerArguments=none', 'none'), reserve=lambda *a, **k: contextlib.nullcontext())
        for name, value in changes.items():
            p = patch.object(entry, name, value)
            p.start()
            self.addCleanup(p.stop)
        # run() took its default folders from the real work root when it was defined.
        for name, value in dict(__defaults__=(self.host,), __kwdefaults__=dict(env=None, deadline=60, logroot=self.out)).items():
            p = patch.object(entry.run, name, value)
            p.start()
            self.addCleanup(p.stop)

    def prepare(self, version, twin):
        """In place of the assembler: 488 sources, the number and the observer mark among them."""
        files = {f'f{i:03d}.cpp': f'{version} {i}' for i in range(485)}
        overlays = ['WayfarerRuntime.cpp', 'WayfarerGameRuntime.cpp', 'WayfarerClientHUD.cpp']
        files.update({k: json.dumps([version, twin]) for k in overlays})
        files['f000.cpp'] = self.text
        for name, text in files.items():
            (self.source / name).write_text(text)
        inputs = {n: sha(t.encode()) for n, t in files.items()}
        target = self.out / (version + ('-fixture' if twin else '-play'))
        target.mkdir(parents=True, exist_ok=True)
        player = inputs | {k: sha(json.dumps([version, False]).encode()) for k in overlays}
        return target, dict(version=version, observer=twin, inputs=inputs, playerInputs=player, template={},
                            targetEngine='5.9', gameSourceHash=sha(repr(sorted(player.items())).encode()), diffProof={})

    def build(self, version, twin=False, how='normal'):
        """Run the entry. Returns whether a compiler was started."""
        starts = self.host / 'starts.txt'
        (self.host / 'how.txt').write_text(how)
        before = starts.read_text() if starts.exists() else ''
        self.said = io.StringIO()
        with contextlib.redirect_stdout(self.said):
            entry.build(version, twin)
        return (starts.read_text() if starts.exists() else '') != before

    def refused(self, version, twin=False, how='normal'):
        with self.assertRaises((ValueError, RuntimeError)):
            self.build(version, twin, how)
        self.no_receipt(version, twin)

    def at(self, version, twin=False):
        return self.out / (version + ('-fixture' if twin else '-play'))

    def no_receipt(self, version, twin=False):
        self.assertEqual([], [n for n in ('build.json', 'inputs.json') if (self.at(version, twin) / n).exists()])

    def good(self, version, twin=False):
        """The receipts name 488 inputs, and the program next to them was made from exactly these."""
        d = self.at(version, twin)
        rec, info, program = entry.load(d / 'build.json'), entry.load(d / 'inputs.json'), (d / NAME).read_bytes()
        self.assertEqual(488, len(info['inputs']))
        self.assertEqual(info['inputs'], rec['certificate']['inputs'])
        self.assertEqual({sha(program)}, {rec['sha256'], info['exe']})
        self.assertEqual((version + '\0').encode('utf-16le') in program, True)
        self.assertEqual('FirstHaulTest'.encode('utf-16le') in program, twin)
        self.prepare(version, twin)
        self.assertEqual(sha(b''.join((self.source / n).read_bytes() for n in sorted(info['inputs']))), program[-64:].decode())
        return info['exe']

    def aside(self, version, twin=False):
        return sorted((p for p in self.at(version, twin).iterdir() if p.is_dir()), key=lambda p: p.stat().st_ctime_ns)

    # -- what has to be stopped

    def test_exit_zero_without_result(self):
        """T0042: 438-fixture was built, then the compiler of 439-play stopped while it waited, exit code 0."""
        for how in UNFINISHED:
            with self.subTest(how=how):
                self.build('crossing438', True)
                self.refused('crossing439', how=how)
                kept = self.aside('crossing439')[-1]
                self.assertIn('Log file:', (kept / 'compiler-output.log').read_text())
                self.assertIn('did not finish', entry.load(kept / 'why.json')['reason'])
                self.good('crossing438', True)

    def test_leftover_program(self):
        """The compiler reports success, but the program in the work root is still the last one."""
        self.build('crossing438')
        self.refused('crossing439', how='links nothing')

    def test_player_and_observer_mixed_up(self):
        self.refused('crossing439', False, 'wrong twin')
        self.refused('crossing439', True, 'wrong twin')

    def test_program_of_another_version(self):
        self.refused('crossing439', how='wrong version')

    def test_source_edited_during_the_compile(self):
        self.refused('crossing439', how='source edited meanwhile')

    def test_false_receipt_is_not_a_cache(self):
        """Exactly what the entry wrote on 2026-12-30: every hash agrees, the program is the observer of 438."""
        self.build('crossing438', True)
        old = (self.at('crossing438', True) / NAME).read_bytes()
        target, info = self.prepare('crossing439', False)
        log = b'Log file: ' + str(target / 'ubt.log').encode('gbk', 'replace') + b'\r\n'
        (target / 'compiler-output.log').write_bytes(log)
        (target / NAME).write_bytes(old)
        made = dict(engine=SPEC, template={}, inputs=info['inputs'], observer=False, relativeDebugPaths='none')
        entry.store(target / 'build.json', dict(binary=NAME, sha256=sha(old), certificate=made, configuration='Shipping',
                                                ubt=dict(exit=0, seconds=434.72, output=sha(log)), diffProof={}))
        entry.store(target / 'inputs.json', dict(info, engine=SPEC, exe=sha(old)))
        self.assertTrue(self.build('crossing439'), 'the false receipt was taken for a cache')
        self.good('crossing439')

    def test_damaged_caches(self):
        def swap(name, change):
            f = self.at('crossing439') / name
            f.write_bytes(change(f.read_bytes()))
        other = lambda key, value: lambda b: json.dumps(dict(json.loads(b), **{key: value})).encode()
        cases = {'log of another run': ('compiler-output.log', lambda b: b.replace(b'Succeeded', b'Failed (X)')),
                 'program exchanged': (NAME, lambda b: b[:-1] + b'x'),
                 'hash in one receipt only': ('build.json', other('sha256', '0' * 64)),
                 'receipt of the observer': ('inputs.json', other('observer', True)),
                 'receipt of another version': ('inputs.json', other('version', 'crossing438')),
                 'cut off receipt': ('build.json', lambda b: b[:200]),
                 'second receipt gone': ('inputs.json', None), 'first receipt gone': ('build.json', None)}
        for name, (file, change) in cases.items():
            with self.subTest(name):
                self.build('crossing439')
                if change:
                    swap(file, change)
                else:
                    (self.at('crossing439') / file).unlink()
                self.assertTrue(self.build('crossing439'), name + ' was taken for a cache')
                self.good('crossing439')

    def test_unfinished_rebuild_takes_the_old_receipt_away(self):
        """439 was built, its sources change, the compiler stops: the receipt of the old sources must not stay in place."""
        self.build('crossing439')
        self.text = 'second'
        self.refused('crossing439', how='stopped while waiting')

    def test_editor_target_too(self):
        """author59 compiles the editor module through the same run(). Other tools have no result line."""
        (self.host / 'how.txt').write_text('stopped while waiting')
        ubt = [sys.executable, self.host.parent / 'UnrealBuildTool.dll', '-Project=' + str(entry.PROJECT), '-log=' + str(self.host / 'e.log')]
        with contextlib.redirect_stdout(io.StringIO()):
            with self.assertRaises(ValueError):
                entry.run('compile-editor', ubt)
            self.assertEqual(0, entry.run('other-tool', [sys.executable, '-c', 'print("no result line")'])['exit'])

    # -- what has to go on working

    def test_normal_build(self):
        for twin in (False, True):
            self.assertTrue(self.build('crossing439', twin))
            self.good('crossing439', twin)
        self.assertEqual([], self.aside('crossing439'))

    def test_same_inputs_need_no_compiler(self):
        self.build('crossing439')
        first = self.good('crossing439')
        self.assertFalse(self.build('crossing439'))
        self.assertIn('verified cached ' + first, self.said.getvalue())
        self.assertEqual(first, self.good('crossing439'))

    def test_same_inputs_after_the_twin(self):
        """The twin was built in between. The program is reused and the work root holds it again, as a cook needs it."""
        self.build('crossing439')
        first = self.good('crossing439')
        self.build('crossing439', True)
        self.assertFalse(self.build('crossing439'), 'compiled again for nothing')
        self.assertEqual(first, sha((self.host / 'Binaries/Win64' / NAME).read_bytes()))

    def test_emptied_work_root(self):
        """Without its .target file a cook could not be staged, so the program is built again."""
        self.build('crossing439')
        (self.host / 'Binaries/Win64' / NAME).with_suffix('.target').unlink()
        self.assertTrue(self.build('crossing439'))
        self.good('crossing439')

    def test_entry_itself_killed(self):
        """Then nobody wrote a failure note, there is only a log. The next run keeps that log and builds."""
        target, _ = self.prepare('crossing439', False)
        (target / 'compiler-output.log').write_text('Log file: first try')
        self.assertTrue(self.build('crossing439'))
        self.good('crossing439')
        self.assertEqual('Log file: first try', (self.aside('crossing439')[0] / 'compiler-output.log').read_text())

    def test_changed_inputs_are_compiled(self):
        self.build('crossing439')
        first = self.good('crossing439')
        self.text = 'second'
        self.assertTrue(self.build('crossing439'))
        self.assertNotEqual(first, self.good('crossing439'))

    def test_retry_after_failures(self):
        self.build('crossing438', True)
        for how in ('stopped while waiting', 'stopped after the link', 'compile error'):
            self.refused('crossing439', how=how)
        self.assertTrue(self.build('crossing439'))
        self.good('crossing439')
        self.assertFalse(self.build('crossing439'))
        self.assertEqual(3, len(self.aside('crossing439')))

    def test_failure_leaves_other_programs_reusable(self):
        self.build('crossing438')
        first = self.good('crossing438')
        self.refused('crossing439', how='stopped while compiling')
        self.assertFalse(self.build('crossing438'), 'a valid program was lost')
        self.assertEqual(first, self.good('crossing438'))


    def test_agreeing_receipts_can_still_be_wrong(self):
        tag = 'crossing439'
        self.build(tag)
        root = self.at(tag)
        self.good(tag)
        pristine = {k: (root / (k + '.json')).read_bytes() for k in ('build', 'inputs')}
        for case in ('exit', 'configuration', 'exe alias', '487 rows', 'source stamp', 'production hash',
                     'target template', 'target engine', 'diff', 'duplicate result', 'another directory',
                     'not a link', 'result before link'):
            with self.subTest(case):
                record, info = (json.loads(pristine[k]) for k in ('build', 'inputs'))
                trail = root / 'compiler-output.log'
                initial = trail.read_bytes()
                if case == 'exit': record['ubt']['exit'] = 7
                elif case == 'configuration': record['configuration'] = 'Development'
                elif case == 'exe alias': record['binary'] = './' + NAME
                elif case == '487 rows':
                    for src in (info['inputs'], info['playerInputs'], record['certificate']['inputs']):
                        del src['f001.cpp']
                elif case == 'source stamp': info['gameSourceHash'] = '2' * 64
                elif case == 'production hash':
                    info['playerInputs']['f001.cpp'] = '0' * 64
                    info['gameSourceHash'] = sha(repr(sorted(info['playerInputs'].items())).encode())
                elif case == 'target template': info['template'] = {'another': 'template'}
                elif case == 'target engine': info['engine']['version']['Changelist'] += 1
                elif case == 'diff': info['diffProof'] = {'a': 1}
                else:
                    if case == 'duplicate result': data = initial + b'Result: Failed\n'
                    elif case == 'another directory': data = initial.replace(b'crossing439-play', b'other-crossing439-play')
                    elif case == 'not a link': data = initial.replace(NAME.encode() + b' [', NAME.encode() + b'.tmp [')
                    else: data = b'Result: Succeeded\n' + initial.replace(b'Result: Succeeded', b'')
                    self.assertNotEqual(initial, data)
                    trail.write_bytes(data)
                    record['ubt']['output'] = sha(data)
                entry.store(root / 'build.json', record)
                entry.store(root / 'inputs.json', info)
                try:
                    with self.assertRaises(ValueError, msg=case):
                        entry.proven(tag, False)
                finally:
                    trail.write_bytes(initial)
                    for key, raw in pristine.items():
                        (root / (key + '.json')).write_bytes(raw)

    def test_structurally_invalid_cache_is_retired(self):
        tag = 'crossing439'
        self.build(tag)
        d = self.at(tag)
        for key, value in (('build', []), ('inputs', 3), ('build', {'certificate': None})):
            with self.subTest(key=key):
                entry.store(d / (key + '.json'), value)
                self.assertTrue(self.build(tag))
                self.good(tag)

    def test_corrupt_host_target(self):
        self.build('crossing439')
        dest = (self.host / 'Binaries/Win64' / NAME).with_suffix('.target')
        meta = entry.load(dest)
        meta['Version']['Changelist'] += 1
        entry.store(dest, meta)
        self.assertTrue(self.build('crossing439'))
        self.good('crossing439')
        self.assertEqual(SPEC['version'], entry.load(dest)['Version'])

    def test_state_is_complete_before_receipt_published(self):
        saved = entry.store
        published = []
        def observe(file, data):
            if file.name == 'build.json':
                published.append((file.with_name('inputs.json').is_file(), file.with_name(NAME).is_file()))
            return saved(file, data)
        with patch.object(entry, 'store', observe):
            self.build('crossing439')
        self.assertEqual([(True, True)], published)


if __name__ == '__main__':
    unittest.main()
