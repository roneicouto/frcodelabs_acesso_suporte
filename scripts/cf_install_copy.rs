//! Verified Windows installation, with completion metadata copied last.
use serde::Deserialize;
use sha2::{Digest, Sha256};
use std::{collections::BTreeMap, fs, path::{Component, Path, PathBuf}};

type Result<T> = std::result::Result<T, Box<dyn std::error::Error + Send + Sync>>;
const MANIFEST: &str = "cf_bundle_manifest.json";
const LEGAL: &str = "data/flutter_assets/assets/cf_legal.json";

#[derive(Deserialize)]
struct Manifest {
    format: u32,
    version: String,
    profile: String,
    architecture: String,
    files: BTreeMap<String, String>,
}

fn quoted(path: &Path) -> Result<String> {
    let value = path.to_str().ok_or("Installation path is not Unicode")?;
    if value.chars().any(|c| matches!(c, '%' | '"' | '\r' | '\n' | '\0' | '|' | '<' | '>')) {
        return Err("Unsafe installation path".into());
    }
    Ok(format!("\"{value}\""))
}

fn relative(value: &str) -> Result<PathBuf> {
    let path = PathBuf::from(value.replace('/', "\\"));
    if value.contains(':') || path.as_os_str().is_empty()
        || !path.components().all(|part| matches!(part, Component::Normal(_))) {
        return Err("Bundle file escaped the installation directory".into());
    }
    quoted(&path)?;
    Ok(path)
}

pub fn command(source_exe: &Path, target: &Path, system: &Path,
               version: &str, profile: &str, architecture: &str) -> Result<String> {
    let source = source_exe.parent().ok_or("Missing source directory")?;
    let raw = fs::read(source.join(MANIFEST))?;
    if raw.len() > 2 * 1024 * 1024 { return Err("Bundle manifest is too large".into()); }
    let manifest: Manifest = serde_json::from_slice(&raw)?;
    if manifest.format != 1 || manifest.version != version || manifest.profile != profile
        || manifest.architecture != architecture || manifest.files.is_empty() || manifest.files.len() > 8192 {
        return Err("Bundle identity does not match this installer".into());
    }
    let executable = source_exe.file_name().and_then(|name| name.to_str()).ok_or("Missing executable name")?;
    if !manifest.files.contains_key(executable) { return Err("Executable is missing from bundle manifest".into()); }
    let mut files = Vec::new();
    for (name, expected) in &manifest.files {
        let path = relative(name)?;
        if name == MANIFEST { return Err("Manifest cannot hash itself".into()); }
        let actual = format!("{:x}", Sha256::digest(fs::read(source.join(&path))?));
        if actual != *expected { return Err(format!("Source bundle verification failed: {name}").into()); }
        files.push((name.as_str(), path));
    }
    let fc = quoted(&system.join("fc.exe"))?;
    let exclude = "\"%RUSTDESK_OUTPUT_DIR%\\cf-copy-exclude.txt\"";
    let mut script = format!(
        "{} -n 3 127.0.0.1 >nul\r\n> {exclude} echo cf_legal.json\r\n>> {exclude} echo {MANIFEST}\r\npushd \"%RUSTDESK_OUTPUT_DIR%\"\r\nif errorlevel 1 exit /b 1\r\n{} {} {} /Y /E /H /I /K /R /Z /EXCLUDE:cf-copy-exclude.txt\r\nif errorlevel 1 (popd & exit /b 1)\r\npopd\r\n",
        quoted(&system.join("ping.exe"))?, quoted(&system.join("xcopy.exe"))?, quoted(source)?, quoted(target)?);
    for (name, path) in &files {
        if *name == LEGAL { continue; }
        script.push_str(&format!("{fc} /B {} {} >nul\r\nif errorlevel 1 exit /b 1\r\n",
                                quoted(&source.join(path))?, quoted(&target.join(path))?));
    }
    // Even older updaters use cf_legal.json as their completion signal.
    // Publish it only after all executable/library/data comparisons succeeded.
    for name in [MANIFEST, LEGAL] {
        if name == LEGAL && !manifest.files.contains_key(LEGAL) { continue; }
        let path = relative(name)?;
        let destination = target.join(&path);
        let parent = destination.parent().ok_or("Missing marker directory")?;
        script.push_str(&format!("if not exist {} md {}\r\ncopy /Y {} {} >nul\r\nif errorlevel 1 exit /b 1\r\n{fc} /B {} {} >nul\r\nif errorlevel 1 exit /b 1\r\n",
            quoted(parent)?, quoted(parent)?, quoted(&source.join(&path))?, quoted(&destination)?,
            quoted(&source.join(path))?, quoted(&destination)?));
    }
    Ok(script)
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::{os::windows::fs::OpenOptionsExt, process::Command};

    #[test]
    fn locked_library_cannot_publish_new_version_and_retry_copies_every_file() {
        let folder = std::env::temp_dir().join(format!("CFLink-copy-{}", uuid::Uuid::new_v4()));
        let source = folder.join("source! with space & apostrophe's");
        let target = folder.join("installed client");
        let output = folder.join("protected output");
        for path in [&source, &target, &output] { fs::create_dir_all(path).unwrap(); }
        let legal = relative(LEGAL).unwrap();
        fs::create_dir_all(source.join(&legal).parent().unwrap()).unwrap();
        fs::create_dir_all(target.join(&legal).parent().unwrap()).unwrap();
        fs::write(source.join("client.exe"), b"new executable").unwrap();
        fs::write(source.join("librustdesk.dll"), b"new library").unwrap();
        fs::write(source.join(&legal), br#"{"version":"9.9.9"}"#).unwrap();
        fs::write(target.join("client.exe"), b"old executable").unwrap();
        fs::write(target.join("librustdesk.dll"), b"old library").unwrap();
        fs::write(target.join(&legal), br#"{"version":"1.0.0"}"#).unwrap();
        let mut entries = BTreeMap::new();
        for name in ["client.exe", "librustdesk.dll", LEGAL] {
            entries.insert(name, format!("{:x}", Sha256::digest(fs::read(source.join(relative(name).unwrap())).unwrap())));
        }
        fs::write(source.join(MANIFEST), serde_json::to_vec(&serde_json::json!({"format":1,
            "version":"9.9.9","profile":"full","architecture":"x64","files":entries})).unwrap()).unwrap();
        let system = PathBuf::from(std::env::var_os("SystemRoot").unwrap()).join("System32");
        let script = command(&source.join("client.exe"), &target, &system, "9.9.9", "full", "x64").unwrap();
        let batch = folder.join("copy.cmd");
        fs::write(&batch, format!("@echo off\r\nsetlocal EnableExtensions DisableDelayedExpansion\r\nset \"RUSTDESK_OUTPUT_DIR={}\"\r\n{script}\r\nexit /b 0\r\n", output.display())).unwrap();
        let locked = fs::OpenOptions::new().read(true).share_mode(winapi::um::winnt::FILE_SHARE_READ)
            .open(target.join("librustdesk.dll")).unwrap();
        let run = || Command::new(system.join("cmd.exe")).args(["/d", "/c"]).arg(&batch).output().unwrap();
        let failure = run();
        assert!(!failure.status.success(), "Locked DLL incorrectly reported success");
        assert_eq!(fs::read(target.join(&legal)).unwrap(), br#"{"version":"1.0.0"}"#);
        drop(locked);
        let success = run();
        assert!(success.status.success(), "{} {}", String::from_utf8_lossy(&success.stdout), String::from_utf8_lossy(&success.stderr));
        for name in ["client.exe", "librustdesk.dll", LEGAL, MANIFEST] {
            let path = relative(name).unwrap();
            assert_eq!(fs::read(source.join(&path)).unwrap(), fs::read(target.join(path)).unwrap());
        }
        fs::write(source.join("librustdesk.dll"), b"corrupt extraction").unwrap();
        assert!(command(&source.join("client.exe"), &target, &system, "9.9.9", "full", "x64").is_err());
        assert!(folder.starts_with(std::env::temp_dir()));
        fs::remove_dir_all(folder).unwrap();
    }
}
