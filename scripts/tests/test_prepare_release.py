import importlib.util
import json
import struct
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest.mock import patch

SCRIPTS = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SCRIPTS))
spec = importlib.util.spec_from_file_location('prepare_release', SCRIPTS / 'prepare-release.py')
release = importlib.util.module_from_spec(spec)
spec.loader.exec_module(release)


class ReleaseCompletenessTests(unittest.TestCase):
    def make_project(self, root):
        (root / 'config').mkdir()
        (root / 'config/client.json').write_text(json.dumps({'version': '9.0.0', 'full_app_name': 'CFLink', 'qs_app_name': 'CFLinkQS'}))
        (root / 'dist/windows').mkdir(parents=True)
        for name in ('CFLink-9.0.0-install.exe', 'CFLinkQS-9.0.0.exe', 'CFLinkQS-9.0.0-x86.exe'):
            data = bytearray(128)
            data[:2] = b'MZ'
            struct.pack_into('<I', data, 0x3c, 64)
            data[64:68] = b'PE\0\0'
            struct.pack_into('<H', data, 68, 0x14c if '-x86' in name else 0x8664)
            (root / 'dist/windows' / name).write_bytes(data)
        for name in ('cflink-1.0.2-arm64.dmg', 'cflinkqs-1.0.2-arm64.dmg'):
            (root / 'dist/windows' / name).write_bytes(b'test-dmg')
        for name in ('CFLink-9.0.0-source.zip', 'CFLink-9.0.0-qs-x86-source.zip', 'CFLink-1.0.2-source.zip'):
            with zipfile.ZipFile(root / 'dist' / name, 'w') as z:
                z.writestr('cf-link/config/client.json', '{}')

    def test_missing_x86_refuses_release_even_with_other_packages_present(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            self.make_project(root)
            (root / 'dist/windows/CFLinkQS-9.0.0-x86.exe').unlink()
            with patch.object(release, 'ROOT', root), patch.object(sys, 'argv', ['prepare-release.py', '--check-only']):
                with self.assertRaisesRegex(SystemExit, 'CFLinkQS-9.0.0-x86.exe'):
                    release.main()

    def test_x64_cannot_be_renamed_as_the_x86_package(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            self.make_project(root)
            (root / 'dist/windows/CFLinkQS-9.0.0-x86.exe').write_bytes((root / 'dist/windows/CFLinkQS-9.0.0.exe').read_bytes())
            with patch.object(release, 'ROOT', root), patch.object(sys, 'argv', ['prepare-release.py', '--check-only']):
                with self.assertRaisesRegex(SystemExit, 'Incorrect Windows architecture: CFLink-Windows-QS-x86.exe'):
                    release.main()

    def test_binaries_and_sources_without_bundle_verification_cannot_be_released(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            self.make_project(root)
            with patch.object(release, 'ROOT', root), patch.object(sys, 'argv', ['prepare-release.py', '--check-only']):
                with self.assertRaisesRegex(ValueError, 'bundle verification manifest'):
                    release.main()


if __name__ == '__main__':
    unittest.main()
