# Real updater + harmless installer fixture. No service, registry or real UAC changes.
$ErrorActionPreference = 'Stop'
$TaskRoot = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot '..\..'))
$TestRoot = Join-Path ([IO.Path]::GetTempPath()) ('CFLink-installed-QS-test-' + [Guid]::NewGuid().ToString('N'))
$ClientFolder = Join-Path $TestRoot "installed user's files"
New-Item -ItemType Directory -Force $ClientFolder | Out-Null
$Runtime = Join-Path $ClientFolder 'CFLinkQS.exe'
$Package = Join-Path $TestRoot 'package.exe'
Add-Type -OutputAssembly $Runtime -OutputType ConsoleApplication -TypeDefinition @'
using System;
using System.IO;
using System.Threading;
public class InstalledQsFixture {
    public static void Main(string[] args) {
        if (args.Length > 0 && args[0] == "wait") { Thread.Sleep(1200); return; }
        string target = Environment.GetEnvironmentVariable("CF_QS_TEST_TARGET");
        if (args.Length > 0 && args[0] == "--update") {
            string folder = Path.Combine(Path.GetDirectoryName(target), "data", "flutter_assets", "assets");
            Directory.CreateDirectory(folder);
            File.WriteAllText(Path.Combine(folder,"cf_legal.json"), "{\"version\":\"9.9.9\"}");
            Func<string,string> sha = path => BitConverter.ToString(System.Security.Cryptography.SHA256.Create().ComputeHash(File.ReadAllBytes(path))).Replace("-", "").ToLowerInvariant();
            string legal = Path.Combine(folder,"cf_legal.json");
            File.WriteAllText(Path.Combine(Path.GetDirectoryName(target),"cf_bundle_manifest.json"),
                "{\"format\":1,\"version\":\"9.9.9\",\"profile\":\"qs\",\"files\":{\"CFLinkQS.exe\":\"" + sha(target) +
                "\",\"data/flutter_assets/assets/cf_legal.json\":\"" + sha(legal) + "\"}}");
            File.WriteAllText(target + ".updated", "bundle installer used");
        } else { File.WriteAllText(target + ".opened", "opened"); }
    }
}
'@
Copy-Item -LiteralPath $Runtime -Destination $Package
[IO.File]::AppendAllText($Package, 'CF QS package fixture overlay')
$RuntimeHash = (Get-FileHash -LiteralPath $Runtime).Hash
$PreviousTarget = $env:CF_QS_TEST_TARGET
$env:CF_QS_TEST_TARGET = $Runtime
try {
    $Parent = Microsoft.PowerShell.Management\Start-Process -FilePath $Runtime -ArgumentList 'wait' -WindowStyle Hidden -PassThru
    $Plan = Join-Path $TestRoot 'plan.json'
    @{ mode='installed'; profile='qs'; version='9.9.9'; package=$Package;
       target=$Runtime; runtime=$Runtime; processId=$Parent.Id;
       bytes=(Get-Item -LiteralPath $Package).Length;
       sha256=(Get-FileHash -LiteralPath $Package).Hash.ToLowerInvariant()
    } | ConvertTo-Json | Set-Content -LiteralPath $Plan -Encoding UTF8
    Set-Content -LiteralPath "$Plan.go" -Value go -Encoding ASCII
    # Intercept only the fixture's UAC launch, preserving the real process/wait flow.
    function Start-Process {
        param($FilePath, $ArgumentList, $Verb, $WindowStyle, [switch]$PassThru)
        if ($Verb) {
            if ($FilePath -ne $Package -or $Verb -ne 'RunAs' -or $ArgumentList -ne '--update') {
                throw 'Unexpected elevated installer invocation'
            }
            Set-Content -LiteralPath (Join-Path $TestRoot 'uac-requested') -Value yes
        }
        Microsoft.PowerShell.Management\Start-Process -FilePath $FilePath -ArgumentList $(if ($ArgumentList) { $ArgumentList } else { @('open') }) -WindowStyle Hidden -PassThru:$PassThru
    }
    function Get-CimInstance {
        param($ClassName, $Filter)
        if ($ClassName -ne 'Win32_Process' -or $Filter -notlike "*Name = 'CFLinkQS.exe'*") {
            throw 'Updater queried the wrong installed client profile'
        }
        @()
    }
    & (Join-Path $TaskRoot 'scripts/cf_update_windows.ps1') -Plan $Plan
    $deadline = (Get-Date).AddSeconds(5)
    while (-not (Test-Path -LiteralPath "$Runtime.opened") -and (Get-Date) -lt $deadline) { Start-Sleep -Milliseconds 100 }
    foreach ($item in @("$Plan.done", "$Runtime.updated", "$Runtime.opened", (Join-Path $TestRoot 'uac-requested'))) {
        if (-not (Test-Path -LiteralPath $item)) { throw "Missing fixture evidence: $item" }
    }
    if ((Get-FileHash -LiteralPath $Runtime).Hash -ne $RuntimeHash -or
        $RuntimeHash -eq (Get-FileHash -LiteralPath $Package).Hash) {
        throw 'Updater replaced installed runtime with a wrapper'
    }
    Write-Output 'PASS: installed QS uses --update with UAC, waits for QS profile/metadata and reopens without replacing the runtime directly.'
    Write-Output "Evidence: $TestRoot"
} finally {
    $env:CF_QS_TEST_TARGET = $PreviousTarget
}
