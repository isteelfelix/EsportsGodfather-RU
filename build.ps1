param([string]$GameDir = 'D:\Steam\steamapps\common\Esports Godfather')
$ErrorActionPreference = 'Stop'
Push-Location $PSScriptRoot
try {
    python tools/localization.py check
    if ($LASTEXITCODE) { throw 'Translation validation failed' }
    python tools/check_meaning.py
    if ($LASTEXITCODE) { throw 'Review the flagged translations against the current rules' }
    dotnet build plugin/RU.csproj -c Release "-p:GameDir=$GameDir" -p:NuGetAudit=false
    if ($LASTEXITCODE) { throw 'DLL build failed' }
    $base = Join-Path $PSScriptRoot 'dist'
    $stage = Join-Path $base ([guid]::NewGuid().ToString('N'))
    $target = Join-Path $stage '3544601792'
    $null = New-Item -ItemType Directory -Path "$target\Dll\RU","$target\Localization\English" -Force
    Copy-Item -LiteralPath mod.json -Destination $target
    Copy-Item -LiteralPath plugin\bin\Release\netstandard2.1\RU.dll -Destination "$target\Dll\RU"
    Copy-Item -Path src\*.json,src\EnglishFGUI.xml -Destination "$target\Localization\English"
    pwsh -NoProfile -File tools/smoke.ps1 -GameDir $GameDir -Pack $target
    if ($LASTEXITCODE) { throw 'Game parser smoke test failed' }
    $version = (Get-Content -Raw mod.json | ConvertFrom-Json).version
    $zip = Join-Path $base "EsportsGodfather-RU-$version.zip"
    Compress-Archive -LiteralPath $target -DestinationPath $zip -Force
    Write-Output "Workshop content $target"
    Write-Output "Archive $zip"
} finally {
    Pop-Location
}
