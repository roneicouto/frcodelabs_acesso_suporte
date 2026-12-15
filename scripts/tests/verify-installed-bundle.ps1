$ErrorActionPreference = 'Stop'
$Project = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot '../..'))
$Ast = [Management.Automation.Language.Parser]::ParseFile((Join-Path $Project 'scripts/cf_update_windows.ps1'), [ref]$null, [ref]$null)
$Function = $Ast.Find({param($Node) $Node -is [Management.Automation.Language.FunctionDefinitionAst] -and $Node.Name -eq 'Test-InstalledBundle'}, $true)
. ([ScriptBlock]::Create($Function.Extent.Text))
$Folder = Join-Path ([IO.Path]::GetTempPath()) ('CFLink-bundle-test-' + [Guid]::NewGuid().ToString('N'))
New-Item -ItemType Directory -Path $Folder | Out-Null
Set-Content -LiteralPath (Join-Path $Folder 'CFLink.exe') -Value 'new executable'
Set-Content -LiteralPath (Join-Path $Folder 'librustdesk.dll') -Value 'new native library'
$Files = @{}
foreach ($Name in @('CFLink.exe','librustdesk.dll')) { $Files[$Name] = (Get-FileHash -LiteralPath (Join-Path $Folder $Name)).Hash.ToLowerInvariant() }
$Receipt = Join-Path $Folder 'cf_bundle_manifest.json'
@{format=1;version='9.9.9';profile='full';files=$Files} | ConvertTo-Json -Depth 5 | Set-Content -LiteralPath $Receipt -Encoding UTF8
Test-InstalledBundle $Folder '9.9.9' 'full' 'CFLink.exe'
Write-Output 'PASS: complete bundle verified against its actual files'
Set-Content -LiteralPath (Join-Path $Folder 'librustdesk.dll') -Value 'old native library'
$Rejected = $false
try { Test-InstalledBundle $Folder '9.9.9' 'full' 'CFLink.exe' } catch { $Rejected = $true }
if (-not $Rejected) { throw 'Old DLL was accepted despite a new version marker' }
Write-Output 'PASS: partial update with old native DLL rejected despite new version marker'
$Files = @{'CFLink.exe'=$Files['CFLink.exe'];'../escape.dll'=('a'*64)}
@{format=1;version='9.9.9';profile='full';files=$Files} | ConvertTo-Json -Depth 5 | Set-Content -LiteralPath $Receipt -Encoding UTF8
$Rejected = $false
try { Test-InstalledBundle $Folder '9.9.9' 'full' 'CFLink.exe' } catch { $Rejected = $true }
if (-not $Rejected) { throw 'Unsafe manifest path was accepted' }
Write-Output 'PASS: manifest paths cannot escape the installation directory'
