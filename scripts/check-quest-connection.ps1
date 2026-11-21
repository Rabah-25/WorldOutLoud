param(
 [string]$Serial='340YC20G7L00MF',
 [string]$Adb='C:\Program Files\Unity\Hub\Editor\6000.3.0f1\Editor\Data\PlaybackEngines\AndroidPlayer\SDK\platform-tools\adb.exe',
 [uri]$Backend
)
$ErrorActionPreference='Stop'
if(!(Test-Path -LiteralPath $Adb)){throw 'ADB unavailable; supply the installed platform-tools path.'}
$devices=& $Adb devices -l
$match=$devices | Where-Object {$_ -match ('^'+[regex]::Escape($Serial)+'\s+')}
if(!$match){Write-Output 'USB: no target in ADB device list'}
elseif($match -match '\sunauthorized\b'){Write-Output 'USB: unauthorized; accept the normal headset USB dialog'}
elseif($match -notmatch '\sdevice\b'){Write-Output 'USB: target offline or unavailable'}
else {
 Write-Output 'USB: authorized'
 $model=& $Adb -s $Serial shell getprop ro.product.model
 if($model.Trim() -ne 'Quest 3S'){throw 'Target is not the expected Quest 3S; no further device commands.'}
 $package=& $Adb -s $Serial shell pm path org.worldoutloud.quest
 Write-Output ('WorldOutLoud installed: '+[bool]($package -match '^package:'))
 $appPid=& $Adb -s $Serial shell pidof org.worldoutloud.quest
 Write-Output ('WorldOutLoud running: '+[bool]$appPid)
 & $Adb -s $Serial shell ip -o -4 addr show wlan0
}
$hotspot=Get-NetIPAddress -AddressFamily IPv4 -ErrorAction SilentlyContinue | Where-Object {$_.InterfaceAlias -like 'Local Area Connection*' -and $_.IPAddress -notlike '169.254.*'}
if($hotspot){$hotspot | Select-Object InterfaceAlias,IPAddress}else{Write-Output 'Hotspot: no usable IPv4 on the discovered hotspot adapters; peer association NOT verified'}
if(!$Backend){Write-Output 'Backend/TLS/signaling/ICE/RTP: NOT-RUN; supply the current trusted HTTPS origin';return}
if($Backend.Scheme -ne 'https' -or $Backend.UserInfo -or $Backend.Query -or $Backend.Fragment -or $Backend.AbsolutePath -ne '/'){throw 'Expected a trusted HTTPS origin without credentials, query or path.'}
try {
 $cfg=Invoke-RestMethod ($Backend.AbsoluteUri.TrimEnd('/')+'/api/config') -TimeoutSec 10
 Write-Output ('HTTPS config: PASS; environment='+$cfg.deployment_environment)
}catch {Write-Output ('HTTPS config failed: '+$_.Exception.GetType().Name);Write-Output 'DNS/TLS/HTTP: inspect the local exception; no security bypass attempted';return}
if(!$env:WOL_DIAGNOSTIC_TOKEN){Write-Output 'Signaling/ICE/RTP: NOT-RUN; no in-memory diagnostic bearer supplied';return}
try {
 $status=Invoke-RestMethod ($Backend.AbsoluteUri.TrimEnd('/')+'/api/status') -Headers @{Authorization=('Bearer '+$env:WOL_DIAGNOSTIC_TOKEN)} -TimeoutSec 10
 Write-Output ('Publisher state: '+$status.publisher_state)
 Write-Output ('Received frames: '+$status.metrics.received)
 if($status.publisher_state -eq 'failed'){Write-Output 'Connection failed: inspect app ICE and signaling logs'}
 elseif(!$status.stream){Write-Output 'No live publisher for this authenticated user'}
 elseif(!$status.metrics.received){Write-Output 'No received video yet; an SDP response alone is insufficient'}
 else {Write-Output 'Frames received this session/process; changing viewer video and freshness require separate verification'}
}catch {Write-Output ('Private status failed: '+$_.Exception.GetType().Name)}
