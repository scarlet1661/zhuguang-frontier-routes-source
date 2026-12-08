"""Desktop identity regression: a sandbox target is not a changed shortcut."""
import json
import tempfile
import unittest
from pathlib import Path
import versions


class ShortcutIdentityTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.shortcut = self.root / 'desktop.lnk'
        self.shortcut.write_bytes(b'unchanged-installed-shortcut')
        self.exe = self.root / 'Shipping.exe'
        self.exe.write_bytes(b'installed-game')
        self.receipt = self.root / 'desktop-installation.json'
        self.receipt.write_text(json.dumps(dict(executable=str(self.exe), links=[dict(
            path=str(self.shortcut), target=str(self.exe), sha256=versions.digest(self.shortcut))])), encoding='utf8')

    def link(self, target):
        return dict(path=str(self.shortcut), target=str(target))

    def test_nonexistent_sandbox_target_uses_exact_installed_shortcut(self):
        wrong = self.root / 'CodexSandboxOffline' / 'Shipping.exe'
        result = versions.shortcut_identity(self.link(wrong), [self.receipt])
        self.assertEqual(result['target'], str(self.exe))
        self.assertEqual(result['identityMethod'], 'unchanged-installed-shortcut-sha256')

    def test_empty_target_fallback_still_works(self):
        result = versions.shortcut_identity(self.link(''), [self.receipt])
        self.assertEqual(result['target'], str(self.exe))

    def test_changed_link_cannot_be_recovered_from_old_receipt(self):
        self.shortcut.write_bytes(b'user-changed-shortcut')
        observed = self.link(self.root / 'missing.exe')
        self.assertEqual(versions.shortcut_identity(observed, [self.receipt]), observed)

    def test_existing_observed_target_is_not_replaced(self):
        other = self.root / 'another-game.exe'
        other.write_bytes(b'user-selected-target')
        observed = self.link(other)
        self.assertEqual(versions.shortcut_identity(observed, [self.receipt]), observed)

    def test_missing_recorded_program_is_not_accepted(self):
        self.exe.unlink()
        observed = self.link(self.root / 'missing.exe')
        self.assertEqual(versions.shortcut_identity(observed, [self.receipt]), observed)

    def test_same_executable_on_patch_partial_install_and_rollback(self):
        guide=self.root/'guide.txt'
        patch=self.root/'material.pak'
        exe_sha=versions.digest(self.exe)
        guide.write_bytes(b'701')
        original={self.exe.name:exe_sha,guide.name:versions.digest(guide)}
        guide.write_bytes(b'711')
        patch.write_bytes(b'new content')
        updated={**original,guide.name:versions.digest(guide),patch.name:versions.digest(patch)}
        receipts=[]
        for version,manifest in ((711,updated),(701,original)):
            p=self.root/f'{version}.json'
            p.write_text(json.dumps(dict(installed=True,target=str(self.root),hashes=manifest)))
            receipts.append(p)
        def match():
            return versions.installed_game(receipts,self.root,self.exe.name,exe_sha)[1]
        self.assertEqual(match(),receipts[0])
        patch.unlink()
        self.assertIsNone(match())
        guide.write_bytes(b'701')
        self.assertEqual(match(),receipts[1])


if __name__ == '__main__': unittest.main()
