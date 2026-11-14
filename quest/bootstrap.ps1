param([string]$SamplePath = '')
$ErrorActionPreference = 'Stop'
$repoRoot = Split-Path $PSScriptRoot -Parent
$project = Join-Path $PSScriptRoot 'WorldOutLoud'
$revision = '3baac1a1a53aa00af3f639425914f14238a97f84'
if (!$SamplePath) {
    $SamplePath = Join-Path $repoRoot 'tmp/meta-camera-pinned'
    if (!(Test-Path -LiteralPath $SamplePath)) {
        git clone https://github.com/oculus-samples/Unity-PassthroughCameraApiSamples.git $SamplePath
        if ($LASTEXITCODE) { throw 'Official sample clone failed' }
        git -C $SamplePath checkout $revision
        if ($LASTEXITCODE) { throw 'Pinned revision unavailable' }
    }
}
$actual = git -C $SamplePath rev-parse HEAD
if ($actual.Trim() -ne $revision) { throw "Expected official revision $revision" }
$modelRoot = Join-Path $SamplePath 'Assets/PassthroughCameraApiSamples/MultiObjectDetection/SentisInference/Model'
$expected = @{
    'yolov9onnx.onnx' = '189ED26D273423B02243CE7F0A7795ACC7DA8049F879F8B73A0684D25D1138FD'
    'yolov9sentis.sentis' = 'CC25E14D60A90EFEDDAEEDCC5A666C342345E722B281A3F6E73C692ADB796B21'
}
foreach ($file in $expected.Keys) {
    if ((Get-FileHash -LiteralPath (Join-Path $modelRoot $file)).Hash -ne $expected[$file]) { throw "Model hash mismatch: $file" }
}
$official = Join-Path $project 'Assets/OfficialMeta'
if (Test-Path -LiteralPath $official) { throw 'OfficialMeta already exists. Preserve it; use a fresh checkout to bootstrap again.' }
New-Item -ItemType Directory -Force $official | Out-Null
Copy-Item -Path (Join-Path $SamplePath 'Assets/*') -Destination $official -Recurse
# Preserve upstream project settings, GUIDs, XR loader configuration and license notices.
Get-ChildItem -LiteralPath (Join-Path $SamplePath 'ProjectSettings') -File |
    Where-Object Name -ne 'ProjectVersion.txt' |
    Copy-Item -Destination (Join-Path $project 'ProjectSettings')
Copy-Item -LiteralPath (Join-Path $SamplePath 'LICENSE.txt') -Destination (Join-Path $official 'UPSTREAM-LICENSE.txt')
# Preserve every official sample module dependency, adding our explicitly pinned packages.
$manifestPath = Join-Path $project 'Packages/manifest.json'
$localManifest = Get-Content -LiteralPath $manifestPath -Raw | ConvertFrom-Json
$officialManifest = Get-Content -LiteralPath (Join-Path $SamplePath 'Packages/manifest.json') -Raw | ConvertFrom-Json
foreach ($dependency in $officialManifest.dependencies.PSObject.Properties) {
    if (!$localManifest.dependencies.PSObject.Properties[$dependency.Name]) {
        $localManifest.dependencies | Add-Member -NotePropertyName $dependency.Name -NotePropertyValue $dependency.Value
    }
}
$localManifest | ConvertTo-Json -Depth 8 | Set-Content -LiteralPath $manifestPath -Encoding UTF8
Write-Output 'Official source and model hashes verified. Open Unity 6000.3.0f1 and run WorldOutLoud > Generate Quest Scene.'
