param([int]$Port=8003,[string]$HttpsEndpoint,[switch]$Check)
$ErrorActionPreference='Stop'
Set-Location (Split-Path $PSScriptRoot -Parent)
$python=Join-Path $PWD '.venv/Scripts/python.exe'
if(!(Test-Path -LiteralPath $python)){throw 'Project Python environment missing'}
$arguments=@('-m','scripts.start_live','--port',[string]$Port)
if($HttpsEndpoint){$arguments+=@('--https-endpoint',$HttpsEndpoint)}
if($Check){$arguments+='--check'}
& $python @arguments
exit $LASTEXITCODE
