param([string]$AndroidTools='C:\Program Files\Unity\Hub\Editor\6000.3.0f1\Editor\Data\PlaybackEngines\AndroidPlayer')
$ErrorActionPreference='Stop'
Set-Location $PSScriptRoot
$env:JAVA_HOME=Join-Path $AndroidTools 'OpenJDK';$env:ANDROID_HOME=Join-Path $AndroidTools 'SDK'
$launcher=Join-Path $AndroidTools 'Tools/gradle/lib/gradle-launcher-8.13.jar'
if(!(Test-Path $launcher)){throw 'Pinned Gradle 8.13 from Unity Android tools is required; see README.'}
& "$env:JAVA_HOME/bin/java.exe" '-Dorg.gradle.internal.http.socketTimeout=15000' '-Dorg.gradle.internal.http.connectionTimeout=15000' -classpath $launcher org.gradle.launcher.GradleMain :app:assembleDebug :app:testDebugUnitTest --console plain
if($LASTEXITCODE -ne 0){exit $LASTEXITCODE}
$dest=Join-Path $PSScriptRoot ('build-artifacts/'+(Get-Date -Format yyyyMMdd-HHmmss))
New-Item -Type Directory -Force $dest | Out-Null
Copy-Item app/build/outputs/apk/debug/app-debug.apk (Join-Path $dest 'WorldOutLoud-native-phone.apk')
& "$env:ANDROID_HOME/build-tools/36.0.0/apksigner.bat" verify (Join-Path $dest 'WorldOutLoud-native-phone.apk')
if($LASTEXITCODE -ne 0){exit $LASTEXITCODE}
Write-Output (Join-Path $dest 'WorldOutLoud-native-phone.apk')
