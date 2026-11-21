# Read-only: these commands never change adapters, forwarding or firewall rules.
Get-NetIPConfiguration -All | ForEach-Object {
    [pscustomobject]@{Adapter=$_.InterfaceAlias; Description=$_.InterfaceDescription; IPv4=($_.IPv4Address.IPAddress -join ','); Gateway=($_.IPv4DefaultGateway.NextHop -join ','); Profile=$_.NetProfile.NetworkCategory}
} | Format-Table -AutoSize
Get-NetTCPConnection -State Listen -ErrorAction SilentlyContinue | Where-Object LocalPort -in 8002,5173 | Select-Object LocalAddress,LocalPort,OwningProcess
Get-NetFirewallProfile | Select-Object Name,Enabled,DefaultInboundAction
