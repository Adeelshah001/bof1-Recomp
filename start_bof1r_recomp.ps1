[CmdletBinding()]
param([switch]$FastBuild, [switch]$BuildBootstrap, [switch]$StageBootstrap, [string]$RomPath,
      [switch]$OmniLaunch, [switch]$OmniBuild, [switch]$CheckUpdate, [ValidateSet('usa','eu','jp')][string]$Region,
      [ValidateSet('en','fr','de','ja')][string]$Language, [long]$OmniOwner)

$ErrorActionPreference = 'Stop'
# The patch loop below probes git with commands that are EXPECTED to fail
# (reverse-check = "is this patch already applied?"). PowerShell 7 turns a
# failing native command into a fatal error under 'Stop'; turn that off so
# the probes behave the way the script was written. Harmless on PS 5.1.
$PSNativeCommandUseErrorActionPreference = $false
$root = $PSScriptRoot
$inputRoot = if ($env:BOF1R_OMNI_INPUT_ROOT) { $env:BOF1R_OMNI_INPUT_ROOT } else { $root }
$local = Join-Path $root 'LocalBuild'
$roms = Join-Path $local 'roms'
$cli = Join-Path $local 'cli'
# The project lives on a local disk folder now (it used to sit inside a
# cloud-synced folder, where git working trees misbehave: stale file
# content served to git made every patch fail). Keep the whole project -
# this checkout included - out of any synced folder.
$framework = Join-Path $local 'gbarecomp'
$preparation = Join-Path $root 'preparation'
$portable = Test-Path -LiteralPath (Join-Path $preparation 'gbarecomp/CMakeLists.txt')
if ($portable) { $framework = Join-Path $preparation 'gbarecomp' }
$output = Join-Path $local 'BOF1R_Recomp'
$build = Join-Path $local 'build'
$buildOutput = $root  # one-build rule: the single exe lives in the root, replaced each build
if ($StageBootstrap) { $buildOutput = Join-Path $local 'bootstrap-staging' }
$dataDirectory = Join-Path $root 'game-data'
$private = Test-Path -LiteralPath (Join-Path $preparation 'private-rom-only') -PathType Leaf
$bios = Join-Path $root 'gba_bios.bin'
$biosHash = '300c20df6731a33952ded8c436f7f186d25d3492'
$biosConfig = Join-Path $framework 'bios/gba_bios.toml'
$profile = $null
if ($OmniBuild) {
    if (-not $Region -or -not $RomPath -or $FastBuild -or $StageBootstrap) { throw 'Omni build requires one verified ROM and region.' }
    $profile = Join-Path $local "profiles/$Region"
    $output = Join-Path $profile 'recompiled'
    $build = Join-Path $profile 'build'
    $buildOutput = Join-Path $profile 'stage'
    $roms = Join-Path $profile 'inputs'
    $dataDirectory = Join-Path $profile 'game-data'
}
$biosOutput = Join-Path $output 'bios'
$useOpenBios = $private -or $OmniBuild
if ($useOpenBios) {
    $bios = Join-Path $preparation 'open-gba-bios.bin'
    $biosHash = '2e41f9d30ecdf1c4540edf89ac16f49bf327edb7'
    $biosConfig = Join-Path $preparation 'open_bios.reference.toml'
    $privatePatch = Join-Path $preparation 'Breath of Fire Improved 2.2.ips'
    $required = @($bios, $biosConfig)
    if ($private -and (-not $OmniBuild -or $Region -eq 'usa')) { $required += $privatePatch }
    foreach ($inputFile in $required) {
        if (-not (Test-Path -LiteralPath $inputFile -PathType Leaf)) { throw "Incomplete setup package: $inputFile. Extract the complete release ZIP." }
    }
    $configHash = (Get-FileHash -LiteralPath $biosConfig -Algorithm SHA256).Hash.ToLowerInvariant()
    $flavor = "open-$biosHash-$($configHash.Substring(0, 12))"
    $biosOutput = Join-Path $output "bios-$flavor"
    if (-not $OmniBuild) { $build = Join-Path $local "build-$flavor" }
}

function Invoke-Checked($Program, [string[]]$Arguments) {
    & $Program @Arguments
    if ($LASTEXITCODE -ne 0) { throw "$Program exited with code $LASTEXITCODE." }
}

function Invoke-PlayerBuild($Cmake, [string[]]$Arguments, [long]$Owner) {
    if (-not $Owner) { Invoke-Checked $Cmake $Arguments; return }
    # Only the interruptible build joins the GUI's job, never setup, the updater, or the game.
    & (Join-Path $root 'BOF1R.exe') --compile-job $Owner $Cmake @Arguments | ForEach-Object { $_ }
    if ($LASTEXITCODE -eq 1223) { exit 1223 }
    if ($LASTEXITCODE -ne 0) { throw "$Cmake exited with code $LASTEXITCODE." }
}

function Assert-Hash($Path, $Expected, $Algorithm = 'SHA1') {
    if ((Get-FileHash -LiteralPath $Path -Algorithm $Algorithm).Hash -ne $Expected) {
        throw "Unexpected $Algorithm for $Path. Expected $Expected."
    }
}

function Initialize-ProfileConfig($Source, $Destination) {
    if (-not (Test-Path -LiteralPath $Destination)) {
        [IO.File]::Copy($Source, $Destination, $false)
    }
}

function Enter-BuildTools {
    if ((Get-Command cl.exe, cmake.exe, ninja.exe -ErrorAction SilentlyContinue).Count -eq 3) { return }
    $vswhere = Join-Path ${env:ProgramFiles(x86)} 'Microsoft Visual Studio/Installer/vswhere.exe'
    if (-not (Test-Path -LiteralPath $vswhere)) {
        throw 'Visual Studio C++ Build Tools with x64, CMake, and Ninja are required.'
    }
    $vs = & $vswhere -latest -products '*' -requires Microsoft.VisualStudio.Component.VC.Tools.x86.x64 -property installationPath
    if (-not $vs) { throw 'Visual Studio C++ Build Tools with x64 support are required.' }
    Import-Module (Join-Path $vs 'Common7/Tools/Microsoft.VisualStudio.DevShell.dll')
    Enter-VsDevShell -VsInstallPath $vs -SkipAutomaticLocation -DevCmdArguments '-arch=x64 -host_arch=x64'
    $cmakeTools = Join-Path $vs 'Common7/IDE/CommonExtensions/Microsoft/CMake'
    $env:Path = "$(Join-Path $cmakeTools 'CMake/bin');$(Join-Path $cmakeTools 'Ninja');$env:Path"
}

if ($BuildBootstrap) {
    $target = Join-Path $root 'BOF1R.exe'
    if (Test-Path -LiteralPath $target) { throw "BOF1R.exe already exists at $target." }
    Enter-BuildTools
    New-Item -ItemType Directory -Force -Path $local | Out-Null
    $candidate = Join-Path $local 'BOF1R.bootstrap.exe'
    Invoke-Checked cl.exe @('/nologo', '/std:c++20', '/EHsc', '/O2', '/MT', '/W3',
        (Join-Path $root 'BOF1R.cpp'), ('/Fo:' + (Join-Path $local 'BOF1R.bootstrap.obj')), ('/Fe:' + $candidate),
        '/link', '/SUBSYSTEM:WINDOWS', 'user32.lib', 'gdi32.lib', 'comdlg32.lib', 'shell32.lib')
    [IO.File]::Move($candidate, $target)
    Write-Host "Setup executable at $target"
    return
}

function Get-OmniPython {
    $bundled = Join-Path $preparation 'python/python.exe'
    if (Test-Path -LiteralPath $bundled -PathType Leaf) { return $bundled }
    $installed = Get-Command python.exe -ErrorAction SilentlyContinue
    if ($installed) { return $installed.Source }
    throw 'Omni needs Python 3. Extract the complete package or install Python 3.'
}

function Get-VerifiedRegion($Python, $Path) {
    $value = & $Python (Join-Path $root 'scripts/prepare-region.py') identify $Path
    if ($LASTEXITCODE -ne 0 -or $value -notin 'usa', 'eu', 'jp') {
        throw 'Not a verified clean USA, European, or Japanese ROM.'
    }
    return $value
}

function Get-OmniDialogOwner {
    if ($OmniOwner -eq 0) { return }
    # Wrap the launcher's HWND without subclassing a different process's window.
    if (-not ('Bof1rDialogOwner' -as [type])) {
        Add-Type -ReferencedAssemblies ([Windows.Forms.IWin32Window].Assembly.Location) -TypeDefinition @'
public sealed class Bof1rDialogOwner : System.Windows.Forms.IWin32Window {
    public Bof1rDialogOwner(long handle) { Handle = new System.IntPtr(handle); }
    public System.IntPtr Handle { get; private set; }
}
'@
    }
    return [Bof1rDialogOwner]::new($OmniOwner)
}

function Choose-OmniFile($Prompt, $Filter) {
    $picker = New-Object Windows.Forms.OpenFileDialog
    $picker.Title = $Prompt
    $picker.Filter = $Filter
    $picker.InitialDirectory = Join-Path $root 'game'
    try {
        if ($picker.ShowDialog((Get-OmniDialogOwner)) -eq [Windows.Forms.DialogResult]::OK) { return $picker.FileName }
    } finally { $picker.Dispose() }
}

if ($OmniLaunch) {
    Add-Type -AssemblyName System.Windows.Forms
    try {
        $python = Get-OmniPython
        $updater = Join-Path $root 'scripts/omni-update.py'
        if ($CheckUpdate) {
            & $python $updater $root --manual
            return
        }
        if (Test-Path -LiteralPath $updater -PathType Leaf) {
            try { & $python $updater $root } catch { Write-Output "Update service unavailable." }
        }
        $profiles = Join-Path $local 'profiles'
        $catalogScript = Join-Path $root 'scripts/omni-catalog.py'
        $remember = -not $Language -and $env:BOF1R_OMNI_HEADLESS -ne '1' -and $env:BOF1R_OMNI_BUILD_ONLY -ne '1'
        $remembered = $null
        if ($remember -and -not ($Region -or $RomPath)) {
            $remembered = & $python $catalogScript $root --remembered
        }
        New-Item -ItemType Directory -Force -Path (Join-Path $root 'game') | Out-Null
        if (-not $Region) {
            if ($Language -in 'fr', 'de') { $Region = 'eu' }
            if ($Language -eq 'ja') { $Region = 'jp' }
        }
        if ($RomPath) {
            $actual = Get-VerifiedRegion $python $RomPath
            if ($Region -and $actual -ne $Region) { throw "Selected ROM is $actual, not $Region." }
            $Region = $actual
        } elseif ($remembered -in 'usa', 'eu', 'jp') {
            $Region = $remembered
        } else {
            $entries = @()
            $ready = @{}
            $labels = @{ usa='USA'; eu='Europe (Regional Preview)'; jp='Japan (Regional Preview)' }
            foreach ($code in 'usa', 'eu', 'jp') {
                if ($Region -and $Region -ne $code) { continue }
                if ((Test-Path -LiteralPath (Join-Path $profiles "$code/BOF1R-game.exe") -PathType Leaf) -and
                    (Test-Path -LiteralPath (Join-Path $profiles "$code/game.toml") -PathType Leaf)) {
                    $ready[$code] = $true
                    $entries += @{ Region=$code; Path=''; Label=$labels[$code] }
                }
            }
            $catalog = & $python $catalogScript $root --json
            if ($LASTEXITCODE -ne 0) { throw 'Could not check the game folder.' }
            foreach ($line in $catalog) {
                $candidate = ConvertFrom-Json -InputObject $line
                $code = $candidate.region
                $file = $candidate.path
                if (($Region -and $Region -ne $code) -or $ready[$code]) { continue }
                $entries += @{ Region=$code; Path=$file; Label="$($labels[$code]): $([IO.Path]::GetFileName($file))" }
            }
            if ($Language -eq 'en' -and -not $Region) {
                $english = @($entries | Where-Object { $_.Region -eq 'usa' })
                if ($english.Count -eq 0) { $english = @($entries | Where-Object { $_.Region -eq 'eu' }) }
                $entries = $english
            }
            if ($entries.Count -gt 1 -or ($entries.Count -eq 1 -and $remembered -eq 'stale')) {
                $form = New-Object Windows.Forms.Form
                $form.Text = 'Breath of Fire Recomp'
                $form.StartPosition = 'CenterScreen'
                $form.ClientSize = [Drawing.Size]::new(440, 140)
                $combo = New-Object Windows.Forms.ComboBox
                $combo.DropDownStyle = 'DropDownList'
                $combo.SetBounds(20, 20, 400, 28)
                foreach ($entry in $entries) { [void]$combo.Items.Add($entry.Label) }
                $combo.SelectedIndex = 0
                $play = New-Object Windows.Forms.Button
                $play.Text = 'Play'
                $play.DialogResult = 'OK'
                $play.SetBounds(20, 68, 100, 32)
                $form.Controls.AddRange(@($combo, $play))
                $form.AcceptButton = $play
                try {
                    if ($form.ShowDialog((Get-OmniDialogOwner)) -ne [Windows.Forms.DialogResult]::OK) { return }
                    $entries = @($entries[$combo.SelectedIndex])
                } finally { $form.Dispose() }
            }
            if ($entries.Count -eq 1) {
                $Region = $entries[0].Region
                $RomPath = $entries[0].Path
            } else {
                $RomPath = Choose-OmniFile 'Select a clean USA, European, or Japanese ROM' 'GBA ROM or ZIP|*.gba;*.zip;*.bin'
                if (-not $RomPath) { return }
                $actual = Get-VerifiedRegion $python $RomPath
                if ($Region -and $actual -ne $Region) { throw "Selected ROM is $actual, not $Region." }
                $Region = $actual
            }
        }
        if ($Language -and ("$Region/$Language" -notin 'usa/en', 'eu/en', 'eu/fr', 'eu/de', 'jp/ja')) {
            throw 'The selected ROM does not contain that language.'
        }
        $selectedProfile = Join-Path $profiles $Region
        $game = Join-Path $selectedProfile 'BOF1R-game.exe'
        if (-not (Test-Path -LiteralPath $game -PathType Leaf) -or
            -not (Test-Path -LiteralPath (Join-Path $selectedProfile 'game.toml') -PathType Leaf)) {
            & $PSCommandPath -OmniBuild -Region $Region -RomPath $RomPath -OmniOwner $OmniOwner
            if ($LASTEXITCODE -eq 1223) { exit 1223 }
        }
        $env:BOF1R_OMNI_ROOT = $root
        $env:BOF1R_OMNI_APP = $root
        $env:BOF1R_OMNI_GAME_CONFIG = $null
        if (Test-Path -LiteralPath $updater -PathType Leaf) {
            try {
                $updateArgs = @($updater, $root, '--activate', $Region, '--json')
                if ($RomPath) { $updateArgs += @('--rom', $RomPath) }
                $updated = & $python @updateArgs | ForEach-Object {
                    if ($_ -like '##PHASE *') { Write-Host $_ } else { $_ }
                }
                if ($updated) {
                    $app, $exe, $config = ConvertFrom-Json -InputObject $updated
                    if ((Test-Path -LiteralPath $exe -PathType Leaf) -and
                        (Test-Path -LiteralPath $config -PathType Leaf)) {
                        $env:BOF1R_OMNI_APP = $app
                        $env:BOF1R_OMNI_GAME_CONFIG = $config
                        $game = $exe
                    }
                }
            } catch { Write-Output "The update was not activated; using previous game." }
        }
        $env:BOF1R_OMNI_LAUNCHER = Join-Path $root 'BOF1R.exe'
        $env:BOF1R_OMNI_REGION = $Region
        $env:BOF1R_OMNI_LANGUAGE = $Language
        Start-Process -FilePath $game -WorkingDirectory $selectedProfile
        if ($remember -and (-not $remembered -or $remembered -eq 'stale')) {
            try { & $python $catalogScript $root --remember $Region $RomPath | Out-Null }
            catch { Write-Verbose 'Could not save the last game selection.' }
        }
        return
    } catch {
        [void][Windows.Forms.MessageBox]::Show((Get-OmniDialogOwner), $_.Exception.Message, 'Breath of Fire Recomp')
        throw
    }
}

function Apply-ImprovedPatch([byte[]]$Rom, [byte[]]$Patch) {
    $ascii = [System.Text.Encoding]::ASCII
    if ($Patch.Length -lt 8 -or $ascii.GetString($Patch, 0, 5) -cne 'PATCH') {
        throw 'Invalid IPS header.'
    }

    $i = 5
    while ($i + 3 -le $Patch.Length) {
        if ($ascii.GetString($Patch, $i, 3) -ceq 'EOF') {
            if ($i + 3 -ne $Patch.Length) { throw 'Unexpected IPS data after EOF.' }
            return
        }
        if ($i + 5 -gt $Patch.Length) { throw 'Truncated IPS record.' }
        $offset = ([int]$Patch[$i] -shl 16) -bor ([int]$Patch[$i + 1] -shl 8) -bor $Patch[$i + 2]
        $count = ([int]$Patch[$i + 3] -shl 8) -bor $Patch[$i + 4]
        $i += 5

        if ($count -eq 0) {
            if ($i + 3 -gt $Patch.Length) { throw 'Truncated IPS repeat record.' }
            $repeat = ([int]$Patch[$i] -shl 8) -bor $Patch[$i + 1]
            if ($repeat -eq 0 -or $offset + $repeat -gt $Rom.Length) { throw 'Invalid IPS repeat extent.' }
            for ($j = 0; $j -lt $repeat; $j++) { $Rom[$offset + $j] = $Patch[$i + 2] }
            $i += 3
        } else {
            if ($i + $count -gt $Patch.Length -or $offset + $count -gt $Rom.Length) {
                throw 'Invalid IPS record extent.'
            }
            [Array]::Copy($Patch, $i, $Rom, $offset, $count)
            $i += $count
        }
    }
    throw 'Missing IPS EOF.'
}

# Ensure directories exist
New-Item -ItemType Directory -Force -Path $roms, $cli, $output, $buildOutput, $dataDirectory | Out-Null

# Progress markers for the launcher (##PHASE lines on stdout; harmless
# in a console). Ranges (lo-hi) are interpolated by the build tool's own
# [n/m] step lines.
Write-Output '##PHASE 2 Starting'

# -FastBuild skips everything that prepares inputs (ROM, framework,
# SDL2, recompiled game code) and goes straight to the cmake build -
# valid only when a full build already exists. The launcher uses it for
# updates that only touch the game's own src/ files.
if (-not $FastBuild) {
if ($OmniBuild) {
    $python = Get-OmniPython
    $actual = Get-VerifiedRegion $python $RomPath
    if ($actual -ne $Region) { throw "Selected ROM is $actual, not $Region." }
    Assert-Hash $bios $biosHash
    if ($Region -eq 'usa') {
        $patch = if ($private) { $privatePatch } else { Join-Path $preparation 'improved-2.2.bofpatch' }
        if (-not (Test-Path -LiteralPath $patch -PathType Leaf)) {
            throw 'The bundled USA patch is missing. Extract the complete release ZIP.'
        }
        Invoke-Checked $python @((Join-Path $root 'scripts/prepare-assets.py'), $root, $dataDirectory, $patch, $RomPath)
        $patched = Join-Path $dataDirectory 'bof1_improved_usa.gba'
        $configText = (Get-Content -Raw -LiteralPath (Join-Path $root 'game.toml')).Replace('Saves/bof1_improved_usa.sav', '../../../Saves/bof1_improved_usa.sav')
        if ($useOpenBios) {
            $configText = $configText.Replace('game-data/gba_bios.bin', 'game-data/open-gba-bios.bin').Replace('300c20df6731a33952ded8c436f7f186d25d3492', $biosHash)
        }
        [IO.File]::WriteAllText((Join-Path $profile 'game.toml'), $configText)
        New-Item -ItemType Directory -Force -Path (Join-Path $root 'Saves') | Out-Null
    } else {
        $patched = Join-Path $dataDirectory "omni-${Region}-r3.gba"
        Invoke-Checked $python @((Join-Path $root 'scripts/prepare-region.py'), 'prepare', $RomPath, $patched)
        $destinationBIOS = Join-Path $dataDirectory 'open-gba-bios.bin'
        if (-not (Test-Path -LiteralPath $destinationBIOS)) { [IO.File]::Copy($bios, $destinationBIOS, $false) }
        Assert-Hash $destinationBIOS $biosHash
        Copy-Item -LiteralPath (Join-Path $root "profiles/$Region.toml") -Destination (Join-Path $profile 'game.toml')
        New-Item -ItemType Directory -Force -Path (Join-Path $profile 'Saves') | Out-Null
    }
    Initialize-ProfileConfig (Join-Path $root 'config.ini') (Join-Path $profile 'config.ini')
    Write-Output '##PHASE 8 ROM verified'
} else {
# Extract and patch ROM
$stockName = 'Breath of Fire (USA).gba'
$patchName = 'Breath of Fire Improved 2.2.ips'
$stockArchive = Join-Path $root 'Breath of Fire (USA).zip'
$stock = Join-Path $root $stockName
if ($RomPath) {
    if (-not (Test-Path -LiteralPath $RomPath -PathType Leaf)) { throw 'Selected ROM file is missing.' }
    switch ([IO.Path]::GetExtension($RomPath)) {
        '.gba' { $stock = $RomPath; $stockArchive = $null }
        '.zip' { $stockArchive = $RomPath }
        default { throw 'Choose a .gba or .zip ROM.' }
    }
}
if ($stockArchive -and (Test-Path -LiteralPath $stockArchive -PathType Leaf)) {
    Invoke-Checked tar.exe @('-xf', $stockArchive, '-C', $roms, $stockName)
    $stock = Join-Path $roms $stockName
}
if ($private) {
    $patch = $privatePatch
} else {
    Invoke-Checked tar.exe @('-xf', (Join-Path $root 'Breath of Fire Improved (GBA) - RHDN 3214.7z'), '-C', $roms, $patchName)
    $patch = Join-Path $roms $patchName
}
Assert-Hash $stock 'b30533f68037b47d5439bab0182169e4a643a38d'
Assert-Hash $patch 'bae4a2bbbef02b780f90af9ac3bc8c35a0112289'
Assert-Hash $bios $biosHash

$buffer = [IO.File]::ReadAllBytes($stock)
Apply-ImprovedPatch $buffer ([IO.File]::ReadAllBytes($patch))
$sha1 = [Security.Cryptography.SHA1]::Create()
try { $patchedHash = [BitConverter]::ToString($sha1.ComputeHash($buffer)).Replace('-', '') }
finally { $sha1.Dispose() }
if ($patchedHash -ne '9344dcd2c815e6a5f54ead51dc45d734c3141506') { throw 'Patched ROM SHA-1 mismatch.' }
$patched = Join-Path $roms 'bof1_improved_usa.gba'
[IO.File]::WriteAllBytes($patched, $buffer)
Write-Host "Verified patched USA ROM ($patchedHash)."
Write-Output '##PHASE 8 ROM verified'

foreach ($asset in $patched, $bios) {
    $name = Split-Path -Leaf $asset
    $destination = Join-Path $dataDirectory $name
    if (-not (Test-Path -LiteralPath $destination)) { [IO.File]::Copy($asset, $destination) }
    Assert-Hash $destination (Get-FileHash -Algorithm SHA1 -LiteralPath $asset).Hash
}

} # legacy root build

# The exe lives in the root now, so it reads the root game.toml and
# config.ini directly - no adjusted copies in a subfolder anymore.

# Fetch/verify GBARecomp framework
if (-not $portable) {
$frameworkRevision = 'c1a5fda36fb41c2fcba6c901692006ac69d50555'
if (-not (Test-Path -LiteralPath (Join-Path $framework '.git'))) {
    Invoke-Checked git @('-c', 'core.longpaths=true', 'clone', '--branch', 'v0.4.1', '--depth', '1',
        'https://github.com/mstan/gbarecomp.git', $framework)
}
$revision = git -C $framework rev-parse HEAD
if ($LASTEXITCODE -ne 0 -or $revision -ne $frameworkRevision) { throw "Expected GBARecomp $frameworkRevision." }
# Reset the framework checkout to the exact pinned source before patching.
# A checkout that was used by hand (or converted to Windows line endings by
# git) makes the patches fail with "patch does not apply" even though the
# revision check passed. The framework folder is a build input, re-cloned
# by this script when missing; the game's own files live outside it.
Invoke-Checked git @('-C', $framework, 'config', 'core.autocrlf', 'false')
Invoke-Checked git @('-C', $framework, 'reset', '--hard', 'HEAD')
foreach ($patchName in 'gbarecomp-stage2-overlay-76936bd.patch', 'gbarecomp-hidden-title-startup.patch',
    'gbarecomp-wide-blank-margins.patch', 'gbarecomp-live-widescreen-toggle.patch', 'gbarecomp-bof1r-fixes.patch',
    'gbarecomp-bof1r-wide-perf.patch', 'gbarecomp-bof1r-recomp-menu.patch', 'gbarecomp-bof1r-improved-xp.patch', 'gbarecomp-bof1r-omni-language.patch', 'gbarecomp-bof1r-audio-snapshot.patch', 'gbarecomp-bof1r-input-remap.patch', 'gbarecomp-bof1r-quit-game.patch', 'gbarecomp-bof1r-overlay-include-root.patch', 'gbarecomp-bof1r-jp-a0-palette.patch',
    'gbarecomp-bof1r-keyboard-remap.patch',
    'gbarecomp-bof1r-battle-entry-backdrop.patch',
    'gbarecomp-bof1r-menu-presentation.patch',
    'gbarecomp-bof1r-menu-fullscreen.patch',
    'gbarecomp-bof1r-controls-alt.patch',
    'gbarecomp-bof1r-menu-resolution.patch',
    'gbarecomp-bof1r-persistent-quick-save.patch',
    'gbarecomp-bof1r-display-filter.patch',
    'gbarecomp-bof1r-controls-labels.patch',
    'gbarecomp-bof1r-wide-row-scratch.patch') {
    $frameworkPatch = Join-Path $root "patches/$patchName"
    # Probe with the error level downgraded just for this call: "not applied
    # yet" makes git exit nonzero, which must not kill the script.
    $prevEAP = $ErrorActionPreference
    $ErrorActionPreference = 'Continue'
    & git -C $framework apply --reverse --check --ignore-whitespace $frameworkPatch 2>$null
    $patchApplied = $LASTEXITCODE -eq 0
    $ErrorActionPreference = $prevEAP
    if (-not $patchApplied) { Invoke-Checked git @('-C', $framework, 'apply', '--ignore-whitespace', $frameworkPatch) }
}
if (-not (Test-Path -LiteralPath (Join-Path $framework 'external/arm-recomp-core/CMakeLists.txt'))) {
    Invoke-Checked git @('-C', $framework, 'submodule', 'update', '--init', '--depth', '1', 'external/arm-recomp-core')
}
}
Write-Output '##PHASE 18 Framework ready'

function Copy-StagedDirectory($Source, $Destination) {
    # PS 5.1 Copy-Item can fail to merge existing subdirectories; no /MIR or /PURGE here.
    & (Join-Path $env:SystemRoot 'System32/robocopy.exe') $Source $Destination /E /IS /IT /IM /XJ /R:0 /W:0 /NFL /NDL /NJH /NJS /NP
    if ($LASTEXITCODE -ge 8) { throw "Could not refresh staged build tools (Robocopy $LASTEXITCODE)." }
}

# Fetch/verify SDL2. The player package stages the SDL2 x64 development
# files as a folder (preparation/SDL2-2.32.10) instead of the upstream
# archive; the package SHA256SUMS manifest covers every staged file, so
# the portable path needs no per-archive hash. A bare checkout keeps
# the download-and-verify flow below.
$sdlStaged = Join-Path $preparation 'SDL2-2.32.10'
# After a self-update, the updater has refreshed preparation/ and left
# LocalBuild/update/pending.txt: the staged tool copies below must be
# refreshed from it too, not skipped just because they already exist.
$updatePending = Test-Path -LiteralPath (Join-Path $local 'update/pending.txt')
if ($portable -and (Test-Path -LiteralPath (Join-Path $sdlStaged 'include/SDL.h'))) {
    if ($updatePending -or -not (Test-Path -LiteralPath (Join-Path $local 'SDL2-2.32.10/include/SDL.h'))) {
        Copy-StagedDirectory $sdlStaged (Join-Path $local 'SDL2-2.32.10')
    }
} else {
$sdlZip = Join-Path $local 'SDL2-devel-2.32.10-VC.zip'
if ($portable) { $sdlZip = Join-Path $preparation 'SDL2-devel-2.32.10-VC.zip' }
if (-not (Test-Path -LiteralPath $sdlZip)) {
    if ($portable) { throw "Missing packaged SDL2 archive: $sdlZip" }
    Invoke-Checked curl.exe @('--fail', '--location', '--output', $sdlZip,
        'https://github.com/libsdl-org/SDL/releases/download/release-2.32.10/SDL2-devel-2.32.10-VC.zip')
}
Assert-Hash $sdlZip 'af347939395a58b365846aaea27391e69f9ec9d4dd650d6ac40802159b418a6e' 'SHA256'
Invoke-Checked tar.exe @('-xf', $sdlZip, '-C', $local)
}
Write-Output '##PHASE 26 SDL2 ready'

# Fetch/verify GBARecomp CLI
$cliZip = Join-Path $root 'gbarecomp-cli-windows-x86_64.zip'
if ($portable) { $cliZip = Join-Path $preparation 'gbarecomp-cli-windows-x86_64.zip' }
Assert-Hash $cliZip '35e0d204026c5d3b13af77e5c02a869b9367f7865e9822c8f8233c6a45a23d9e' 'SHA256'
$core = Join-Path $cli '_internal/gba_recompile-core.exe'
$gameConfig = if ($OmniBuild) { Join-Path $profile 'game.toml' } else { Join-Path $root 'game.toml' }
if ($OmniBuild) {
    $cacheScript = Join-Path $root 'scripts/cache-codegen.py'
    Invoke-Checked $python @($cacheScript, 'cli', $cliZip, $cli)
    Write-Output '##PHASE 30-52 Recompiling game code'
    Invoke-Checked $python @($cacheScript, 'rom', $patched, (Join-Path $output 'generated'),
        '--tool', $core, '--config', $gameConfig, '--runtime', $cliZip)
    Write-Output '##PHASE 52 Game code recompiled'
    Invoke-Checked $python @($cacheScript, 'bios', $bios, $biosOutput,
        '--tool', $core, '--config', $biosConfig, '--runtime', $cliZip)
} else {
    Invoke-Checked tar.exe @('-xf', $cliZip, '-C', $cli)
    Write-Output '##PHASE 30-52 Recompiling game code'
    Invoke-Checked $core @('--rom', $patched, '--config', $gameConfig, '--out', (Join-Path $output 'generated'))
    Write-Output '##PHASE 52 Game code recompiled'
    Invoke-Checked $core @('--bios', $bios, '--config', $biosConfig, '--out', $biosOutput)
}
Write-Output '##PHASE 58 BIOS recompiled'
}

function Repair-WinLibsManifestSpec($Compiler) {
    $toolchain = Split-Path -Parent $Compiler
    $libgcc = Join-Path $toolchain 'lib/gcc/x86_64-w64-mingw32/16.2.0'
    $specs = Join-Path $libgcc 'specs'
    $manifest = Join-Path $toolchain 'x86_64-w64-mingw32/lib/default-manifest.o'
    if ((Test-Path -LiteralPath $specs) -or
        -not (Test-Path -LiteralPath $libgcc -PathType Container) -or
        -not (Test-Path -LiteralPath $manifest -PathType Leaf)) { return }

    $stock = @(Invoke-Checked (Join-Path $Compiler 'gcc.exe') @('-dumpspecs'))
    $line = [Array]::IndexOf($stock, '*endfile:') + 1
    if ($line -eq 0 -or $line -ge $stock.Count) { throw 'WinLibs endfile spec not found.' }
    # The stock if-exists function reparses spaces in the resolved path. Let %s resolve it as one argument.
    $fixed = $stock[$line].Replace('%:if-exists(default-manifest.o%s)', 'default-manifest.o%s')
    if ($fixed -ne $stock[$line]) {
        $staged = "$specs.$([Guid]::NewGuid().ToString('N')).tmp"
        [IO.File]::WriteAllText($staged, "*endfile:`n$fixed`n`n")
        [IO.File]::Move($staged, $specs)
    }
}

function Get-PackagedCompiler($Preparation, $CacheFile) {
    $toolchain = Join-Path $Preparation 'mingw64'
    $bin = Join-Path $toolchain 'bin'
    foreach ($relative in 'bin/gcc.exe', 'bin/g++.exe', 'bin/windres.exe', 'lib/gcc/x86_64-w64-mingw32/16.2.0/specs') {
        if (-not (Test-Path -LiteralPath (Join-Path $toolchain $relative) -PathType Leaf)) { return }
    }
    # An interrupted older install must keep the compiler already in its cache.
    if (Test-Path -LiteralPath $CacheFile -PathType Leaf) {
        $existing = [regex]::Match((Get-Content -LiteralPath $CacheFile -Raw),
            '(?m)^CMAKE_CXX_COMPILER:[^=\r\n]+=([^\r\n]+)')
        if ($existing.Success -and $existing.Groups[1].Value.Replace('\', '/') -ne
                (Join-Path $bin 'g++.exe').Replace('\', '/')) { return }
    }
    return $bin
}

# New packages already contain the corrected WinLibs specs. Use that tree
# directly; keep the old staging path for previous archives and their caches.
$overlay = Join-Path $root 'overlay_toolchain'
$gccStaged = Join-Path $preparation 'mingw64'
$cacheFile = Join-Path $build 'CMakeCache.txt'
# A CMake cache remembers absolute paths from the run that created it. If
# this one points at a different project or framework location, it is stale:
# stop and let the player use a separate folder.
if (Test-Path -LiteralPath $cacheFile) {
    $cacheText = Get-Content -LiteralPath $cacheFile -Raw
    if (-not $cacheText.Contains(($root -replace '\\', '/')) -or
        -not $cacheText.Contains(($framework -replace '\\', '/'))) {
        throw "Build cache belongs to another install. Use a new folder."
    }
}

$packagedCompiler = if ($portable) { Get-PackagedCompiler $preparation $cacheFile }
if (-not $packagedCompiler -and $portable -and (Test-Path -LiteralPath (Join-Path $gccStaged 'bin/g++.exe'))) {
    if ($updatePending -or -not (Test-Path -LiteralPath (Join-Path $overlay 'mingw64/bin/g++.exe'))) {
        New-Item -ItemType Directory -Force $overlay | Out-Null
        Copy-StagedDirectory $gccStaged (Join-Path $overlay 'mingw64')
    }
} elseif (-not $packagedCompiler) {
$gccName = 'winlibs-x86_64-posix-seh-gcc-16.2.0-mingw-w64ucrt-14.0.0-r3.zip'
$gccZip = Join-Path $local $gccName
if ($portable) { $gccZip = Join-Path $preparation $gccName }
if (-not (Test-Path -LiteralPath $gccZip)) {
    if ($portable) { throw "Missing packaged compiler: $gccZip" }
    Invoke-Checked curl.exe @('--fail', '--location', '--output', $gccZip,
        'https://github.com/brechtsanders/winlibs_mingw/releases/download/16.2.0posix-23.1.3-14.0.0-ucrt-r3/winlibs-x86_64-posix-seh-gcc-16.2.0-mingw-w64ucrt-14.0.0-r3.zip')
}
Assert-Hash $gccZip '3c69305081e4a647144339a936244fcf7d3d9e558319e1ad7be2cd2886d4b6a1' 'SHA256'
if (-not (Test-Path -LiteralPath (Join-Path $overlay 'mingw64/bin/g++.exe'))) {
    New-Item -ItemType Directory -Force $overlay | Out-Null
    Invoke-Checked tar.exe @('-xf', $gccZip, '-C', $overlay)
}
}
$configureOptions = @("-DGBARECOMP_ROOT=$framework")
if ($OmniBuild) { $configureOptions += @("-DBOF1R_OMNI_REGION=$Region", "-DBOF1R_RECOMP_OUTPUT=$output") }
if ($private -or $OmniBuild) { $configureOptions += "-DGBARECOMP_GENERATED_BIOS_DIR=$biosOutput" }
if ($portable) {
    $cmake = Join-Path $preparation 'cmake/bin/cmake.exe'
    $ninja = Join-Path $preparation 'ninja.exe'
    $compiler = if ($packagedCompiler) { $packagedCompiler } else {
        $legacy = Join-Path $overlay 'mingw64/bin'
        Repair-WinLibsManifestSpec $legacy
        $legacy
    }
    $configureOptions += @("-DCMAKE_MAKE_PROGRAM=$ninja",
        "-DCMAKE_C_COMPILER=$(Join-Path $compiler 'gcc.exe')",
        "-DCMAKE_CXX_COMPILER=$(Join-Path $compiler 'g++.exe')",
        "-DCMAKE_RC_COMPILER:FILEPATH=$((Join-Path $compiler 'windres.exe').Replace('\', '/'))",
        '-DCMAKE_EXE_LINKER_FLAGS=-static')
} else {
    Enter-BuildTools
    $cmake = 'cmake.exe'
}
if ($FastBuild) { Write-Output '##PHASE 25 Build tools ready' } else { Write-Output '##PHASE 64 Build tools ready' }

# Build
if ($FastBuild -and -not (Test-Path -LiteralPath (Join-Path $build 'CMakeCache.txt'))) {
    throw 'Fast build needs an existing full build. Run without -FastBuild once.'
}
if ($FastBuild) { Write-Output '##PHASE 28 Configuring' } else { Write-Output '##PHASE 66 Configuring' }
if ($OmniBuild) {
    $configureOptions += "-DBOF1R_COMPACT_GUEST_PYTHON:FILEPATH=$python"
}
Invoke-Checked $cmake (@('-S', $root, '-B', $build, '-G', 'Ninja', '-DCMAKE_BUILD_TYPE=Release',
    '-DCMAKE_TRY_COMPILE_CONFIGURATION=Release', "-DCMAKE_RUNTIME_OUTPUT_DIRECTORY=$buildOutput") + $configureOptions)
if ($FastBuild) { Write-Output '##PHASE 32-92 Building' } else { Write-Output '##PHASE 68-94 Building' }
$buildOwner = if ($portable -and $OmniBuild) { $OmniOwner } else { 0 }
Invoke-PlayerBuild $cmake @('--build', $build, '--target', 'BOF1R', '--parallel', '4') $buildOwner
Write-Output '##PHASE 94 Built'

if (-not $packagedCompiler) {
    New-Item -ItemType Directory -Force (Join-Path $overlay 'include') | Out-Null
    foreach ($header in 'overlay_abi.h', 'overlay_runtime_arm.h') {
        Copy-Item -LiteralPath (Join-Path $framework "src/runtime/$header") -Destination (Join-Path $overlay "include/$header") -Force
    }
}
Write-Output '##PHASE 98 Toolchain ready'

if ($OmniBuild) {
    Copy-Item -LiteralPath (Join-Path $buildOutput 'SDL2.dll') -Destination $profile
    $sourceRom = Join-Path $profile 'source-rom.txt'
    if (-not (Test-Path -LiteralPath $sourceRom)) {
        [IO.File]::WriteAllText($sourceRom, $RomPath, [Text.UTF8Encoding]::new($false))
    }
    $installedGame = Join-Path $profile 'BOF1R-game.exe'
    $builtGame = Join-Path $buildOutput 'BOF1R.exe'
    if (Test-Path -LiteralPath $installedGame) {
        $backup = Join-Path $profile ("BOF1R-game.previous-" + [Guid]::NewGuid().ToString('N') + '.exe')
        $stagedGame = "$backup.staged"
        [IO.File]::Copy($builtGame, $stagedGame, $false)
        [IO.File]::Replace($stagedGame, $installedGame, $backup)
    } else {
        [IO.File]::Copy($builtGame, $installedGame, $false)
    }
}

if ($StageBootstrap) {
    # The running setup window owns the root executable until it exits.
    # SDL uses the pinned library staged by the game target.
    Copy-Item -LiteralPath (Join-Path $buildOutput 'SDL2.dll') -Destination $root -Force
}

Write-Output '##PHASE 100 Complete'
Write-Host "Build complete. Executable at $(Join-Path $buildOutput 'BOF1R.exe')"
