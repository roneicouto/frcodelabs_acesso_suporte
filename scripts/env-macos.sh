#!/usr/bin/env bash
# Source this file; paths and versions stay scoped to the project.
task_root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
export CARGO_HOME="$task_root/.tools/cargo"
export RUSTUP_HOME="$task_root/.tools/rustup"
export RUSTUP_TOOLCHAIN="$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["rust_macos"])' "$task_root/config/source-lock.json")"
brew_prefix="$(brew --prefix 2>/dev/null || echo '/opt/homebrew')"
mkdir -p "$task_root/.tools/bin"
if command -v glibtoolize >/dev/null 2>&1; then
  ln -sf "$(command -v glibtoolize)" "$task_root/.tools/bin/libtoolize"
elif [[ -x "$brew_prefix/bin/glibtoolize" ]]; then
  ln -sf "$brew_prefix/bin/glibtoolize" "$task_root/.tools/bin/libtoolize"
fi

export CFLINK_FLUTTER_SDK="$task_root/.tools/flutter"
if [[ "$(uname -m)" == arm64 ]]; then
  mac_flutter="$(python3 -c 'import json,sys; c=json.load(open(sys.argv[1])); print(c.get("flutter_macos_arm64",c["flutter"]))' "$task_root/config/source-lock.json")"
  export CFLINK_FLUTTER_SDK="$task_root/.tools/flutter-macos-arm64-$mac_flutter"
fi
export PATH="$task_root/.tools/bin:$brew_prefix/opt/libtool/libexec/gnubin:$task_root/.tools/python/bin:$CARGO_HOME/bin:$CFLINK_FLUTTER_SDK/bin:$(brew --prefix gnu-sed)/libexec/gnubin:$PATH"
export ACLOCAL_PATH="$brew_prefix/share/aclocal:${ACLOCAL_PATH:-}"
export VCPKG_ROOT="$task_root/.tools/vcpkg"
export VCPKG_DOWNLOADS="$task_root/.tools/downloads"
export MACOSX_DEPLOYMENT_TARGET="$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["macos_minimum"])' "$task_root/config/source-lock.json")"
export FLUTTER_XCODE_MACOSX_DEPLOYMENT_TARGET="$MACOSX_DEPLOYMENT_TARGET"
export FLUTTER_XCODE_ARCHS="$(uname -m)"
export FLUTTER_XCODE_ONLY_ACTIVE_ARCH=YES
export COCOAPODS_DISABLE_STATS=true
export FLUTTER_SUPPRESS_ANALYTICS=true
export LIBCLANG_PATH="$(brew --prefix llvm)/lib"
export LLVM_ROOT="$(brew --prefix llvm)"
case "$(uname -m)" in
  arm64) export VCPKG_DEFAULT_TRIPLET=arm64-osx ;;
  x86_64) export VCPKG_DEFAULT_TRIPLET=x64-osx ;;
  *) echo 'Unsupported Mac architecture' >&2; return 1 ;;
esac
export VCPKG_DEFAULT_HOST_TRIPLET="$VCPKG_DEFAULT_TRIPLET"
export SODIUM_LIB_DIR="$VCPKG_ROOT/installed/$VCPKG_DEFAULT_TRIPLET/lib"
