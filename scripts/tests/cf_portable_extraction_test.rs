use super::BinaryData;
use std::{fs, io::Write, os::windows::fs::OpenOptionsExt};

#[test]
fn locked_extracted_library_is_rejected_until_it_can_be_replaced() {
    let nonce = std::time::SystemTime::now().duration_since(std::time::UNIX_EPOCH).unwrap().as_nanos();
    let folder = std::env::temp_dir().join(format!("CFLink-extraction-{}-{nonce}", std::process::id()));
    fs::create_dir_all(&folder).unwrap();
    let path = folder.join("librustdesk.dll");
    fs::write(&path, b"old library").unwrap();
    let expected = b"new library";
    let mut compressed = Vec::new();
    {
        let mut writer = brotli::CompressorWriter::new(&mut compressed, 4096, 3, 22);
        writer.write_all(expected).unwrap();
    }
    let file = BinaryData {
        md5_code: Box::leak(format!("{:x}", md5::compute(expected)).into_bytes().into_boxed_slice()),
        raw: Box::leak(compressed.into_boxed_slice()), path: "librustdesk.dll".into(),
    };
    let lock = fs::OpenOptions::new().read(true).share_mode(winapi::um::winnt::FILE_SHARE_READ).open(&path).unwrap();
    file.write_to_file(&folder);
    assert!(file.verify_written(&folder).is_err(), "A stale locked library must prevent launch");
    drop(lock);
    file.write_to_file(&folder);
    file.verify_written(&folder).unwrap();
    assert_eq!(fs::read(path).unwrap(), expected);
    assert!(folder.starts_with(std::env::temp_dir()));
    fs::remove_dir_all(folder).unwrap();
}
