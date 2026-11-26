#[path = "../cf_qs_tray.rs"]
mod cf_qs_tray;
mod cf_link_config {
    pub const QS_APP_NAME: &str = "CF QS tray fixture";
}
use std::{
    mem, ptr,
    time::{Duration, Instant},
};
use winapi::{
    shared::{minwindef::*, windef::*},
    um::{libloaderapi::GetModuleHandleW, winuser::*},
};
fn wide(s: &str) -> Vec<u16> {
    s.encode_utf16().chain(Some(0)).collect()
}
unsafe fn wait(mut condition: impl FnMut() -> bool) {
    let end = Instant::now() + Duration::from_secs(3);
    while !condition() {
        let mut m: MSG = mem::zeroed();
        while PeekMessageW(&mut m, ptr::null_mut(), 0, 0, PM_REMOVE) > 0 {
            TranslateMessage(&m);
            DispatchMessageW(&m);
        }
        assert!(Instant::now() < end, "window condition timed out");
        std::thread::sleep(Duration::from_millis(10));
    }
}
fn main() {
    unsafe {
        let class = wide("H-SMILE-FRAME");
        let mut wc: WNDCLASSW = mem::zeroed();
        wc.lpfnWndProc = Some(DefWindowProcW);
        wc.hInstance = GetModuleHandleW(ptr::null());
        wc.lpszClassName = class.as_ptr();
        wc.hIcon = LoadIconW(ptr::null_mut(), IDI_APPLICATION);
        RegisterClassW(&wc);
        let h = CreateWindowExW(
            0,
            class.as_ptr(),
            wide("CF QS isolated tray test").as_ptr(),
            WS_OVERLAPPEDWINDOW,
            100,
            100,
            300,
            180,
            ptr::null_mut(),
            ptr::null_mut(),
            wc.hInstance,
            ptr::null_mut(),
        );
        assert!(!h.is_null());
        ShowWindow(h, SW_SHOWNOACTIVATE);
        cf_qs_tray::hide().unwrap();
        wait(|| IsWindowVisible(h) == 0);
        assert!(cf_qs_tray::is_active());
        let tray = FindWindowW(wide("CFLinkQsTrayWindow").as_ptr(), ptr::null());
        assert!(!tray.is_null());
        PostMessageW(tray, WM_APP + 41, 0, WM_LBUTTONUP as LPARAM);
        wait(|| IsWindowVisible(h) != 0 && !cf_qs_tray::is_active());
        println!("PASS tray click restores main window and removes icon");
        cf_qs_tray::hide().unwrap();
        wait(|| IsWindowVisible(h) == 0);
        std::thread::sleep(Duration::from_millis(650));
        ShowWindow(h, SW_SHOWNOACTIVATE);
        wait(|| !cf_qs_tray::is_active());
        println!("PASS manual restore removes tray icon");
        cf_qs_tray::hide().unwrap();
        wait(|| IsWindowVisible(h) == 0);
        let tray = FindWindowW(wide("CFLinkQsTrayWindow").as_ptr(), ptr::null());
        PostMessageW(tray, WM_COMMAND, 2, 0);
        wait(|| IsWindow(h) == 0 && !cf_qs_tray::is_active());
        println!("PASS tray Exit closes the application window");
    }
}
