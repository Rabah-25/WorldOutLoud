param([switch]$Json)
# Read-only discovery; virtual adapters are not assumed to be a Quest route.
$ErrorActionPreference='Stop'
$rows=@(Get-NetIPConfiguration -All | ForEach-Object {
 [pscustomobject]@{alias=$_.InterfaceAlias;description=$_.InterfaceDescription;ipv4=@($_.IPv4Address.IPAddress);gateway=@($_.IPv4DefaultGateway.NextHop);profile=[string]$_.NetProfile.NetworkCategory}
})
$listeners=@(Get-NetTCPConnection -State Listen -ErrorAction SilentlyContinue | Where-Object LocalPort -in 8002,8001,5173 | Select-Object LocalAddress,LocalPort)
$firewalls=@(Get-NetFirewallProfile -ErrorAction SilentlyContinue | Select-Object Name,Enabled,DefaultInboundAction)
$inputJson=@{adapters=$rows;listeners=$listeners;firewalls=$firewalls} | ConvertTo-Json -Depth 6 -Compress
$root=Split-Path $PSScriptRoot -Parent
$python=Join-Path $root '.venv/Scripts/python.exe'
$result=$inputJson | & $python -m scripts.network_config
if($LASTEXITCODE -ne 0){throw 'Network discovery failed'}
if($Json){$result}else{
 $r=$result | ConvertFrom-Json
 $r.interfaces | Select-Object alias,kind,@{n='IPv4';e={$_.usable_ipv4 -join ', '}},@{n='Gateway';e={$_.gateway -join ', '}},profile | Format-Table -AutoSize
 Write-Output ('Hotspot: '+$r.hotspot_status)
 $r.listeners | Format-Table
 Get-NetFirewallProfile | Select-Object Name,Enabled,DefaultInboundAction
}
