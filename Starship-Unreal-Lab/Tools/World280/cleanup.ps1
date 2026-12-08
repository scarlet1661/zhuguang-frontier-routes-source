$ErrorActionPreference = 'Stop'
$host280 = 'C:\Users\A\AppData\Local\Temp\WayfarerRuntimeBuild\20261031-213640-1d70c730'
$out280 = 'C:\Users\A\Documents\ChatGPT\游戏\Starship-Unreal-Lab\Automation\Evidence\MiningTrial280-20261101'
$target280 = 'C:\Users\A\AppData\Local\Temp\WayfarerRuntimeBuild\20261031-213640-1d70c730\Plugins\Mining280Preview\Intermediate'
$resolved280 = (Resolve-Path -LiteralPath $target280).ProviderPath
if ($resolved280 -ne $target280 -or -not $resolved280.StartsWith($host280 + '\Plugins\Mining280Preview\', [StringComparison]::OrdinalIgnoreCase)) { throw 'Unexpected cleanup target' }
$active280 = @(Get-CimInstance Win32_Process | Where-Object { $_.Name -in @('UnrealEditor.exe','UnrealEditor-Cmd.exe','dotnet.exe','ShaderCompileWorker.exe') -and $_.CommandLine -like "*$host280*" })
if ($active280.Count) { throw 'Isolated host still in use' }
$reparse280 = @(Get-Item -LiteralPath $host280,($host280+'\Plugins'),($host280+'\Plugins\Mining280Preview'),$resolved280; Get-ChildItem -LiteralPath $resolved280 -Recurse -Force) | Where-Object { $_.Attributes -band [IO.FileAttributes]::ReparsePoint }
if ($reparse280) { throw 'Reparse point found' }
$protected280 = @(Get-ChildItem -LiteralPath ($host280+'\Plugins\Mining280Preview\Binaries'),($host280+'\Plugins\Mining280Preview\Source'),($host280+'\Content\Mining280') -File -Recurse)
$hashes280 = @{}; foreach ($f280 in $protected280) { $hashes280[$f280.FullName] = (Get-FileHash -LiteralPath $f280.FullName -Algorithm SHA256).Hash }
$files280 = @(Get-ChildItem -LiteralPath $resolved280 -Recurse -File -Force)
$record280 = [ordered]@{ task='MAIN280'; target=$resolved280; files=$files280.Count; bytes=($files280|Measure-Object Length -Sum).Sum; protectedFiles=$hashes280.Count; deleted=$false }
$record280 | ConvertTo-Json | Set-Content -LiteralPath ($out280+'\cleanup.json') -Encoding utf8
Remove-Item -LiteralPath $resolved280 -Recurse -Force
foreach ($pair280 in $hashes280.GetEnumerator()) { if ((Get-FileHash -LiteralPath $pair280.Key -Algorithm SHA256).Hash -ne $pair280.Value) { throw 'Preserved file changed' } }
$record280.deleted = -not (Test-Path -LiteralPath $resolved280)
$record280 | ConvertTo-Json | Set-Content -LiteralPath ($out280+'\cleanup.json') -Encoding utf8
$record280 | ConvertTo-Json
