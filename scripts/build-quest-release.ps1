param([string]$Editor='C:/Program Files/Unity/Hub/Editor/6000.3.0f1/Editor/Unity.exe')
$ErrorActionPreference='Stop'
Set-Location (Split-Path $PSScriptRoot -Parent)
& ./.venv/Scripts/python.exe -m scripts.build_quest_release --editor $Editor
exit $LASTEXITCODE
