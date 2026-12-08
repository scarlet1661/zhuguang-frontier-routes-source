param(
    [ValidateSet('Doctor','Prepare','Review','LoginThenReview','DeepSeekDoctor','DeepSeekReview')][string]$Action='Doctor',
    [ValidateSet('helm','gameplay','upgrades','hull','equipment','spaceport','portlabel','blockout')][string]$Scope='helm',
    [ValidateSet('low','medium','high')][string]$ReviewEffort='medium',
    [ValidateRange(0,900)][int]$ReviewTimeoutSeconds=0
)
$ErrorActionPreference='Stop'
$projectRoot=Split-Path -Parent $PSScriptRoot
$config=Get-Content -LiteralPath (Join-Path $projectRoot 'collaboration/local.json') -Raw | ConvertFrom-Json
if($Action -in @('DeepSeekDoctor','DeepSeekReview')) {
    & (Join-Path $PSScriptRoot 'deepseek-review.ps1') -Action $(if($Action -eq 'DeepSeekDoctor'){'Doctor'}else{'Review'})
    exit $LASTEXITCODE
}
$reviewRoot=Join-Path $projectRoot 'artifacts/collaboration'
New-Item -ItemType Directory -Force -Path $reviewRoot | Out-Null

function Write-Json($Path,$Value) {
    $Value | ConvertTo-Json -Depth 12 | Set-Content -LiteralPath $Path -Encoding utf8
}
function Find-Claude {
    if(Test-Path -LiteralPath $config.claudeExecutable) { return $config.claudeExecutable }
    # Desktop updates can replace the versioned Code runtime.
    $cache=Join-Path $env:LOCALAPPDATA 'Packages/Claude_pzs8sxrjxfjjc/LocalCache/Roaming/Claude/claude-code'
    if(Test-Path -LiteralPath $cache) {
        $candidate=Get-ChildItem -LiteralPath $cache -Directory |
            Where-Object Name -match '^\d+\.\d+\.\d+$' |
            Sort-Object {[version]$_.Name} -Descending |
            ForEach-Object {Get-ChildItem -LiteralPath $_.FullName -Filter claude.exe -Recurse -File} |
            Select-Object -First 1
        if($candidate) { return $candidate.FullName }
    }
    $command=Get-Command claude.exe -ErrorAction SilentlyContinue
    if($command -and $command.Source -notmatch 'WindowsApps\\Claude_[^\\]+\\app\\claude.exe$') {return $command.Source}
    throw 'Claude Code CLI not found. Configure collaboration/local.json.'
}
function Run-Claude([string[]]$Arguments,[string]$WorkingDirectory,[string]$InputText='',[int]$Timeout=30) {
    $info=[Diagnostics.ProcessStartInfo]::new()
    $info.FileName=Find-Claude
    $info.WorkingDirectory=$WorkingDirectory
    $info.UseShellExecute=$false
    $info.CreateNoWindow=$true
    $info.WindowStyle=[Diagnostics.ProcessWindowStyle]::Hidden
    $info.RedirectStandardInput=$true
    $info.RedirectStandardOutput=$true
    $info.RedirectStandardError=$true
    $info.StandardInputEncoding=[Text.UTF8Encoding]::new($false)
    $info.StandardOutputEncoding=[Text.UTF8Encoding]::new($false)
    $info.StandardErrorEncoding=[Text.UTF8Encoding]::new($false)
    foreach($argument in $Arguments) { $info.ArgumentList.Add($argument) }
    if($config.claudeConfigDirectory) { $info.Environment['CLAUDE_CONFIG_DIR']=$config.claudeConfigDirectory }
    $info.Environment['CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC']='1'
    $p=[Diagnostics.Process]::Start($info)
    $stdout=$p.StandardOutput.ReadToEndAsync()
    $stderr=$p.StandardError.ReadToEndAsync()
    if($InputText) {$p.StandardInput.Write($InputText)}
    $p.StandardInput.Close()
    if(-not $p.WaitForExit($Timeout*1000)) {
        $p.Kill($true); $p.WaitForExit()
        return @{exitCode=124;stdout=$stdout.Result;stderr='Timed out';timedOut=$true}
    }
    return @{exitCode=$p.ExitCode;stdout=$stdout.Result;stderr=$stderr.Result;timedOut=$false}
}
function Get-Auth {
    $result=Run-Claude -Arguments @('auth','status') -WorkingDirectory $projectRoot
    try {
        $auth=$result.stdout | ConvertFrom-Json
        return @{loggedIn=($auth.loggedIn -eq $true);method=$auth.authMethod;configDirectory=$auth.configDirectory;exitCode=$result.exitCode}
    } catch { return @{loggedIn=$false;method='unknown';exitCode=$result.exitCode} }
}
function Prepare-Review {
	# Refuse to label old captures as a review of newer code.
	$evidenceFile=if($Scope -eq 'gameplay'){'collaboration/gameplay-evidence.json'}else{'collaboration/evidence.json'}
	if($Scope -eq 'upgrades'){$evidenceFile='collaboration/upgrades-evidence.json'}
	if($Scope -eq 'hull'){$evidenceFile='collaboration/hull-evidence.json'}
	if($Scope -eq 'equipment'){$evidenceFile='collaboration/equipment-evidence.json'}
	if($Scope -eq 'spaceport'){$evidenceFile='collaboration/spaceport-evidence.json'}
	if($Scope -eq 'portlabel'){$evidenceFile='collaboration/portlabel-evidence.json'}
	if($Scope -eq 'blockout'){$evidenceFile='collaboration/blockout-evidence.json'}
	foreach($entry in (Get-Content -LiteralPath (Join-Path $projectRoot $evidenceFile) -Raw | ConvertFrom-Json)) {
		if((Get-FileHash -LiteralPath (Join-Path $projectRoot $entry.source)).Hash -ne $entry.sha256) {
			throw 'Review evidence is stale. Refresh game captures and collaboration/evidence.json before reviewing changed code.'
		}
	}
    $id=(Get-Date -Format 'yyyyMMdd-HHmmss')+'-'+[guid]::NewGuid().ToString('N').Substring(0,6)
    $run=Join-Path $reviewRoot $id
    $inputPath=Join-Path $run 'input'
    New-Item -ItemType Directory -Force -Path $inputPath | Out-Null
    # Explicit allowlist: no user saves, logs, secrets, account data or entire project scan.
    $files=@('src/flight_ui.gd','src/hud.gd','src/flight.gd','src/typography.gd')
    $screens=@{
        'cruise-720.png'='artifacts/market-v25/release-final/artifacts/helm/02-cruise-1024.png'
        'cruise-1080.png'='artifacts/market-v25/release-final/artifacts/helm/02-cruise-1920.png'
        'warning-720.png'='artifacts/market-v25/release-final/artifacts/helm/02-cold-alert-720.png'
        'docked-720.png'='artifacts/market-v25/release-final/artifacts/helm/01-mixed-cargo-720.png'
        'cockpit-1080.png'='artifacts/market-v25/release-final/artifacts/helm/03-cockpit-dashboard-1080.png'
        'cockpit-720.png'='artifacts/market-v25/release-final/artifacts/helm/04-cockpit-1024.png'
        'short-toast-720.png'='artifacts/market-v25/release-final/artifacts/helm/02b-short-toast-720.png'
        'braking-720.png'='artifacts/market-v25/release-final/artifacts/helm/02c-braking-720.png'
        'docked-cockpit-720.png'='artifacts/market-v25/release-final/artifacts/helm/05-docked-cockpit-720.png'
        'docked-cockpit-1080.png'='artifacts/market-v25/release-final/artifacts/helm/05-docked-cockpit-1080.png'
    }
    if($Scope -eq 'gameplay') {
        $files=@('src/flight_ui.gd','src/hud.gd','src/flight.gd','src/economy.gd','src/cold_chain.gd','src/commerce_ui.gd','src/mission_ui.gd','src/mission.gd')
        $screens=@{
            'market-after-purchase-720.png'='artifacts/market-v25/release-final/artifacts/market/04-market-after-purchase-720.png'
            'arrival-market-720.png'='artifacts/market-v25/release-final/artifacts/free/01a-arrival-market.png'
            'orders-720.png'='artifacts/market-v25/release-final/artifacts/market/01-orders-720.png'
            'market-overview-720.png'='artifacts/market-v25/release-final/artifacts/market/02-market-720.png'
            'medicine-quote-720.png'='artifacts/market-v25/release-final/artifacts/market/03-medicine-quote-720.png'
            'fault-options-720.png'='artifacts/market-v25/release-final/artifacts/market/07-fault-options-720.png'
            'arrival-costs-720.png'='artifacts/market-v25/release-final/artifacts/free/01b-arrival-cost-breakdown.png'
        }
    }
    if($Scope -eq 'upgrades') {
        $files=@('src/economy.gd','src/mission.gd','src/cold_chain.gd','src/upgrades_ui.gd','src/mission_ui.gd','src/flight_ui.gd','src/kestrel_art.gd','src/hull_surface.gd')
        $screens=@{
            'upgrades-720.png'='artifacts/upgrades-v26/ui4/01-upgrades-720.png'
            'upgrade-preview-720.png'='artifacts/upgrades-v26/ui4/02-preview-720.png'
            'installed-1080.png'='artifacts/upgrades-v26/ui4/04-installed-1080.png'
            'full-hold-720.png'='artifacts/upgrades-v26/ui4/06-full-hold-720.png'
            'hull-before.png'='artifacts/upgrades-v26/hull-before/01-forward.png'
            'hull-aft-before.png'='artifacts/upgrades-v26/hull-before/02-aft.png'
            'hull-after.png'='artifacts/upgrades-v26/release-v2/artifacts/hull/01-forward.png'
            'hull-aft.png'='artifacts/upgrades-v26/release-v2/artifacts/hull/02-aft.png'
        }
    }
    if($Scope -eq 'hull') {
        $files=@('src/kestrel_art.gd','src/hull_surface.gd','src/starter_ship.gd')
        $screens=@{
            'aft-before-fix.png'='artifacts/upgrades-v26/release-v2/artifacts/hull/02-aft.png'
            'aft-final.png'='artifacts/upgrades-v26/release-v4/artifacts/hull/02-aft.png'
            'front-final.png'='artifacts/upgrades-v26/release-v4/artifacts/hull/01-forward.png'
        }
    }
    if($Scope -eq 'equipment') {
        $files=@('src/upgrade_art.gd','src/berth_art.gd','src/starter_ship.gd','src/mission_props.gd','src/flight.gd','src/workbay_art.gd')
        $screens=@{
            'mk0-rack.png'='artifacts/upgrade-art-v27/release-v2/artifacts/equipment/mk0-rack-detail.png'
            'mk1-rack.png'='artifacts/upgrade-art-v27/release-v2/artifacts/equipment/mk1-rack-detail.png'
            'mk2-rack.png'='artifacts/upgrade-art-v27/release-v2/artifacts/equipment/mk2-rack-detail.png'
            'both-racks.png'='artifacts/upgrade-art-v27/release-v2/artifacts/equipment/mk2-cargo.png'
            'mk0-cold.png'='artifacts/upgrade-art-v27/release-v2/artifacts/equipment/mk0-cold.png'
            'mk2-cold.png'='artifacts/upgrade-art-v27/release-v2/artifacts/equipment/mk2-cold.png'
            'mk0-service.png'='artifacts/upgrade-art-v27/release-v2/artifacts/equipment/mk0-service.png'
            'mk2-service.png'='artifacts/upgrade-art-v27/release-v2/artifacts/equipment/mk2-service.png'
            'docked.png'='artifacts/upgrade-art-v27/release-v2/artifacts/berth/01-docked.png'
            'flight.png'='artifacts/upgrade-art-v27/release-v2/artifacts/berth/03-clean-flight.png'
            'belly.png'='artifacts/upgrade-art-v27/release-v2/artifacts/berth/04-belly-doors.png'
            'boarding.png'='artifacts/upgrade-art-v27/release-v2/artifacts/berth/07-boarding.png'
        }
    }
    if($Scope -eq 'spaceport') {
        $files=@('src/station_art.gd','src/berth_art.gd','src/flight.gd','src/starter_ship.gd','src/ship_finish.gd')
        $screens=@{
            'before-port.png'='artifacts/upgrade-art-v27/release-v2/artifacts/berth/01-docked.png'
            'docked.png'='artifacts/spaceport-v28/release-v2/artifacts/port/01-docked.png'
            'port.png'='artifacts/spaceport-v28/release-v2/artifacts/port/01-docked-port.png'
            'station.png'='artifacts/port-blockout-v29/release-v3/artifacts/port/01-docked-overview.png'
            'terminal.png'='artifacts/spaceport-v28/release-v2/artifacts/port/01-docked-terminal.png'
            'arrival.png'='artifacts/spaceport-v28/release-v2/artifacts/port/06-arrival-station.png'
            'boarding.png'='artifacts/spaceport-v28/release-v2/artifacts/port/07-boarding.png'
            'concourse.png'='artifacts/spaceport-v28/release-v2/artifacts/port/08-concourse.png'
        }
    }
    if($Scope -eq 'portlabel') {
        $files=@('src/starter_ship.gd','src/station_art.gd')
        $screens=@{
            'boarding-before.png'='artifacts/spaceport-v28/art5/07-boarding.png'
            'boarding-final.png'='artifacts/spaceport-v28/label1/01-boarding-header.png'
            'boarding-close.png'='artifacts/spaceport-v28/label1/02-header-close.png'
            'station-entrance.png'='artifacts/spaceport-v28/label1/03-station-entrance.png'
        }
    }
    if($Scope -eq 'blockout') {
        $files=@('src/hull_surface.gd','src/kestrel_art.gd','src/hull_form.gd','scripts/hull_fields_verify.gd','scripts/cargo_bays_verify.gd','artifacts/hull-fields-v65/context.txt','artifacts/hull-fields-v65/verification.txt')
        $screens=@{'bow-comparison.png'='artifacts/hull-fields-v65/bow-comparison.png';'roof-comparison.png'='artifacts/hull-fields-v65/roof-comparison.png';'side-comparison.png'='artifacts/hull-fields-v65/side-comparison.png'}
    }
    $manifest=@()
    foreach($relative in $files) {
        $source=Join-Path $projectRoot $relative
        $destination=Join-Path $inputPath (Split-Path -Leaf $relative)
        Copy-Item -LiteralPath $source -Destination $destination
        $manifest+=@{source=$relative;file=(Split-Path -Leaf $relative);sha256=(Get-FileHash -LiteralPath $source).Hash}
    }
    foreach($name in $screens.Keys) {
        $source=Join-Path $projectRoot $screens[$name]
        Copy-Item -LiteralPath $source -Destination (Join-Path $inputPath $name)
        $manifest+=@{source=$screens[$name];file=$name;sha256=(Get-FileHash -LiteralPath $source).Hash}
    }
    $briefFile=if($Scope -eq 'gameplay'){'collaboration/gameplay-ui-brief.txt'}else{'collaboration/review-brief.txt'}
    if($Scope -eq 'upgrades'){$briefFile='collaboration/upgrades-brief.txt'}
    if($Scope -eq 'hull'){$briefFile='collaboration/hull-brief.txt'}
    if($Scope -eq 'equipment'){$briefFile='collaboration/equipment-brief.txt'}
    if($Scope -eq 'spaceport'){$briefFile='collaboration/spaceport-brief.txt'}
    if($Scope -eq 'portlabel'){$briefFile='collaboration/portlabel-brief.txt'}
    if($Scope -eq 'blockout'){$briefFile='collaboration/blockout-brief.txt'}
    Copy-Item -LiteralPath (Join-Path $projectRoot $briefFile) -Destination (Join-Path $inputPath 'brief.txt')
    Write-Json (Join-Path $run 'manifest.json') $manifest
    Write-Json (Join-Path $reviewRoot 'latest.json') @{run=$run;status='prepared';at=(Get-Date).ToString('o')}
    return $run
}
function Publish-Status($Run,$Status,$Extra=@{}) {
    $data=@{run=$Run;status=$Status;at=(Get-Date).ToString('o');deepseekCalled=$false}
    foreach($key in $Extra.Keys) {$data[$key]=$Extra[$key]}
    Write-Json (Join-Path $Run 'status.json') $data
    Write-Json (Join-Path $reviewRoot 'latest.json') $data
    return $data
}
$runLock=$null
if($Action -in @('Prepare','Review','LoginThenReview')) {
    try {
        $runLock=[IO.File]::Open((Join-Path $reviewRoot 'run.lock'),[IO.FileMode]::OpenOrCreate,[IO.FileAccess]::ReadWrite,[IO.FileShare]::None)
    } catch {
        Write-Output 'A review or login is already running; no duplicate request was started.'
        exit 5
    }
}
try {
if($Action -eq 'Doctor') {
    $auth=Get-Auth
    $version=Run-Claude -Arguments @('--version') -WorkingDirectory $projectRoot
    $data=@{executable=(Find-Claude);version=$version.stdout.Trim();auth=$auth;deepseekEnabled=$config.deepseekEnabled;keyFile=$config.deepseekKeyFile;consoleWindow=$false}
    Write-Json (Join-Path $reviewRoot 'doctor.json') $data
    $data | ConvertTo-Json -Depth 5
    exit 0
}
$run=Prepare-Review
if($Action -eq 'Prepare') { $run; exit 0 }
$auth=Get-Auth
if(-not $auth.loggedIn -and $Action -eq 'LoginThenReview') {
    Publish-Status $run 'awaiting_browser_login' | Out-Null
    # This action is only started by the user's explicit click. It may open the
    # official browser login, but neither this wrapper nor its CLI shows a console.
    $login=Run-Claude -Arguments @('auth','login','--claudeai') -WorkingDirectory $projectRoot -Timeout 600
    # Never persist or print login URLs, authorization codes or raw auth output.
    $auth=Get-Auth
}
if(-not $auth.loggedIn) {
    Publish-Status $run 'blocked_auth' @{message='Claude desktop is installed, but the independent Code CLI requires official login.'} | ConvertTo-Json
    exit 3
}
$inputPath=Join-Path $run 'input'
$cliArgs=@('-p','--restricted','--tools','Read','--allowedTools','Read','--permission-prompts','none',
    '--disallowedTools','mcp__*','--strict-mcp-config','--mcp-config',(Join-Path $projectRoot 'collaboration/empty-mcp.json'),
    '--settings',(Join-Path $projectRoot 'collaboration/review-settings.json'),
    '--no-session-persistence','--output-format','stream-json','--verbose','--max-turns',[string]$(if($Scope -eq 'blockout'){12}else{$config.maxTurns}),
    '--max-budget-usd',$config.maxBudgetUsd.ToString([Globalization.CultureInfo]::InvariantCulture))
$cliArgs+=@('--effort',$ReviewEffort)
$prompt=Get-Content -LiteralPath (Join-Path $inputPath 'brief.txt') -Raw
$names=@((Get-Content -LiteralPath (Join-Path $run 'manifest.json') -Raw | ConvertFrom-Json) | ForEach-Object {$_.file})
$prompt+="`n`n材料清单（确切相对文件名；Read 不能列目录，不要猜测路径）：`n"+($names -join "`n")
$prompt+="`n`nReview only files in the current working directory. Read the supplied PNGs using Read. Return your complete Chinese review in the final response. Do not write files."
Publish-Status $run 'running' @{maxTurns=$(if($Scope -eq 'blockout'){12}else{$config.maxTurns});estimatedBudgetUsd=$config.maxBudgetUsd} | Out-Null
$reviewTimeout=if($ReviewTimeoutSeconds -gt 0){$ReviewTimeoutSeconds}else{$config.timeoutSeconds}
$result=Run-Claude -Arguments $cliArgs -WorkingDirectory $inputPath -InputText $prompt -Timeout $reviewTimeout
$response=$null
$reads=@{}
$readSuccess=@()
foreach($line in ($result.stdout -split "`n")) {
    try {$event=$line | ConvertFrom-Json -ErrorAction Stop} catch {continue}
    if($event.type -eq 'result') {$response=$event}
    foreach($block in $event.message.content) {
        if($block.type -eq 'tool_use' -and $block.name -eq 'Read') {$reads[$block.id]=$block.input.file_path}
        if($block.type -eq 'tool_result' -and -not $block.is_error -and $reads.ContainsKey($block.tool_use_id)) {
            $readSuccess+=Split-Path -Leaf $reads[$block.tool_use_id]
        }
    }
}
Write-Json (Join-Path $run 'read-evidence.json') @($readSuccess | Select-Object -Unique)
# Keep final metadata, not raw tool output or embedded image payloads.
Write-Json (Join-Path $run 'response.json') $response
$unchanged=$true
foreach($entry in (Get-Content (Join-Path $run 'manifest.json') -Raw | ConvertFrom-Json)) {
    if((Get-FileHash -LiteralPath (Join-Path $projectRoot $entry.source)).Hash -ne $entry.sha256) {$unchanged=$false}
}
if($result.exitCode -ne 0 -or -not $response -or $response.is_error -or -not $response.result) {
    # Do not dump raw stderr or authentication details into reports.
    Publish-Status $run 'failed' @{exitCode=$result.exitCode;timedOut=$result.timedOut;sourceUnchanged=$unchanged;reason=$response.subtype} | ConvertTo-Json
    exit 4
}
$response.result | Set-Content -LiteralPath (Join-Path $run 'claude-review.md') -Encoding utf8
$sufficient=(@($readSuccess | Where-Object {$_ -like '*.png'} | Select-Object -Unique).Count -ge 3 -and $readSuccess -contains 'flight_ui.gd' -and $readSuccess -contains 'hud.gd')
if($Scope -eq 'gameplay') {
    $requiredReads=@('market-after-purchase-720.png','arrival-market-720.png','orders-720.png','market-overview-720.png','medicine-quote-720.png','fault-options-720.png','arrival-costs-720.png','flight_ui.gd','economy.gd','cold_chain.gd','commerce_ui.gd','mission_ui.gd','mission.gd')
    $sufficient=@($requiredReads | Where-Object {$readSuccess -notcontains $_}).Count -eq 0
}
$status=if($sufficient){'complete'}else{'incomplete_evidence'}
if($Scope -eq 'upgrades') {
    $requiredReads=@('upgrades-720.png','upgrade-preview-720.png','installed-1080.png','full-hold-720.png','hull-before.png','hull-after.png','hull-aft.png','hull-aft-before.png','economy.gd','mission.gd','cold_chain.gd','upgrades_ui.gd','mission_ui.gd','kestrel_art.gd')
    $sufficient=@($requiredReads | Where-Object {$readSuccess -notcontains $_}).Count -eq 0
    $status=if($sufficient -and $unchanged){'complete'}else{'incomplete_evidence'}
}
if($Scope -eq 'hull') {
    $requiredReads=@('aft-before-fix.png','aft-final.png','front-final.png','kestrel_art.gd','hull_surface.gd','starter_ship.gd')
    $sufficient=@($requiredReads | Where-Object {$readSuccess -notcontains $_}).Count -eq 0
    $status=if($sufficient -and $unchanged){'complete'}else{'incomplete_evidence'}
}
if($Scope -eq 'equipment') {
    $requiredReads=@('upgrade_art.gd','berth_art.gd','starter_ship.gd','mission_props.gd','flight.gd','workbay_art.gd','mk0-rack.png','mk1-rack.png','mk2-rack.png','both-racks.png','mk0-cold.png','mk2-cold.png','mk0-service.png','mk2-service.png','docked.png','flight.png','belly.png','boarding.png')
    $sufficient=@($requiredReads | Where-Object {$readSuccess -notcontains $_}).Count -eq 0
    $status=if($sufficient -and $unchanged){'complete'}else{'incomplete_evidence'}
}
if($Scope -eq 'spaceport') {
    $requiredReads=@('station_art.gd','berth_art.gd','flight.gd','starter_ship.gd','ship_finish.gd','before-port.png','docked.png','port.png','station.png','terminal.png','arrival.png','boarding.png','concourse.png')
    $sufficient=@($requiredReads | Where-Object {$readSuccess -notcontains $_}).Count -eq 0
    $status=if($sufficient -and $unchanged){'complete'}else{'incomplete_evidence'}
}
if($Scope -eq 'portlabel') {
    $requiredReads=@('starter_ship.gd','station_art.gd','boarding-before.png','boarding-final.png','boarding-close.png','station-entrance.png')
    $sufficient=@($requiredReads | Where-Object {$readSuccess -notcontains $_}).Count -eq 0
    $status=if($sufficient -and $unchanged){'complete'}else{'incomplete_evidence'}
}
if($Scope -eq 'blockout') {
    $requiredReads=@('hull_surface.gd','kestrel_art.gd','hull_form.gd','hull_fields_verify.gd','cargo_bays_verify.gd','context.txt','verification.txt','bow-comparison.png','roof-comparison.png','side-comparison.png')
    $sufficient=@($requiredReads | Where-Object {$readSuccess -notcontains $_}).Count -eq 0
    $status=if($sufficient -and $unchanged){'complete'}else{'incomplete_evidence'}
}
Publish-Status $run $status @{sourceUnchanged=$unchanged;estimatedCostUsd=$response.total_cost_usd;report=(Join-Path $run 'claude-review.md');modelUsage=$response.modelUsage;visualEvidenceVerified=$sufficient} | ConvertTo-Json -Depth 6


} finally { if($runLock) { $runLock.Dispose() } }














