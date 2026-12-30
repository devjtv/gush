<#
Finds Blood, Clang and the Windows SDK, and sets the variables a build needs. Dot-source it:
    . .\toolchain.ps1
Outside a Visual Studio prompt nothing sets LIB or INCLUDE, and Blood 0.0.26 doesn't find them by
itself (upstream issue #8610). INCLUDE matters as soon as a package has C files, and Blood's window
library does; without it the build fails with "clang failed without a verifiable depfile".
#>
function Use-Toolchain {
    $blood = Join-Path $env:LOCALAPPDATA "Programs\Blood\bin"
    if (-not (Test-Path "$blood\blood.exe")) { throw "Blood isn't installed at $blood" }
    $llvm = Join-Path $env:LOCALAPPDATA "Programs\rush-llvm-23.1.7\bin"
    if (-not (Test-Path "$llvm\clang.exe")) { $llvm = Join-Path $env:ProgramFiles "LLVM\bin" }
    if (-not (Test-Path "$llvm\clang.exe")) { throw "clang.exe not found. Install LLVM 18 or newer." }

    $vswhere = Join-Path ${env:ProgramFiles(x86)} "Microsoft Visual Studio\Installer\vswhere.exe"
    if (-not (Test-Path $vswhere)) { throw "Visual Studio Build Tools aren't installed." }
    $vs = & $vswhere -latest -products * -requires Microsoft.VisualStudio.Component.VC.Tools.x86.x64 -property installationPath
    if (-not $vs) { throw "The Visual C++ tools aren't installed." }
    $vcVersion = (Get-Content (Join-Path $vs "VC\Auxiliary\Build\Microsoft.VCToolsVersion.default.txt")).Trim()
    $vc = Join-Path $vs "VC\Tools\MSVC\$vcVersion"
    $kits = Join-Path ${env:ProgramFiles(x86)} "Windows Kits\10"
    $sdk = Get-ChildItem "$kits\Lib" -Directory | Where-Object { Test-Path "$($_.FullName)\ucrt\x64" } |
        Sort-Object { [version]$_.Name } | Select-Object -Last 1
    if (-not $sdk) { throw "The Windows SDK isn't installed." }

    $env:LIB = "$vc\lib\x64;$($sdk.FullName)\ucrt\x64;$($sdk.FullName)\um\x64"
    $inc = "$kits\Include\$($sdk.Name)"
    $env:INCLUDE = "$vc\include;$inc\ucrt;$inc\um;$inc\shared;$inc\winrt"
    $env:BLOOD_CC = "$llvm\clang.exe"
    $env:PATH = "$blood;$llvm;$env:PATH"
}
Use-Toolchain
