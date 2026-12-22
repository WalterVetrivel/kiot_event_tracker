# Starts the KIOT Event Tracker and opens it in the browser.
# The first run installs what the app needs. Later runs install and build only what changed.
param([switch]$NoBrowser)

$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot

function Stop-WithMessage([string]$Message) {
    Write-Host ''
    Write-Host $Message -ForegroundColor Red
    exit 1
}

function Find-Python {
    foreach ($candidate in @(@('py', '-3'), @('python'), @('python3'))) {
        $command = $candidate[0]
        $extra = @($candidate | Select-Object -Skip 1)
        if (-not (Get-Command $command -ErrorAction SilentlyContinue)) { continue }
        try {
            & $command @extra -c 'import sys; sys.exit(sys.version_info < (3, 11))' 2>$null
            if ($LASTEXITCODE -eq 0) { return $candidate }
        } catch { }
    }
    Stop-WithMessage 'Python 3.11 or later is needed. Install it from https://www.python.org/downloads/ and run this again.'
}

function Test-Node {
    if (-not (Get-Command node -ErrorAction SilentlyContinue)) { return $false }
    return ([version](& node -p 'process.versions.node')) -ge [version]'22.17.0'
}

# True when the file differs from the copy noted at the end of the last successful install.
function Test-Changed([string]$File, [string]$Stamp) {
    if (-not (Test-Path $Stamp)) { return $true }
    return (Get-FileHash $File).Hash -ne (Get-Content $Stamp -Raw).Trim()
}

function Test-BuildNeeded {
    $built = 'frontend\build\200.html'
    if (-not (Test-Path $built)) { return $true }
    $sources = Get-ChildItem 'frontend\src', 'frontend\static', 'frontend\package-lock.json', 'frontend\vite.config.ts' -Recurse -File
    $newest = ($sources | Sort-Object LastWriteTimeUtc -Descending | Select-Object -First 1).LastWriteTimeUtc
    return $newest -gt (Get-Item $built).LastWriteTimeUtc
}

# Asks 127.0.0.1, because Windows tries "localhost" over IPv6 first and waits two seconds for it.
function Test-AppReady([int]$Port) {
    try {
        return (Invoke-RestMethod "http://127.0.0.1:$Port/api/health" -TimeoutSec 5).app -eq 'kiot-event-tracker'
    } catch { return $false }
}

# Settings
if (-not (Test-Path '.env')) {
    Copy-Item '.env.example' '.env'
    Write-Host 'Created .env. Add your Groq key there when you want to use the assistant.'
}
$port = 8000
$portLine = Get-Content '.env' | Where-Object { $_ -match '^\s*PORT\s*=\s*(\d+)\s*$' } | Select-Object -Last 1
if ($portLine) { $port = [int]($portLine -replace '\D', '') }
$url = "http://localhost:$port"

if (Test-AppReady $port) {
    Write-Host "The app is already running at $url"
    if (-not $NoBrowser) { Start-Process $url }
    exit 0
}

# Back end
$venvPython = '.venv\Scripts\python.exe'
if (-not (Test-Path $venvPython)) {
    Write-Host 'Setting up Python...'
    $python = @(Find-Python)
    $extra = @($python | Select-Object -Skip 1)
    & $python[0] @extra -m venv .venv
    if ($LASTEXITCODE -ne 0) { Stop-WithMessage 'Python could not be set up.' }
}
$stamp = '.venv\installed.txt'
if (Test-Changed 'backend\requirements.txt' $stamp) {
    Write-Host 'Installing Python packages...'
    & $venvPython -m pip install --quiet --disable-pip-version-check -r backend\requirements.txt
    if ($LASTEXITCODE -ne 0) { Stop-WithMessage 'The Python packages could not be installed. Check the internet connection and run this again.' }
    (Get-FileHash 'backend\requirements.txt').Hash | Set-Content $stamp
}

# Front end
if (Test-BuildNeeded) {
    if (-not (Test-Node)) {
        Stop-WithMessage 'Node.js 22.17 or later is needed. Install it from https://nodejs.org/ and run this again.'
    }
    Push-Location frontend
    $stamp = 'node_modules\installed.txt'
    if (Test-Changed 'package-lock.json' $stamp) {
        Write-Host 'Installing web packages...'
        & npm.cmd ci --no-audit --no-fund --loglevel=error
        if ($LASTEXITCODE -ne 0) { Stop-WithMessage 'The web packages could not be installed. Check the internet connection and run this again.' }
        (Get-FileHash 'package-lock.json').Hash | Set-Content $stamp
    }
    Write-Host 'Building the web app...'
    & npm.cmd run build --silent
    if ($LASTEXITCODE -ne 0) { Stop-WithMessage 'The web app could not be built.' }
    Pop-Location
}

# Run
Write-Host "Starting at $url. Press Ctrl+C to stop."
$server = Start-Process (Resolve-Path $venvPython) -ArgumentList '-m', 'app' -WorkingDirectory 'backend' -NoNewWindow -PassThru
$null = $server.Handle  # Keeps the exit code readable after the app stops.
try {
    $deadline = (Get-Date).AddSeconds(60)
    while (-not (Test-AppReady $port)) {
        if ($server.HasExited) { Stop-WithMessage "The app could not start. If another program uses port $port, change PORT in .env." }
        if ((Get-Date) -gt $deadline) { Stop-WithMessage 'The app did not answer within a minute.' }
        Start-Sleep -Milliseconds 300
    }
    if (-not $NoBrowser) { Start-Process $url }
    $server.WaitForExit()
} finally {
    if (-not $server.HasExited) {
        # Stops the app and the Python process it runs in.
        & taskkill.exe /PID $server.Id /T /F | Out-Null
    }
}
