import base64
import importlib.util
import json
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SCRIPTS))
from source_privacy import connection_replacements, public_source_bytes, verify_public_zip
spec = importlib.util.spec_from_file_location('migration', SCRIPTS / 'configure-server-migration.py')
migration = importlib.util.module_from_spec(spec)
spec.loader.exec_module(migration)


class ServerMigrationTests(unittest.TestCase):
    def test_import_preserves_old_credentials_and_is_idempotent(self):
        old_key = base64.b64encode(b'o' * 32).decode()
        new_key = base64.b64encode(b'n' * 32).decode()
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / 'config').mkdir()
            (root / 'assets').mkdir()
            key = root / 'assets/id_ed25519.pub'
            key.write_text(old_key)
            config = {'id_server': 'old.example.invalid:21116', 'relay_server': 'old-relay.example.invalid:21117',
                      'public_key_file': 'assets/id_ed25519.pub', 'default_receive_password': 'test-only-password'}
            path = root / 'config/client.json'
            path.write_text(json.dumps(config))
            env = root / '.env.servidor_novo'
            env.write_text(f'servidor_id="new.example.invalid"\nservidor_relay=new-relay.example.invalid\nchave_publica={new_key}\n')
            migration.configure(root, env)
            result = json.loads(path.read_text())
            self.assertEqual(result['legacy_server'], {'id_server': config['id_server'], 'relay_server': config['relay_server'], 'public_key': old_key})
            self.assertEqual(result['id_server'], 'new.example.invalid:21116')
            self.assertEqual(result['default_receive_password'], config['default_receive_password'])
            self.assertEqual(key.read_text().strip(), new_key)
            before = path.read_bytes()
            migration.configure(root, env)
            self.assertEqual(path.read_bytes(), before)
            replacements = connection_replacements(result, root)
            self.assertIn(config['id_server'], replacements)
            self.assertIn(old_key, replacements)
            self.assertIn(new_key, replacements)
            public = json.loads(public_source_bytes('cf-link/config/client.json', path.read_bytes(), [config['default_receive_password']], replacements))
            self.assertTrue(all(value == '' for value in public['legacy_server'].values()))
            env.write_text(f'servidor_id=support.example.invalid\nservidor_relay=support.example.invalid\nchave_publica={new_key}\n')
            with self.assertRaises(ValueError):
                migration.configure(root, env)
            migration.configure(root, env, update_primary=True)
            updated = json.loads(path.read_text())
            self.assertEqual(updated['legacy_server'], result['legacy_server'])
            self.assertEqual(updated['id_server'], 'support.example.invalid:21116')
            self.assertEqual(updated['relay_server'], 'support.example.invalid:21117')
            self.assertEqual(key.read_text().strip(), new_key)
            self.assertEqual(updated['default_receive_password'], config['default_receive_password'])
            before = path.read_bytes()
            env.write_text(f'servidor_id=other.example.invalid\nservidor_relay=other.example.invalid\nchave_publica={old_key}\n')
            with self.assertRaises(ValueError):
                migration.configure(root, env, update_primary=True)
            self.assertEqual(path.read_bytes(), before)

    def test_invalid_endpoints_cannot_add_untrusted_parts(self):
        for value in ['https://server.invalid', 'user:pass@server.invalid', 'host.invalid/path', 'host.invalid?key=x', 'bad host.invalid', 'host.invalid:99999']:
            with self.subTest(value=value), self.assertRaises(ValueError):
                migration.endpoint(value, 21116)

    def test_legacy_generated_constants_are_blank_in_public_sources(self):
        data = b'pub const LEGACY_ID_SERVER: &str = "old.invalid:21116";\npub const LEGACY_PUBLIC_KEY: &str = "fixture-key";\n'
        public = public_source_bytes('cf-link/upstream/src/cf_link_config.rs', data, [])
        self.assertNotIn(b'old.invalid', public)
        self.assertNotIn(b'fixture-key', public)
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'source.zip'
            for name, contents in [('config/client.json', b'{"legacy_server":{"id_server":"old.invalid"}}'),
                                   ('upstream/src/cf_link_config.rs', data), ('.env.servidor_novo', b'example=value')]:
                with zipfile.ZipFile(path, 'w') as archive:
                    archive.writestr('cf-link/' + name, contents)
                with self.assertRaises(ValueError):
                    verify_public_zip(path, [])


if __name__ == '__main__':
    unittest.main()
