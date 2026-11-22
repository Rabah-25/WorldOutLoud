param([ValidateSet('A','B')][string]$Account='B',[switch]$Static)
$ErrorActionPreference='Stop'
Set-Location (Split-Path $PSScriptRoot -Parent)
$python=Join-Path $PWD '.venv/Scripts/python.exe'
if(!(Test-Path -LiteralPath $python)){throw 'BLOCKED: project Python environment missing'}
$extra=@('--account',$Account);if($Static){$extra+='--static'}
& $python -m scripts.preflight @extra
exit $LASTEXITCODE
