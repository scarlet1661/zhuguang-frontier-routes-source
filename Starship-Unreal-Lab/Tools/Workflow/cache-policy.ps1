function Get-WfCacheDisposition([string]$Path,[long]$Bytes,[datetime]$LastUseUtc,[long]$FreeBytes,[switch]$Closed) {
    $leaf=[IO.Path]::GetFileName($Path)
    if($Closed){return 'closed'}
    if($leaf -in @('StagedBuilds','Shaders')){return 'disposable-stage'}
    if($FreeBytes -lt 32GB){return 'disk-pressure'}
    if($Bytes -gt 6GB){return 'over-budget'}
    if(([datetime]::UtcNow-$LastUseUtc).TotalHours -ge 24){return 'cold'}
    return 'keep-hot'
}
