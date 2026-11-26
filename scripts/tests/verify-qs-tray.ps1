param([string[]]$Targets = @('x86_64-pc-windows-msvc', 'i686-pc-windows-msvc'))
. "$PSScriptRoot\..\env.ps1"
$Probe = Join-Path $TaskRoot '.tools\qs-tray-tests'
New-Item -ItemType Directory -Force $Probe | Out-Null
@'
[package]
name = "cf-qs-tray-test"
version = "0.1.0"
edition = "2021"
[[bin]]
name = "cf-qs-tray-test"
path = "../../scripts/tests/qs-tray-host.rs"
[dependencies]
winapi = { version = "0.3.9", features = ["winuser", "shellapi", "libloaderapi"] }
'@ | Set-Content -LiteralPath (Join-Path $Probe 'Cargo.toml') -Encoding ASCII
foreach ($Target in $Targets) {
    $old = $ErrorActionPreference
    $ErrorActionPreference = 'Continue'
    cargo run --offline --manifest-path "$Probe/Cargo.toml" --target $Target
    $code = $LASTEXITCODE
    $ErrorActionPreference = $old
    if ($code -ne 0) { throw "QS tray verification failed: $Target" }
}
