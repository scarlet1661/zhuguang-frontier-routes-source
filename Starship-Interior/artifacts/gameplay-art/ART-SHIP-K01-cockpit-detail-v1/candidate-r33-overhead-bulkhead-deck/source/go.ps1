# Runs run.ps1, waiting (15 s steps) while a client or Unreal process holds the machine.
param([Parameter(Mandatory)][string]$Blend, [Parameter(Mandatory)][string]$Script, [Parameter(Mandatory)][string]$Log,
      [string[]]$Rest = @(), [int]$MaxWaits = 120)
$waits = 0
while ($true) {
    $result = & (Join-Path $PSScriptRoot 'run.ps1') -Blend $Blend -Script $Script -Log $Log -Rest $Rest
    if ("$result" -match 'BUSY' -and $waits -lt $MaxWaits) { Start-Sleep -Seconds 15; $waits++ } else { break }
}
Write-Output "waits $waits; $result"