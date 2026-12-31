# Installs Gush for you alone, from the folder this file is in. No administrator, and nothing starts by itself.
#
#   powershell -ExecutionPolicy Bypass -File install.ps1            install, or put a newer one in place of the old
#   powershell -ExecutionPolicy Bypass -File install.ps1 -Remove    take it away again. Your threads and settings stay
param([switch]$Remove, [string]$To = (Join-Path $env:LOCALAPPDATA "Programs\Gush"), [switch]$NoPath)
$ErrorActionPreference = "Stop"
$menu = if ($NoPath) { "" } else { Join-Path ([Environment]::GetFolderPath("Programs")) "Gush.lnk" }

# As it's written, so an entry like %USERPROFILE%\bin stays one.
function Get-UserPath {
    $key = [Microsoft.Win32.Registry]::CurrentUser.OpenSubKey("Environment")
    $all = if ($key) { $key.GetValue("Path", "", "DoNotExpandEnvironmentNames"); $key.Close() } else { "" }
    @(($all -split ";") | Where-Object { $_ })
}
function Set-UserPath([string[]]$All) {
    $key = [Microsoft.Win32.Registry]::CurrentUser.CreateSubKey("Environment")
    $key.SetValue("Path", ($All -join ";"), "ExpandString"); $key.Close()
    # Tells the programs that are open. Setting any variable this way does.
    [Environment]::SetEnvironmentVariable("GUSH_PATH_CHANGED", "1", "User"); [Environment]::SetEnvironmentVariable("GUSH_PATH_CHANGED", $null, "User")
}

# A program that's open can't be overwritten, but it can be moved aside.
function Move-Aside([string]$Folder) {
    Get-ChildItem $Folder -Filter "*.old-*" -ErrorAction SilentlyContinue | ForEach-Object { try { Remove-Item $_.FullName -Force -ErrorAction Stop } catch {} }
    foreach ($name in "gush.exe", "gush-window.exe") {
        $at = Join-Path $Folder $name
        if (Test-Path $at) { try { Remove-Item $at -Force -ErrorAction Stop } catch { Rename-Item $at ("$name.old-{0}" -f (Get-Date -Format "yyyyMMddHHmmss")) } }
    }
}

if ($Remove) {
    $gush = Join-Path $To "gush.exe"
    if (-not (Test-Path $gush)) { Write-Host "Gush isn't in $To."; exit 0 }
    if (-not $NoPath) { & $gush service off | Out-Null }
    & $gush engine stop | Out-Null
    Move-Aside $To
    foreach ($part in "assets", "SHA256SUMS", "install.ps1") { $at = Join-Path $To $part; if (Test-Path $at) { Remove-Item $at -Recurse -Force } }
    if (-not (Get-ChildItem $To -Force)) { Remove-Item $To }
    if (-not $NoPath) {
        if (Test-Path $menu) { Remove-Item $menu }
        Set-UserPath @(Get-UserPath | Where-Object { $_ -ne $To })
    }
    Write-Host "Gush is gone. Your threads and settings are still there."
    exit 0
}

# The copy inside the installed Gush would put it in its own place, and lose it on the way.
if ([IO.Path]::GetFullPath($PSScriptRoot).TrimEnd("\") -eq [IO.Path]::GetFullPath($To).TrimEnd("\")) { Write-Host "Gush is already installed here. To put a newer one in its place: gush update now"; exit 1 }

# Nothing is touched before every file is known to be whole.
$sums = Join-Path $PSScriptRoot "SHA256SUMS"
if (-not (Test-Path $sums)) { Write-Host "This folder isn't complete: SHA256SUMS is missing."; exit 1 }
foreach ($line in Get-Content $sums -Encoding UTF8) {
    $sum, $name = $line -split "  ", 2
    $file = Join-Path $PSScriptRoot $name
    if (-not (Test-Path -LiteralPath $file) -or (Get-FileHash -LiteralPath $file -Algorithm SHA256).Hash -ne $sum) { Write-Host "$name is damaged or missing. Download Gush again. Nothing was installed."; exit 1 }
}
New-Item -ItemType Directory -Force $To | Out-Null
Move-Aside $To
foreach ($part in "gush.exe", "gush-window.exe", "SHA256SUMS", "install.ps1") { Copy-Item (Join-Path $PSScriptRoot $part) $To -Force }
$old = Join-Path $To "assets"
if (Test-Path $old) { Remove-Item $old -Recurse -Force }
Copy-Item (Join-Path $PSScriptRoot "assets") $To -Recurse
Write-Host "Installed Gush in $To."
if (-not $NoPath) {
    $shell = New-Object -ComObject WScript.Shell
    $link = $shell.CreateShortcut($menu); $link.TargetPath = Join-Path $To "gush-window.exe"; $link.WorkingDirectory = $env:USERPROFILE; $link.Description = "One window for every coding agent"; $link.Save()
    if ((Get-UserPath) -notcontains $To) { Set-UserPath (@(Get-UserPath) + $To); Write-Host "Open a new terminal, so it finds gush." }
}
if ((& (Join-Path $To "gush.exe") engine status | Select-Object -First 1) -like "running*") { Write-Host "An older Gush is still running. When its agents are done: gush engine restart" }
Write-Host "Start with: gush --help"
