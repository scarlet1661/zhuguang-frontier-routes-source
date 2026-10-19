param(
    [Parameter(Mandatory=$true)][string]$Script,
    [Parameter(Mandatory=$true)][string]$Log,
    [string]$Save,
    [string]$Output,
    [switch]$Headless,
    [switch]$Packed,
    [switch]$PortBlockout
)
$ErrorActionPreference='Stop'
$projectRoot=Split-Path -Parent $PSScriptRoot
$info=[System.Diagnostics.ProcessStartInfo]::new()
$info.FileName=Join-Path $projectRoot 'tools\godot\Godot_v4.7.2-stable_win64.exe'
$info.WorkingDirectory=$projectRoot
$info.UseShellExecute=$false
$info.CreateNoWindow=$true
$info.WindowStyle=[System.Diagnostics.ProcessWindowStyle]::Hidden
# GUI binary + no console + off-screen, unfocused render window.
$arguments='--path . --position -16000,-16000 --no-focus --audio-driver Dummy'
if ($Headless) { $arguments+=' --headless' }
if ($Packed) { $arguments+=' --main-pack build/Wayfarer.pck' }
$arguments+=' --script "'+$Script+'" --log-file "'+$Log+'" --'
if ($PortBlockout) { $arguments+=' --port-blockout' }
if ($Save) { $arguments+=' "--mission-save='+$Save+'"' }
if ($Output) { $arguments+=' "--capture-output='+$Output+'"' }
$info.Arguments=$arguments
$process=[System.Diagnostics.Process]::Start($info)
[pscustomobject]@{ProcessId=$process.Id;Log=$Log;ConsoleWindow=$false}
