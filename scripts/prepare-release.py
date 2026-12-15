"""Stage a complete public release; refuse to omit any Windows profile."""
import argparse
import hashlib
import json
import shutil
import struct
from pathlib import Path

from source_privacy import connection_replacements, verify_public_zip
from bundle_integrity import verify_bundle

ROOT = Path(__file__).resolve().parents[1]


def sha256(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--check-only', action='store_true')
    args = parser.parse_args()
    config = json.loads((ROOT / 'config/client.json').read_text(encoding='utf-8'))
    version = config['version']
    full = config.get('full_app_name', 'FRCodeLabs')
    qs = config.get('qs_app_name', f'{full}QS')
    tag = 'v' + version
    # All three Windows binaries and both corresponding sources are mandatory.
    files = [
        (f'windows/{full}-{version}-install.exe', f'{full}-Windows-Full-install.exe', version, 'windows', 'full', 'x64'),
        (f'windows/{qs}-{version}.exe', f'{full}-Windows-QS.exe', version, 'windows', 'qs', 'x64'),
        (f'windows/{qs}-{version}-x86.exe', f'{full}-Windows-QS-x86.exe', version, 'windows', 'qs', 'x86'),
        (f'{full}-{version}-source.zip', f'{full}-{version}-source.zip', version, 'source', None, None),
        (f'{full}-{version}-qs-x86-source.zip', f'{full}-{version}-qs-x86-source.zip', version, 'source', 'qs', 'x86'),
        (f'windows/{full.lower()}-1.0.2-arm64.dmg', f'{full}-macOS-Full-arm64.dmg', '1.0.2', 'macos', 'full', 'arm64'),
        (f'windows/{qs.lower()}-1.0.2-arm64.dmg', f'{full}-macOS-QS-arm64.dmg', '1.0.2', 'macos', 'qs', 'arm64'),
        (f'{full}-1.0.2-source.zip', f'{full}-1.0.2-source.zip', '1.0.2', 'source', None, None),
    ]
    missing = [source for source, *_ in files if not (ROOT / 'dist' / source).is_file()]
    if missing:
        raise SystemExit('Release incomplete; build/export required files: ' + ', '.join(missing))
    forbidden = [config.get('default_receive_password', '')] + list(connection_replacements(config, ROOT))
    entries = []
    for source, name, package_version, platform, profile, architecture in files:
        path = ROOT / 'dist' / source
        if platform == 'source':
            verify_public_zip(path, forbidden)
        if platform == 'windows':
            data = path.read_bytes()
            offset = struct.unpack_from('<I', data, 0x3c)[0]
            if data[:2] != b'MZ' or data[offset:offset+4] != b'PE\0\0':
                raise SystemExit('Invalid Windows binary: ' + name)
            machine = struct.unpack_from('<H', data, offset+4)[0]
            if machine != (0x14c if architecture == 'x86' else 0x8664):
                raise SystemExit('Incorrect Windows architecture: ' + name)
        entries.append({'name': name, 'original_file': source, 'version': package_version,
                        'platform': platform, 'profile': profile, 'architecture': architecture,
                        'bytes': path.stat().st_size, 'sha256': sha256(path)})
    for variant, profile, architecture in [('full', 'full', 'x64'), ('qs', 'qs', 'x64'), ('qs-x86', 'qs', 'x86')]:
        verify_bundle(ROOT / 'dist/windows' / variant, version, profile, architecture,
                      config.get(profile + '_app_name', 'CFLink' if profile == 'full' else 'CFLinkQS') + '.exe')
    if args.check_only:
        print('Complete release verified: Full x64, QS x64, QS x86, macOS and sanitized sources.')
        return
    output = ROOT / 'dist/releases' / version
    output.mkdir(parents=True, exist_ok=True)
    repo = config['update_repository']
    for entry in entries:
        shutil.copy2(ROOT / 'dist' / entry['original_file'], output / entry['name'])
        if sha256(output / entry['name']) != entry['sha256']:
            raise SystemExit('Staged file hash mismatch: ' + entry['name'])
        entry['download_url'] = f"https://github.com/{repo}/releases/download/{tag}/{entry['name']}"
        entry['latest_download_url'] = f"https://github.com/{repo}/releases/latest/download/{entry['name']}"
    manifest = {'product': config['product'], 'company': config['company'], 'version': version,
                'rustdesk_base': config['upstream_tag'], 'release_tag': tag, 'macos_version': '1.0.2',
                'artifacts': entries,
                'source_privacy': 'Operational password, ID/relay addresses and public key omitted from public sources. Application binaries keep their authorized configuration.',
                'verification': {'staging': 'Required Windows profiles, executable architectures, source ZIP CRC/privacy and copied-file SHA-256 checked.',
                                 'windows7': 'QS x86 execution on Windows 7 SP1 still requires user pilot; not validated here.',
                                 'macos': 'Previously supplied 1.0.2 DMGs; not rebuilt on Windows.',
                                 'runtime': 'See release notes for checks actually run; remote session and real installer/UAC require pilot.'}}
    manifest_path = output / 'release-manifest.json'
    manifest_path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False)+'\n', encoding='utf-8')
    sums = [(entry['sha256'], entry['name']) for entry in entries]
    sums.append((sha256(manifest_path), 'release-manifest.json'))
    (output / 'SHA256SUMS.txt').write_text(''.join(f'{value}  {name}\n' for value, name in sums), encoding='utf-8')
    expected = {entry['name'] for entry in entries} | {'release-manifest.json', 'SHA256SUMS.txt'}
    if {path.name for path in output.iterdir()} != expected:
        raise SystemExit('Unexpected file in staging directory; review before publishing.')
    print(f'Complete public release staged in {output}')


if __name__ == '__main__':
    main()
