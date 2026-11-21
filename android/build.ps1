param([string]$AndroidTools='C:\Program Files\Unity\Hub\Editor\6000.3.0f1\Editor\Data\PlaybackEngines\AndroidPlayer')
$ErrorActionPreference='Stop'
Set-Location $PSScriptRoot
$env:JAVA_HOME=Join-Path $AndroidTools 'OpenJDK';$bt=Join-Path $AndroidTools 'SDK/build-tools/36.0.0';$jar=Join-Path $AndroidTools 'SDK/platforms/android-35/android.jar'
$signer=Join-Path $env:USERPROFILE '.android/debug.keystore';if(!(Test-Path $signer)){throw 'Local Android development signing key missing; do not substitute the Quest key.'}
$out=Join-Path $PSScriptRoot ('bin/'+[guid]::NewGuid());New-Item -Type Directory "$out/classes","$out/dex" | Out-Null
function CheckExit { if($LASTEXITCODE -ne 0){throw "Android tool failed: $LASTEXITCODE"} }
& "$env:JAVA_HOME/bin/javac" -encoding UTF-8 -source 8 -target 8 -bootclasspath $jar -d "$out/classes" src/org/worldoutloud/phone/PublisherActivity.java; CheckExit
& "$env:JAVA_HOME/bin/jar" cf "$out/classes.jar" -C "$out/classes" .; CheckExit
& "$bt/d8.bat" --lib $jar --min-api 28 --output "$out/dex" "$out/classes.jar"; CheckExit
& "$bt/aapt2.exe" link -I $jar --manifest AndroidManifest.xml -o "$out/base.apk"; CheckExit
& "$env:JAVA_HOME/bin/jar" uf "$out/base.apk" -C "$out/dex" classes.dex; CheckExit
& "$bt/zipalign.exe" -f 4 "$out/base.apk" "$out/aligned.apk"; CheckExit
& "$bt/apksigner.bat" sign --ks $signer --ks-key-alias androiddebugkey --ks-pass pass:android --out "$out/WorldOutLoud-phone.apk" "$out/aligned.apk"; CheckExit
& "$bt/apksigner.bat" verify "$out/WorldOutLoud-phone.apk"; CheckExit
Copy-Item "$out/WorldOutLoud-phone.apk" 'bin/WorldOutLoud-phone.apk' -Force
Write-Output (Resolve-Path bin/WorldOutLoud-phone.apk).Path
