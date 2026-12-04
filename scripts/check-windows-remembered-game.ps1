# Run under Windows PowerShell 5.1 in the existing interactive windows-updater job.
[CmdletBinding()]
param([Parameter(Mandatory)][string]$Archive)
$ErrorActionPreference = 'Stop'
if ($env:OS -ne 'Windows_NT' -or -not [Environment]::UserInteractive -or
    $PSVersionTable.PSEdition -ne 'Desktop') { throw 'Requires interactive Windows PowerShell 5.1.' }

$archiveItem = Get-Item -LiteralPath $Archive
$archiveHash = (Get-FileHash -LiteralPath $archiveItem.FullName).Hash
$work = Join-Path ([IO.Path]::GetTempPath()) ('bof1r remembered fixture ' + [guid]::NewGuid())
New-Item -ItemType Directory -Path $work | Out-Null
Expand-Archive -LiteralPath $archiveItem.FullName -DestinationPath $work
$install = Join-Path $work 'Breath of Fire Recomp'
$launcher = Join-Path $install 'BOF1R.exe'
$catalog = Join-Path $install 'scripts/omni-catalog.py'
if (-not (Test-Path -LiteralPath $launcher -PathType Leaf) -or
    -not (Select-String -LiteralPath $catalog -SimpleMatch '--remembered' -Quiet)) {
    throw 'Pass the Windows preview ZIP built with the remembered-game prototype.'
}
$profiles = Join-Path $install 'LocalBuild/profiles'
$game = Join-Path $install 'game'
$saves = Join-Path $install 'Saves'
$receipt = Join-Path $install 'LocalBuild/last-game.json'
$ascii = [Text.Encoding]::ASCII
$utf8 = [Text.UTF8Encoding]::new($false)
$null = [IO.Directory]::CreateDirectory($game)
$null = [IO.Directory]::CreateDirectory($saves)

# Only this disposable install accepts two marked synthetic input files. The real UI,
# catalog, save preference and invocation path still run from the packaged release.
[IO.File]::WriteAllText((Join-Path $install 'scripts/prepare-region.py'), @'
from pathlib import Path
import sys
if len(sys.argv) != 3 or sys.argv[1] != "identify":
    raise SystemExit("The remembered-game fixture must never build a game.")
try:
    selection = Path(sys.argv[2]).read_bytes()
except OSError:
    raise SystemExit(1)
for region in ("usa", "eu"):
    if selection == ("BOF1R fixture " + region).encode("ascii"):
        print(region)
        raise SystemExit(0)
raise SystemExit(1)
'@, $utf8)

$stub = @'
using System;
using System.IO;
public static class FixtureGame {
    public static int Main() {
        string marker = Environment.GetEnvironmentVariable("BOF1R_FIXTURE_MARKER");
        if (String.IsNullOrEmpty(marker)) return 2;
        string pending = marker + ".pending";
        File.WriteAllText(pending, Environment.GetEnvironmentVariable("BOF1R_OMNI_REGION")
            + ":" + Environment.GetEnvironmentVariable("BOF1R_OMNI_LANGUAGE"));
        File.Move(pending, marker);
        return 0;
    }
}
'@
$mockExe = Join-Path $work 'fixture-game.exe'
Add-Type -TypeDefinition $stub -OutputAssembly $mockExe -OutputType ConsoleApplication
foreach ($region in 'usa', 'eu') {
    $profile = Join-Path $profiles $region
    $null = [IO.Directory]::CreateDirectory($profile)
    [IO.File]::Copy($mockExe, (Join-Path $profile 'BOF1R-game.exe'))
    $source = Join-Path $game "$region.gba"
    [IO.File]::WriteAllText($source, "BOF1R fixture $region", $ascii)
    [IO.File]::WriteAllText((Join-Path $profile 'source-rom.txt'), $source, $utf8)
    [IO.File]::WriteAllText((Join-Path $profile 'game.toml'), "synthetic $region config", $ascii)
    [IO.File]::WriteAllText((Join-Path $saves "$region.sav"), "synthetic $region save", $ascii)
}

Add-Type -AssemblyName UIAutomationClient, UIAutomationTypes
Add-Type -TypeDefinition @'
using System;
using System.Runtime.InteropServices;
using System.Text;
public static class RememberedGameDialog {
    private delegate bool Visitor(IntPtr window, IntPtr data);
    [DllImport("user32.dll")] private static extern bool EnumWindows(Visitor visitor, IntPtr data);
    [DllImport("user32.dll")] private static extern bool IsWindowVisible(IntPtr window);
    [DllImport("user32.dll")] private static extern uint GetWindowThreadProcessId(IntPtr window, out uint pid);
    [DllImport("user32.dll")] private static extern IntPtr GetAncestor(IntPtr window, uint flags);
    [DllImport("user32.dll", CharSet=CharSet.Unicode)]
    private static extern int GetClassName(IntPtr window, StringBuilder output, int length);
    [DllImport("user32.dll")] private static extern bool PostMessage(IntPtr hwnd, uint msg, IntPtr wp, IntPtr lp);

    public static IntPtr Find(int pid) {
        IntPtr owner = IntPtr.Zero, dialog = IntPtr.Zero;
        EnumWindows(delegate (IntPtr window, IntPtr data) {
            uint process;
            GetWindowThreadProcessId(window, out process);
            var type = new StringBuilder(128);
            GetClassName(window, type, type.Capacity);
            if (process != pid || type.ToString() != "BOF1RSetup") return true;
            owner = window;
            return false;
        }, IntPtr.Zero);
        if (owner == IntPtr.Zero) return IntPtr.Zero;
        EnumWindows(delegate (IntPtr window, IntPtr data) {
            if (window == owner || !IsWindowVisible(window) || GetAncestor(window, 3) != owner) return true;
            var type = new StringBuilder(128);
            GetClassName(window, type, type.Capacity);
            if (!type.ToString().StartsWith("WindowsForms", StringComparison.Ordinal)) return true;
            dialog = window;
            return false;
        }, IntPtr.Zero);
        return dialog;
    }

    public static bool Cancel(IntPtr dialog) {
        return dialog != IntPtr.Zero && PostMessage(dialog, 0x10, IntPtr.Zero, IntPtr.Zero);
    }
}
'@

function Invoke-FixtureLaunch {
    param([string]$Name, [string[]]$Flags, [ValidateSet('none','cancel','play')][string]$Dialog = 'none',
          [string]$Expected = '')
    $marker = Join-Path $work ($Name + '.marker')
    $env:BOF1R_FIXTURE_MARKER = $marker
    $arguments = @{ FilePath = $launcher; WorkingDirectory = $install; PassThru = $true }
    if ($Flags) { $arguments.ArgumentList = $Flags }
    $process = Start-Process @arguments
    $sawDialog = $false
    try {
        $until = [DateTime]::UtcNow.AddSeconds(35)
        do {
            $window = [RememberedGameDialog]::Find($process.Id)
            if ($window -ne [IntPtr]::Zero -and -not $sawDialog) {
                if ($Dialog -eq 'none') { throw "$Name unexpectedly opened a game chooser." }
                if ($Dialog -eq 'cancel') {
                    if (-not [RememberedGameDialog]::Cancel($window)) { throw "$Name could not dismiss its chooser." }
                    $sawDialog = $true
                } else {
                    $element = [Windows.Automation.AutomationElement]::FromHandle($window)
                    $playName = [Windows.Automation.PropertyCondition]::new(
                        [Windows.Automation.AutomationElement]::NameProperty, 'Play')
                    $button = $element.FindFirst([Windows.Automation.TreeScope]::Descendants, $playName)
                    if ($button) {
                        $button.GetCurrentPattern([Windows.Automation.InvokePattern]::Pattern).Invoke()
                        $sawDialog = $true
                    }
                }
            }
            if ($process.HasExited -and (-not $Expected -or (Test-Path -LiteralPath $marker -PathType Leaf))) { break }
            Start-Sleep -Milliseconds 80
        } while ([DateTime]::UtcNow -lt $until)

        if (-not $process.HasExited -or $process.ExitCode -ne 0) { throw "$Name did not exit normally." }
        if (($Dialog -ne 'none') -ne $sawDialog) { throw "$Name chooser assertion failed." }
        if ($Expected) {
            if (-not (Test-Path -LiteralPath $marker -PathType Leaf) -or
                [IO.File]::ReadAllText($marker) -cne $Expected) { throw "$Name did not start $Expected." }
        } elseif (Test-Path -LiteralPath $marker) {
            throw "$Name unexpectedly started a game."
        }
        Write-Host "Passed: $Name"
    } finally {
        if (-not $process.HasExited) {
            [void][RememberedGameDialog]::Cancel([RememberedGameDialog]::Find($process.Id))
            if (-not $process.WaitForExit(4000)) { $process.Kill(); [void]$process.WaitForExit(4000) }
        }
        $process.Dispose()
    }
}

$tracked = @((Join-Path $saves 'usa.sav'), (Join-Path $saves 'eu.sav'))
foreach ($region in 'usa','eu') {
    foreach ($file in 'BOF1R-game.exe','game.toml','source-rom.txt') {
        $tracked += (Get-Item -LiteralPath (Join-Path $profiles "$region/$file")).FullName
    }
}
$hashes = @{}
foreach ($path in $tracked) { $hashes[$path] = (Get-FileHash -LiteralPath $path).Hash }
$oldEnv = @{}
foreach ($key in 'BOF1R_NO_UPDATE_CHECK','BOF1R_OMNI_HEADLESS','BOF1R_OMNI_BUILD_ONLY','BOF1R_FIXTURE_MARKER') {
    $oldEnv[$key] = [Environment]::GetEnvironmentVariable($key, 'Process')
}
try {
    $env:BOF1R_NO_UPDATE_CHECK = '1'
    $env:BOF1R_OMNI_HEADLESS = $null
    $env:BOF1R_OMNI_BUILD_ONLY = $null

    Invoke-FixtureLaunch -Name first-two-profiles -Dialog cancel
    if (Test-Path -LiteralPath $receipt) { throw 'Cancel created a preference.' }

    Invoke-FixtureLaunch -Name explicit-eu -Flags '--region','eu' -Expected 'eu:'
    if ((Get-Content -Raw -LiteralPath $receipt | ConvertFrom-Json).region -cne 'eu') { throw 'EU was not remembered.' }
    $euHash = (Get-FileHash -LiteralPath $receipt).Hash
    Invoke-FixtureLaunch -Name remembered-eu -Expected 'eu:'
    Invoke-FixtureLaunch -Name game-menu-language -Flags '--region','usa','--language','en' -Expected 'usa:en'
    $env:BOF1R_OMNI_HEADLESS = '1'
    Invoke-FixtureLaunch -Name headless-override -Flags '--region','usa' -Expected 'usa:'
    $env:BOF1R_OMNI_HEADLESS = $null
    Invoke-FixtureLaunch -Name manual-updater -Flags '--check-update'
    if ((Get-FileHash -LiteralPath $receipt).Hash -ne $euHash) { throw 'Explicit language, headless or updater changed the preference.' }

    Move-Item -LiteralPath (Join-Path $game 'eu.gba') -Destination (Join-Path $work 'offline-eu.gba')
    Invoke-FixtureLaunch -Name compiled-eu-offline -Flags '--region','eu' -Expected 'eu:'
    $online = (Get-Item -LiteralPath (Join-Path $profiles 'eu')).FullName
    $offline = Join-Path $work 'offline-eu-profile'
    Move-Item -LiteralPath $online -Destination $offline
    Invoke-FixtureLaunch -Name stale-one-choice-cancel -Dialog cancel
    if ((Get-FileHash -LiteralPath $receipt).Hash -ne $euHash) { throw 'Offline launch or Cancel modified the preference.' }

    Invoke-FixtureLaunch -Name stale-one-choice-play -Dialog play -Expected 'usa:'
    if ((Get-Content -Raw -LiteralPath $receipt | ConvertFrom-Json).region -cne 'usa') { throw 'The confirmed USA choice was not remembered.' }
    Invoke-FixtureLaunch -Name remembered-usa -Expected 'usa:'
    Move-Item -LiteralPath $receipt -Destination (Join-Path $work 'last-receipt.json')
    Invoke-FixtureLaunch -Name fresh-single-profile -Expected 'usa:'

    foreach ($path in $tracked) {
        $actual = if ($path.StartsWith($online + '\', [StringComparison]::OrdinalIgnoreCase)) {
            Join-Path $offline ([IO.Path]::GetFileName($path))
        } else { $path }
        if ((Get-FileHash -LiteralPath $actual).Hash -ne $hashes[$path]) { throw "Save or cached profile changed: $path" }
    }
    if (@(Get-ChildItem -LiteralPath $profiles, $offline -Recurse -Directory |
          Where-Object { $_.Name -in 'build','stage','recompiled','game-data' }).Count) {
        throw 'The launcher attempted a rebuild.'
    }
    if (@(Get-ChildItem -LiteralPath $saves -Recurse -Force -File).Count -ne 2) { throw 'Unexpected save created.' }
    if ((Get-FileHash -LiteralPath $archiveItem.FullName).Hash -ne $archiveHash) { throw 'Input ZIP was modified.' }
    Write-Host "Verified native remembered-game chooser, overrides, offline play, and unchanged saves/builds: $work"
} finally {
    foreach ($key in $oldEnv.Keys) { [Environment]::SetEnvironmentVariable($key, $oldEnv[$key], 'Process') }
}
