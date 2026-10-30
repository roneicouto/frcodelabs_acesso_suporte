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
        self.assertEqual(public['id_server'], 'example.test:21116')
        rust = f'pub const DEFAULT_RECEIVE_PASSWORD: &str = "{secret}";\npub const APP: &str = "Example";\n'.encode()
        output = public_source_bytes('cf-link/upstream/src/cf_link_config.rs', rust, [secret])
        self.assertNotIn(secret.encode(), output)
        self.assertIn(b'pub const APP: &str = "Example";', output)

    def test_unexpected_credential_copy_blocks_export(self):
        with self.assertRaises(ValueError):
            public_source_bytes('cf-link/README.md', b'unexpected-test-secret', ['unexpected-test-secret'])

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
