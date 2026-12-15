param([switch]$SkipDependencies)
. "$PSScriptRoot\env.ps1"
Set-Location $TaskRoot
function Invoke-X86Step([string]$Executable, [string[]]$Arguments) {
    $PreviousPreference = $ErrorActionPreference
    $ErrorActionPreference = 'Continue'
    & $Executable @Arguments
    $StepExitCode = $LASTEXITCODE
    $ErrorActionPreference = $PreviousPreference
    if ($StepExitCode -ne 0) { throw "x86 build step failed: $Executable (exit $StepExitCode)" }
}
$ClientConfig = Get-Content config\client.json -Raw | ConvertFrom-Json
$X86Config = Get-Content config\windows-x86.json -Raw | ConvertFrom-Json
Invoke-X86Step 'python' @('scripts/prepare.py')
Invoke-X86Step 'python' @('scripts/export-icons.py')
Invoke-X86Step 'rustup' @('target', 'add', $X86Config.target, '--toolchain', $X86Config.rust)
if (-not $SkipDependencies) {
    Invoke-X86Step "$env:VCPKG_TOOL_ROOT\vcpkg.exe" @('install', '--triplet', 'x86-windows-static', "--vcpkg-root=$env:VCPKG_TOOL_ROOT", "--x-install-root=$env:VCPKG_TOOL_ROOT\installed", "--x-manifest-root=$TaskRoot\config\windows-x86-vcpkg")
}
Invoke-X86Step 'python' @('scripts/prepare-windows-x86.py')
$X86Source = Join-Path $TaskRoot '.tools\qs-x86\upstream'
$DownloadFolder = Join-Path $TaskRoot '.tools\qs-x86\downloads'
New-Item -ItemType Directory -Force $DownloadFolder | Out-Null
$SciterDll = Join-Path $DownloadFolder 'sciter.dll'
if (-not (Test-Path -LiteralPath $SciterDll)) {
    Invoke-WebRequest "https://raw.githubusercontent.com/c-smile/sciter-sdk/$($X86Config.sciter_sdk_revision)/bin.win/x32/sciter.dll" -OutFile $SciterDll
}
if ((Get-FileHash -LiteralPath $SciterDll -Algorithm SHA256).Hash.ToLowerInvariant() -ne $X86Config.sciter_dll_sha256) { throw 'Sciter x86 runtime hash mismatch' }
# Scope unstable thiscall support to this child build; the existing x64 build stays stable.
$X86Environment = @{}
foreach ($Key in @('RUSTUP_TOOLCHAIN','RUSTC_BOOTSTRAP','CARGO_TARGET_DIR','VCPKG_ROOT','VCPKG_INSTALLED_ROOT','VCPKG_DEFAULT_TRIPLET','CARGO_TARGET_I686_PC_WINDOWS_MSVC_RUSTFLAGS','PYTHONUTF8','SODIUM_LIB_DIR_i686_pc_windows_msvc')) {
    $X86Environment[$Key] = [Environment]::GetEnvironmentVariable($Key, 'Process')
}
$env:RUSTUP_TOOLCHAIN = $X86Config.rust
$env:RUSTC_BOOTSTRAP = '1'
$env:CARGO_TARGET_DIR = Join-Path $TaskRoot '.tools\qs-x86\target'
$env:VCPKG_DEFAULT_TRIPLET = 'x86-windows-static'
$env:VCPKG_ROOT = $env:VCPKG_TOOL_ROOT
$env:VCPKG_INSTALLED_ROOT = Join-Path $env:VCPKG_TOOL_ROOT 'installed'
$env:SODIUM_LIB_DIR_i686_pc_windows_msvc = Join-Path $env:VCPKG_ROOT 'installed\x86-windows-static\lib'
$env:CARGO_TARGET_I686_PC_WINDOWS_MSVC_RUSTFLAGS = '-C target-feature=+crt-static -C link-arg=/SUBSYSTEM:WINDOWS,6.01'
Push-Location $X86Source
try {
    $env:PYTHONUTF8 = '1'
    Invoke-X86Step 'python' @('res/inline-sciter.py')
    Invoke-X86Step 'cargo' @('build', '--locked', '--release', '--bin', 'rustdesk', '--features', 'inline,cf-qs', '--target', $X86Config.target)
    $Bundle = Join-Path $TaskRoot 'dist\windows\qs-x86'
    New-Item -ItemType Directory -Force $Bundle | Out-Null
    Copy-Item -LiteralPath "$env:CARGO_TARGET_DIR\$($X86Config.target)\release\rustdesk.exe" -Destination "$Bundle\$($ClientConfig.qs_app_name).exe" -Force
    Copy-Item -LiteralPath $SciterDll -Destination "$Bundle\sciter.dll" -Force
    Copy-Item -LiteralPath "$TaskRoot\LICENCE" -Destination "$Bundle\LICENCE.txt" -Force
    Copy-Item -LiteralPath "$TaskRoot\docs\NOTICE.txt" -Destination "$Bundle\NOTICE.txt" -Force
    Copy-Item -LiteralPath "$TaskRoot\docs\SCITER-LICENSE.htm" -Destination "$Bundle\SCITER-LICENSE.htm" -Force
    Copy-Item -LiteralPath "$TaskRoot\config\windows-x86.json" -Destination "$Bundle\BUILD-x86.json" -Force
    Invoke-X86Step 'python' @("$TaskRoot/scripts/stamp-windows-bundle.py", 'qs-x86')
    Invoke-X86Step 'python' @('libs/portable/generate.py', '-f', $Bundle, '-o', 'libs/portable', '-e', "$Bundle\$($ClientConfig.qs_app_name).exe", '-l', '6', '-t', $X86Config.target)
    $Package = Join-Path $TaskRoot "dist\windows\$($ClientConfig.qs_app_name)-$($ClientConfig.version)-x86.exe"
    $StablePackage = Join-Path $TaskRoot "dist\windows\$($ClientConfig.full_app_name)-Windows-QS-x86.exe"
    Copy-Item -LiteralPath "$env:CARGO_TARGET_DIR\$($X86Config.target)\release\rustdesk-portable-packer.exe" -Destination $Package -Force
    Copy-Item -LiteralPath $Package -Destination $StablePackage -Force
    Get-FileHash -LiteralPath $Package -Algorithm SHA256 | Format-List
} finally {
    Pop-Location
    foreach ($Key in $X86Environment.Keys) { [Environment]::SetEnvironmentVariable($Key, $X86Environment[$Key], 'Process') }
}
