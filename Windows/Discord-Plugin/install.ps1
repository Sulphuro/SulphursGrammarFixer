param([switch]$Uninstall)

# Sulphur's Grammar Fixer - Discord plugin installer
# Installs everything that is missing (Git, Node.js, pnpm, Discord, Vencord), adds the plugin,
# builds Vencord and (first time only) patches Discord.

$ErrorActionPreference = "Stop"
try { [Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12 } catch { }
try { $Host.UI.RawUI.WindowTitle = "Sulphur's Grammar Fixer - Discord plugin installer" } catch { }

$here = Split-Path -Parent $MyInvocation.MyCommand.Path
$pluginSource = Join-Path $here "plugin\index.tsx"
$pluginFolder = "sulphursGrammarFixer"
$oldFolders = @("autoPolish", "autopolish", "AutoPolish")
$stateDir = Join-Path $env:APPDATA "SulphursGrammarFixerInstaller"
$pathFile = Join-Path $stateDir "vencord_path.txt"
$injectedFile = Join-Path $stateDir "injected.txt"
$discordBranches = @("Discord", "DiscordPTB", "DiscordCanary")

# ------------------------------------------------------------------ small helpers

function Say($text, $color = "White") { Write-Host $text -ForegroundColor $color }
function Step($n, $total, $text) { Write-Host ""; Write-Host ("[{0}/{1}] {2}" -f $n, $total, $text) -ForegroundColor Cyan }
function Good($text) { Write-Host ("   OK  " + $text) -ForegroundColor Green }
function Pause-Close { Write-Host ""; Read-Host "Press Enter to close this window" | Out-Null }
function Has-Command($name) { return [bool](Get-Command $name -ErrorAction SilentlyContinue) }

function Ask-YesNo($question, $defaultYes) {
    $hint = "[y/N]"
    if ($defaultYes) { $hint = "[Y/n]" }
    $answer = (Read-Host ("{0} {1}" -f $question, $hint)).Trim().ToLower()
    if ($answer -eq "") { return $defaultYes }
    return ($answer -eq "y" -or $answer -eq "yes")
}

# programs that were just installed are not in this window's PATH yet: reload it
function Refresh-Path {
    $machine = [Environment]::GetEnvironmentVariable("Path", "Machine")
    $user = [Environment]::GetEnvironmentVariable("Path", "User")
    $env:Path = $machine + ";" + $user
    $extras = @("C:\Program Files\nodejs", "C:\Program Files\Git\cmd", (Join-Path $env:APPDATA "npm"))
    foreach ($extra in $extras) {
        if ((Test-Path -LiteralPath $extra) -and ($env:Path -notlike ("*" + $extra + "*"))) {
            $env:Path = $env:Path + ";" + $extra
        }
    }
}

function Download-File($url, $out) {
    Say ("   Downloading " + $url) DarkGray
    Invoke-WebRequest -Uri $url -OutFile $out -UseBasicParsing
}

# ------------------------------------------------------------------ installing missing programs

function Install-NodeDirect {
    $index = Invoke-RestMethod -Uri "https://nodejs.org/dist/index.json"
    $lts = $index | Where-Object { $_.lts } | Select-Object -First 1
    $version = $lts.version
    $file = "node-" + $version + "-x64.msi"
    $tmp = Join-Path $env:TEMP $file
    Download-File ("https://nodejs.org/dist/" + $version + "/" + $file) $tmp
    Say "   Windows will ask for permission. Click Yes." Yellow
    Start-Process -FilePath "msiexec.exe" -ArgumentList @("/i", ('"' + $tmp + '"'), "/passive", "/norestart") -Wait -Verb RunAs
}

function Install-GitDirect {
    $release = Invoke-RestMethod -Uri "https://api.github.com/repos/git-for-windows/git/releases/latest" -Headers @{ "User-Agent" = "SulphursInstaller" }
    $asset = $release.assets | Where-Object { $_.name -match '^Git-.*-64-bit\.exe$' } | Select-Object -First 1
    if (-not $asset) { throw "I couldn't find the Git download. Install Git from https://git-scm.com/download/win and run this again." }
    $tmp = Join-Path $env:TEMP $asset.name
    Download-File $asset.browser_download_url $tmp
    Say "   Windows will ask for permission. Click Yes." Yellow
    Start-Process -FilePath $tmp -ArgumentList @("/VERYSILENT", "/NORESTART", "/SP-") -Wait -Verb RunAs
}

function Ensure-Tool($command, $label, $wingetId, $directFunction) {
    if (Has-Command $command) {
        Good ($label + " found")
        return
    }
    Say ("   " + $label + " is missing. Installing it for you...") Yellow
    $done = $false
    if (Has-Command "winget") {
        try {
            & winget install -e --id $wingetId --silent --accept-package-agreements --accept-source-agreements | Out-Host
        } catch { }
        Refresh-Path
        $done = Has-Command $command
    }
    if (-not $done) {
        & $directFunction
        Refresh-Path
        $done = Has-Command $command
    }
    if (-not $done) {
        throw ("I couldn't install " + $label + " automatically. Install it from its website, then run this again.")
    }
    Good ($label + " installed")
}

function Get-DiscordInstalls {
    $found = @()
    foreach ($name in $discordBranches) {
        $folder = Join-Path $env:LOCALAPPDATA $name
        if ((Test-Path -LiteralPath (Join-Path $folder "Update.exe")) -and (@(Get-ChildItem -LiteralPath $folder -Filter "app-*" -ErrorAction SilentlyContinue).Count -gt 0)) {
            $found += $name
        }
    }
    return $found
}

function Install-Discord {
    $done = $false
    if (Has-Command "winget") {
        try {
            & winget install -e --id Discord.Discord --silent --accept-package-agreements --accept-source-agreements | Out-Host
        } catch { }
    }
    if (@(Get-DiscordInstalls).Count -eq 0) {
        $tmp = Join-Path $env:TEMP "DiscordSetup.exe"
        Download-File "https://discord.com/api/downloads/distributions/app/installers/latest?channel=stable&platform=win&arch=x64" $tmp
        Start-Process -FilePath $tmp
    }
    Say "   Waiting for Discord to finish installing (up to 3 minutes)..." Yellow
    for ($i = 0; $i -lt 90; $i++) {
        if (@(Get-DiscordInstalls).Count -gt 0) { $done = $true; break }
        Start-Sleep -Seconds 2
    }
    if (-not $done) { throw "Discord didn't finish installing. Install it from https://discord.com/download, sign in once, then run this again." }
    Start-Sleep -Seconds 5
}

# ------------------------------------------------------------------ finding / downloading Vencord

function Test-VencordFolder($path) {
    try {
        if (-not $path) { return $false }
        if (-not (Test-Path -LiteralPath $path)) { return $false }
        $pkg = Join-Path $path "package.json"
        if (-not (Test-Path -LiteralPath $pkg)) { return $false }
        if (-not (Test-Path -LiteralPath (Join-Path $path "src\plugins"))) { return $false }
        $text = Get-Content -LiteralPath $pkg -Raw
        return [bool]($text -match '"name"\s*:\s*"vencord"')
    } catch {
        return $false
    }
}

function Get-DriveRoots {
    $roots = @()
    try {
        foreach ($d in [System.IO.DriveInfo]::GetDrives()) {
            if (($d.DriveType -eq [System.IO.DriveType]::Fixed) -and $d.IsReady) { $roots += $d.RootDirectory.FullName }
        }
    } catch { }
    if ($roots.Count -eq 0) { $roots = @("C:\") }
    return $roots
}

function Find-Vencord {
    $candidates = @()
    if (Test-Path -LiteralPath $pathFile) { $candidates += (Get-Content -LiteralPath $pathFile -Raw).Trim() }

    $bases = @()
    $userHome = $env:USERPROFILE
    $bases += [Environment]::GetFolderPath("MyDocuments")
    $bases += [Environment]::GetFolderPath("Desktop")
    $bases += [System.IO.Path]::Combine($userHome, "Documents")
    $bases += [System.IO.Path]::Combine($userHome, "Downloads")
    $bases += $userHome
    if ($env:OneDrive) {
        $bases += [System.IO.Path]::Combine($env:OneDrive, "Documents")
        $bases += [System.IO.Path]::Combine($env:OneDrive, "Desktop")
    }
    foreach ($root in (Get-DriveRoots)) { $bases += $root }

    $subs = @("", "GitHub", "Projects", "Dev", "Code", "source\repos")
    $names = @("Vencord", "vencord", "Vencord-main", "Vencord-source")
    foreach ($base in $bases) {
        if (-not $base) { continue }
        foreach ($sub in $subs) {
            foreach ($name in $names) {
                $candidates += [System.IO.Path]::Combine($base, $sub, $name)
            }
        }
    }
    foreach ($c in $candidates) {
        if (Test-VencordFolder $c) { return $c }
    }
    return $null
}

function Pick-Folder {
    try {
        Add-Type -AssemblyName System.Windows.Forms
        $dialog = New-Object System.Windows.Forms.FolderBrowserDialog
        $dialog.Description = "Select your Vencord folder (the one that contains package.json and a src folder)"
        $dialog.ShowNewFolderButton = $false
        if ($dialog.ShowDialog() -eq [System.Windows.Forms.DialogResult]::OK) { return $dialog.SelectedPath }
        return $null
    } catch {
        $typed = Read-Host "Type the full path of your Vencord folder"
        return $typed.Trim('"', ' ')
    }
}

function Get-VencordFresh {
    $docs = [Environment]::GetFolderPath("MyDocuments")
    $target = [System.IO.Path]::Combine($docs, "Vencord")
    if (Test-Path -LiteralPath $target) { $target = [System.IO.Path]::Combine($docs, "Vencord-source") }
    Say ("   Downloading Vencord into " + $target + " (about a minute)...") Yellow
    & git clone "https://github.com/Vendicated/Vencord.git" $target | Out-Host
    if ($LASTEXITCODE -ne 0) { throw "Downloading Vencord failed. Check your internet connection and run this again." }
    return $target
}

# ------------------------------------------------------------------ main

try {
    Write-Host ""
    Write-Host "  ==================================================" -ForegroundColor Magenta
    Write-Host "    Sulphur's Grammar Fixer  -  Discord plugin" -ForegroundColor Magenta
    Write-Host "    Made by Sulphur" -ForegroundColor DarkMagenta
    Write-Host "  ==================================================" -ForegroundColor Magenta

    if ((-not $Uninstall) -and (-not (Test-Path -LiteralPath $pluginSource))) {
        throw "I can't find the plugin file (plugin\index.tsx). Extract the whole zip first, then run this again."
    }

    $total = 6
    if ($Uninstall) { $total = 4 }
    Refresh-Path

    # ---- 1. programs
    Step 1 $total "Checking the programs we need..."
    $missing = @()
    if ((-not $Uninstall) -and (-not (Has-Command "git"))) { $missing += "Git" }
    if (-not (Has-Command "node")) { $missing += "Node.js" }
    if (-not (Has-Command "pnpm")) { $missing += "pnpm" }
    if ($missing.Count -gt 0) {
        Say ("   Not installed yet: " + ($missing -join ", ")) Yellow
        Say "   I can install these for you. Windows may ask for permission a few times: click Yes." Yellow
        if (-not (Ask-YesNo "   Install them now?" $true)) {
            throw "Without those programs I can't continue. Run this again when you are ready."
        }
    }
    if (-not $Uninstall) { Ensure-Tool "git" "Git" "Git.Git" "Install-GitDirect" }
    Ensure-Tool "node" "Node.js" "OpenJS.NodeJS.LTS" "Install-NodeDirect"
    if (-not (Has-Command "pnpm")) {
        Say "   Installing pnpm..." Yellow
        & npm install -g pnpm | Out-Host
        if ($LASTEXITCODE -ne 0) { throw "Installing pnpm failed. Run   npm install -g pnpm   yourself and try again." }
        Refresh-Path
        if (-not (Has-Command "pnpm")) { throw "pnpm was installed but Windows can't find it yet. Close this window and run the installer again." }
    }
    Good "pnpm found"

    # ---- 2. Discord
    $stepNumber = 2
    if (-not $Uninstall) {
        Step 2 $total "Checking Discord..."
        $installs = @(Get-DiscordInstalls)
        if ($installs.Count -gt 0) {
            Good ("Discord found (" + ($installs -join ", ") + ")")
        } else {
            Say "   Discord is not installed on this PC." Yellow
            if (-not (Ask-YesNo "   Install Discord now?" $true)) {
                throw "The plugin needs Discord. Install it from https://discord.com/download and run this again."
            }
            Install-Discord
            Good "Discord installed"
            Say "   Open Discord once and sign in when you are ready. I'll close it for the next step." Yellow
        }
        $stepNumber = 3
    }

    # ---- Vencord source
    Step $stepNumber $total "Looking for Vencord..."
    $vencord = Find-Vencord
    if ($vencord) {
        Good ("Found it: " + $vencord)
    } else {
        if ($Uninstall) { throw "I couldn't find your Vencord folder, so there is nothing to remove." }
        Say "   Vencord isn't on this PC yet (or I couldn't find it)." Yellow
        $download = Ask-YesNo "   Download a fresh copy of Vencord now? (say N to pick the folder yourself)" $true
        if ($download) {
            $vencord = Get-VencordFresh
        } else {
            Say "   A window will open: pick the Vencord folder." Yellow
            $picked = Pick-Folder
            if (-not (Test-VencordFolder $picked)) {
                throw "That folder doesn't look like Vencord's source (it needs package.json and src\plugins)."
            }
            $vencord = $picked
        }
        Good ("Using: " + $vencord)
    }
    New-Item -ItemType Directory -Force -Path $stateDir | Out-Null
    [System.IO.File]::WriteAllText($pathFile, $vencord)

    $userPlugins = Join-Path $vencord "src\userplugins"
    New-Item -ItemType Directory -Force -Path $userPlugins | Out-Null

    # ---- plugin
    $stepNumber = $stepNumber + 1
    if ($Uninstall) {
        Step $stepNumber $total "Removing the plugin..."
    } else {
        Step $stepNumber $total "Putting the plugin in Vencord..."
    }
    foreach ($old in $oldFolders) {
        $oldPath = Join-Path $userPlugins $old
        if (Test-Path -LiteralPath $oldPath) {
            Remove-Item -LiteralPath $oldPath -Recurse -Force
            Good ("Removed the old plugin folder: " + $old)
        }
    }
    $dest = Join-Path $userPlugins $pluginFolder
    if ($Uninstall) {
        if (Test-Path -LiteralPath $dest) {
            Remove-Item -LiteralPath $dest -Recurse -Force
            Good "Plugin removed"
        } else {
            Say "   The plugin wasn't installed." Yellow
        }
    } else {
        New-Item -ItemType Directory -Force -Path $dest | Out-Null
        Get-ChildItem -LiteralPath $dest -Filter "index.*" -ErrorAction SilentlyContinue | Remove-Item -Force
        Copy-Item -LiteralPath $pluginSource -Destination (Join-Path $dest "index.tsx") -Force
        Good ("Plugin copied to src\userplugins\" + $pluginFolder)
    }

    # ---- build
    $stepNumber = $stepNumber + 1
    Step $stepNumber $total "Building Vencord (a few minutes the first time)..."
    Push-Location -LiteralPath $vencord
    try {
        if (-not (Test-Path -LiteralPath (Join-Path $vencord "node_modules"))) {
            Say "   First time: downloading Vencord's packages..." Yellow
            & pnpm install --frozen-lockfile
            if ($LASTEXITCODE -ne 0) { throw "pnpm install failed (see the messages above)." }
        }
        & pnpm build
        if ($LASTEXITCODE -ne 0) { throw "The build failed (see the red text above). Nothing else was changed." }
        Good "Build finished"

        if ($Uninstall) {
            Write-Host ""
            Say "  Done. Press Ctrl+R in Discord (or restart it) and the plugin is gone." Green
            Pause-Close
            exit 0
        }

        # ---- patch Discord (only needed once) + restart
        $stepNumber = $stepNumber + 1
        Step $stepNumber $total "Patching Discord..."
        $running = @(Get-Process -Name @("Discord", "DiscordPTB", "DiscordCanary", "DiscordDevelopment") -ErrorAction SilentlyContinue)
        $closed = @()
        if ($running.Count -gt 0) {
            Say "   Discord is open. Closing it for a moment..." Yellow
            $closed = @($running | ForEach-Object { $_.ProcessName } | Select-Object -Unique)
            $running | Stop-Process -Force -ErrorAction SilentlyContinue
            Start-Sleep -Seconds 3
        }

        $alreadyDone = Test-Path -LiteralPath $injectedFile
        Write-Host ""
        Say "   Patching Discord with Vencord is only needed the FIRST time." White
        Say "   If you can already see a 'Vencord' section in Discord's settings, answer N." White
        $doInject = Ask-YesNo "   Run the Vencord patcher now?" (-not $alreadyDone)
        if ($doInject) {
            Say "   The Vencord installer opens next: pick your Discord (arrow keys + Enter) and choose Install / Patch." Yellow
            & pnpm inject
            if ($LASTEXITCODE -ne 0) { throw "The Vencord patcher reported a problem (see above)." }
            [System.IO.File]::WriteAllText($injectedFile, "yes")
            Good "Discord patched"
        }

        if ($closed.Count -eq 0) { $closed = @(Get-DiscordInstalls | Select-Object -First 1) }
        foreach ($name in $closed) {
            $updateExe = Join-Path $env:LOCALAPPDATA ($name + "\Update.exe")
            if (Test-Path -LiteralPath $updateExe) {
                Start-Process -FilePath $updateExe -ArgumentList @("--processStart", ($name + ".exe"))
                Good ("Started " + $name + " again")
            }
        }
    } finally {
        Pop-Location
    }

    Write-Host ""
    Write-Host "  ==================================================" -ForegroundColor Green
    Write-Host "   All done!" -ForegroundColor Green
    Write-Host "   In Discord open:  Settings > Vencord > Plugins" -ForegroundColor Green
    Write-Host "   search  Sulphur  and switch on  Sulphur's Grammar Fixer." -ForegroundColor Green
    Write-Host "   (If Discord was already open, press Ctrl+R first.)" -ForegroundColor Green
    Write-Host "  ==================================================" -ForegroundColor Green
    Pause-Close
    exit 0
}
catch {
    Write-Host ""
    Write-Host "  Something went wrong:" -ForegroundColor Red
    Write-Host ("  " + $_.Exception.Message) -ForegroundColor Red
    Write-Host ""
    Write-Host "  You can just run the installer again." -ForegroundColor Yellow
    Pause-Close
    exit 1
}
