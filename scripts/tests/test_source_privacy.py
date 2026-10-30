import json
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from source_privacy import public_source_bytes, verify_public_zip


class PublicSourcePrivacyTests(unittest.TestCase):
    def test_removes_configuration_credential_preserving_other_settings(self):
        secret = 'test-only-private-credential'
        data = json.dumps({'default_receive_password': secret, 'id_server': 'example.test:21116'}).encode()
        public = json.loads(public_source_bytes('cf-link/config/client.json', data, [secret]))
        self.assertEqual(public['default_receive_password'], '')
        self.assertEqual(public['id_server'], '')
        rust = f'pub const DEFAULT_RECEIVE_PASSWORD: &str = "{secret}";\npub const APP: &str = "Example";\n'.encode()
        output = public_source_bytes('cf-link/upstream/src/cf_link_config.rs', rust, [secret])
        self.assertNotIn(secret.encode(), output)
        self.assertIn(b'pub const APP: &str = "Example";', output)

    def test_unexpected_credential_copy_blocks_export(self):
        with self.assertRaises(ValueError):
            public_source_bytes('cf-link/README.md', b'unexpected-test-secret', ['unexpected-test-secret'])

    def test_server_settings_removed_from_generated_code_docs_and_key(self):
        replacements = {'192.0.2.10': 'server.example.invalid', 'test-public-key': 'PUBLIC_KEY_REQUIRED'}
        doc = public_source_bytes('cf-link/docs/setup.md', b'192.0.2.10:21116 test-public-key', [], replacements)
        self.assertEqual(doc, b'server.example.invalid:21116 PUBLIC_KEY_REQUIRED')
        self.assertEqual(public_source_bytes('cf-link/assets/id_ed25519.pub', b'test-public-key', []), b'')
        rust = b'pub const ID_SERVER: &str = "192.0.2.10:21116";\r\r\npub const PUBLIC_KEY: &str = "test-public-key";\r\n'
        clean = public_source_bytes('cf-link/upstream/src/cf_link_config.rs', rust, [], replacements)
        self.assertNotIn(b'192.0.2.10', clean)
        self.assertNotIn(b'test-public-key', clean)

    def test_archive_check_rejects_other_operational_settings(self):
        with tempfile.TemporaryDirectory() as folder:
            archive = Path(folder) / 'sources.zip'
            for name, data in [('config/client.json', '{"id_server":"example.test"}'),
                               ('assets/id_ed25519.pub', 'another-key'),
                               ('upstream/src/cf_link_config.rs', 'pub const RELAY_SERVER: &str = "relay.test";')]:
                with zipfile.ZipFile(archive, 'w') as z:
                    z.writestr('cf-link/' + name, data)
                with self.assertRaises(ValueError):
                    verify_public_zip(archive, [])

    def test_archive_check_rejects_utf16_copy(self):
        with tempfile.TemporaryDirectory() as folder:
            archive = Path(folder) / 'sources.zip'
            with zipfile.ZipFile(archive, 'w') as z:
                z.writestr('example.txt', 'test-secret'.encode('utf-16-le'))
            with self.assertRaises(ValueError):
                verify_public_zip(archive, ['test-secret'])
            with zipfile.ZipFile(archive, 'w') as z:
                z.writestr('cf-link/config/client.json', '{"default_receive_password":"a-different-secret"}')
            with self.assertRaises(ValueError):
                verify_public_zip(archive, [])


if __name__ == '__main__':
    unittest.main()
