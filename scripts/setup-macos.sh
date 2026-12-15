#!/usr/bin/env bash
set -euo pipefail
[[ "$(uname -s)" == Darwin ]] || { echo 'Execute este script no MacBook.' >&2; exit 1; }
task_root="$(cd "$(dirname "$0")/.." && pwd)"
cd "$task_root"
command -v brew >/dev/null || { echo 'Instale o Homebrew conforme docs/MACBOOK.md.' >&2; exit 1; }
xcodebuild -version >/dev/null || { echo 'Instale e abra o Xcode completo antes de continuar.' >&2; exit 1; }
if [[ "$(sysctl -in sysctl.proc_translated 2>/dev/null || true)" == 1 ]]; then
  echo 'Abra um Terminal nativo, fora do Rosetta, e execute novamente.' >&2; exit 1
fi
brew install python cmake ninja pkg-config llvm nasm yasm autoconf autoconf-archive automake libtool cocoapods gnu-sed
mkdir -p .tools/downloads
python3 scripts/bootstrap-source.py
python3 -m venv .tools/python
.tools/python/bin/python -m pip install 'pillow==12.3.0'
export CARGO_HOME="$task_root/.tools/cargo" RUSTUP_HOME="$task_root/.tools/rustup"
mac_rust="$(python3 -c 'import json; print(json.load(open("config/source-lock.json"))["rust_macos"])')"
if [[ ! -x "$CARGO_HOME/bin/rustup" ]]; then
  curl --fail --location --proto '=https' --tlsv1.2 https://sh.rustup.rs -o .tools/downloads/rustup-init.sh
  sh .tools/downloads/rustup-init.sh -y --no-modify-path --profile minimal --default-toolchain "$mac_rust"
fi
export PATH="$CARGO_HOME/bin:$PATH"
rustup toolchain install "$mac_rust" --profile minimal --component rustfmt
flutter_version="$(python3 -c 'import json,platform; c=json.load(open("config/source-lock.json")); print(c.get("flutter_macos_arm64",c["flutter"]) if platform.machine()=="arm64" else c["flutter"])')"
flutter_sdk=.tools/flutter
[[ "$(uname -m)" != arm64 ]] || flutter_sdk=".tools/flutter-macos-arm64-$flutter_version"
if [[ ! -d "$flutter_sdk/.git" ]]; then
  git clone --depth 1 --branch "$flutter_version" https://github.com/flutter/flutter.git "$flutter_sdk"
fi
[[ "$(git -C "$flutter_sdk" describe --tags --exact-match HEAD)" == "$flutter_version" ]] || { echo 'Private Flutter SDK version mismatch' >&2; exit 1; }
vcpkg_commit="$(python3 -c 'import json; print(json.load(open("config/source-lock.json"))["vcpkg_commit"])')"
if [[ ! -d .tools/vcpkg/.git ]]; then
  git clone https://github.com/microsoft/vcpkg.git .tools/vcpkg
  git -C .tools/vcpkg checkout "$vcpkg_commit"
fi
[[ "$(git -C .tools/vcpkg rev-parse HEAD)" == "$vcpkg_commit" ]] || { echo 'Private vcpkg version mismatch' >&2; exit 1; }
source scripts/env-macos.sh
python3 scripts/prepare.py
python3 scripts/prepare-sodium.py
python3 scripts/export-icons.py
python3 scripts/prepare-macos-tools.py
[[ -x "$VCPKG_ROOT/vcpkg" ]] || "$VCPKG_ROOT/bootstrap-vcpkg.sh" -disableMetrics
"$VCPKG_ROOT/vcpkg" install --x-manifest-root="$task_root/config/macos-vcpkg" --x-install-root="$VCPKG_ROOT/installed" --triplet "$VCPKG_DEFAULT_TRIPLET" --host-triplet "$VCPKG_DEFAULT_HOST_TRIPLET"
[[ -x "$CARGO_HOME/bin/cargo-expand" ]] || cargo install cargo-expand --version "$(python3 -c 'import json; print(json.load(open("config/source-lock.json"))["cargo_expand"])')" --locked
[[ -x "$CARGO_HOME/bin/flutter_rust_bridge_codegen" ]] || cargo install flutter_rust_bridge_codegen --version "$(python3 -c 'import json; print(json.load(open("config/source-lock.json"))["bridge_codegen"])')" --features uuid --locked
flutter config --enable-macos-desktop --no-analytics
flutter precache --macos
if ! grep -q 'dialogTheme: DialogThemeData(' upstream/flutter/lib/common.dart; then
  cp config/flutter-pubspec.lock upstream/flutter/pubspec.lock
fi
python3 scripts/prepare-macos-source.py
(cd upstream/flutter && flutter pub get --enforce-lockfile)
export RUST_LOG=info
(cd upstream && flutter_rust_bridge_codegen --rust-input src/flutter_ffi.rs --dart-output flutter/lib/generated_bridge.dart --c-output flutter/macos/Runner/bridge_generated.h --llvm-path "$LLVM_ROOT")
echo 'Preparação concluída. Execute: bash scripts/build-macos.sh both'
