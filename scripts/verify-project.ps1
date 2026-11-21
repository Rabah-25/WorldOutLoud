param([switch]$NativeAndroid,[switch]$Unity,[switch]$Demo)
$ErrorActionPreference='Stop'
Set-Location (Split-Path $PSScriptRoot -Parent)
$root=$PWD.Path
$out=Join-Path $root ('tmp/verify-'+(Get-Date -Format yyyyMMdd-HHmmss))
New-Item -ItemType Directory -Force $out | Out-Null
$results=New-Object System.Collections.Generic.List[object]
function Check([string]$Name,[string]$Exe,[string[]]$Arguments){
 $log=Join-Path $out ($Name+'.log')
 & $Exe @Arguments *> $log
 $code=$LASTEXITCODE
 $results.Add([pscustomobject]@{name=$Name;status=$(if($code -eq 0){'PASS'}else{'FAIL'});exit_code=$code;log=$log})
 $results | ConvertTo-Json -Depth 4 | Set-Content (Join-Path $out 'results.json')
 Write-Output ($Name+': exit '+$code)
 Get-Content $log -Tail 5
 if($code -ne 0){throw ($Name+' failed; inspect '+$log)}
}
$python=Join-Path $root '.venv/Scripts/python.exe'
Check 'python-contracts' $python @('-m','pytest','tests','-q','-p','no:cacheprovider','--basetemp',($out+'/pytest'))
Check 'javascript' 'node.exe' @('--test','tests/*.test.js')
Check 'dashboard-build' 'npm.cmd' @('run','build')
Check 'quest-core' 'dotnet.exe' @('run','--project','quest/CoreChecks')
Check 'quest-syntax' 'dotnet.exe' @('run','--project','quest/SourceChecks')
Check 'secrets' $python @('-m','scripts.check_secrets')
if($NativeAndroid){Check 'native-android' 'powershell.exe' @('-NoProfile','-ExecutionPolicy','Bypass','-File',($root+'/android/native/build.ps1'))}
if($Unity){
 $editor='C:/Program Files/Unity/Hub/Editor/6000.3.0f1/Editor/Unity.exe'
 $env:WORLDOUTLOUD_APK_OUTPUT=Join-Path $root ('quest/WorldOutLoud/Builds/Recovery/WorldOutLoud-verify-'+(Get-Date -Format yyyyMMdd-HHmmss)+'.apk')
 Check 'unity-player' $editor @('-batchmode','-quit','-buildTarget','Android','-projectPath',($root+'/quest/WorldOutLoud'),'-executeMethod','WorldOutLoud.Editor.BuildQuest.Build','-logFile',($out+'/unity.log'))
 Remove-Item Env:WORLDOUTLOUD_APK_OUTPUT
}
if($Demo){Check 'disposable-demo' 'powershell.exe' @('-NoProfile','-ExecutionPolicy','Bypass','-File',($root+'/scripts/run-end-to-end-demo.ps1'))}
Write-Output ('Verification report: '+$out+'/results.json')
Write-Output 'Hardware, real microphones, Gemini provider, cross-network ICE and production deployment: NOT-RUN by this script. Native/Unity/demo only run with their explicit switches.'
