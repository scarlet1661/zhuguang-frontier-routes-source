# Shared boundaries. Callers still supply an explicit generated role and positive allowlist.
function Assert-WfGeneratedPath([string]$Path,[string]$Root,[switch]$Tree) {
    $rootFull=[IO.Path]::GetFullPath($Root).TrimEnd('\')
    $full=[IO.Path]::GetFullPath($Path)
    if(!$full.StartsWith($rootFull+'\',[StringComparison]::OrdinalIgnoreCase) -or $full -match '(?i)[\\/](PlayerData|\.git|Starship-Unity-Lab|Starship-Interior)(?:[\\/]|$)'){throw "Outside generated scope: $full"}
    for($p=$full;$p;$p=[IO.Path]::GetDirectoryName($p)){
        $i=Get-Item -LiteralPath $p -Force -ErrorAction Stop
        if($i.Attributes -band [IO.FileAttributes]::ReparsePoint){throw "Linked path refused: $p"}
    }
    if($Tree){
        $todo=[Collections.Generic.Stack[string]]::new();$todo.Push($full)
        while($todo.Count){foreach($child in Get-ChildItem -LiteralPath $todo.Pop() -Force -ErrorAction Stop){
            if($child.Name -in @('PlayerData','.git','Starship-Interior','Starship-Unity-Lab') -or ($child.Attributes -band [IO.FileAttributes]::ReparsePoint)){throw "Protected descendant: $($child.FullName)"}
            if($child.PSIsContainer){$todo.Push($child.FullName)}
        }}
    }
    return $full
}
function Assert-WfHostIdle([string[]]$Hosts){
    $processes=@(Get-CimInstance Win32_Process -ErrorAction Stop)
    foreach($ref in $Hosts){
        $base=[IO.Path]::GetFullPath($ref).TrimEnd('\')
        foreach($p in $processes){
            if(($p.ExecutablePath -and $p.ExecutablePath.StartsWith($base+'\',[StringComparison]::OrdinalIgnoreCase)) -or ($p.CommandLine -and $p.CommandLine.Contains($base,[StringComparison]::OrdinalIgnoreCase))){throw "Host referenced by PID $($p.ProcessId)"}
        }
    }
}
