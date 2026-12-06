import importlib.util
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

spec = importlib.util.spec_from_file_location('sync_ui', Path(__file__).with_name('sync-ui.py'))
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


class SyncTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.source = self.root / 'image-wwwroot'
        self.source.mkdir()
        self.destination = self.root / 'persistent-ui'
        self.policy = self.root / 'policy.js'
        self.policy.write_text('window.policy = true;')
        self.release('v1')

    def release(self, version):
        (self.source / 'index.html').write_text(
            f'<html><head><script src="{version}.js"></script></head><body></body></html>')
        (self.source / f'{version}.js').write_text(f'window.version="{version}";')
        (self.source / 'asset-manifest.json').write_text(json.dumps({'main': f'{version}.js'}))

    def sync(self):
        return module.sync(self.source, self.destination, self.policy)

    def test_upstream_upgrade_switches_ui_and_keeps_policy_without_rebuild(self):
        self.assertTrue(self.sync())
        first = (self.destination / 'automatic').resolve()
        self.release('v2')
        self.assertTrue(self.sync())
        current = self.destination / 'automatic'
        self.assertNotEqual(first, current.resolve())
        self.assertIn('v2.js', (current / 'index.html').read_text())
        self.assertEqual((current / 'index.html').read_text().count('slskd-notifications.'), 1)
        self.assertTrue((current / 'v2.js').is_file())
        self.assertEqual(len(list(current.glob('slskd-notifications.*.js'))), 1)

    def test_noop_does_not_republish_or_stack_script_tags(self):
        self.sync()
        original = (self.destination / 'automatic').lstat().st_ino
        self.assertFalse(self.sync())
        self.assertEqual(original, (self.destination / 'automatic').lstat().st_ino)

    def test_policy_update_republishes_without_upstream_version_change(self):
        self.sync()
        previous = (self.destination / 'automatic').resolve()
        self.policy.write_text('window.policy = 2;')
        self.assertTrue(self.sync())
        self.assertNotEqual(previous, (self.destination / 'automatic').resolve())

    def test_unknown_html_format_serves_new_upstream_instead_of_stale_ui(self):
        self.sync()
        (self.source / 'index.html').write_text('<html>unexpected new format</html>')
        self.assertTrue(self.sync())
        self.assertEqual((self.destination / 'automatic/index.html').read_text(),
                         '<html>unexpected new format</html>')

    def test_headless_html_can_inject_at_body_end(self):
        (self.source / 'index.html').write_text('<html><body>new version</body></html>')
        self.sync()
        self.assertIn('slskd-notifications.', (self.destination / 'automatic/index.html').read_text())

    def test_copy_failure_keeps_working_generation_and_cleans_staging(self):
        self.sync()
        previous = (self.destination / 'automatic').resolve()
        self.release('v2')
        with patch.object(module.shutil, 'copytree', side_effect=OSError('interrupted copy')):
            with self.assertRaises(OSError):
                self.sync()
        self.assertEqual(previous, (self.destination / 'automatic').resolve())
        self.assertEqual(list((self.destination / 'generations').glob('.staging-*')), [])

    def test_old_generations_are_bounded(self):
        for version in range(5):
            self.release(f'v{version}')
            self.sync()
        self.assertEqual(len(list((self.destination / 'generations').iterdir())), 3)
        self.assertIn('v4.js', (self.destination / 'automatic/index.html').read_text())

    def test_stopped_app_is_left_alone(self):
        proc = self.root / 'proc'
        proc.mkdir()
        self.assertIsNone(module.find_source(self.root / 'app', proc))

    def test_process_must_use_the_expected_app_config(self):
        app = self.root / 'app'
        app.mkdir()
        (app / 'slskd.yml').write_text('private config')
        proc = self.root / 'proc'
        target = proc / '123'
        (target / 'root/app').mkdir(parents=True)
        (target / 'comm').write_text('slskd\n')
        (target / 'cgroup').write_text('0::/docker-test\n')
        (target / 'root/app/slskd.yml').write_text('different config')
        self.assertIsNone(module.find_source(app, proc))
        (target / 'root/app/slskd.yml').unlink()
        os.link(app / 'slskd.yml', target / 'root/app/slskd.yml')
        self.assertEqual(module.find_source(app, proc), target / 'root/slskd/wwwroot')


if __name__ == '__main__':
    unittest.main()
