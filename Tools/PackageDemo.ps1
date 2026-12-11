# Packages the SignSaathi demo app into Packaged\Windows (see CLAUDE.md, "Demo app").
# Close the Unreal Editor first: the editor and the cook together run out of memory on a 32 GB PC.
#
#   .\Tools\PackageDemo.ps1             compile, cook, stage and archive
#   .\Tools\PackageDemo.ps1 -SkipCook   after a change to Config\ only (seconds instead of minutes)
#   .\Tools\PackageDemo.ps1 -Zip        also write Packaged\SignSaathi-Windows.zip to share
param(
    [switch]$SkipCook,
    [switch]$Zip,
    [string]$EngineDir = 'C:\Program Files\Epic Games\UE_5.9'
)
$ErrorActionPreference = 'Stop'

$ProjectDir = Split-Path $PSScriptRoot -Parent
$Project = Join-Path $ProjectDir 'ISL_UE5_7.uproject'
$Packaged = Join-Path $ProjectDir 'Packaged'
$AppDir = Join-Path $Packaged 'Windows'

if (Get-Process UnrealEditor -ErrorAction SilentlyContinue) {
    throw 'Close the Unreal Editor first: packaging with it open runs out of memory.'
}

# The archive step adds files but never removes old ones.
if (Test-Path $AppDir) { Remove-Item -Recurse -Force $AppDir }

$Steps = if ($SkipCook) { @('-skipcook') } else { @('-build', '-cook', '-map=/Game/Main') }
& "$EngineDir\Engine\Build\BatchFiles\RunUAT.bat" BuildCookRun "-project=$Project" -noP4 -platform=Win64 `
    -clientconfig=Shipping @Steps -stage -pak -iostore -compressed -prereqs -nodebuginfo `
    -archive "-archivedirectory=$Packaged" -utf8output -unattended
if ($LASTEXITCODE -ne 0) { throw "BuildCookRun failed with exit code $LASTEXITCODE." }

# The launcher exe takes the target's name; it finds the real exe from data inside it, so it can be renamed.
Rename-Item (Join-Path $AppDir 'ISL_UE5_7.exe') 'SignSaathi.exe'

Set-Content -Encoding Ascii (Join-Path $AppDir 'SignSaathi (DirectX 11).bat') @'
@rem Starts SignSaathi with DirectX 11, for graphics drivers that misbehave with DirectX 12 (older Intel UHD).
@start "" "%~dp0SignSaathi.exe" -dx11
'@

Set-Content -Encoding Ascii (Join-Path $AppDir 'README.txt') @'
SignSaathi - Indian Sign Language avatar demo

Run SignSaathi.exe. It opens full screen:
  Play demo      signs the demo sentences, with the current sign shown on the left
  Stop           stops signing
  Quality        steps the graphics quality Low / Medium / High / Epic (saved for next time)
  Exit or Esc    quits; Alt+Enter switches between full screen and a window

The first launch tests the PC and picks a quality level to match. On a laptop with integrated
graphics (Intel UHD and the like) that is usually Low; press Quality to change it.

If the app does not start, or shows a black screen:
  1. Run "SignSaathi (DirectX 11).bat" instead.
  2. Install Engine\Extras\Redist\en-us\vc_redist.x64.exe (Microsoft Visual C++ runtime).
  3. Update the graphics driver.

Needs Windows 10 or 11 (64-bit) and a GPU with DirectX 11 or 12.
'@

$Size = (Get-ChildItem $AppDir -Recurse -File | Measure-Object Length -Sum).Sum / 1GB
Write-Host ("Packaged {0:N2} GB to {1}" -f $Size, $AppDir)

if ($Zip) {
    $ZipPath = Join-Path $Packaged 'SignSaathi-Windows.zip'
    if (Test-Path $ZipPath) { Remove-Item $ZipPath }
    # tar ships with Windows 10+ and zips much faster than Compress-Archive. The folder is renamed while zipping so the
    # zip unzips to SignSaathi\ rather than Windows\; the staging manifests are left out, since the app doesn't read them.
    Rename-Item $AppDir 'SignSaathi'
    try {
        tar -a -c -f $ZipPath --exclude 'Manifest_*.txt' -C $Packaged SignSaathi
        if ($LASTEXITCODE -ne 0) { throw "tar failed with exit code $LASTEXITCODE." }
    }
    finally {
        Rename-Item (Join-Path $Packaged 'SignSaathi') 'Windows'
    }
    Write-Host ("Zipped {0:N2} GB to {1}" -f ((Get-Item $ZipPath).Length / 1GB), $ZipPath)
}
