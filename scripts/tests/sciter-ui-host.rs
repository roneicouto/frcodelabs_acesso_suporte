//! Offline renderer for verify-qs-x86-ui.py; never connects to a RustDesk server.
fn main() {
    sciter::set_library(&std::env::var("CF_SCITER_DLL").expect("CF_SCITER_DLL")).unwrap();
    sciter::set_options(sciter::RuntimeOptions::ScriptFeatures(0xff)).unwrap();
    let mut frame = sciter::WindowBuilder::main_window().create();
    frame.set_title("CF QS offline UI test");
    assert!(frame.load_file(&std::env::args().nth(1).expect("HTML fixture")));
    frame.collapse(true);
    frame.run_loop();
}
