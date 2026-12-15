"""Record the exact assembled client files before creating the portable package."""
import argparse
import hashlib
import json
import os
import struct
import subprocess
from pathlib import Path
from bundle_integrity import verify_bundle

ROOT = Path(__file__).resolve().parents[1]
parser = argparse.ArgumentParser()
parser.add_argument('variant', choices=['full', 'qs', 'qs-x86'])
args = parser.parse_args()
config = json.loads((ROOT / 'config/client.json').read_text(encoding='utf-8'))
folder = ROOT / 'dist/windows' / args.variant
profile = 'full' if args.variant == 'full' else 'qs'
architecture = 'x86' if args.variant == 'qs-x86' else 'x64'
exe = folder / (config[profile + '_app_name'] + '.exe')
data = exe.read_bytes()
pe = struct.unpack_from('<I', data, 0x3c)[0]
if data[:2] != b'MZ' or struct.unpack_from('<H', data, pe + 4)[0] != (0x14c if architecture == 'x86' else 0x8664):
    raise SystemExit('Incorrect bundle executable architecture')
result = subprocess.run([str(exe), '--version'], capture_output=True, text=True, timeout=20)
if result.returncode != 0 or result.stdout.strip() != config['upstream_tag']:
    raise SystemExit('Actual native base does not match the declared RustDesk version')
environment = dict(os.environ, CF_BUNDLE_EXE=str(exe))
version = subprocess.run(['powershell.exe', '-NoProfile', '-Command',
    "$v=[Diagnostics.FileVersionInfo]::GetVersionInfo($env:CF_BUNDLE_EXE); '{0}.{1}.{2}' -f $v.FileMajorPart,$v.FileMinorPart,$v.FileBuildPart"],
    env=environment, capture_output=True, text=True, timeout=20)
if version.returncode != 0 or version.stdout.strip() != config['version']:
    raise SystemExit('Executable customization version does not match the requested bundle')
legal = folder / 'data/flutter_assets/assets/cf_legal.json'
if legal.is_file():
    metadata = json.loads(legal.read_text(encoding='utf-8'))
    if metadata.get('version') != config['version'] or metadata.get('base') != config['upstream_tag']:
        raise SystemExit('Interface metadata does not match the executable version')
marker = folder / 'cf_bundle_manifest.json'
files = {}
for path in sorted(folder.rglob('*')):
    if path.is_symlink():
        raise SystemExit('Bundle contains a symbolic link')
    if path.is_file() and path != marker:
        files[path.relative_to(folder).as_posix()] = hashlib.sha256(path.read_bytes()).hexdigest()
marker.write_text(json.dumps({'format': 1, 'version': config['version'], 'profile': profile,
                             'architecture': architecture, 'files': files}, indent=2) + '\n', encoding='utf-8')
verify_bundle(folder, config['version'], profile, architecture, exe.name)
print(f'{args.variant}: sealed {len(files)} files for {config["version"]}')
