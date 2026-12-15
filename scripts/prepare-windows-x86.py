"""Create a separate Sciter QS source tree; never patch the x64 checkout."""
import base64
import json
import re
import shutil
import subprocess
from pathlib import Path
from prepare import ROOT, SOURCE, replace_once

DEST = ROOT / '.tools/qs-x86/upstream'


def write(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding='utf-8', newline='\n')


def main():
    config = json.loads((ROOT / 'config/client.json').read_text(encoding='utf-8'))
    sciter_rev = json.loads((ROOT / 'config/windows-x86.json').read_text(encoding='utf-8'))['sciter_rust_revision']
    # The source archive has no nested Git metadata, but retains tracked sources.
    if (SOURCE / '.git').exists():
        paths = subprocess.check_output(['git', 'ls-files', '--recurse-submodules', '-z'], cwd=SOURCE).decode().split('\0')
        files = {SOURCE / p for p in paths if p}
        for pattern in ['src/cf_link*.rs', 'src/cf_qs_startup.rs', 'src/cf_qs_tray.rs', 'src/platform/windows/cf_install_copy.rs', 'src/version.rs', 'libs/portable/src/cf_installer.rs', 'libs/portable/src/cf_extraction_tests.rs', 'libs/scrap/generated/*']:
            files.update(SOURCE.glob(pattern))
    else:
        files = {p for p in SOURCE.rglob('*') if p.is_file() and not any(part in {'.git', 'target', 'build', '.dart_tool', '.symlinks'} for part in p.relative_to(SOURCE).parts)}
    for src in files:
        if src.is_file():
            dst = DEST / src.relative_to(SOURCE)
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, dst)
    shutil.copytree(ROOT / 'vendor', DEST.parent / 'vendor', dirs_exist_ok=True)
    cargo = DEST / 'Cargo.toml'
    text = cargo.read_text(encoding='utf-8').replace('branch = "dyn"', f'rev = "{sciter_rev}"')
    text = text.replace('crate-type = ["cdylib", "staticlib", "rlib"]', 'crate-type = ["rlib"]')
    sodium_patch = 'libsodium-sys = { path = "../vendor/libsodium-sys" }'
    if sodium_patch not in text:
        text = text.replace('[patch.crates-io]\n', '[patch.crates-io]\n' + sodium_patch + '\n', 1)
    write(cargo, text)
    lock = DEST / 'Cargo.lock'
    text = re.sub(r'git\+https://github.com/rustdesk-org/rust-sciter\?branch=dyn#[a-f0-9]+',
        f'git+https://github.com/rustdesk-org/rust-sciter?rev={sciter_rev}#{sciter_rev}', lock.read_text(encoding='utf-8'))
    text = re.sub(r'(name = "libsodium-sys"\nversion = "0.2.7"\n)source = "[^"\n]+"\nchecksum = "[^"\n]+"\n', r'\1', text)
    write(lock, text)
    for relative in ['build.rs', 'libs/portable/build.rs']:
        build = DEST / relative
        text = build.read_text(encoding='utf-8')
        metadata = {'CompanyName': config['company'], 'ProductName': config['product'] + ' QS',
            'FileDescription': config['product'] + ' QS (32 bits)', 'FileVersion': config['version'], 'ProductVersion': config['version']}
        hook = ''.join(f'        res.set({json.dumps(k)}, {json.dumps(v, ensure_ascii=False)});\n' for k, v in metadata.items())
        version_number = sum(int(n) << shift for n, shift in zip(config['version'].split('.'), [48, 32, 16]))
        hook += f'        res.set_version_info(winres::VersionInfo::FILEVERSION, {version_number});\n'
        hook += f'        res.set_version_info(winres::VersionInfo::PRODUCTVERSION, {version_number});\n'
        write(build, text.replace('        match res.compile() {', hook + '        match res.compile() {', 1))
    shutil.copy2(ROOT / 'scripts/cf_qs_x86.rs', DEST / 'src/cf_qs_x86.rs')
    constants = {'VERSION': config['version'], 'UPDATE_REPOSITORY': config['update_repository'],
        'APP_NAME': config['qs_app_name'], 'UPDATE_ASSET': f"{config['full_app_name']}-Windows-QS-x86.exe"}
    write(DEST / 'src/cf_qs_x86_config.rs', ''.join(f'pub const {k}: &str = {json.dumps(v)};\n' for k, v in constants.items()))
    lib = DEST / 'src/lib.rs'
    write(lib, lib.read_text(encoding='utf-8') + '\n#[cfg(all(windows, target_arch = "x86", feature = "cf-qs", not(feature = "flutter")))]\npub mod cf_qs_x86;\n')
    main = DEST / 'src/main.rs'
    replace_once(main, 'fn main() -> std::process::ExitCode {\n    #[cfg(windows)]',
        'fn main() -> std::process::ExitCode {\n    if cf_qs_x86::run_helper() { return std::process::ExitCode::SUCCESS; }\n    #[cfg(windows)]')
    ui = DEST / 'src/ui.rs'
    text = ui.read_text(encoding='utf-8').replace('impl UI {', '''impl UI {
    fn cf_qs_status(&self) -> String { crate::cf_qs_x86::status() }
    fn cf_qs_check(&self) { crate::cf_qs_x86::check(); }
    fn cf_qs_download(&self) { crate::cf_qs_x86::download(); }
    fn cf_qs_apply(&self) -> bool { crate::cf_qs_x86::apply() }
    fn cf_qs_startup_init(&self) -> String { crate::cf_qs_startup::initialize(); crate::cf_qs_startup::status() }
    fn cf_qs_startup_status(&self) -> String { crate::cf_qs_startup::status() }
    fn cf_qs_startup_hide(&self) -> String { crate::cf_qs_startup::hide_to_tray(); crate::cf_qs_startup::status() }
    fn cf_qs_startup_set(&self, values: String) -> String { crate::cf_qs_startup::configure(&values); crate::cf_qs_startup::status() }
''', 1).replace('        fn t(String);', '''        fn t(String);
        fn cf_qs_status();
        fn cf_qs_check();
        fn cf_qs_download();
        fn cf_qs_apply();
        fn cf_qs_startup_init();
        fn cf_qs_startup_status();
        fn cf_qs_startup_hide();
        fn cf_qs_startup_set(String);''', 1)
    old_icon = '    fn get_icon(&mut self) -> String {\n        get_icon()\n    }'
    if text.count(old_icon) != 1:
        raise RuntimeError('Unexpected Sciter window-icon hook')
    icon_uri = 'data:image/png;base64,' + base64.b64encode((ROOT / 'branding/cf-link-symbol.png').read_bytes()).decode()
    text = text.replace(old_icon, '    fn get_icon(&mut self) -> String {\n        ' + json.dumps(icon_uri) + '.to_owned()\n    }', 1)
    text = text.replace('        LocalConfig::set_size(x, y, w, h);', '        crate::portable_service::client::drop_portable_service_shared_memory();\n        LocalConfig::set_size(x, y, w, h);', 1)
    text = text.replace('log::debug!("Found dll:{}, \\n {:?}", p, sciter::set_library(&p));',
        'let sciter_result = sciter::set_library(&p);\n                log::debug!("Sciter runtime {}: {:?}", p, sciter_result);', 1)
    text = text.replace('        std::thread::spawn(move || check_zombie());',
        '        crate::ui_interface::start_option_status_sync();\n        std::thread::spawn(move || check_zombie());', 1)
    write(ui, text)
    html = (ROOT / 'scripts/windows-x86/index.html').read_text(encoding='utf-8')
    replacements = {'__PRODUCT__': config['product'], '__COMPANY__': config['company'], '__VERSION__': config['version'], '__BASE__': config['upstream_tag'],
        '__LOGO__': base64.b64encode((ROOT / 'branding/cf-link-symbol.png').read_bytes()).decode(),
        '__LICENSE__': (ROOT / 'LICENCE').read_text(encoding='utf-8').replace('&', '&amp;').replace('<', '&lt;'),
        '__NOTICE__': (ROOT / 'docs/NOTICE.txt').read_text(encoding='utf-8').replace('&', '&amp;').replace('<', '&lt;')}
    for old, new in replacements.items():
        html = html.replace(old, new)
    write(DEST / 'src/ui/index.html', '\ufeff' + html)
    common = DEST / 'src/ui/common.css'
    write(common, common.read_text(encoding='utf-8') + '\nhtml { var(bg): #111827; var(text): #F9FAFB; var(gray-bg): #1F2937; var(button): #306BEB; var(accent): #306BEB; var(border): #374151; var(light-text): #aaa; }\nbody { background: color(bg); } button.button { color: #fff; }\n')
    # Keep the existing approval/chat UI, with the shared forced dark palette.
    packer = DEST / 'libs/portable/src/main.rs'
    text = packer.read_text(encoding='utf-8').replace('.map(|stem| stem.trim().to_lowercase())', '.map(|stem| format!("{}-x86", stem.trim().to_lowercase()))')
    write(packer, text)
    print('Independent x86 Sciter QS source prepared; x64 source/bundles preserved.')


if __name__ == '__main__':
    main()
