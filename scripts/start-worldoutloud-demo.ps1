param([string]$AssetsRoot=(Split-Path $PSScriptRoot -Parent), [uri]$HttpsEndpoint, [switch]$Check, [switch]$TemporaryTunnel, [switch]$SkipDeviceDiscovery,[ValidateSet('A','B')][string]$Account='A')
$ErrorActionPreference='Stop'
Set-Location (Split-Path $PSScriptRoot -Parent)
& "$PSScriptRoot/check-demo-network.ps1"
if(!$SkipDeviceDiscovery){& "$PSScriptRoot/check-quest-connection.ps1"}
$asset=(Resolve-Path -LiteralPath $AssetsRoot).Path
$py=Join-Path $asset '.venv/Scripts/python.exe'
if (!(Test-Path $py) -or !(Test-Path dist/index.html)) {throw 'Install the documented Python dependencies and run npm ci and npm run build first.'}
$extra=@(); if($HttpsEndpoint){$extra=@($HttpsEndpoint.AbsoluteUri)}
if($TemporaryTunnel){$extra+='--tunnel'}
if($Check){$extra+='--check'}
$extra+=@('--account',$Account)
& $py -m scripts.start_demo $asset @extra
exit $LASTEXITCODE
