param([string]$Serial='340YC20G7L00MF',[ValidateRange(10,300)][int]$Seconds=60,[switch]$Update,[switch]$NoBackend,[switch]$Automated,[switch]$RestorePresentation)
$ErrorActionPreference='Stop'
Set-Location (Split-Path $PSScriptRoot -Parent)
if($RestorePresentation){& .venv/Scripts/python.exe -m scripts.hil_restore_presentation;exit $LASTEXITCODE}
if($Automated){
 if($Serial -ne '340YC20G7L00MF' -or $NoBackend){throw 'Automated mode requires the authorized Quest and an already-running verified backend.'}
 & .venv/Scripts/python.exe -m scripts.hil_live_acceptance
 exit $LASTEXITCODE
}
$argsList=@('-m','scripts.quest_hil','--serial',$Serial,'--seconds',[string]$Seconds)
if($Update){$argsList+='--update'}
if($NoBackend){$argsList+='--no-backend'}
& .venv/Scripts/python.exe @argsList
exit $LASTEXITCODE
