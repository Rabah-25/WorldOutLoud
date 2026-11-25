param([string]$Serial='340YC20G7L00MF',[ValidateRange(10,300)][int]$Seconds=60,[switch]$Update,[switch]$NoBackend)
$ErrorActionPreference='Stop'
Set-Location (Split-Path $PSScriptRoot -Parent)
$argsList=@('-m','scripts.quest_hil','--serial',$Serial,'--seconds',[string]$Seconds)
if($Update){$argsList+='--update'}
if($NoBackend){$argsList+='--no-backend'}
& .venv/Scripts/python.exe @argsList
exit $LASTEXITCODE
