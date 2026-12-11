import importlib.util
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location('sync_platform', ROOT / 'scripts/sync-platform.py')
sync = importlib.util.module_from_spec(spec)
spec.loader.exec_module(sync)


class PlatformSyncTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='platform-sync-test-')
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.git('init', '-q')
        self.git('config', 'user.name', 'Platform Test')
        self.git('config', 'user.email', 'test@example.com')
        self.write('shared.cpp', 'first\nbase\nlast\n')
        self.write('engine.cpp', 'engine base\n')
        self.write('remove.h', 'unchanged\n')
        self.base = self.commit()
        self.policy = {'allowed_paths': ['shared.cpp', 'remove.h', 'new.h'],
                       'allowed_new_prefixes': [], 'allowed_new_extensions': []}
        self.release = {'tag_name': 'v2', 'html_url': 'https://github.com/' + sync.SOURCE + '/releases/tag/v2'}

    def git(self, *args):
        return sync.git(self.root, *args).decode().strip()

    def write(self, name, data):
        (self.root / name).write_text(data)

    def commit(self):
        self.git('add', '.')
        self.git('commit', '-qm', 'Fixture update')
        return self.git('rev-parse', 'HEAD')

    def prepare(self, target):
        return sync.prepare(self.root, self.base, target, self.release, self.policy)

    def test_unbound_edits_survive_clean_merge(self):
        self.write('shared.cpp', 'first\nbase\nplatform fix\n')
        target = self.commit()
        self.git('checkout', '-q', self.base)
        self.write('shared.cpp', 'Unbound fix\nbase\nlast\n')
        self.commit()
        report = self.prepare(target)
        self.assertEqual((self.root / 'shared.cpp').read_text(), 'Unbound fix\nbase\nplatform fix\n')
        self.assertEqual(report['applied_paths'], ['shared.cpp'])
        self.assertEqual(report['conflict_paths'], [])

    def test_conflict_leaves_ours_intact_and_writes_patch(self):
        self.write('shared.cpp', 'first\nplatform\nlast\n')
        target = self.commit()
        self.git('checkout', '-q', self.base)
        self.write('shared.cpp', 'first\nUnbound\nlast\n')
        self.commit()
        report = self.prepare(target)
        self.assertEqual((self.root / 'shared.cpp').read_text(), 'first\nUnbound\nlast\n')
        self.assertEqual(report['conflict_paths'], ['shared.cpp'])
        patch = (self.root / 'platform-update.patch').read_text()
        self.assertIn('+++ b/shared.cpp', patch)
        self.assertNotIn('<<<<<<<', (self.root / 'shared.cpp').read_text())

    def test_engine_and_submodule_pins_are_not_imported(self):
        self.write('engine.cpp', 'new upstream engine\n')
        self.write('.gitmodules', '[submodule "engine"]\n')
        target = self.commit()
        self.git('checkout', '-q', self.base)
        self.write('engine.cpp', 'Unbound engine\n')
        self.commit()
        report = self.prepare(target)
        self.assertEqual((self.root / 'engine.cpp').read_text(), 'Unbound engine\n')
        self.assertFalse((self.root / '.gitmodules').exists())
        self.assertEqual(report['manual_paths'], ['.gitmodules', 'engine.cpp'])

    def test_new_files_and_safe_deletions(self):
        self.write('new.h', 'new utility\n')
        (self.root / 'remove.h').unlink()
        target = self.commit()
        self.git('checkout', '-q', self.base)
        report = self.prepare(target)
        self.assertEqual((self.root / 'new.h').read_text(), 'new utility\n')
        self.assertFalse((self.root / 'remove.h').exists())
        self.assertEqual(set(report['applied_paths']), {'new.h', 'remove.h'})

    def test_upstream_deletion_does_not_delete_custom_file(self):
        (self.root / 'remove.h').unlink()
        target = self.commit()
        self.git('checkout', '-q', self.base)
        self.write('remove.h', 'Unbound custom\n')
        self.commit()
        report = self.prepare(target)
        self.assertEqual((self.root / 'remove.h').read_text(), 'Unbound custom\n')
        self.assertEqual(report['conflict_paths'], ['remove.h'])

    def test_binary_and_symlink_changes_require_review(self):
        (self.root / 'shared.cpp').write_bytes(b'\0binary')
        (self.root / 'new.h').symlink_to('shared.cpp')
        target = self.commit()
        self.git('checkout', '-q', self.base)
        report = self.prepare(target)
        self.assertEqual((self.root / 'shared.cpp').read_text(), 'first\nbase\nlast\n')
        self.assertFalse((self.root / 'new.h').exists())
        self.assertEqual(set(report['manual_paths']), {'shared.cpp', 'new.h'})

    def test_verified_baseline_is_not_rewritten(self):
        self.write('shared.cpp', 'new\n')
        target = self.commit()
        self.git('checkout', '-q', self.base)
        self.write('platform-baseline.json', '{"verified":"unchanged"}\n')
        self.commit()
        self.prepare(target)
        self.assertEqual((self.root / 'platform-baseline.json').read_text(), '{"verified":"unchanged"}\n')

    def test_multiple_merge_conflicts_are_reported(self):
        a = 'a\nx\n' + 'middle\n' * 20 + 'b\nx\n'
        b = 'upstream\nx\n' + 'middle\n' * 20 + 'upstream\nx\n'
        c = 'Unbound\nx\n' + 'middle\n' * 20 + 'Unbound\nx\n'
        self.assertIsNone(sync.merge_text(c, a, b))

    def test_rewritten_upstream_history_is_rejected(self):
        self.git('checkout', '--orphan', 'independent')
        self.write('shared.cpp', 'unrelated\n')
        target = self.commit()
        self.git('checkout', '-q', self.base)
        with self.assertRaisesRegex(ValueError, 'history diverged'):
            self.prepare(target)

    def test_scoped_paths_exclude_assets_identity_and_workflows(self):
        policy = sync.policy_at(ROOT)
        self.assertTrue(sync.selected('soh/ios/NewController.mm', policy))
        for name in ['.github/workflows/example.yml', 'soh/ios/Info.plist.in',
                     'soh/ios/Assets.xcassets/icon.png', 'libultraship', 'AGENTS.md', '../outside.cpp']:
            self.assertFalse(sync.selected(name, policy), name)

    def test_remote_write_guards_reject_wrong_actor_repository_and_names(self):
        context = {'GITHUB_REPOSITORY': sync.DESTINATION,
                   'GITHUB_REPOSITORY_OWNER': 'linkzenic', 'GITHUB_ACTOR': 'linkzenic'}
        for key in context:
            wrong = dict(context, **{key: 'different'})
            with patch.dict(sync.os.environ, wrong, clear=True):
                with self.assertRaises(ValueError):
                    sync.verify_write(self.root, 'platform-updates/1234')
        with patch.dict(sync.os.environ, context, clear=True):
            with patch.object(sync, 'api', return_value={'id': 1, 'full_name': sync.DESTINATION, 'owner': {'login': 'linkzenic'}}):
                with self.assertRaises(ValueError):
                    sync.verify_write(self.root, 'platform-updates/1234')



if __name__ == '__main__':
    unittest.main()
