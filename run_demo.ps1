param(
    [string]$Source = "data\videos",
    [int]$SkipFrames = 10,
    [int]$MaxFrames = 0,
    [double]$Conf = 0.35,
    [string]$Device = "cpu"
)

$ErrorActionPreference = "Stop"

$ProjectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $ProjectRoot

$Python = Join-Path $ProjectRoot ".conda\python.exe"
if (-not (Test-Path -LiteralPath $Python)) {
    throw "Project environment was not found at .conda\python.exe. Create it first, then install requirements.txt."
}

$ArgsList = @(
    "src\detect.py",
    "--source", $Source,
    "--model", "models\yolo26n.pt",
    "--skip-frames", "$SkipFrames",
    "--conf", "$Conf",
    "--device", $Device
)

if ($MaxFrames -gt 0) {
    $ArgsList += @("--max-frames", "$MaxFrames")
}

& $Python @ArgsList
