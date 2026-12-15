"""Package source and build instructions without tool caches or credentials."""
import argparse
import json
import subprocess
import zipfile
from pathlib import Path
from source_privacy import BUILD_NOTICE, connection_replacements, public_source_bytes, verify_public_zip

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "upstream"
config = json.loads((ROOT / "config/client.json").read_text(encoding="utf-8"))
parser = argparse.ArgumentParser()
parser.add_argument('--variant', choices=['qs-x86'])
args = parser.parse_args()
variant = f'-{args.variant}' if args.variant else ''
output = ROOT / "dist" / f"{config.get('full_app_name', 'FRCodeLabs')}-{config['version']}{variant}-source.zip"
output.parent.mkdir(parents=True, exist_ok=True)


def tracked_files(folder):
    result = subprocess.check_output(["git", "ls-files", "-z"], cwd=folder).decode("utf-8")
    return [folder / path for path in result.split("\0") if path and (folder / path).is_file()]


files = set(tracked_files(SOURCE))
files.update(tracked_files(SOURCE / "libs/hbb_common"))
files.update(SOURCE.glob("flutter/test/cf_service_recovery_test.dart"))
for pattern in ["libs/portable/src/cf_installer.rs", "src/cf_link.rs", "src/bridge_generated*.rs", "src/version.rs", "flutter/lib/generated_bridge*", "flutter/lib/cf_*.dart", "flutter/test/cf_update_test.dart", "flutter/assets/cf_*", "flutter/assets/logo*.png", "flutter/assets/icon.png", "flutter/macos/Runner/bridge_generated.h", "flutter/ios/Runner/bridge_generated.h"]:
    files.update(SOURCE.glob(pattern))
for folder in ["scripts", "config", "docs", "branding", "vendor"]:
    files.update(path for path in (ROOT / folder).rglob("*") if path.is_file() and "__pycache__" not in path.parts)
files.update([ROOT / "README.md", ROOT / "LICENCE", ROOT / "assets/id_ed25519.pub", ROOT / ".gitignore", ROOT / ".gitattributes"])
files.update([ROOT / "AGENTS.md"])
files.update(SOURCE.glob('src/cf_qs_startup.rs'))
files.update(SOURCE.glob('src/cf_qs_tray.rs'))
files.update(SOURCE.glob('src/platform/windows/cf_install_copy.rs'))
files.update(SOURCE.glob('libs/portable/src/cf_extraction_tests.rs'))
temporary = output.with_suffix(".tmp.zip")
forbidden_passwords = [config.get('default_receive_password', ''), config.get('secondary_receive_password', '')]
connections = connection_replacements(config, ROOT)
with zipfile.ZipFile(temporary, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6, strict_timestamps=False) as archive:
    for file in sorted(files):
        if file.is_file():
            name = "fr-code-labs/" + file.relative_to(ROOT).as_posix()
            data = public_source_bytes(name, file.read_bytes(), forbidden_passwords, connections)
            info = zipfile.ZipInfo.from_file(file, name, strict_timestamps=False)
            archive.writestr(info, data, compress_type=zipfile.ZIP_DEFLATED, compresslevel=6)
    archive.writestr('fr-code-labs/LEIA-ANTES-DE-COMPILAR.md', BUILD_NOTICE)
verify_public_zip(temporary, forbidden_passwords + list(connections))
temporary.replace(output)
print(f"Corresponding project source: {output}")
