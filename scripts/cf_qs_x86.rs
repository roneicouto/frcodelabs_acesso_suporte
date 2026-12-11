//! QS x86 update flow, independent of Flutter and of PowerShell availability.
use serde::{Deserialize, Serialize};
use sha2::{Digest, Sha256};
use std::os::windows::process::CommandExt;
use std::{
    fs,
    io::{Read, Seek, SeekFrom, Write},
    path::{Path, PathBuf},
    process::{Command, Stdio},
    sync::Mutex,
    time::{Duration, Instant},
};

mod settings {
    include!("cf_qs_x86_config.rs");
}
use settings::*;
type Result<T> = std::result::Result<T, Box<dyn std::error::Error + Send + Sync>>;
const MAX_BYTES: u64 = 512 * 1024 * 1024;

#[derive(Clone, Serialize, Deserialize)]
struct Release {
    version: String,
    url: String,
    bytes: u64,
    sha256: String,
}
#[derive(Default, Serialize)]
struct State {
    phase: &'static str,
    detail: String,
    busy: bool,
    #[serde(skip)]
    release: Option<Release>,
    #[serde(skip)]
    folder: Option<PathBuf>,
}
lazy_static::lazy_static! { static ref STATE: Mutex<State> = Mutex::new(State::default()); }

pub fn status() -> String {
    serde_json::to_string(&*STATE.lock().unwrap()).unwrap_or_else(|_| "{}".to_owned())
}
fn message(phase: &'static str, detail: impl Into<String>, busy: bool) {
    let mut state = STATE.lock().unwrap();
    state.phase = phase;
    state.detail = detail.into();
    state.busy = busy;
}
fn version(value: &str) -> Option<Vec<u32>> {
    let parts: Vec<_> = value
        .strip_prefix('v')
        .unwrap_or(value)
        .split('.')
        .map(str::parse::<u32>)
        .collect();
    if parts.len() != 3 {
        return None;
    }
    parts
        .into_iter()
        .collect::<std::result::Result<Vec<_>, _>>()
        .ok()
}
fn select(data: &serde_json::Value, current: &str) -> Option<Release> {
    if data["draft"].as_bool() == Some(true) || data["prerelease"].as_bool() == Some(true) {
        return None;
    }
    let tag = data["tag_name"].as_str()?;
    if version(tag)? <= version(current)? {
        return None;
    }
    let asset = data["assets"]
        .as_array()?
        .iter()
        .find(|a| a["name"] == UPDATE_ASSET && a["state"] == "uploaded")?;
    let package_version = asset["label"]
        .as_str()
        .and_then(|s| s.split_whitespace().last())
        .filter(|s| s.starts_with('v') && version(s).is_some())
        .unwrap_or(tag);
    if version(package_version)? <= version(current)? {
        return None;
    }
    let url = asset["browser_download_url"].as_str()?;
    if url
        != format!("https://github.com/{UPDATE_REPOSITORY}/releases/download/{tag}/{UPDATE_ASSET}")
    {
        return None;
    }
    let bytes = asset["size"].as_u64()?;
    let sha256 = asset["digest"]
        .as_str()?
        .strip_prefix("sha256:")?
        .to_lowercase();
    if bytes == 0
        || bytes > MAX_BYTES
        || sha256.len() != 64
        || !sha256.bytes().all(|b| b.is_ascii_hexdigit())
    {
        return None;
    }
    Some(Release {
        version: package_version.trim_start_matches('v').to_owned(),
        url: url.to_owned(),
        bytes,
        sha256,
    })
}
fn client() -> Result<reqwest::blocking::Client> {
    Ok(reqwest::blocking::Client::builder()
        .use_rustls_tls()
        .user_agent(format!("{APP_NAME}-x86/{VERSION}"))
        .connect_timeout(Duration::from_secs(20))
        .timeout(Duration::from_secs(600))
        .build()?)
}
pub fn check() {
    {
        let mut state = STATE.lock().unwrap();
        if state.busy {
            return;
        }
        state.busy = true;
    }
    message("checking", "Verificando atualização...", true);
    std::thread::spawn(|| {
        let result = (|| -> Result<Option<Release>> {
            let mut response = client()?
                .get(format!(
                    "https://api.github.com/repos/{UPDATE_REPOSITORY}/releases/latest"
                ))
                .header("Accept", "application/vnd.github+json")
                .timeout(Duration::from_secs(20))
                .send()?
                .error_for_status()?;
            let mut bytes = vec![];
            Read::by_ref(&mut response)
                .take(1024 * 1024 + 1)
                .read_to_end(&mut bytes)?;
            if bytes.len() > 1024 * 1024 {
                return Err("Resposta de atualização inválida".into());
            }
            Ok(select(&serde_json::from_slice(&bytes)?, VERSION))
        })();
        match result {
            Ok(Some(release)) => {
                let detail = format!("Nova versão {} disponível", release.version);
                STATE.lock().unwrap().release = Some(release);
                message("available", detail, false);
            }
            Ok(None) => message(
                "current",
                "Você está na versão mais recente compatível com QS 32 bits.",
                false,
            ),
            Err(error) => {
                hbb_common::log::debug!("QS x86 update check: {}", error);
                message(
                    "error",
                    "Não foi possível verificar. Tente novamente mais tarde.",
                    false,
                );
            }
        }
    });
}

fn verify_package(path: &Path, release: &Release) -> Result<()> {
    if path.metadata()?.len() != release.bytes {
        return Err("Tamanho do pacote incorreto".into());
    }
    let mut file = fs::File::open(path)?;
    let mut hash = Sha256::new();
    let mut buffer = [0u8; 65536];
    loop {
        let n = file.read(&mut buffer)?;
        if n == 0 {
            break;
        }
        hash.update(&buffer[..n]);
    }
    if format!("{:x}", hash.finalize()) != release.sha256 {
        return Err("SHA-256 incorreto".into());
    }
    let mut header = [0u8; 64];
    file.seek(SeekFrom::Start(0))?;
    file.read_exact(&mut header)?;
    if &header[..2] != b"MZ" {
        return Err("Pacote Windows inválido".into());
    }
    let offset = u32::from_le_bytes(header[60..64].try_into()?) as u64;
    if offset + 6 > release.bytes {
        return Err("Cabeçalho PE inválido".into());
    }
    let mut pe = [0u8; 6];
    file.seek(SeekFrom::Start(offset))?;
    file.read_exact(&mut pe)?;
    if &pe[..4] != b"PE\0\0" || pe[4..6] != [0x4c, 0x01] {
        return Err("O pacote precisa ser Windows x86".into());
    }
    Ok(())
}
pub fn download() {
    let release = {
        let mut state = STATE.lock().unwrap();
        if state.busy {
            return;
        }
        let Some(release) = state.release.clone() else {
            return;
        };
        state.busy = true;
        release
    };
    message("downloading", "Baixando atualização...", true);
    std::thread::spawn(move || {
        let result = (|| -> Result<PathBuf> {
            let folder = std::env::temp_dir()
                .join(format!("{APP_NAME}-x86-update-{}", uuid::Uuid::new_v4()));
            fs::create_dir(&folder)?;
            let result = (|| -> Result<()> {
                let mut response = client()?.get(&release.url).send()?.error_for_status()?;
                let partial = folder.join("package.partial");
                let mut output = fs::File::create(&partial)?;
                let mut received = 0u64;
                let mut buffer = [0u8; 65536];
                loop {
                    let n = response.read(&mut buffer)?;
                    if n == 0 {
                        break;
                    }
                    received += n as u64;
                    if received > release.bytes {
                        return Err("Download maior que o esperado".into());
                    }
                    output.write_all(&buffer[..n])?;
                    message(
                        "downloading",
                        format!("Baixando... {}%", received * 100 / release.bytes),
                        true,
                    );
                }
                output.sync_all()?;
                drop(output);
                verify_package(&partial, &release)?;
                fs::rename(partial, folder.join("package.exe"))?;
                Ok(())
            })();
            if let Err(error) = result {
                if let Err(cleanup) = fs::remove_dir_all(&folder) {
                    hbb_common::log::debug!("QS update cleanup: {}", cleanup);
                }
                return Err(error);
            }
            Ok(folder)
        })();
        match result {
            Ok(folder) => {
                STATE.lock().unwrap().folder = Some(folder);
                message(
                    "ready",
                    "Download verificado. Pronto para atualizar.",
                    false,
                );
            }
            Err(error) => {
                hbb_common::log::error!("QS x86 download: {}", error);
                message(
                    "error",
                    "Não foi possível baixar/verificar a atualização. Tente novamente.",
                    false,
                );
            }
        }
    });
}

#[derive(Serialize, Deserialize)]
struct Plan {
    target: PathBuf,
    runtime: PathBuf,
    package: PathBuf,
    pid: u32,
    release: Release,
}

pub fn apply() -> bool {
    let result = (|| -> Result<()> {
        let (folder, release) = {
            let state = STATE.lock().unwrap();
            (
                state.folder.clone().ok_or("Download ausente")?,
                state.release.clone().ok_or("Versão ausente")?,
            )
        };
        // Installed QS updates the full bundle/service through the native
        // installer, never by replacing an installed EXE with the wrapper.
        if !crate::cf_link::installed_update_exe().is_empty() {
            let package = folder.join("package.exe");
            verify_package(&package, &release)?;
            if !crate::platform::run_uac(&package.to_string_lossy(), "--update")? {
                return Err("Atualização não autorizada pelo Windows".into());
            }
            return Ok(());
        }
        let target = fs::canonicalize(
            std::env::var_os("CFLINK_PORTABLE_SOURCE")
                .ok_or("Abra pelo pacote portátil original para atualizar")?,
        )?;
        let runtime = fs::canonicalize(std::env::current_exe()?)?;
        if target == runtime
            || target
                .extension()
                .and_then(|s| s.to_str())
                .map_or(true, |s| !s.eq_ignore_ascii_case("exe"))
        {
            return Err("Launcher portátil inválido".into());
        }
        let plan = Plan {
            target,
            runtime: runtime.clone(),
            package: folder.join("package.exe"),
            pid: std::process::id(),
            release,
        };
        verify_package(&plan.package, &plan.release)?;
        fs::write(folder.join("plan.json"), serde_json::to_vec(&plan)?)?;
        let helper = folder.join("apply.exe");
        fs::copy(runtime, &helper)?;
        let mut child = Command::new(helper)
            .arg("--cf-qs-apply")
            .arg(folder.join("plan.json"))
            .creation_flags(winapi::um::winbase::CREATE_NO_WINDOW)
            .stdin(Stdio::null())
            .stdout(Stdio::null())
            .stderr(Stdio::null())
            .spawn()?;
        let deadline = Instant::now() + Duration::from_secs(15);
        while !folder.join("ready").exists() {
            if child.try_wait()?.is_some() {
                return Err("O atualizador não iniciou".into());
            }
            if Instant::now() > deadline {
                child.kill()?;
                return Err("Tempo de inicialização excedido".into());
            }
            std::thread::sleep(Duration::from_millis(100));
        }
        fs::write(folder.join("go"), b"go")?;
        Ok(())
    })();
    match result {
        Ok(()) => true,
        Err(error) => {
            message("error", error.to_string(), false);
            false
        }
    }
}

pub fn run_helper() -> bool {
    let args: Vec<_> = std::env::args_os().collect();
    if args.get(1).and_then(|s| s.to_str()) != Some("--cf-qs-apply") {
        return false;
    }
    if let Some(path) = args.get(2) {
        let path = PathBuf::from(path);
        if let Err(error) = install(&path) {
            if let Err(log_error) = fs::write(path.with_extension("error.log"), error.to_string()) {
                eprintln!("{}; {}", error, log_error);
            }
            crate::platform::message_box(&format!(
                "Não foi possível atualizar o QS.\n{}\nDetalhes: {}",
                error,
                path.with_extension("error.log").display()
            ));
        }
    }
    true
}

fn install(path: &Path) -> Result<()> {
    let plan: Plan = serde_json::from_slice(&fs::read(path)?)?;
    let folder = path.parent().ok_or("Plano sem diretório")?;
    let runtime_name = format!("{APP_NAME}.exe");
    if !plan.target.is_absolute()
        || !plan.runtime.is_absolute()
        || plan.runtime.file_name().and_then(|s| s.to_str()) != Some(runtime_name.as_str())
        || plan.target == plan.runtime
        || plan.package != folder.join("package.exe")
    {
        return Err("Plano de atualização inválido".into());
    }
    verify_package(&plan.package, &plan.release)?;
    use winapi::um::{
        handleapi::CloseHandle, processthreadsapi::OpenProcess, synchapi::WaitForSingleObject,
        winbase::WAIT_OBJECT_0, winnt::SYNCHRONIZE,
    };
    let handle = unsafe { OpenProcess(SYNCHRONIZE, 0, plan.pid) };
    if handle.is_null() {
        return Err("Processo original não encontrado".into());
    }
    let result = (|| -> Result<()> {
        fs::write(folder.join("ready"), b"ready")?;
        let deadline = Instant::now() + Duration::from_secs(45);
        while !folder.join("go").exists() {
            if Instant::now() > deadline {
                return Err("Atualização não confirmada".into());
            }
            std::thread::sleep(Duration::from_millis(100));
        }
        if unsafe { WaitForSingleObject(handle, 90_000) } != WAIT_OBJECT_0 {
            return Err("Feche a janela QS para atualizar".into());
        }
        Ok(())
    })();
    unsafe {
        CloseHandle(handle);
    }
    result?;
    let backup = plan.target.with_extension("previous.exe");
    let mut replaced = false;
    let result = (|| -> Result<()> {
        let deadline = Instant::now() + Duration::from_secs(20);
        while fs::OpenOptions::new()
            .write(true)
            .open(&plan.runtime)
            .is_err()
        {
            if Instant::now() > deadline {
                return Err("Feche as outras janelas do QS antes de atualizar".into());
            }
            std::thread::sleep(Duration::from_millis(100));
        }
        // Stage on the destination volume so ReplaceFileW can commit atomically.
        let stage = plan.target.with_extension("update-new.exe");
        fs::copy(&plan.package, &stage)?;
        verify_package(&stage, &plan.release)?;
        use std::os::windows::ffi::OsStrExt;
        let wide = |p: &Path| {
            p.as_os_str()
                .encode_wide()
                .chain(Some(0))
                .collect::<Vec<_>>()
        };
        let (target_w, stage_w, backup_w) = (wide(&plan.target), wide(&stage), wide(&backup));
        use windows::{
            core::PCWSTR,
            Win32::Storage::FileSystem::{ReplaceFileW, REPLACE_FILE_FLAGS},
        };
        unsafe {
            ReplaceFileW(
                PCWSTR(target_w.as_ptr()),
                PCWSTR(stage_w.as_ptr()),
                PCWSTR(backup_w.as_ptr()),
                REPLACE_FILE_FLAGS(0),
                None,
                None,
            )
        }?;
        replaced = true;
        Command::new(&plan.target)
            .creation_flags(winapi::um::winbase::CREATE_NO_WINDOW)
            .spawn()?;
        Ok(())
    })();
    if let Err(error) = result {
        if replaced {
            fs::copy(&backup, &plan.target)?;
        }
        Command::new(&plan.target)
            .creation_flags(winapi::um::winbase::CREATE_NO_WINDOW)
            .spawn()?;
        return Err(error.into());
    }
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn selects_only_new_x86_qs_from_own_repository() {
        let mut data = serde_json::json!({"tag_name":"v9.0.0", "assets":[{"name":UPDATE_ASSET,"state":"uploaded","label":"QS - v9.0.0","browser_download_url":format!("https://github.com/{UPDATE_REPOSITORY}/releases/download/v9.0.0/{UPDATE_ASSET}"),"size":1024,"digest":format!("sha256:{}", "a".repeat(64))}]});
        assert!(select(&data, "1.0.0").is_some());
        assert!(select(&data, "9.0.0").is_none());
        data["assets"][0]["name"] = "CFLink-Windows-QS.exe".into();
        assert!(select(&data, "1.0.0").is_none());
        data["assets"][0]["name"] = UPDATE_ASSET.into();
        data["assets"][0]["browser_download_url"] = "https://example.com/foreign.exe".into();
        assert!(select(&data, "1.0.0").is_none());
    }
    #[test]
    fn package_rejects_wrong_architecture_and_digest() {
        let path = std::env::temp_dir().join(format!("qs-x86-{}.exe", uuid::Uuid::new_v4()));
        let mut data = vec![0u8; 96];
        data[..2].copy_from_slice(b"MZ");
        data[60] = 64;
        data[64..70].copy_from_slice(b"PE\0\0\x4c\x01");
        fs::write(&path, &data).unwrap();
        let mut release = Release {
            version: "9.0.0".into(),
            url: String::new(),
            bytes: 96,
            sha256: format!("{:x}", Sha256::digest(&data)),
        };
        assert!(verify_package(&path, &release).is_ok());
        release.sha256 = "0".repeat(64);
        assert!(verify_package(&path, &release).is_err());
        data[68..70].copy_from_slice(&[0x64, 0x86]);
        fs::write(&path, &data).unwrap();
        release.sha256 = format!("{:x}", Sha256::digest(&data));
        assert!(verify_package(&path, &release).is_err());
        fs::remove_file(path).unwrap();
    }
}
