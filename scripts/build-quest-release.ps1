param([string]$Editor='C:/Program Files/Unity/Hub/Editor/6000.3.0f1/Editor/Unity.exe',[switch]$Integrated,[switch]$GeminiOnly)
$ErrorActionPreference='Stop'
Set-Location (Split-Path $PSScriptRoot -Parent)
$extra=@();if($Integrated){$extra+= '--integrated'};if($GeminiOnly){$extra+='--gemini-only'}
& ./.venv/Scripts/python.exe -m scripts.build_quest_release --editor $Editor @extra
exit $LASTEXITCODE
