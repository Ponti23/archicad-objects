#Requires -Version 5.1
<#
.SYNOPSIS
    Build the AC20 Bridge add-on for Archicad 20 and optionally install it.

.DESCRIPTION
    Needs two things that are not in this repository:
      1. The ARCHICAD 20 API Development Kit (Support\Inc\ACAPinc.h and
         Support\Lib\Win\ACAP_STAT.lib). It is downloaded from Graphisoft with
         a Graphisoft ID login.
      2. Visual Studio Build Tools with the v140 (VS2015) C++ toolset, or a
         newer MSVC if you accept the risk of a newer compiler for an AC20
         add-on.

.PARAMETER DevKit
    Root folder of the extracted AC20 API DevKit (the folder that contains
    Support\Inc\ACAPinc.h). Defaults to $env:AC20_DEVKIT, then a few common
    locations.

.PARAMETER Install
    Copy the built .apx into the Archicad 20 Add-Ons folder. Archicad must be
    restarted before it loads a new add-on; this script never restarts it.

.EXAMPLE
    powershell -ExecutionPolicy Bypass -File addon\build.ps1 -DevKit C:\AC20DevKit -Install
#>
[CmdletBinding()]
param(
    [string]$DevKit = $env:AC20_DEVKIT,
    [string]$Configuration = 'Release',
    [string]$Platform = 'x64',
    [string]$Toolset = '',
    [string]$ArchicadRoot = 'E:\Archicad\ArchiCAD 20 PORTABLE\ARCHICAD 20',
    [switch]$Install
)

$ErrorActionPreference = 'Stop'
$Project = Join-Path $PSScriptRoot 'AC20Bridge.vcxproj'

function Find-DevKit([string]$start) {
    if ([string]::IsNullOrWhiteSpace($start)) { return $null }
    $hit = Get-ChildItem -LiteralPath $start -Filter 'ACAPinc.h' -Recurse -ErrorAction SilentlyContinue |
        Where-Object { $_.FullName -match '\\Support\\Inc\\ACAPinc\.h$' } |
        Select-Object -First 1
    if ($null -eq $hit) { return $null }
    # ...\Support\Inc\ACAPinc.h -> ...\
    return (Split-Path -Parent (Split-Path -Parent (Split-Path -Parent $hit.FullName)))
}

if ([string]::IsNullOrWhiteSpace($DevKit)) {
    $candidates = @(
        (Join-Path $PSScriptRoot 'devkit'),
        (Join-Path $PSScriptRoot '..\DevKit'),
        'C:\AC20DevKit',
        (Join-Path $env:USERPROFILE 'Downloads'),
        'F:\Projects\_tools',
        'E:\Projects\_tools',
        'C:\Tools',
        'D:\Tools'
    )
    foreach ($candidate in $candidates) {
        if (Test-Path -LiteralPath $candidate) {
            $found = Find-DevKit $candidate
            if ($found) {
                $DevKit = $found
                break
            }
        }
    }
} else {
    $normalized = Find-DevKit $DevKit
    if ($normalized) { $DevKit = $normalized }
}

$acapinc = if ($DevKit) { Join-Path $DevKit 'Support\Inc\ACAPinc.h' } else { $null }
$acapstat = if ($DevKit) { Join-Path $DevKit 'Support\Lib\Win\ACAP_STAT.lib' } else { $null }

if (-not $DevKit -or -not (Test-Path -LiteralPath $acapinc) -or -not (Test-Path -LiteralPath $acapstat)) {
    Write-Host ''
    Write-Host 'AC20 DevKit not found.' -ForegroundColor Yellow
    Write-Host ''
    Write-Host '  1. Sign in at https://archicadapi.graphisoft.com/downloads/ (Graphisoft ID login is required)'
    Write-Host '     and download the ARCHICAD 20 API Development Kit.'
    Write-Host '  2. Extract it to a folder, for example C:\AC20DevKit.'
    Write-Host '  3. Re-run:'
    Write-Host '       powershell -ExecutionPolicy Bypass -File addon\build.ps1 -DevKit C:\AC20DevKit -Install'
    Write-Host ''
    Write-Host 'The DevKit is deliberately not committed to this repository.'
    exit 1
}

$vswhere = Join-Path ${env:ProgramFiles(x86)} 'Microsoft Visual Studio\Installer\vswhere.exe'
$msbuild = $null
if (Test-Path -LiteralPath $vswhere) {
    $msbuild = & $vswhere -latest -products * -requires Microsoft.Component.MSBuild -find 'MSBuild\**\Bin\MSBuild.exe' |
        Select-Object -First 1
}

if (-not $msbuild -or -not (Test-Path -LiteralPath $msbuild)) {
    Write-Host ''
    Write-Host 'MSBuild / Visual Studio C++ build tools not found.' -ForegroundColor Yellow
    Write-Host ''
    Write-Host 'Install Visual Studio 2022 Build Tools with the v140 toolset and a Windows 10 SDK.'
    Write-Host 'This needs an administrator/UAC prompt (roughly 4-6 GB on disk):'
    Write-Host ''
    Write-Host '  winget install --id Microsoft.VisualStudio.2022.BuildTools --exact --accept-package-agreements --accept-source-agreements --override "--quiet --wait --add Microsoft.VisualStudio.Workload.VCTools --add Microsoft.VisualStudio.Component.VC.140 --add Microsoft.VisualStudio.Component.VC.Tools.x86.x64 --add Microsoft.VisualStudio.Component.Windows10SDK.19041 --includeRecommended"'
    Write-Host ''
    Write-Host 'Or use the Visual Studio Installer GUI: Desktop development with C++ ->'
    Write-Host 'Individual components -> "MSVC v140 - VS 2015 C++ build tools (v14.00)".'
    exit 1
}

$msbuildArgs = @(
    $Project,
    "/p:Configuration=$Configuration",
    "/p:Platform=$Platform",
    "/p:AC20_DEVKIT=$DevKit",
    '/m',
    '/v:m'
)
if (-not [string]::IsNullOrWhiteSpace($Toolset)) {
    $msbuildArgs += "/p:PlatformToolset=$Toolset"
}

Write-Host "DevKit  : $DevKit"
Write-Host "MSBuild : $msbuild"
Write-Host "Project : $Project"
Write-Host ''

& $msbuild @msbuildArgs
if ($LASTEXITCODE -ne 0) {
    Write-Host ''
    Write-Host 'Build failed.' -ForegroundColor Red
    exit $LASTEXITCODE
}

$apx = Join-Path $PSScriptRoot "build\$Platform\$Configuration\AC20Bridge.apx"
if (-not (Test-Path -LiteralPath $apx)) {
    Write-Host "Build finished but $apx was not produced." -ForegroundColor Red
    exit 1
}

Write-Host ''
Write-Host "Built: $apx" -ForegroundColor Green

$addOns = Join-Path $ArchicadRoot 'Add-Ons'
if ($Install) {
    if (-not (Test-Path -LiteralPath $addOns)) {
        Write-Host "Add-Ons folder not found: $addOns" -ForegroundColor Yellow
        Write-Host "Copy $apx there manually."
        exit 1
    }
    $target = Join-Path $addOns 'AC20Bridge.apx'
    Copy-Item -LiteralPath $apx -Destination $target -Force
    Write-Host "Installed: $target" -ForegroundColor Green
    Write-Host ''
    Write-Host 'Restart Archicad 20 yourself when it is safe to do so; the add-on only loads at startup.'
} else {
    Write-Host ''
    Write-Host 'To install, copy the .apx to:'
    Write-Host "  $addOns\AC20Bridge.apx"
    Write-Host 'or re-run this script with -Install.'
    Write-Host ''
    Write-Host 'Restart Archicad 20 yourself when it is safe to do so; the add-on only loads at startup.'
}

Write-Host ''
Write-Host 'The bridge binds to 127.0.0.1:19720 only.'
