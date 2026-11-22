param([switch]$WithoutBrowser,[switch]$LocalVision,[ValidateSet('A','B')][string]$Account='A')
$ErrorActionPreference='Stop'
Set-Location (Split-Path $PSScriptRoot -Parent)
$python=Join-Path $PWD '.venv/Scripts/python.exe'
& $python -m scripts.check_config --demo
if($LASTEXITCODE -ne 0){exit $LASTEXITCODE}
if(!$WithoutBrowser){
 $env:WOL_DEMO_BROWSER='true'
 $candidates=@((Join-Path $PWD 'tmp/ui-tools/node_modules'),(Join-Path (Split-Path $PWD -Parent) 'tmp/ui-tools/node_modules'))
 if(!$env:WOL_QA_MODULES){$env:WOL_QA_MODULES=$candidates | Where-Object {Test-Path (Join-Path $_ 'playwright-core')} | Select-Object -First 1}
 if(!$env:WOL_QA_MODULES){throw 'Install playwright-core in tmp/ui-tools; or run -WithoutBrowser and report browser NOT-RUN.'}
 if(!$env:WOL_CHROME){$env:WOL_CHROME=@('C:\Program Files\Google\Chrome\Application\chrome.exe','C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe') | Where-Object {Test-Path $_} | Select-Object -First 1}
}else{$env:WOL_DEMO_BROWSER='false'}
if($LocalVision){& $python -m scripts.local_vlm scripts.run_disposable_checks --pipeline --account $Account}
else{& $python -m scripts.run_disposable_checks --pipeline --account $Account}
exit $LASTEXITCODE
