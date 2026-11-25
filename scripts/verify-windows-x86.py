"""Check the x86 bundle and ensure existing x64 packages remain unchanged."""
import hashlib
import json
import struct
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
config = json.loads((ROOT / 'config/client.json').read_text(encoding='utf-8'))
bundle = ROOT / 'dist/windows/qs-x86'
wrapper = ROOT / f"dist/windows/{config['qs_app_name']}-{config['version']}-x86.exe"
for path in [wrapper, bundle / (config['qs_app_name'] + '.exe'), bundle / 'sciter.dll']:
    data = path.read_bytes()
    assert data[:2] == b'MZ', path.name
    offset = struct.unpack_from('<I', data, 0x3c)[0]
    assert data[offset:offset+4] == b'PE\0\0'
    assert struct.unpack_from('<H', data, offset+4)[0] == 0x14c, f'{path.name} is not x86'
    assert struct.unpack_from('<H', data, offset+24)[0] == 0x10b, f'{path.name} is not PE32'
    print(f'{path.name}: Windows PE32 / i386 verified')
exe = bundle / (config['qs_app_name'] + '.exe')
result = subprocess.run([str(exe), '--version'], capture_output=True, timeout=30, text=True)
assert result.returncode == 0 and result.stdout.strip() == config['upstream_tag'], result
payload = exe.read_bytes()
for text in ['Seu Computador', 'Senha de uso único', 'Sobre / Licenças', config['version'], config['id_server']]:
    assert text.encode('utf-8') in payload, text
for name in ['LICENCE.txt', 'NOTICE.txt', 'SCITER-LICENSE.htm', 'BUILD-x86.json']:
    assert (bundle / name).is_file(), name
manifest = ROOT / 'dist/release-manifest.json'
if manifest.exists():
    rows = json.loads(manifest.read_text(encoding='utf-8'))['artifacts']
    for name in [f"windows/{config['full_app_name']}-{config['version']}-install.exe", f"windows/{config['qs_app_name']}-{config['version']}.exe"]:
        artifact = ROOT / 'dist' / name
        previous = next((row for row in rows if row['file'] == name), None)
        if artifact.exists() and previous:
            assert hashlib.sha256(artifact.read_bytes()).hexdigest() == previous['sha256'], name
            print(f'Existing x64 package unchanged: {artifact.name}')
print('Bundle, base version, brand/server and notices passed; Windows 7 execution still requires pilot.')
