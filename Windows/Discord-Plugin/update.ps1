# Sulphur's Grammar Fixer - updates the Discord plugin to the newest version (Windows PowerShell)
#
#   powershell -ExecutionPolicy Bypass -File update.ps1            update + rebuild
#   powershell -ExecutionPolicy Bypass -File update.ps1 -Force     rebuild even if already newest
#   irm https://raw.githubusercontent.com/Sulphuro/SulphursGrammarFixer/main/Windows/Discord-Plugin/update.ps1 | iex
#
# It downloads the newest plugin file, puts it into your Vencord folder and rebuilds Vencord.
# Discord does not need to be patched again. Just reload it afterwards (Ctrl+R).
$Force = ($args -contains "-Force")

$ErrorActionPreference = "Stop"
try { [Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12 } catch {}

$url = $env:SGF_URL
if (-not $url) { $url = "https://raw.githubusercontent.com/Sulphuro/SulphursGrammarFixer/main/source/discord-plugin/index.tsx" }
$nativeUrl = $env:SGF_NATIVE_URL
if (-not $nativeUrl) { $nativeUrl = "https://raw.githubusercontent.com/Sulphuro/SulphursGrammarFixer/main/source/discord-plugin/native.ts" }
$pluginDirName = "sulphursGrammarFixer"
$pathFile = Join-Path $env:APPDATA "SulphursGrammarFixerInstaller\vencord_path.txt"

function Say($t)  { Write-Host "[update] $t" -ForegroundColor Cyan }
function Good($t) { Write-Host "[ ok ] $t" -ForegroundColor Green }
function Die($t)  { Write-Host "[fail] $t" -ForegroundColor Red; Write-Host "       Nothing was broken. You can run this again."; return }

# programs that were installed recently may not be in this window's PATH yet
$machine = [Environment]::GetEnvironmentVariable("Path", "Machine")
$user = [Environment]::GetEnvironmentVariable("Path", "User")
$env:Path = $machine + ";" + $user
foreach ($extra in @("C:\Program Files\nodejs", "C:\Program Files\Git\cmd", (Join-Path $env:APPDATA "npm"))) {
    if ((Test-Path -LiteralPath $extra) -and ($env:Path -notlike ("*" + $extra + "*"))) { $env:Path = $env:Path + ";" + $extra }
}

function Test-Vencord($dir) {
    try {
        if (-not $dir) { return $false }
        $pkg = $dir.TrimEnd('\') + "\package.json"
        if (-not (Test-Path -LiteralPath $pkg)) { return $false }
        if (-not (Test-Path -LiteralPath ($dir.TrimEnd('\') + "\src\plugins"))) { return $false }
        return [bool](Select-String -LiteralPath $pkg -Pattern '"name"\s*:\s*"vencord"' -Quiet)
    } catch { return $false }
}

function Find-Vencord {
    # saved by the installer
    try {
        if (Test-Path -LiteralPath $pathFile) {
            $saved = (Get-Content -LiteralPath $pathFile -Raw).Trim()
            if (Test-Vencord $saved) { return $saved }
        }
    } catch {}
    # common places, only on drives that really exist (plain string joins: Join-Path throws on missing drives)
    $bases = @("$env:USERPROFILE\Documents", "$env:USERPROFILE\Desktop", "$env:USERPROFILE\Downloads", "$env:USERPROFILE", "$env:USERPROFILE\source\repos")
    try { foreach ($d in [System.IO.DriveInfo]::GetDrives()) { if ($d.IsReady) { $bases += $d.RootDirectory.FullName } } } catch {}
    foreach ($base in $bases) {
        foreach ($name in @("Vencord", "vencord", "Vencord-main", "Vencord-source")) {
            $c = $base.TrimEnd('\') + "\" + $name
            if (Test-Vencord $c) { return $c }
        }
    }
    return $null
}

function Run-Update {
    if (-not (Get-Command pnpm -ErrorAction SilentlyContinue)) { Die "pnpm is missing. Run the installer (Install-Discord-Plugin.bat) once first."; return }

    Say "Looking for your Vencord folder..."
    $vencord = Find-Vencord
    if (-not $vencord) { Die "Couldn't find your Vencord folder. Run the installer once first (Install-Discord-Plugin.bat)."; return }
    Good "Vencord: $vencord"

    Say "Downloading the newest plugin..."
    $tmp = Join-Path $env:TEMP "sgf-plugin-index.tsx"
    try { Invoke-WebRequest -UseBasicParsing -Uri $url -OutFile $tmp } catch { Die "Download failed. Check your internet connection."; return }
    if (-not (Select-String -LiteralPath $tmp -Pattern "Sulphur's Grammar Fixer" -SimpleMatch -Quiet)) { Die "The downloaded file doesn't look like the plugin, so I didn't use it."; return }
    Good ("Downloaded (" + (Get-Item -LiteralPath $tmp).Length + " bytes)")

    # the helper that powers the "Update now" button (optional)
    $tmpNative = Join-Path $env:TEMP "sgf-plugin-native.ts"
    $haveNative = $false
    try {
        Invoke-WebRequest -UseBasicParsing -Uri $nativeUrl -OutFile $tmpNative
        if (Select-String -LiteralPath $tmpNative -Pattern "updatePlugin" -SimpleMatch -Quiet) { $haveNative = $true }
    } catch {}

    $destDir = Join-Path $vencord ("src\userplugins\" + $pluginDirName)
    $dest = Join-Path $destDir "index.tsx"
    $destNative = Join-Path $destDir "native.ts"
    $same = (Test-Path -LiteralPath $dest) -and ((Get-FileHash -LiteralPath $tmp).Hash -eq (Get-FileHash -LiteralPath $dest).Hash)
    if ($same -and $haveNative) {
        $same = (Test-Path -LiteralPath $destNative) -and ((Get-FileHash -LiteralPath $tmpNative).Hash -eq (Get-FileHash -LiteralPath $destNative).Hash)
    }
    if ($same -and (-not $Force)) {
        Good "You already have the newest version. (Use -Force to rebuild anyway.)"
        Remove-Item -LiteralPath $tmp -Force
        if (Test-Path -LiteralPath $tmpNative) { Remove-Item -LiteralPath $tmpNative -Force }
        return
    }
    New-Item -ItemType Directory -Force -Path $destDir | Out-Null
    Copy-Item -LiteralPath $tmp -Destination $dest -Force
    if ($haveNative) { Copy-Item -LiteralPath $tmpNative -Destination $destNative -Force }
    Remove-Item -LiteralPath $tmp -Force
    if (Test-Path -LiteralPath $tmpNative) { Remove-Item -LiteralPath $tmpNative -Force }
    Good "Plugin file updated"

    Say "Rebuilding Vencord (this takes a minute)..."
    Push-Location $vencord
    try {
        & pnpm build
        if ($LASTEXITCODE -ne 0) { Die "pnpm build failed (see the red text above)."; return }
        $renderer = Join-Path $vencord "dist\renderer.js"
        if ((Test-Path -LiteralPath $renderer) -and -not (Select-String -LiteralPath $renderer -Pattern "Sulphur's Grammar Fixer" -SimpleMatch -Quiet)) {
            Die "Build finished but the plugin isn't inside it. Run the installer again."; return
        }
    } finally { Pop-Location }
    Good "Build finished"
    Write-Host ""
    Write-Host "Done! Quit Discord completely (right-click its tray icon > Quit) and open it again to get the new version." -ForegroundColor Green
    Write-Host "After that, the Update now button in the update pop-up does this for you."
}

try { Run-Update } catch { Write-Host "[fail] $($_.Exception.Message)" -ForegroundColor Red }
