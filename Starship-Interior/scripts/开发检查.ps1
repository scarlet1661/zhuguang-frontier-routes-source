param([switch]$Render)
$ErrorActionPreference = 'Stop'
$projectRoot = Split-Path -Parent $PSScriptRoot
$engine = Join-Path $projectRoot 'tools\godot\Godot_v4.7.2-stable_win64.exe'
function Invoke-QuietGodot([string]$Arguments) {
    $info=[System.Diagnostics.ProcessStartInfo]::new()
    $info.FileName=$engine
    $info.WorkingDirectory=$projectRoot
    $info.UseShellExecute=$false
    $info.CreateNoWindow=$true
    $info.WindowStyle=[System.Diagnostics.ProcessWindowStyle]::Hidden
    $info.Arguments=$Arguments
    $process=[System.Diagnostics.Process]::Start($info)
    if (-not $process.WaitForExit(60000)) { throw 'Check still running; inspect its log before retrying.' }
    if ($process.ExitCode -ne 0) { throw 'Godot check failed; inspect the log.' }
}
Push-Location -LiteralPath $projectRoot
try {
    Invoke-QuietGodot '--headless --path . --editor --import --quit --log-file artifacts/import.log'
    if (Select-String -LiteralPath 'artifacts/import.log' -Pattern 'SCRIPT ERROR|ERROR:' -Quiet) { throw 'Godot import reported errors' }
    Invoke-QuietGodot '--headless --path . --script scripts/verify.gd --log-file artifacts/verify.log -- --mission-save=res://artifacts/walk-verification-unused.json'
    if ($Render) {
        $guiEngine = Join-Path $projectRoot 'tools\godot\Godot_v4.7.2-stable_win64.exe'
        $p = Start-Process -FilePath $guiEngine -ArgumentList @('--path','.', '--position','-16000,-16000','--audio-driver','Dummy','--script','scripts/capture.gd','--log-file','artifacts/capture.log') -WorkingDirectory $projectRoot -WindowStyle Hidden -PassThru
        if (-not $p.WaitForExit(60000)) { throw 'Rendering has not finished within 60 seconds; inspect artifacts/capture.log before retrying.' }
        if ($p.ExitCode -ne 0) { throw 'Render verification failed' }
    }
} finally { Pop-Location }
