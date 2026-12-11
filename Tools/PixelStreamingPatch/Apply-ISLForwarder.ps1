# Appends the SignSaathi message forwarder (isl_forwarder.js) to the Pixel Streaming web player in an Unreal Engine install.
# The Chrome extension posts {type:'ue_command', command:{animation, speed}} into the Pixel Streaming iframe; the forwarder
# hands `command` to Unreal with emitUIInteraction, which arrives in AISLController::OnMessageReceived.
#
# Usage (PowerShell, with the editor closed):
#   .\Apply-ISLForwarder.ps1 -EngineDir "C:\Program Files\Epic Games\UE_5.9"
# Safe to re-run: a player.js that already has the forwarder is left alone. The first run keeps player.js.bak.
# Re-run after every engine update or reinstall (it overwrites player.js). Then rebuild the game target, which copies
# the web servers into the project's Samples/PixelStreaming.
param(
    [string]$EngineDir = "C:\Program Files\Epic Games\UE_5.9"
)

$snippet = Get-Content -Raw (Join-Path $PSScriptRoot "isl_forwarder.js")
$marker = "ISL Extension Message Forwarder"
$found = 0
foreach ($plugin in "PixelStreaming", "PixelStreaming2") {
    $file = Join-Path $EngineDir "Engine\Plugins\Media\$plugin\Resources\WebServers\SignallingWebServer\www\player.js"
    if (-not (Test-Path $file)) { Write-Host "skip  $plugin (no player.js at $file)"; continue }
    $found++
    if ((Get-Content -Raw $file).Contains($marker)) { Write-Host "ok    $plugin (already patched)"; continue }
    if (-not (Test-Path "$file.bak")) { Copy-Item $file "$file.bak" }
    Add-Content -Path $file -Value $snippet -Encoding utf8 -NoNewline
    Write-Host "patch $plugin -> $file"
}
if ($found -eq 0) { Write-Error "No player.js found under $EngineDir. Pass -EngineDir with the engine's install folder."; exit 1 }
