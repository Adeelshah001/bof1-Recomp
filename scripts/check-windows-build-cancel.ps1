param([Parameter(Mandatory = $true)][string]$Launcher)

$ErrorActionPreference = 'Stop'
if (-not [Environment]::UserInteractive) { throw 'The build-cancel probe requires a Windows desktop.' }
Add-Type -AssemblyName System.Drawing
Add-Type -TypeDefinition @'
using System;
using System.Runtime.InteropServices;
using System.Text;
public static class BuildCancelProbe {
    [DllImport("user32.dll", CharSet=CharSet.Unicode)] public static extern IntPtr FindWindow(string type, string title);
    [DllImport("user32.dll", CharSet=CharSet.Unicode)] public static extern int GetWindowText(IntPtr hwnd, StringBuilder text, int length);
    [DllImport("user32.dll")] public static extern IntPtr GetDlgItem(IntPtr hwnd, int id);
    [DllImport("user32.dll")] public static extern uint GetWindowThreadProcessId(IntPtr hwnd, out uint process);
    [DllImport("user32.dll")] public static extern bool IsWindowVisible(IntPtr hwnd);
    [DllImport("user32.dll")] public static extern bool IsWindowEnabled(IntPtr hwnd);
    [DllImport("user32.dll")] public static extern bool PostMessage(IntPtr hwnd, uint msg, IntPtr wParam, IntPtr lParam);
    [DllImport("user32.dll", CharSet=CharSet.Unicode)] public static extern IntPtr SendMessageTimeout(IntPtr hwnd, uint msg,
        IntPtr wParam, [Out] StringBuilder text, uint flags, uint timeout, out IntPtr result);
    [DllImport("user32.dll")] public static extern IntPtr GetForegroundWindow();
    [DllImport("dwmapi.dll")] public static extern int DwmGetWindowAttribute(IntPtr hwnd, uint id, out Rect rect, uint size);
    [StructLayout(LayoutKind.Sequential)] public struct Rect { public int Left, Top, Right, Bottom; }
}
'@

$source = Join-Path $PSScriptRoot '../start_bof1r_recomp.ps1'
$ast = [System.Management.Automation.Language.Parser]::ParseFile($source, [ref]$null, [ref]$null)
$buildCommand = $ast.Find({ param($node)
    $node -is [System.Management.Automation.Language.FunctionDefinitionAst] -and $node.Name -eq 'Invoke-PlayerBuild'
}, $false)
if ($null -eq $buildCommand) { throw 'Could not locate the production native build launcher.' }

$root = Join-Path $env:RUNNER_TEMP ("BOF1R build cancel " + [Guid]::NewGuid().ToString('N'))
New-Item -ItemType Directory -Path (Join-Path $root 'scripts'), (Join-Path $root 'Saves') -Force | Out-Null
Copy-Item -LiteralPath $Launcher -Destination (Join-Path $root 'BOF1R.exe')
Set-Content -LiteralPath (Join-Path $root 'scripts/omni-catalog.py') -Value '# Launcher mode marker.' -Encoding ascii
Set-Content -LiteralPath (Join-Path $root 'invoke-build.ps1') -Value $buildCommand.Extent.Text -Encoding ascii
$save = Join-Path $root 'Saves/existing.sav'
[IO.File]::WriteAllText($save, 'Existing save fixture')

Set-Content -LiteralPath (Join-Path $root 'start_bof1r_recomp.ps1') -Encoding ascii -Value @'
param([switch]$OmniLaunch, [switch]$OmniBuild, [long]$OmniOwner)
$ErrorActionPreference = 'Stop'
$root = $PSScriptRoot
. (Join-Path $root 'invoke-build.ps1')
$mode = [IO.File]::ReadAllText((Join-Path $root 'fixture-mode'))
if ($OmniLaunch) {
    & $PSCommandPath -OmniBuild -OmniOwner $OmniOwner
    if ($LASTEXITCODE -eq 1223) { exit 1223 }
    [IO.File]::WriteAllText((Join-Path $root "continued-$mode"), 'Normal setup continued')
    return
}
Write-Output '##PHASE 68-94 Building'
Invoke-PlayerBuild (Join-Path $PSHOME 'powershell.exe') @('-NoProfile', '-NonInteractive',
    '-ExecutionPolicy', 'Bypass', '-File', (Join-Path $root 'workload.ps1'), $mode) $OmniOwner
'@
Set-Content -LiteralPath (Join-Path $root 'workload.ps1') -Encoding ascii -Value @'
param([string]$Mode)
if ($Mode -eq 'success') { Write-Output '[1/1] Compiled fixture'; return }
$child = Start-Process -FilePath (Join-Path $PSHOME 'powershell.exe') -WindowStyle Hidden -PassThru -ArgumentList '-NoProfile -NonInteractive -Command "Start-Sleep -Seconds 90"'
$pidStage = Join-Path $PSScriptRoot "pids-$Mode.stage"
[IO.File]::WriteAllLines($pidStage, [string[]]@($PID, $child.Id))
[IO.File]::Move($pidStage, (Join-Path $PSScriptRoot "pids-$Mode"))
Write-Output '[1/2] Compiling fixture'
$child.WaitForExit()
'@

function Wait-Condition([scriptblock]$Condition, [string]$Failure) {
    $deadline = [DateTime]::UtcNow.AddSeconds(15)
    do {
        if (& $Condition) { return }
        Start-Sleep -Milliseconds 100
    } while ([DateTime]::UtcNow -lt $deadline)
    throw $Failure
}

function Get-SetupWindow($Process) {
    $window = [BuildCancelProbe]::FindWindow('BOF1RSetup', 'Breath of Fire Recomp')
    [uint32]$owner = 0
    [void][BuildCancelProbe]::GetWindowThreadProcessId($window, [ref]$owner)
    if ($owner -eq $Process.Id) { return $window }
    return [IntPtr]::Zero
}

function Get-ActionLabel($Window) {
    $button = [BuildCancelProbe]::GetDlgItem($Window, 100)
    if (-not [BuildCancelProbe]::IsWindowVisible($button) -or -not [BuildCancelProbe]::IsWindowEnabled($button)) { return '' }
    $text = [Text.StringBuilder]::new(64)
    [void][BuildCancelProbe]::GetWindowText($button, $text, $text.Capacity)
    return $text.ToString()
}

function Get-SetupStatus($Window) {
    $status = [BuildCancelProbe]::GetDlgItem($Window, 102)
    $text = [Text.StringBuilder]::new(128)
    $length = [IntPtr]::Zero
    # WM_GETTEXT with SMTO_ABORTIFHUNG reads the native control across processes.
    [void][BuildCancelProbe]::SendMessageTimeout($status, 0xD, [IntPtr]$text.Capacity, $text, 2, 500, [ref]$length)
    return $text.ToString()
}

function Capture-SetupWindow($Window) {
    if ($env:RUNNER_ENVIRONMENT -ne 'github-hosted' -or [BuildCancelProbe]::GetForegroundWindow() -ne $Window) {
        Write-Warning 'The setup window is not foreground on a hosted desktop, so no screenshot was captured.'
        return
    }
    $rect = [BuildCancelProbe+Rect]::new()
    if ([BuildCancelProbe]::DwmGetWindowAttribute($Window, 9, [ref]$rect, 16) -ne 0 -or
        $rect.Right -le $rect.Left -or $rect.Bottom -le $rect.Top) { return }
    $bitmap = [Drawing.Bitmap]::new(($rect.Right - $rect.Left), ($rect.Bottom - $rect.Top))
    try {
        $graphics = [Drawing.Graphics]::FromImage($bitmap)
        try { $graphics.CopyFromScreen($rect.Left, $rect.Top, 0, 0, $bitmap.Size) }
        finally { $graphics.Dispose() }
        if ([BuildCancelProbe]::GetForegroundWindow() -eq $Window) {
            $bitmap.Save((Join-Path $env:RUNNER_TEMP 'bof1r-build-cancel.png'), [Drawing.Imaging.ImageFormat]::Png)
        }
    } finally { $bitmap.Dispose() }
}

$log = Join-Path $root 'LocalBuild/setup.log'
foreach ($mode in 'close', 'button') {
    [IO.File]::WriteAllText((Join-Path $root 'fixture-mode'), $mode)
    $process = Start-Process -FilePath (Join-Path $root 'BOF1R.exe') -WorkingDirectory $root -PassThru
    $pidFile = Join-Path $root "pids-$mode"
    try {
        Wait-Condition { (Get-ActionLabel (Get-SetupWindow $process)) -eq 'Cancel build' -and
            (Test-Path -LiteralPath $pidFile) } "Native build did not show Cancel (log: $log)"
        $window = Get-SetupWindow $process
        $workloads = @(Get-Content -LiteralPath $pidFile | ForEach-Object {
            $workload = Get-Process -Id ([int]$_)
            [void]$workload.Handle  # Keep the native handle open across cancellation.
            $workload
        })
        if ($workloads.Count -ne 2) { throw 'Did not observe both synthetic compiler processes.' }
        if ($workloads[0].PriorityClass -ne [Diagnostics.ProcessPriorityClass]::BelowNormal) {
            throw 'Compilation did not yield scheduling priority to foreground apps.'
        }
        if ($mode -eq 'close') {
            $firstStatus = Get-SetupStatus $window
            $elapsedPattern = '^Building the game\.\.\. (?:\d+m )?\d+s elapsed$'
            if ($firstStatus -notmatch $elapsedPattern) { throw 'Active compilation did not show elapsed time.' }
            Wait-Condition {
                $status = Get-SetupStatus $window
                $status -match $elapsedPattern -and $status -ne $firstStatus
            } 'Elapsed time stopped updating between native compiler messages.'
            Capture-SetupWindow $window
            if (-not [BuildCancelProbe]::PostMessage($window, 0x10, [IntPtr]::Zero, [IntPtr]::Zero)) {
                throw 'Could not send the window close command.'
            }
            if (-not $process.WaitForExit(15000) -or $process.ExitCode -ne 0) { throw 'Closing did not stop setup.' }
        } else {
            $button = [BuildCancelProbe]::GetDlgItem($window, 100)
            if (-not [BuildCancelProbe]::PostMessage($button, 0xF5, [IntPtr]::Zero, [IntPtr]::Zero)) {
                throw 'Could not click the native Cancel button.'
            }
            Wait-Condition { (Get-ActionLabel $window) -eq 'Retry' } 'Cancel did not return the window to Retry.'
            Start-Sleep -Milliseconds 1100
            if ((Get-SetupStatus $window) -notmatch '^Build canceled') { throw 'The elapsed clock replaced the cancellation status.' }
        }
        foreach ($workload in $workloads) {
            if (-not $workload.WaitForExit(5000)) { throw 'Cancel left a compiler descendant running.' }
        }
        if ((Get-Content -LiteralPath $log -Raw) -notmatch 'Build canceled' -or
            (Test-Path -LiteralPath (Join-Path $root "continued-$mode"))) { throw 'Cancel was not kept distinct from success.' }
        if ([IO.File]::ReadAllText($save) -ne 'Existing save fixture') { throw 'Cancel changed the existing save.' }
        if ($mode -eq 'button') {
            [IO.File]::WriteAllText((Join-Path $root 'fixture-mode'), 'success')
            if (-not [BuildCancelProbe]::PostMessage($button, 0xF5, [IntPtr]::Zero, [IntPtr]::Zero)) {
                throw 'Could not click Retry.'
            }
            if (-not $process.WaitForExit(15000) -or $process.ExitCode -ne 0 -or
                -not (Test-Path -LiteralPath (Join-Path $root 'continued-success'))) { throw 'Normal setup did not complete after retry.' }
        }
    } catch {
        if (Test-Path -LiteralPath $log) { Get-Content -LiteralPath $log | Write-Host }
        throw
    } finally {
        if (-not $process.HasExited) { $process.Kill(); [void]$process.WaitForExit(5000) }
    }
}
