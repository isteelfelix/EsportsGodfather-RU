#Requires -Version 7.0
param(
    [string]$GameDir = $env:ESPORTS_GODFATHER_DIR
)

$ErrorActionPreference = 'Stop'
if (-not $GameDir) {
    throw 'Pass -GameDir or set ESPORTS_GODFATHER_DIR to the game installation directory.'
}
$GameDir = (Resolve-Path -LiteralPath $GameDir).Path
if (-not (Test-Path -LiteralPath (Join-Path $GameDir 'Esport Godfather_Data\Managed\Assembly-CSharp.dll'))) {
    throw "Game assemblies not found in $GameDir"
}

Push-Location $PSScriptRoot
try {
    python tools/localization.py check
    if ($LASTEXITCODE) { throw 'Translation validation failed' }
    python tools/check_meaning.py
    if ($LASTEXITCODE) { throw 'Review the flagged translations against the current rules' }

    $version = (Get-Content -Raw mod.json | ConvertFrom-Json).version
    if ($version -notmatch '^\d+\.\d+\.\d+$') { throw 'Expected a three-part mod version' }
    dotnet build plugin/RU.csproj -c Release "-p:GameDir=$GameDir" "-p:Version=$version"
    if ($LASTEXITCODE) { throw 'DLL build failed' }

    # Isolate each run so removed tables cannot survive from a previous build.
    $stage = Join-Path $PSScriptRoot 'dist' ([guid]::NewGuid().ToString('N'))
    $target = Join-Path $stage '3544601792'
    $null = New-Item -ItemType Directory -Path "$target\Dll\RU", "$target\Localization\English" -Force
    Copy-Item -LiteralPath mod.json -Destination $target
    Copy-Item -LiteralPath plugin\bin\Release\netstandard2.1\RU.dll -Destination "$target\Dll\RU"
    Copy-Item -Path src\*.json, src\EnglishFGUI.xml -Destination "$target\Localization\English"

    pwsh -NoProfile -File tools/smoke.ps1 -GameDir $GameDir -Pack $target
    if ($LASTEXITCODE) { throw 'Game parser smoke test failed' }

    $zip = Join-Path $stage "EsportsGodfather-RU-$version.zip"
    Compress-Archive -LiteralPath $target -DestinationPath $zip
    Write-Output "Workshop content $target"
    Write-Output "Archive $zip"
} finally {
    Pop-Location
}
