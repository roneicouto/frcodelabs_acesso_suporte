//! Per-user Windows startup preferences for the portable QS (both architectures).
use hbb_common::config::LocalConfig;
use serde::Serialize;
use std::{io, path::Path, sync::{Mutex, atomic::{AtomicBool, Ordering}}};
use winreg::{enums::*, RegKey};

const START_WINDOWS: &str = "cf-qs-start-with-windows";
const START_MINIMIZED: &str = "cf-qs-start-minimized";
const RUN_KEY: &str = r"Software\Microsoft\Windows\CurrentVersion\Run";
static LAST_ERROR: Mutex<String> = Mutex::new(String::new());
static INSTALLING: AtomicBool = AtomicBool::new(false);
static INSTALL_ERROR: Mutex<String> = Mutex::new(String::new());

#[derive(Serialize)]
struct State {
    start_with_windows: bool,
    start_minimized: bool,
    windows_startup: bool,
    tray_active: bool,
    installed: bool,
    service_running: bool,
    installing: bool,
    install_error: String,
    error: String,
}

fn enabled(value: &str) -> bool {
    // Empty means first run; explicit N survives subsequent launches and updates.
    value != "N"
}

pub fn status() -> String {
    serde_json::to_string(&State {
        start_with_windows: enabled(&LocalConfig::get_option(START_WINDOWS)),
        start_minimized: enabled(&LocalConfig::get_option(START_MINIMIZED)),
        windows_startup: is_windows_startup(),
        tray_active: crate::cf_qs_tray::is_active(),
        installed: crate::platform::is_cur_exe_the_installed(),
        service_running: crate::platform::is_self_service_running(),
        installing: INSTALLING.load(Ordering::Acquire),
        install_error: INSTALL_ERROR.lock().unwrap().clone(),
        error: LAST_ERROR.lock().unwrap().clone(),
    }).unwrap_or_else(|_| "{}".to_owned())
}

fn launcher_command(path: &Path) -> io::Result<String> {
    if !path.is_absolute() || !path.is_file()
        || !path.extension().and_then(|s| s.to_str()).map_or(false, |s| s.eq_ignore_ascii_case("exe")) {
        return Err(io::Error::new(io::ErrorKind::InvalidInput, "Abra o pacote portátil original do QS para configurar a inicialização."));
    }
    let canonical = std::fs::canonicalize(path)?;
    let text = canonical.to_str().ok_or_else(|| io::Error::new(io::ErrorKind::InvalidInput, "Caminho do QS inválido."))?;
    // Shell startup expects a conventional Windows path, including after an update.
    let normalized = if let Some(unc) = text.strip_prefix(r"\\?\UNC\") {
        format!(r"\\{}", unc)
    } else {
        text.strip_prefix(r"\\?\").unwrap_or(text).to_owned()
    };
    let command = format!("\"{}\" --cf-qs-startup", normalized);
    if normalized.contains('"') || command.encode_utf16().count() > 260 {
        return Err(io::Error::new(io::ErrorKind::InvalidInput, "Mova o portátil para uma pasta com caminho mais curto e abra-o novamente."));
    }
    Ok(command)
}

pub fn is_windows_startup() -> bool {
    std::env::var_os("CFLINK_WINDOWS_STARTUP").as_deref() == Some(std::ffi::OsStr::new("1"))
}

pub fn hide_to_tray() -> bool {
    match crate::cf_qs_tray::hide() {
        Ok(()) => true,
        Err(error) => {
            *LAST_ERROR.lock().unwrap() = format!("Não foi possível abrir a bandeja do QS: {}", error);
            false
        }
    }
}

fn update_run_value(root: &RegKey, subkey: &str, name: &str, command: Option<&str>) -> io::Result<()> {
    let key = match root.open_subkey_with_flags(subkey, KEY_QUERY_VALUE | KEY_SET_VALUE) {
        Ok(key) => key,
        Err(error) if error.kind() == io::ErrorKind::NotFound && command.is_none() => return Ok(()),
        Err(error) if error.kind() == io::ErrorKind::NotFound => root.create_subkey(subkey)?.0,
        Err(error) => return Err(error),
    };
    match command {
        Some(command) => {
            // Avoid rewriting Run on every login when the launcher did not move.
            if key.get_value::<String, _>(name).ok().as_deref() != Some(command) {
                key.set_value(name, &command)?;
            }
        }
        None => match key.delete_value(name) {
            Ok(()) => {},
            Err(error) if error.kind() == io::ErrorKind::NotFound => {},
            Err(error) => return Err(error),
        },
    }
    Ok(())
}

fn register(start: bool) -> io::Result<()> {
    let command = if start {
        let path = std::env::var_os("CFLINK_PORTABLE_SOURCE").ok_or_else(||
            io::Error::new(io::ErrorKind::NotFound, "Abra o pacote portátil original do QS para configurar a inicialização."))?;
        Some(launcher_command(Path::new(&path))?)
    } else {
        None
    };
    update_run_value(&RegKey::predef(HKEY_CURRENT_USER), RUN_KEY,
        crate::cf_link_config::QS_APP_NAME, command.as_deref())
}

pub fn initialize() {
    // Installed clients use the service and the native --tray Startup shortcut.
    // Remove the old portable Run value; never point it back at a download.
    let result = register(!crate::platform::is_cur_exe_the_installed()
        && enabled(&LocalConfig::get_option(START_WINDOWS)));
    *LAST_ERROR.lock().unwrap() = result.err().map(|e|
        format!("Não foi possível configurar o início com Windows: {}", e)).unwrap_or_default();
}

/// Invoked only by the explicit install/repair button. Native handoff handles UAC.
pub fn install() {
    if INSTALLING.swap(true, Ordering::AcqRel) { return; }
    INSTALL_ERROR.lock().unwrap().clear();
    let result = std::thread::Builder::new().name("cf-qs-install".into()).spawn(|| {
        let result = if crate::platform::is_cur_exe_the_installed() {
            // install_service exits after success; on cancellation it returns.
            crate::platform::install_service();
            Err(hbb_common::anyhow::anyhow!("Não foi possível iniciar/reparar o serviço. Verifique a autorização de administrador."))
        } else {
            crate::platform::install_me("desktopicon startmenu", String::new(), false, false)
        };
        match result {
            Ok(()) => std::process::exit(0), // native installer reopens the installed GUI + tray
            Err(error) => {
                *INSTALL_ERROR.lock().unwrap() = format!("Instalação não concluída: {}", error);
                INSTALLING.store(false, Ordering::Release);
            }
        }
    });
    if let Err(error) = result {
        *INSTALL_ERROR.lock().unwrap() = error.to_string();
        INSTALLING.store(false, Ordering::Release);
    }
}

pub fn configure(json: &str) {
    let result = (|| -> Result<(), String> {
        let values: serde_json::Value = serde_json::from_str(json).map_err(|_| "Preferências inválidas.".to_owned())?;
        if values.get("install").and_then(|v| v.as_bool()) == Some(true) {
            install();
            return Ok(());
        }
        if crate::platform::is_cur_exe_the_installed() {
            return Err("A instalação inicia pelo serviço do Windows e pelo ícone da bandeja.".into());
        }
        for (field, key) in [("start_with_windows", START_WINDOWS), ("start_minimized", START_MINIMIZED)] {
            if let Some(value) = values.get(field) {
                let value = value.as_bool().ok_or_else(|| "Preferências inválidas.".to_owned())?;
                if key == START_WINDOWS {
                    // On failure retain the old preference, so the checkbox does not lie.
                    register(value).map_err(|e| format!("Não foi possível alterar o início com Windows: {}", e))?;
                }
                LocalConfig::set_option(key.to_owned(), if value { "Y" } else { "N" }.to_owned());
            }
        }
        Ok(())
    })();
    *LAST_ERROR.lock().unwrap() = result.err().unwrap_or_default();
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn first_run_defaults_and_explicit_opt_out() {
        assert!(enabled(""));
        assert!(enabled("Y"));
        assert!(!enabled("N"));
    }

    #[test]
    fn registry_toggle_only_changes_our_value_and_can_update_a_moved_launcher() {
        // Isolated HKCU test key: never touch the real Windows Run key.
        let root = RegKey::predef(HKEY_CURRENT_USER);
        let path = format!(r"Software\CFLinkTests\Startup-{}", uuid::Uuid::new_v4());
        let key = root.create_subkey(&path).unwrap().0;
        key.set_value("OtherApp", &"preserved").unwrap();
        update_run_value(&root, &path, "TestQS", Some(r#""C:\First Folder\QS.exe""#)).unwrap();
        update_run_value(&root, &path, "TestQS", Some(r#""C:\New Folder\QS.exe""#)).unwrap();
        assert_eq!(key.get_value::<String, _>("TestQS").unwrap(), r#""C:\New Folder\QS.exe""#);
        update_run_value(&root, &path, "TestQS", None).unwrap();
        update_run_value(&root, &path, "TestQS", None).unwrap();
        assert!(key.get_value::<String, _>("TestQS").is_err());
        assert_eq!(key.get_value::<String, _>("OtherApp").unwrap(), "preserved");
        drop(key);
        root.delete_subkey_all(&path).unwrap();
    }

    #[test]
    fn command_quotes_the_original_launcher_and_rejects_invalid_paths() {
        let folder = std::env::temp_dir().join(format!("CF QS startup {}", uuid::Uuid::new_v4()));
        std::fs::create_dir(&folder).unwrap();
        let path = folder.join("original launcher.exe");
        std::fs::write(&path, b"test executable path").unwrap();
        let command = launcher_command(&path).unwrap();
        assert!(command.starts_with('"') && command.ends_with("\" --cf-qs-startup"));
        assert!(command.contains("original launcher.exe"));
        assert!(!command.contains(r"\\?\"));
        assert!(launcher_command(Path::new("relative.exe")).is_err());
        std::fs::remove_file(path).unwrap();
        std::fs::remove_dir(folder).unwrap();
    }
}
