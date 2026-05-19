param(
    [string]$Source = "data\videos\demo.mp4",
    [int]$SkipFrames = 2,
    [int]$MaxFrames = 0,
    [double]$Conf = 0.25,
    [string]$Device = "cpu"
)

$ErrorActionPreference = "Stop"

$ProjectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $ProjectRoot

$Python = Join-Path $ProjectRoot ".conda\python.exe"
if (-not (Test-Path -LiteralPath $Python)) {
    throw "Project environment was not found at .conda\python.exe."
}

$DetectArgs = @(
    "src\detect.py",
    "--source", $Source,
    "--skip-frames", "$SkipFrames",
    "--conf", "$Conf",
    "--device", $Device
)

if ($MaxFrames -gt 0) {
    $DetectArgs += @("--max-frames", "$MaxFrames")
}

& $Python @DetectArgs

$SourcePath = [System.IO.Path]::GetFullPath((Join-Path $ProjectRoot $Source))
$Stem = [System.IO.Path]::GetFileNameWithoutExtension($SourcePath)
$DetectionLog = "outputs\logs\$($Stem)_detections.json"

& $Python "src\seat_status.py" `
    "--detections" $DetectionLog `
    "--video" $Source `
    "--seats" "data\seats.json" `
    "--output-dir" "outputs\seat_status"
