param([string]$Helper = '')
$ErrorActionPreference = 'Stop'
$TaskRoot = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot '..\..'))
if (-not $Helper) { $Helper = Join-Path $TaskRoot 'dist\windows\qs-x86\CFLinkQS.exe' }
$TestRoot = Join-Path ([IO.Path]::GetTempPath()) ('CFLink-x86-helper-test-' + [Guid]::NewGuid().ToString('N'))
$Folder = Join-Path $TestRoot "user's files"
New-Item -ItemType Directory -Path $Folder | Out-Null
$Source = Join-Path $TestRoot 'Fixture.cs'
@'
using System;
using System.IO;
using System.Threading;
public class Fixture {
    public static void Main(string[] args) {
        File.WriteAllText(Environment.GetCommandLineArgs()[0] + ".started", string.Join("|", args));
        if (args.Length > 0 && args[0] == "wait") Thread.Sleep(30000);
    }
}
'@ | Set-Content -LiteralPath $Source -Encoding UTF8
$Fixture = Join-Path $TestRoot 'fixture.exe'
& "$env:WINDIR\Microsoft.NET\Framework\v4.0.30319\csc.exe" /nologo /target:winexe /platform:x86 "/out:$Fixture" $Source
if ($LASTEXITCODE -ne 0) { throw 'Fixture build failed' }
$Runtime = Join-Path $Folder 'CFLinkQS.exe'
$Target = Join-Path $Folder 'original launcher.exe'
$Package = Join-Path $Folder 'package.exe'
Copy-Item -LiteralPath $Fixture -Destination $Runtime
Copy-Item -LiteralPath $Fixture -Destination $Package
Set-Content -LiteralPath $Target -Value 'original-version' -Encoding ASCII
$OldHash = (Get-FileHash -LiteralPath $Target).Hash
$Parent = Start-Process -FilePath $Runtime -ArgumentList 'wait' -WindowStyle Hidden -PassThru
$Plan = Join-Path $Folder 'plan.json'
$PlanData = @{
    target=$Target; runtime=$Runtime; package=$Package; pid=$Parent.Id
    release=@{version='9.0.0';url='';bytes=(Get-Item -LiteralPath $Package).Length;sha256=(Get-FileHash -LiteralPath $Package).Hash.ToLowerInvariant()}
} | ConvertTo-Json -Depth 4
[IO.File]::WriteAllText($Plan, $PlanData, (New-Object Text.UTF8Encoding($false)))
$Runner = Start-Process -FilePath $Helper -ArgumentList @('--cf-qs-apply', ('"{0}"' -f $Plan)) -WindowStyle Hidden -PassThru
try {
    $Deadline = (Get-Date).AddSeconds(20)
    while (-not (Test-Path -LiteralPath (Join-Path $Folder 'ready'))) {
        if ($Runner.HasExited -or (Get-Date) -gt $Deadline) { throw 'Native helper did not become ready' }
        Start-Sleep -Milliseconds 100
    }
    Set-Content -LiteralPath (Join-Path $Folder 'go') -Value 'confirmed' -Encoding ASCII
    Start-Sleep -Milliseconds 400
    if ((Get-FileHash -LiteralPath $Target).Hash -ne $OldHash) { throw 'Replaced while parent was still running' }
    Stop-Process -Id $Parent.Id -Force
    if (-not $Runner.WaitForExit(15000)) { throw 'Native helper did not complete' }
    if (Test-Path -LiteralPath ([IO.Path]::ChangeExtension($Plan, 'error.log'))) { throw 'Native helper reported an error' }
    if ((Get-FileHash -LiteralPath $Target).Hash -ne (Get-FileHash -LiteralPath $Package).Hash) { throw 'Target was not updated' }
    $Backup = [IO.Path]::ChangeExtension($Target, 'previous.exe')
    if ((Get-FileHash -LiteralPath $Backup).Hash -ne $OldHash) { throw 'Backup does not contain the previous version' }
    $Deadline = (Get-Date).AddSeconds(5)
    while (-not (Test-Path -LiteralPath "$Target.started")) {
        if ((Get-Date) -gt $Deadline) { throw 'Updated client was not reopened' }
        Start-Sleep -Milliseconds 100
    }
    if ([IO.File]::ReadAllText("$Target.started") -ne '') { throw 'QS restarted with unexpected arguments' }
    Write-Output 'PASS: native x86 helper waited for parent, replaced atomically, preserved backup and reopened QS fixture.'
    Write-Output "Evidence: $TestRoot"
} finally {
    if (-not $Parent.HasExited) { Stop-Process -Id $Parent.Id -Force }
    if (-not $Runner.HasExited) { Stop-Process -Id $Runner.Id -Force }
}
Add-Type -TypeDefinition @'
using System;
using System.Runtime.InteropServices;
public class CfX86TestDialog {
    public delegate bool Visitor(IntPtr h, IntPtr l);
    [DllImport("user32.dll")] static extern bool EnumWindows(Visitor cb, IntPtr l);
    [DllImport("user32.dll")] static extern uint GetWindowThreadProcessId(IntPtr h, out uint pid);
    [DllImport("user32.dll")] static extern bool PostMessage(IntPtr h, uint msg, IntPtr w, IntPtr l);
    public static void Close(int id) { EnumWindows((h,l)=>{ uint owner; GetWindowThreadProcessId(h,out owner); if(owner==id) PostMessage(h,0x10,IntPtr.Zero,IntPtr.Zero); return true; },IntPtr.Zero); }
}
'@
foreach ($Case in @('wrong-hash', 'wrong-architecture')) {
    $BadFolder = Join-Path $TestRoot $Case
    New-Item -ItemType Directory -Path $BadFolder | Out-Null
    $BadPackage = Join-Path $BadFolder 'package.exe'
    $BadRuntime = Join-Path $BadFolder 'CFLinkQS.exe'
    $BadTarget = Join-Path $BadFolder 'original.exe'
    Copy-Item -LiteralPath $Fixture -Destination $BadPackage
    Copy-Item -LiteralPath $Fixture -Destination $BadRuntime
    Copy-Item -LiteralPath $Fixture -Destination $BadTarget
    if ($Case -eq 'wrong-architecture') {
        $Bytes = [IO.File]::ReadAllBytes($BadPackage)
        $PeOffset = [BitConverter]::ToInt32($Bytes, 60)
        $Bytes[$PeOffset + 4] = 0x64; $Bytes[$PeOffset + 5] = 0x86
        [IO.File]::WriteAllBytes($BadPackage, $Bytes)
    }
    $Before = (Get-FileHash -LiteralPath $BadTarget).Hash
    $BadPlan = Join-Path $BadFolder 'plan.json'
    $BadData = @{
        target=$BadTarget;runtime=$BadRuntime;package=$BadPackage;pid=$PID
        release=@{version='9.0.0';url='';bytes=(Get-Item -LiteralPath $BadPackage).Length;sha256=$(if($Case -eq 'wrong-hash') {'0'*64} else {(Get-FileHash -LiteralPath $BadPackage).Hash.ToLowerInvariant()})}
    } | ConvertTo-Json -Depth 4
    [IO.File]::WriteAllText($BadPlan, $BadData, (New-Object Text.UTF8Encoding($false)))
    $BadRunner = Start-Process -FilePath $Helper -ArgumentList @('--cf-qs-apply', ('"{0}"' -f $BadPlan)) -WindowStyle Hidden -PassThru
    try {
        $Deadline = (Get-Date).AddSeconds(10)
        while (-not (Test-Path -LiteralPath ([IO.Path]::ChangeExtension($BadPlan, 'error.log')))) {
            if ((Get-Date) -gt $Deadline) { throw "Invalid package was not rejected: $Case" }
            Start-Sleep -Milliseconds 100
        }
        if ((Get-FileHash -LiteralPath $BadTarget).Hash -ne $Before -or (Test-Path -LiteralPath (Join-Path $BadFolder 'ready'))) { throw 'Invalid package modified target or reached confirmation' }
        [CfX86TestDialog]::Close($BadRunner.Id)
        $BadRunner.WaitForExit(3000) | Out-Null
        Write-Output "PASS: $Case rejected by native helper; previous file preserved."
    } finally { if (-not $BadRunner.HasExited) { Stop-Process -Id $BadRunner.Id -Force } }
}
