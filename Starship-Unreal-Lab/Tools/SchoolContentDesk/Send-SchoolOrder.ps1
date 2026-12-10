param([Parameter(Mandatory)][ValidatePattern('^ZG-TEXT-[0-9]+$')][string]$Order,
      [Parameter(Mandatory)][ValidatePattern('^[a-f0-9]{64}$')][string]$Revision)
$ErrorActionPreference='Stop'
[Console]::OutputEncoding=[Text.UTF8Encoding]::new($false)
Add-Type -AssemblyName UIAutomationClient,UIAutomationTypes
Add-Type -Namespace BG -Name Win -MemberDefinition @'
public delegate bool EnumFn(System.IntPtr h,System.IntPtr ctx);
[System.Runtime.InteropServices.DllImport("user32.dll")] public static extern bool EnumWindows(EnumFn visitor,System.IntPtr ctx);
[System.Runtime.InteropServices.DllImport("user32.dll")] public static extern uint GetWindowThreadProcessId(System.IntPtr h,out uint pid);
[System.Runtime.InteropServices.DllImport("user32.dll")] public static extern bool IsIconic(System.IntPtr h);
[System.Runtime.InteropServices.DllImport("user32.dll")] public static extern bool IsWindowVisible(System.IntPtr h);
[System.Runtime.InteropServices.DllImport("user32.dll")] public static extern System.IntPtr GetForegroundWindow();
[System.Runtime.InteropServices.DllImport("user32.dll",CharSet=System.Runtime.InteropServices.CharSet.Unicode)] public static extern int GetWindowText(System.IntPtr h,System.Text.StringBuilder buf,int n);
'@

$desk = Join-Path (Get-Item $PSScriptRoot).Parent.Parent.Parent.FullName '交付包/学校Claude-内容工单'
$brief = Join-Path $desk "工单/$Order.json"
$filed = Join-Path $desk "待审/$Order.$Revision/文稿.json"
$intent = Join-Path $desk "后台派工/$Order.$Revision.intent"
function IsCurrent {
    if (-not [IO.File]::Exists($brief) -or [IO.File]::Exists($filed)) { return $false }
    # Windows PowerShell launched by a different shell may not discover Get-FileHash.
    $hasher = [Security.Cryptography.SHA256]::Create()
    try {
        $hash = [BitConverter]::ToString($hasher.ComputeHash([IO.File]::ReadAllBytes($brief))).Replace('-','')
        return ($hash -eq $Revision -and -not [IO.File]::Exists($filed))
    } finally { $hasher.Dispose() }
}
if ((Test-Path -LiteralPath $intent) -or -not (IsCurrent)) { 'already handled'; exit 0 }
$orig = 'https://claude.ai/chat/9528fc9d-9fc8-44c3-8666-38ea8c56bb48'
$vp = [System.Windows.Automation.ValuePattern]::Pattern
$ds = [System.Windows.Automation.TreeScope]::Descendants
$tc = [System.Windows.Automation.Condition]::TrueCondition
$docs = @()
$procs = @(Get-Process -Name claude -ErrorAction SilentlyContinue | Where-Object { $_.Path -match 'WindowsApps.*Claude|AppData.*(anthropic|claude).*Claude\.exe$' })
$windows = [Collections.Generic.List[IntPtr]]::new()
[void][BG.Win]::EnumWindows({param($h,$ctx)
    [uint32]$owner=0
    [void][BG.Win]::GetWindowThreadProcessId($h,[ref]$owner)
    if ($owner -in $procs.Id -and [BG.Win]::IsIconic($h) -and [BG.Win]::IsWindowVisible($h)) { $windows.Add($h) }
    return $true
},[IntPtr]::Zero)
foreach ($w in $windows) {
    $root = [System.Windows.Automation.AutomationElement]::FromHandle($w)
    foreach ($e in $root.FindAll($ds, $tc)) {
        if ($e.Current.ControlType -eq [System.Windows.Automation.ControlType]::Document -and
            $e.GetCurrentPattern($vp).Current.Value.TrimEnd('/') -ceq $orig) {
            $docs += [pscustomobject]@{ Element=$e; Window=$w }
        }
    }
}
if ($docs.Count -ne 1) { "waiting for minimized original school chat (windows=$($windows.Count), matching=$($docs.Count))"; exit 3 }
$doc=$docs[0].Element
$win=$docs[0].Window
function Guard {
    if (-not [BG.Win]::IsIconic($win) -or [BG.Win]::GetForegroundWindow() -eq $win -or
        $doc.GetCurrentPattern($vp).Current.Value.TrimEnd('/') -cne $orig) { throw 'School chat state changed' }
}
function Elements { $doc.FindAll($ds,$tc) }
$els = @(Elements)
if (@($els | Where-Object {$_.Current.Name -eq 'John Emory University'}).Count -ne 1) { 'waiting for school account'; exit 3 }
if ($els.Current.Name -contains '停止回复') { 'chat busy'; exit 3 }
$msg = "《逐光》正式派工。请用 read_content_order 读取当前待写工单，核对返回的 revision 为 $Revision 后，只做这一版。沿用已有草稿，按本单的事实、字段和写作指导写齐全部正文，用 submit_content 实际交稿。收到本地成功回执后简短报告，停在这一单；若版本不符、已经交稿或提交失败，请说明。"
$boxes = @($els | Where-Object {$_.Current.AutomationId -eq 'box'})
if ($boxes.Count -ne 1) { 'composer unavailable'; exit 3 }
$value = $boxes[0].GetCurrentPattern($vp)
$previous = $value.Current.Value.Trim()
if ($previous -and $previous -cne $msg) { 'user draft present'; exit 3 }
if ($els.Current.Name -contains ('您说：'+$msg)) { 'sent'; exit 0 }
Guard
if (-not $previous) { $value.SetValue($msg) }
# Check the editable contents and the enabled button together, while the editor exposes both.
$sendCondition = [System.Windows.Automation.PropertyCondition]::new([System.Windows.Automation.AutomationElement]::NameProperty,'发送消息')
for ($attempt=0; $attempt -lt 12; $attempt++) {
    Guard
    $send = $doc.FindFirst($ds,$sendCondition)
    $draft = $value.Current.Value.Trim()
    if ($send -and $send.Current.IsEnabled -and $draft -ceq $msg) { break }
    Start-Sleep -Milliseconds 125
}
if (-not $send -or -not $send.Current.IsEnabled -or $draft -cne $msg) { "draft not ready (length=$($draft.Length), send=$([bool]$send))"; exit 3 }
$invoke = $send.GetCurrentPattern([System.Windows.Automation.InvokePattern]::Pattern)
if (-not (IsCurrent)) { 'order changed'; exit 3 }
Guard
# Reserve before the external side effect. Never replay an uncertain send after a crash.
$reservation = [IO.File]::Open($intent,[IO.FileMode]::CreateNew,[IO.FileAccess]::Write,[IO.FileShare]::Read)
$reservation.Dispose()
Guard
$invoke.Invoke()
for ($i=0;$i -lt 16;$i++) {
    Guard
    if ((@(Elements).Current.Name -contains ('您说：'+$msg))) { 'sent'; exit 0 }
    Start-Sleep -Milliseconds 350
}
'delivery unconfirmed; reserved against replay'; exit 4

