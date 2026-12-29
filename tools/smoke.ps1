#Requires -Version 7.0
param(
    [Parameter(Mandatory)][string]$GameDir,
    [Parameter(Mandatory)][string]$Pack
)
$ErrorActionPreference = 'Stop'
$managed = Join-Path $GameDir 'Esport Godfather_Data\Managed'
foreach ($lib in 'UnityEngine.CoreModule','UnityEngine','Newtonsoft.Json','Utility','Utility.GameSystem','FairyGUI','Assembly-CSharp') {
    [void][Reflection.Assembly]::LoadFrom((Join-Path $managed "$lib.dll"))
}
$manifest = Get-Content -LiteralPath "$Pack\mod.json" -Raw -Encoding UTF8 | ConvertFrom-Json
$dll = [Reflection.Assembly]::LoadFrom((Resolve-Path -LiteralPath (Join-Path "$Pack\Dll" $manifest.dllPaths[0])).Path)
if ($dll.GetName().Version.ToString(3) -ne $manifest.version) { throw 'DLL and mod versions differ' }
$scriptInstance = $dll.CreateInstance('RUmod.MyModScript')
if ($scriptInstance -isnot [Mod.ModScrptBase]) { throw 'Invalid mod entry point' }
$lang = Join-Path $Pack 'Localization\English'
$files = Get-ChildItem -LiteralPath $lang -Filter '*.json'
$count = 0
foreach ($file in $files) {
    $block = [Utility.GameSystem.LocalizationSystem.TextBlockSettingObject]::new()
    $block.Key = $file.BaseName
    $block.ReadJson([IO.File]::ReadAllText($file.FullName))
    $count += $block.itemTextDict.Count
}
$gui = [FairyGUI.Utils.XML]::new([IO.File]::ReadAllText((Resolve-Path -LiteralPath "$lang\EnglishFGUI.xml").Path))
$expected = [xml][IO.File]::ReadAllText((Resolve-Path -LiteralPath "$PSScriptRoot\..\en\EnglishFGUI.xml").Path)
if ($gui.elements.Count -ne $expected.resources.string.Count) { throw 'Incomplete FairyGUI dictionary' }
if ($files.Count -ne (Get-ChildItem "$PSScriptRoot\..\en" -Filter '*.json').Count) { throw 'Incomplete pack' }
"RUmod instance OK. Game loaders read $($files.Count) tables, $count records and $($gui.elements.Count) GUI strings."
