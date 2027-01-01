<#
Checks, tests and builds Gush from any terminal.

  .\build.ps1            check, lint, test and build
  .\build.ps1 check      type-check only
  .\build.ps1 test       run the tests, then the checks
  .\build.ps1 checks     run the real engine with a pretend agent
  .\build.ps1 build      build out\gush.exe, the engine and the commands, and out\gush-window.exe
  .\build.ps1 pack       a folder that can be installed anywhere, in out\pack, from what was built last
  .\build.ps1 release "What's new"   test, build for every system and put it on the releases page; see tools\release.py
  .\build.ps1 lock       fetch packages and update the lock file
  .\build.ps1 shots      draw every screen off-screen into out\shots
#>
param(
    [ValidateSet("all", "check", "lint", "test", "checks", "build", "lock", "shots", "pack", "release")]
    [string]$Task = "all",
    [Parameter(ValueFromRemainingArguments = $true)]
    [string[]]$Rest
)
$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot
. .\toolchain.ps1

function Invoke-Step([string]$Name, [scriptblock]$Body) {
    Write-Host "== $Name"
    & $Body
    if ($LASTEXITCODE -ne 0) { Write-Host "$Name failed ($LASTEXITCODE)"; exit $LASTEXITCODE }
}

New-Item -ItemType Directory -Force out | Out-Null

# Windows won't overwrite a program that's open, but it can be renamed. So a new build never needs yours closed.
function Move-RunningExe([string]$Path) {
    $name = [IO.Path]::GetFileNameWithoutExtension($Path)
    Get-ChildItem out -Filter "$name.old-*.exe" | ForEach-Object { try { Remove-Item $_.FullName -ErrorAction Stop } catch {} }
    if (-not (Test-Path $Path)) { return }
    try { $f = [IO.File]::Open((Resolve-Path $Path), "Open", "ReadWrite", "None"); $f.Close() }
    catch { Rename-Item $Path ("$name.old-{0}.exe" -f (Get-Date -Format "HHmmss")) }
}

if ($Task -eq "release") { python tools\release.py @Rest; exit $LASTEXITCODE }
if ($Task -eq "lock") { Invoke-Step "lock" { blood pkg lock @Rest } }
if ($Task -in "all", "check") { Invoke-Step "check" { blood check @Rest } }
if ($Task -in "all", "lint") { Invoke-Step "lint" { blood lint @Rest } }
if ($Task -in "all", "test") {
    Invoke-Step "test" { blood test @Rest }
    # A Mac asks for a password again when this file isn't exactly the same.
    if ((Get-FileHash mackeys\gush-keys -Algorithm SHA256).Hash -ne (Get-Content mackeys\gush-keys.sha256).Split(" ")[0]) { Write-Host "mackeys\gush-keys has changed. See docs\WORKING.md"; exit 1 }
}
if ($Task -eq "checks" -or ($Task -in "all", "test" -and -not $Rest)) {
    Invoke-Step "build the pretend agent" { blood build gush.standin.main -o out/gush-standin.exe }
    $folder = Join-Path ([IO.Path]::GetTempPath()) "gush-checks-$PID"
    New-Item -ItemType Directory $folder | Out-Null
    try {
        if ($Rest) { Invoke-Step "checks" { & .\out\gush-standin.exe check $folder @Rest } }
        else {
            # Three parts side by side, each with its own engines. What measures speed runs by itself afterwards.
            Write-Host "== checks"
            $parts = foreach ($n in 0..2) {
                New-Item -ItemType Directory "$folder\$n" | Out-Null
                $p = Start-Process out\gush-standin.exe -ArgumentList "check", "`"$folder\$n`"", "--part$n" -PassThru -NoNewWindow -RedirectStandardOutput "$folder\$n.txt"
                $null = $p.Handle
                $p
            }
            $bad = 0
            foreach ($n in 0..2) { $parts[$n].WaitForExit(); Get-Content "$folder\$n.txt" -Encoding UTF8; if ($parts[$n].ExitCode -ne 0) { $bad++ } }
            & .\out\gush-standin.exe check $folder --alone
            if ($LASTEXITCODE -ne 0) { $bad++ }
            if ($bad) { Write-Host "checks failed"; exit 1 }
        }
    }
    finally { Remove-Item -Recurse -Force $folder -ErrorAction SilentlyContinue }
}
if ($Task -in "all", "build") { Move-RunningExe out\gush-window.exe; Invoke-Step "build the window" { blood build gush.main -o out/gush-window.exe @Rest }; Invoke-Step "mark it as a window" { python tools\window_program.py out\gush-window.exe }; Move-RunningExe out\gush.exe; Invoke-Step "build gush" { blood build gush.cli.main -o out/gush.exe @Rest } }
if ($Task -eq "pack") {
    Invoke-Step "see that it opens no terminal" { python tools\window_program.py out\gush-window.exe --check }
    $to = "out\pack\gush-windows-x64"
    if (Test-Path $to) { Remove-Item $to -Recurse -Force }
    New-Item -ItemType Directory -Force "$to\assets" | Out-Null
    Copy-Item out\gush.exe, out\gush-window.exe, tools\install.ps1 $to
    foreach ($d in "fonts", "icons", "scenes", "app") { Copy-Item "assets\$d" "$to\assets" -Recurse }
    $root = (Resolve-Path $to).Path
    $lines = Get-ChildItem $root -Recurse -File | ForEach-Object { "{0}  {1}" -f (Get-FileHash -LiteralPath $_.FullName -Algorithm SHA256).Hash, $_.FullName.Substring($root.Length + 1) }
    [IO.File]::WriteAllLines("$root\SHA256SUMS", $lines)
    Compress-Archive -Path $to -DestinationPath "$to.zip" -Force
    # What Gush downloads when it updates itself.
    & "$env:SystemRoot\System32\tar.exe" -C out\pack -czf "$to.tar.gz" gush-windows-x64
    if ($LASTEXITCODE -ne 0) { Write-Host "tar failed"; exit 1 }
    Write-Host ("packed {0} ({1:N1} MB)" -f "$to.zip", ((Get-Item "$to.zip").Length / 1MB))
}
if ($Task -eq "shots") {
    New-Item -ItemType Directory -Force out\shots | Out-Null
    # Four at a time: quick, and light enough to run while a game is open.
    $all = foreach ($look in "dark", "light") {
        foreach ($screen in "thread", "asks", "changes", "committed", "shell", "agent-screen", "leaving", "files", "reading", "no-site", "split", "three", "finished", "failed", "hover", "hover-empty", "point", "press", "folded", "small-rows", "project-rows", "new", "model", "model-many", "model-find", "model-thread", "project", "stars", "waiting", "long", "free", "past", "past-find", "past-all", "effort", "may", "runs-on", "update-asks", "update-later", "update-works", "update-failed", "found", "placing", "placing-failed", "usage-fold", "usage-far", "toasts", "list-menu", "list-filtered", "list-filter-line", "list-drag", "usage-hot", "usage-old", "accounts", "accounts-point", "accounts-out", "accounts-name", "accounts-sign-in", "accounts-failed", "accounts-page", "limit", "limit-done", "limit-week", "limit-wait", "signed-out", "signed-out-page", "signed-out-menu", "no-plan", "search", "find", "computers", "computers-join", "computers-end", "computers-add", "site", "deploy", "deploying", "stopped", "settings", "steps", "add", "add-search", "projects", "projects-open", "asleep", "peek", "many", "many-find", "general", "agents", "subagents", "code", "alerts", "shortcuts", "keys") { "$screen-$look" }
        foreach ($screen in "thread", "folded", "changes", "shell", "agent-screen", "files", "split", "new", "model-many", "computers", "computers-join", "computers-end", "computers-add", "site", "settings", "add", "projects", "peek", "many", "general", "agents", "subagents") { "$screen-$look-small" }
        foreach ($theme in "Contrast", "Navy", "Moss", "Coffee", "Plum", "Mountains", "Sea", "Forest", "Northern lights", "Dunes", "Sky", "Black hole") { "thread-$look-full-$theme"; "thread-$look-small-$theme" }
        "welcome-$look"; "welcome-agent-$look"; "welcome-$look-small-Sea"; "welcome-agent-$look-small"
    }
    $bad = 0
    for ($i = 0; $i -lt $all.Count; $i += 4) {
        $running = foreach ($name in $all[$i..([Math]::Min($i + 3, $all.Count - 1))]) {
            $null = $name -match '^(.+)-(dark|light)(?:-(small|full))?(?:-(.+))?$'
            $screen, $look, $small, $theme = $Matches[1], $Matches[2], $Matches[3], $Matches[4]
            $size = if ($small -eq "small") { "--small" } else { "" }
            $wear = if ($theme) { "--theme `"$theme`"" } else { "" }
            $name = $name -replace " ", "_"
            $p = Start-Process out\gush-window.exe -ArgumentList (@("--shot", $screen, "--$look", $size, $wear, "--to", "out/shots/$name.png") | Where-Object { $_ }) -PassThru -NoNewWindow
            $null = $p.Handle   # Without this, ExitCode stays empty.
            [pscustomobject]@{ Name = $name; Process = $p }
        }
        foreach ($r in $running) {
            $r.Process.WaitForExit()
            if ($r.Process.ExitCode -ne 0) { Write-Host "$($r.Name) failed ($($r.Process.ExitCode))"; $bad++ }
        }
    }
    Write-Host "$($all.Count - $bad) of $($all.Count) drawn"
    if ($bad) { exit 1 }
}
