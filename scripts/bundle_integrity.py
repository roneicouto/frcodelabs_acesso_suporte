"""Verify an assembled Windows bundle against its per-file SHA-256 receipt."""
import hashlib
import json
from pathlib import Path, PurePosixPath


def verify_bundle(folder, version, profile, architecture, executable):
    folder = Path(folder).resolve()
    path = folder / 'cf_bundle_manifest.json'
    if not path.is_file() or path.stat().st_size > 2 * 1024 * 1024:
        raise ValueError('Missing or invalid bundle verification manifest')
    manifest = json.loads(path.read_text(encoding='utf-8'))
    files = manifest.get('files', {})
    if (manifest.get('format') != 1 or manifest.get('version') != version
            or manifest.get('profile') != profile or manifest.get('architecture') != architecture
            or not isinstance(files, dict) or not 1 <= len(files) <= 8192 or executable not in files):
        raise ValueError('Bundle identity does not match the requested package')
    for name, expected in files.items():
        relative = PurePosixPath(name.replace('\\', '/'))
        target = (folder / str(relative)).resolve()
        if relative.is_absolute() or '..' in relative.parts or ':' in name or not target.is_relative_to(folder):
            raise ValueError('Unsafe bundle verification path')
        if not target.is_file() or hashlib.sha256(target.read_bytes()).hexdigest() != expected:
            raise ValueError(f'Bundle file verification failed: {name}')
    return manifest
