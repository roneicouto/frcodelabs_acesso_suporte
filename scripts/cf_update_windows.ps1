[CmdletBinding(DefaultParameterSetName='Update')]
param(
    [Parameter(Mandatory=$true, ParameterSetName='Update')][string]$Plan,
    [Parameter(Mandatory=$true, ParameterSetName='Verify')][string]$VerifyInstallation,
    [Parameter(Mandatory=$true, ParameterSetName='Verify')][string]$ExpectedVersion
)
$ErrorActionPreference = 'Stop'
$updatePlan = $null
$backup = $null
$replaced = $false
$logPath = if ($Plan) { Join-Path (Split-Path -Parent $Plan) 'update.log' } else { $null }
function Write-UpdateLog([string]$Message) {
    Add-Content -LiteralPath $logPath -Value "$(Get-Date -Format o) $Message" -Encoding UTF8
}
function Same-Path([string]$Left, [string]$Right) {
    return [string]::Equals([IO.Path]::GetFullPath($Left), [IO.Path]::GetFullPath($Right), [StringComparison]::OrdinalIgnoreCase)
}
function Test-InstalledBundle([string]$Folder, [string]$Version, [string]$Profile, [string]$Executable) {
    $Root = [IO.Path]::GetFullPath($Folder).TrimEnd('\')
    $Receipt = Join-Path $Root 'cf_bundle_manifest.json'
    if (-not (Test-Path -LiteralPath $Receipt -PathType Leaf) -or (Get-Item -LiteralPath $Receipt).Length -gt 2MB) {
        throw 'Installation verification manifest is missing or invalid'
    }
    $Bundle = Get-Content -LiteralPath $Receipt -Raw -Encoding UTF8 | ConvertFrom-Json
    if ($Bundle.format -ne 1 -or $Bundle.version -ne $Version -or $Bundle.profile -ne $Profile -or
        -not $Bundle.files.PSObject.Properties[$Executable]) { throw 'Installed bundle identity does not match the update' }
    $Entries = @($Bundle.files.PSObject.Properties)
    if ($Entries.Count -eq 0 -or $Entries.Count -gt 8192) { throw 'Invalid installed bundle file count' }
    foreach ($Entry in $Entries) {
        $Relative = $Entry.Name.Replace('/', '\')
        $Path = [IO.Path]::GetFullPath((Join-Path $Root $Relative))
        if ([IO.Path]::IsPathRooted($Relative) -or $Relative.Contains(':') -or
            -not $Path.StartsWith($Root + '\', [StringComparison]::OrdinalIgnoreCase) -or
            $Entry.Value -notmatch '^[a-f0-9]{64}$' -or -not (Test-Path -LiteralPath $Path -PathType Leaf)) {
            throw 'Invalid or missing installed bundle file'
        }
        if ((Get-FileHash -LiteralPath $Path -Algorithm SHA256).Hash.ToLowerInvariant() -ne $Entry.Value) {
            throw "Installation is incomplete: $($Entry.Name). Run the downloaded installer again."
        }
    }
}
function Restart-Client {
    if ($updatePlan.mode -eq 'portable' -and $updatePlan.profile -eq 'full') {
        Start-Process -FilePath $updatePlan.target -ArgumentList '--noinstall' | Out-Null
    } else {
        Start-Process -FilePath $updatePlan.target | Out-Null
    }
}
if ($PSCmdlet.ParameterSetName -eq 'Verify') {
    $Receipt = Get-Content -LiteralPath (Join-Path $VerifyInstallation 'cf_bundle_manifest.json') -Raw -Encoding UTF8 | ConvertFrom-Json
    if ($Receipt.profile -notin @('full','qs')) { throw 'Unknown installed client profile' }
    $RuntimeName = if ($Receipt.profile -eq 'full') { 'FRCodeLabs.exe' } else { 'FRCodeLabsQS.exe' }
    Test-InstalledBundle $VerifyInstallation $ExpectedVersion $Receipt.profile $RuntimeName
    $Info = New-Object Diagnostics.ProcessStartInfo
    $Info.FileName = [IO.Path]::GetFullPath((Join-Path $VerifyInstallation $RuntimeName))
    $Info.Arguments = '--version'
    $Info.UseShellExecute = $false
    $Info.CreateNoWindow = $true
    $Info.RedirectStandardOutput = $true
    $Info.RedirectStandardError = $true
    $Process = [Diagnostics.Process]::Start($Info)
    if (-not $Process.WaitForExit(15000)) { $Process.Kill(); throw 'Native version query timed out' }
    if ($Process.ExitCode -ne 0) { throw 'Native version query failed' }
    $NativeBase = $Process.StandardOutput.ReadToEnd().Trim()
    $Legal = Join-Path $VerifyInstallation 'data/flutter_assets/assets/cf_legal.json'
    if (Test-Path -LiteralPath $Legal) {
        $Declared = Get-Content -LiteralPath $Legal -Raw -Encoding UTF8 | ConvertFrom-Json
        if ($Declared.base -ne $NativeBase -or $Declared.version -ne $ExpectedVersion) { throw 'Native executable and interface versions do not agree' }
    }
    Write-Output "PASS: $($Receipt.profile) $ExpectedVersion; native base $NativeBase; all recorded file hashes match."
    Write-Output 'Read-only audit complete; no files or services were changed.'
    exit 0
}
try {
    $updatePlan = Get-Content -LiteralPath $Plan -Raw -Encoding UTF8 | ConvertFrom-Json
    if ($updatePlan.mode -notin @('portable', 'installed') -or $updatePlan.profile -notin @('full', 'qs') -or
        $updatePlan.sha256 -notmatch '^[a-f0-9]{64}$' -or $updatePlan.version -notmatch '^\d+\.\d+\.\d+$') {
        throw 'Invalid update plan'
    }
    foreach ($item in @($updatePlan.package, $updatePlan.target, $updatePlan.runtime)) {
        if (-not [IO.Path]::IsPathRooted($item) -or -not (Test-Path -LiteralPath $item -PathType Leaf)) {
            throw 'Update path is unavailable'
        }
    }
    if ((Same-Path $updatePlan.package $updatePlan.target) -or
        [IO.Path]::GetExtension($updatePlan.target) -ne '.exe') { throw 'Invalid update target' }
    $expectedRuntime = if ($updatePlan.profile -eq 'qs') { 'FRCodeLabsQS.exe' } else { 'FRCodeLabs.exe' }
    if ([IO.Path]::GetFileName($updatePlan.runtime) -ne $expectedRuntime) { throw 'Invalid client process' }
    if ($updatePlan.mode -eq 'installed' -and
        -not (Same-Path $updatePlan.target $updatePlan.runtime)) { throw 'Invalid installed client' }
    if ($updatePlan.mode -eq 'portable' -and (Same-Path $updatePlan.target $updatePlan.runtime)) {
        throw 'The portable launcher must be outside the extracted application'
    }
    $file = Get-Item -LiteralPath $updatePlan.package
    if ($file.Length -ne $updatePlan.bytes -or
        (Get-FileHash -LiteralPath $file.FullName -Algorithm SHA256).Hash.ToLowerInvariant() -ne $updatePlan.sha256) {
        throw 'Package integrity check failed'
    }
    Write-UpdateLog "Verified $($updatePlan.profile) $($updatePlan.version), mode $($updatePlan.mode)"
    Set-Content -LiteralPath "$Plan.ready" -Value 'ready' -Encoding ASCII
    $deadline = (Get-Date).AddSeconds(45)
    while (-not (Test-Path -LiteralPath "$Plan.go")) {
        if ((Get-Date) -gt $deadline) { throw 'Update confirmation timed out' }
        Start-Sleep -Milliseconds 200
    }
    $deadline = (Get-Date).AddSeconds(90)
    while ($true) {
        $running = Get-Process -Id $updatePlan.processId -ErrorAction SilentlyContinue
        if (-not $running -or -not (Same-Path $running.Path $updatePlan.runtime)) { break }
        if ((Get-Date) -gt $deadline) { throw 'The application did not close. Close it and try again.' }
        Start-Sleep -Milliseconds 250
    }
    if ($updatePlan.mode -eq 'portable') {
        # The launcher extracts into a shared profile directory. Do not overwrite
        # DLLs used by another session or the portable elevation process.
        $deadline = (Get-Date).AddSeconds(20)
        do {
            $others = @(Get-Process -Name ([IO.Path]::GetFileNameWithoutExtension($updatePlan.runtime)) -ErrorAction SilentlyContinue |
                Where-Object { $_.Path -and (Same-Path $_.Path $updatePlan.runtime) })
            if ($others.Count -eq 0) { break }
            if ((Get-Date) -gt $deadline) { throw 'Close other FR CODE LABS windows before updating.' }
            Start-Sleep -Milliseconds 500
        } while ($true)
        $backup = "$($updatePlan.target).previous"
        $incoming = "$($updatePlan.target).incoming-$([Guid]::NewGuid().ToString('N'))"
        Copy-Item -LiteralPath $updatePlan.package -Destination $incoming
        try {
            [IO.File]::Replace($incoming, $updatePlan.target, $backup, $true)
            $replaced = $true
        } finally {
            if (Test-Path -LiteralPath $incoming) { Remove-Item -LiteralPath $incoming -Force }
        }
    } else {
        # Use the upstream installer to preserve the service, install location,
        # permissions and settings. Windows presents its normal UAC prompt.
        $installer = Start-Process -FilePath $updatePlan.package -ArgumentList '--update' -Verb RunAs -WindowStyle Hidden -PassThru
        $metadata = Join-Path (Split-Path -Parent $updatePlan.target) 'data\flutter_assets\assets\cf_legal.json'
        $deadline = (Get-Date).AddSeconds(180)
        while ($true) {
            $version = if (Test-Path -LiteralPath $metadata) {
                (Get-Content -LiteralPath $metadata -Raw -Encoding UTF8 | ConvertFrom-Json).version
            } else { '' }
            # The packer exits after spawning the native updater. Wait for that
            # direct child, not its restored tray process, which stays running.
            $children = @(Get-CimInstance Win32_Process -Filter "ParentProcessId = $($installer.Id) AND Name = '$expectedRuntime'")
            if ($version -eq $updatePlan.version -and $installer.HasExited -and $children.Count -eq 0) {
                Test-InstalledBundle (Split-Path -Parent $updatePlan.target) $updatePlan.version $updatePlan.profile $expectedRuntime
                break
            }
            if ((Get-Date) -gt $deadline) { throw 'The installer did not finish updating. Run the downloaded package again.' }
            Start-Sleep -Seconds 1
        }
    }
    Restart-Client
    Write-UpdateLog 'Update applied; application launched.'
    Set-Content -LiteralPath "$Plan.done" -Value 'done' -Encoding ASCII
} catch {
    $message = $_.Exception.Message
    Write-UpdateLog "ERROR: $message"
    Set-Content -LiteralPath "$Plan.error" -Value $message -Encoding UTF8
    if (Test-Path -LiteralPath "$Plan.go") {
        if ($replaced -and $backup -and (Test-Path -LiteralPath $backup)) {
            Copy-Item -LiteralPath $backup -Destination $updatePlan.target -Force
        }
        if ($updatePlan -and (Test-Path -LiteralPath $updatePlan.target)) {
            try { Restart-Client } catch { Write-UpdateLog "Restart failed: $_" }
        }
        Add-Type -AssemblyName PresentationFramework
        [System.Windows.MessageBox]::Show("Nao foi possivel concluir a atualizacao do FR CODE LABS.`n$message`n`nDetalhes: $logPath", 'FR CODE LABS') | Out-Null
    }
    exit 1
}

