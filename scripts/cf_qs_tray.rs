//! QS tray in the GUI process: no installed service or elevated process required.
use std::{
    cell::RefCell,
    io, mem, ptr,
    sync::{
        atomic::{AtomicBool, Ordering},
        mpsc,
    },
    time::Duration,
};
use winapi::{
    shared::{minwindef::*, windef::*},
    um::{libloaderapi::GetModuleHandleW, shellapi::*, winuser::*},
};

const CALLBACK: UINT = WM_APP + 41;
static ACTIVE: AtomicBool = AtomicBool::new(false);
struct Tray {
    target: HWND,
    icon: NOTIFYICONDATAW,
    taskbar_created: UINT,
    hidden_once: bool,
}
pub fn is_active() -> bool {
    ACTIVE.load(Ordering::Acquire)
}
thread_local! { static TRAY: RefCell<Option<Tray>> = RefCell::new(None); }
fn wide(text: &str) -> Vec<u16> {
    text.encode_utf16().chain(Some(0)).collect()
}

unsafe extern "system" fn find_window(hwnd: HWND, output: LPARAM) -> BOOL {
    let mut process = 0;
    GetWindowThreadProcessId(hwnd, &mut process);
    if process == std::process::id() {
        let mut name = [0u16; 128];
        let len = GetClassNameW(hwnd, name.as_mut_ptr(), name.len() as i32);
        let name = String::from_utf16_lossy(&name[..len as usize]);
        if name == "H-SMILE-FRAME" || name == "FLUTTER_RUNNER_WIN32_WINDOW" {
            *(output as *mut HWND) = hwnd;
            return FALSE;
        }
    }
    TRUE
}

unsafe fn remove(hwnd: HWND) {
    TRAY.with(|slot| {
        let tray = slot.borrow_mut().take();
        if let Some(mut tray) = tray {
            Shell_NotifyIconW(NIM_DELETE, &mut tray.icon);
        }
    });
    DestroyWindow(hwnd);
}

unsafe extern "system" fn procedure(hwnd: HWND, msg: UINT, wp: WPARAM, lp: LPARAM) -> LRESULT {
    let target = TRAY.with(|s| s.borrow().as_ref().map(|t| t.target));
    let mut open = false;
    let mut quit = false;
    if msg == CALLBACK {
        if lp as UINT == WM_LBUTTONUP || lp as UINT == WM_LBUTTONDBLCLK {
            open = true;
        }
        if lp as UINT == WM_RBUTTONUP {
            let menu = CreatePopupMenu();
            AppendMenuW(menu, MF_STRING, 1, wide("Abrir").as_ptr());
            AppendMenuW(menu, MF_STRING, 2, wide("Sair").as_ptr());
            let mut point: POINT = mem::zeroed();
            GetCursorPos(&mut point);
            ShowWindow(hwnd, SW_SHOWNOACTIVATE);
            SetForegroundWindow(hwnd);
            let action = TrackPopupMenu(
                menu,
                TPM_RETURNCMD | TPM_NONOTIFY,
                point.x,
                point.y,
                0,
                hwnd,
                ptr::null(),
            );
            ShowWindow(hwnd, SW_HIDE);
            DestroyMenu(menu);
            open = action == 1;
            quit = action == 2;
        }
    } else if msg == WM_COMMAND && lp == 0 {
        open = wp == 1;
        quit = wp == 2;
    } else if msg == WM_TIMER {
        if let Some(target) = target {
            if IsWindow(target) == 0 {
                remove(hwnd);
                return 0;
            }
            let restored = TRAY.with(|s| {
                let mut slot = s.borrow_mut();
                let tray = slot.as_mut().unwrap();
                if IsWindowVisible(target) == 0 {
                    tray.hidden_once = true;
                    false
                } else {
                    tray.hidden_once
                }
            });
            if restored {
                remove(hwnd);
                return 0;
            }
        }
    } else if msg == WM_DESTROY {
        TRAY.with(|slot| {
            let tray = slot.borrow_mut().take();
            if let Some(mut tray) = tray {
                Shell_NotifyIconW(NIM_DELETE, &mut tray.icon);
            }
        });
        ACTIVE.store(false, Ordering::Release);
        PostQuitMessage(0);
        return 0;
    } else {
        TRAY.with(|s| {
            if let Some(tray) = s.borrow_mut().as_mut() {
                if msg == tray.taskbar_created {
                    Shell_NotifyIconW(NIM_ADD, &mut tray.icon);
                }
            }
        });
    }
    if let Some(target) = target {
        if open {
            ShowWindowAsync(target, SW_RESTORE);
            SetForegroundWindow(target);
            remove(hwnd);
            return 0;
        }
        if quit {
            PostMessageW(target, WM_CLOSE, 0, 0);
            remove(hwnd);
            return 0;
        }
    }
    DefWindowProcW(hwnd, msg, wp, lp)
}

/// Only hide after Explorer accepted the icon, so a failure leaves the QS accessible.
pub fn hide() -> io::Result<()> {
    if ACTIVE
        .compare_exchange(false, true, Ordering::AcqRel, Ordering::Acquire)
        .is_err()
    {
        return Ok(());
    }
    let mut target: HWND = ptr::null_mut();
    unsafe {
        EnumWindows(Some(find_window), &mut target as *mut HWND as LPARAM);
    }
    if target.is_null() {
        ACTIVE.store(false, Ordering::Release);
        return Err(io::Error::new(
            io::ErrorKind::NotFound,
            "Janela do QS não encontrada.",
        ));
    }
    let mut icon = unsafe { SendMessageW(target, WM_GETICON, ICON_SMALL2 as WPARAM, 0) as HICON };
    if icon.is_null() {
        icon = unsafe { SendMessageW(target, WM_GETICON, ICON_BIG as WPARAM, 0) as HICON };
    }
    if icon.is_null() {
        icon = unsafe { GetClassLongPtrW(target, GCLP_HICON) as HICON };
    }
    if icon.is_null() {
        ACTIVE.store(false, Ordering::Release);
        return Err(io::Error::new(
            io::ErrorKind::NotFound,
            "Ícone do QS indisponível.",
        ));
    }
    let icon_handle = icon as usize;
    let target = target as usize;
    let (tx, rx) = mpsc::sync_channel(1);
    let (commit, committed) = mpsc::sync_channel(1);
    if let Err(error) =
        std::thread::Builder::new()
            .name("cf-qs-tray".into())
            .spawn(move || unsafe {
                let target = target as HWND;
                let result = (|| -> io::Result<HWND> {
                    let class = wide("CFLinkQsTrayWindow");
                    let instance = GetModuleHandleW(ptr::null());
                    let mut wc: WNDCLASSW = mem::zeroed();
                    wc.lpfnWndProc = Some(procedure);
                    wc.hInstance = instance;
                    wc.lpszClassName = class.as_ptr();
                    RegisterClassW(&wc);
                    let hwnd = CreateWindowExW(
                        WS_EX_TOOLWINDOW,
                        class.as_ptr(),
                        class.as_ptr(),
                        WS_POPUP,
                        0,
                        0,
                        0,
                        0,
                        ptr::null_mut(),
                        ptr::null_mut(),
                        instance,
                        ptr::null_mut(),
                    );
                    if hwnd.is_null() {
                        return Err(io::Error::last_os_error());
                    }
                    let mut icon: NOTIFYICONDATAW = mem::zeroed();
                    icon.cbSize = mem::size_of::<NOTIFYICONDATAW>() as DWORD;
                    icon.hWnd = hwnd;
                    icon.uID = 1;
                    icon.uFlags = NIF_ICON | NIF_MESSAGE | NIF_TIP;
                    icon.uCallbackMessage = CALLBACK;
                    icon.hIcon = icon_handle as HICON;
                    let tooltip = wide(&format!(
                        "{} — Abrir / Sair",
                        crate::cf_link_config::QS_APP_NAME
                    ));
                    let mut tip = [0u16; 128];
                    for (a, b) in tip.iter_mut().take(127).zip(tooltip) {
                        *a = b;
                    }
                    icon.szTip = tip;
                    if Shell_NotifyIconW(NIM_ADD, &mut icon) == 0 {
                        DestroyWindow(hwnd);
                        return Err(io::Error::last_os_error());
                    }
                    TRAY.with(|s| {
                        *s.borrow_mut() = Some(Tray {
                            target,
                            icon,
                            hidden_once: false,
                            taskbar_created: RegisterWindowMessageW(
                                wide("TaskbarCreated").as_ptr(),
                            ),
                        })
                    });
                    Ok(hwnd)
                })();
                match result {
                    Ok(hwnd) => {
                        if tx.send(Ok(())).is_err()
                            || committed.recv_timeout(Duration::from_secs(6)).is_err()
                        {
                            remove(hwnd);
                            return;
                        }
                        ShowWindowAsync(target, SW_HIDE);
                        SetTimer(hwnd, 1, 500, None);
                        let mut message: MSG = mem::zeroed();
                        while GetMessageW(&mut message, ptr::null_mut(), 0, 0) > 0 {
                            TranslateMessage(&message);
                            DispatchMessageW(&message);
                        }
                    }
                    Err(error) => {
                        ACTIVE.store(false, Ordering::Release);
                        let _ = tx.send(Err(error));
                    }
                }
            })
    {
        ACTIVE.store(false, Ordering::Release);
        return Err(error);
    }
    rx.recv_timeout(Duration::from_secs(5))
        .map_err(|e| io::Error::new(io::ErrorKind::TimedOut, e.to_string()))??;
    commit
        .send(())
        .map_err(|e| io::Error::new(io::ErrorKind::BrokenPipe, e.to_string()))
}
