param([string]$Destination=(Join-Path (Split-Path (Split-Path $PSScriptRoot -Parent) -Parent) 'WorldOutLoud-Backups'))
$ErrorActionPreference='Stop'
Add-Type -AssemblyName System.Security
Add-Type -AssemblyName System.IO.Compression
$root=Split-Path $PSScriptRoot -Parent
$inputs=@{ 'config/.env'=(Join-Path $root '.env'); 'config/.env.disposable'=(Join-Path $root '.env.disposable'); 'signing/debug.keystore'=(Join-Path $env:USERPROFILE '.android/debug.keystore') }
foreach($legacy in @(Get-ChildItem -LiteralPath (Join-Path $root 'data') -File -Force -ErrorAction SilentlyContinue)){$inputs['legacy/'+$legacy.Name]=$legacy.FullName}
New-Item -ItemType Directory -Force -Path $Destination | Out-Null
$output=Join-Path ([IO.Path]::GetFullPath($Destination)) ('WorldOutLoud-private-'+(Get-Date -Format yyyyMMdd-HHmmss)+'.dpapi')
if(Test-Path -LiteralPath $output){throw 'Refusing to overwrite a private backup'}
$memory=New-Object IO.MemoryStream
$zip=New-Object IO.Compression.ZipArchive($memory,[IO.Compression.ZipArchiveMode]::Create,$true)
try {
 foreach($name in $inputs.Keys){
  $path=$inputs[$name];if(!(Test-Path -LiteralPath $path)){throw ('Required private source missing: '+$name)}
  $entry=$zip.CreateEntry($name);$stream=$entry.Open();$bytes=[IO.File]::ReadAllBytes($path)
  try {$stream.Write($bytes,0,$bytes.Length)}finally{$stream.Dispose();[Array]::Clear($bytes,0,$bytes.Length)}
 }
}finally{$zip.Dispose()}
$payload=$memory.ToArray();$memory.Dispose()
try {
 $encrypted=[Security.Cryptography.ProtectedData]::Protect($payload,$null,[Security.Cryptography.DataProtectionScope]::CurrentUser)
 [IO.File]::WriteAllBytes($output,$encrypted)
 $restored=[Security.Cryptography.ProtectedData]::Unprotect([IO.File]::ReadAllBytes($output),$null,[Security.Cryptography.DataProtectionScope]::CurrentUser)
 if([Convert]::ToBase64String($payload) -ne [Convert]::ToBase64String($restored)){throw 'Private backup verification failed'}
 [Array]::Clear($restored,0,$restored.Length)
}finally{[Array]::Clear($payload,0,$payload.Length)}
Write-Output ('PASS: encrypted backup verified for '+$inputs.Count+' private files: '+$output)
Write-Output 'DPAPI CurrentUser requires this Windows account/machine. Copy encrypted backup and Git bundle to owner-controlled offline media; prepare a separately password-encrypted portable key backup before OS replacement.'
