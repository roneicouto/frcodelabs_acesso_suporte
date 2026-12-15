"""Apply the release's official Flutter 3.44 source/lock deltas on macOS ARM64."""
import json
import platform
import subprocess
from prepare import ROOT, SOURCE

lock = json.loads((ROOT / 'config/source-lock.json').read_text(encoding='utf-8'))
if platform.system() == 'Darwin' and platform.machine() == 'arm64' and lock.get('flutter_macos_arm64', '').startswith('3.44.'):
    subprocess.run(['bash', '.github/patches/apply_flutter_3.44_source_patches.sh'], cwd=SOURCE, check=True)
    print('macOS ARM64 sources use the official Flutter 3.44 patches and lock delta.')
