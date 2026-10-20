#requires -Version 7.0
param([switch]$NoRender,[switch]$PreviewOnly,[string]$ExpectedBlendHash)
$ErrorActionPreference='Stop'
$project=Split-Path (Split-Path $PSScriptRoot -Parent) -Parent
$evidence=Join-Path (Split-Path $project -Parent) 'Starship-Interior/artifacts/blender-corridor-v96'
New-Item -ItemType Directory -Path $evidence -Force | Out-Null
$blend=Join-Path $project 'ArtSource/Corridor/CorridorSample.blend'
if(Test-Path -LiteralPath $blend){
    if(-not $ExpectedBlendHash -or (Get-FileHash -LiteralPath $blend -Algorithm SHA256).Hash -ne $ExpectedBlendHash){throw 'Existing editable Blender source is protected. Review it and supply its current ExpectedBlendHash before regenerating.'}
}
$start=[Diagnostics.ProcessStartInfo]::new()
$start.FileName='C:/Program Files/Blender Foundation/Blender 5.2/blender.exe'
$start.UseShellExecute=$false;$start.CreateNoWindow=$true;$start.WindowStyle='Hidden'
$start.RedirectStandardOutput=$true;$start.RedirectStandardError=$true
foreach($arg in @('--background','--factory-startup','--disable-autoexec','--python-exit-code','1','--python',(Join-Path $PSScriptRoot 'build_corridor.py'))){$start.ArgumentList.Add($arg)}
if($NoRender -or $PreviewOnly){$start.ArgumentList.Add('--')}
if($NoRender){$start.ArgumentList.Add('--no-render')}
if($PreviewOnly){$start.ArgumentList.Add('--preview-only')}
$proc=[Diagnostics.Process]::Start($start)
$stdout=$proc.StandardOutput.ReadToEndAsync();$stderr=$proc.StandardError.ReadToEndAsync()
$proc.WaitForExit()
[IO.File]::WriteAllText((Join-Path $evidence 'blender.log'),$stdout.GetAwaiter().GetResult())
[IO.File]::WriteAllText((Join-Path $evidence 'blender-error.log'),$stderr.GetAwaiter().GetResult())
if($proc.ExitCode -ne 0){throw "Blender failed: $($proc.ExitCode); see $evidence"}
Write-Output 'Background Blender completed; no interactive window was started.'
