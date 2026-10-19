$ErrorActionPreference = 'Stop'
$projectRoot = Split-Path -Parent $PSScriptRoot
Push-Location -LiteralPath $projectRoot
try {
    $info=[System.Diagnostics.ProcessStartInfo]::new()
    $info.FileName=Join-Path $projectRoot 'tools\godot\Godot_v4.7.2-stable_win64.exe'
    $info.WorkingDirectory=$projectRoot
    $info.UseShellExecute=$false
    $info.CreateNoWindow=$true
    $info.WindowStyle=[System.Diagnostics.ProcessWindowStyle]::Hidden
    $info.Arguments='--headless --path . --script scripts/pack.gd --log-file artifacts/pack.log'
    $packProcess=[System.Diagnostics.Process]::Start($info)
    if (-not $packProcess.WaitForExit(30000)) { throw 'Pack still running; inspect artifacts/pack.log.' }
    if ($packProcess.ExitCode -ne 0) { throw 'Pack failed' }
    Copy-Item -LiteralPath 'tools\godot\Godot_v4.7.2-stable_win64.exe' -Destination 'build\Wayfarer.exe'
    Copy-Item -LiteralPath '使用说明.txt' -Destination 'build\使用说明.txt'
    Copy-Item -LiteralPath 'GODOT-LICENSE.txt' -Destination 'build\GODOT-LICENSE.txt'
    Copy-Item -LiteralPath 'assets\pbr\LICENSE.txt' -Destination 'build\材质授权.txt'
    New-Item -ItemType Directory -Force -Path 'build\字体授权' | Out-Null
    Copy-Item -Path 'assets\fonts\*.txt' -Destination 'build\字体授权'
    Copy-Item -LiteralPath 'docs\玩法策划.md' -Destination 'build\玩法策划.md'
    Copy-Item -LiteralPath 'tools\godot\_sc_' -Destination 'build\_sc_'
    Write-Output 'Portable game ready: build\Wayfarer.exe'
} finally { Pop-Location }
