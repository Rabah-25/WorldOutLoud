param([ValidateSet('A','B')][string]$Account='B',[switch]$Check)
$ErrorActionPreference='Stop'
Write-Host 'DISPOSABLE TEST WORKFLOW. For your real account use scripts/start-worldoutloud-live.ps1.'
Set-Location (Split-Path $PSScriptRoot -Parent)
$python=Join-Path $PWD '.venv/Scripts/python.exe'
if(!(Test-Path -LiteralPath $python)){throw 'BLOCKED: project Python environment missing'}
& $python -m scripts.preflight --static --account $Account
if($LASTEXITCODE -ne 0){exit $LASTEXITCODE}
& "$PSScriptRoot/start-worldoutloud-demo.ps1" -Account $Account -SkipDeviceDiscovery -TemporaryTunnel -Check:$Check
exit $LASTEXITCODE
