param(
    [switch]$SkipInstaller
)

$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
Set-Location $Root

Write-Host "==> FlashCap build basliyor..." -ForegroundColor Cyan

Write-Host "==> Bagimliliklar kontrol ediliyor..."
py -m pip install -r requirements.txt -r requirements-build.txt | Out-Null

Write-Host "==> Uygulama ikonu olusturuluyor..."
py scripts/generate_icon.py

Write-Host "==> PyInstaller ile paketleniyor..."
if (Test-Path "build") { Remove-Item -Recurse -Force "build" }
if (Test-Path "dist/FlashCap") { Remove-Item -Recurse -Force "dist/FlashCap" }

py -m PyInstaller FlashCap.spec --noconfirm
if ($LASTEXITCODE -ne 0) {
    throw "PyInstaller basarisiz oldu."
}

$ExePath = Join-Path $Root "dist/FlashCap/FlashCap.exe"
if (-not (Test-Path $ExePath)) {
    throw "FlashCap.exe olusturulamadi: $ExePath"
}

Write-Host "==> Paket hazir: $ExePath" -ForegroundColor Green

if ($SkipInstaller) {
    Write-Host "Kurulum dosyasi atlandi (-SkipInstaller)." -ForegroundColor Yellow
    exit 0
}

$IsccCandidates = @(
    (Get-Command iscc -ErrorAction SilentlyContinue | Select-Object -ExpandProperty Source),
    "$env:LocalAppData\Programs\Inno Setup 6\ISCC.exe",
    "${env:ProgramFiles(x86)}\Inno Setup 6\ISCC.exe",
    "$env:ProgramFiles\Inno Setup 6\ISCC.exe"
) | Where-Object { $_ -and (Test-Path $_) } | Select-Object -First 1

if (-not $IsccCandidates) {
    Write-Host ""
    Write-Host "Inno Setup bulunamadi." -ForegroundColor Yellow
    Write-Host "Kurulum dosyasi (.exe setup) icin su adresden Inno Setup 6 kurun:" -ForegroundColor Yellow
    Write-Host "https://jrsoftware.org/isdl.php" -ForegroundColor Yellow
    Write-Host ""
    Write-Host "Sonra tekrar calistirin: .\scripts\build.ps1" -ForegroundColor Yellow
    Write-Host "Simdilik calisan uygulama: dist\FlashCap\FlashCap.exe" -ForegroundColor Green
    exit 0
}

$Iscc = $IsccCandidates
Write-Host "==> Inno Setup ile kurulum dosyasi olusturuluyor..."
& $Iscc (Join-Path $Root "installer/FlashCap.iss")
if ($LASTEXITCODE -ne 0) {
    throw "Inno Setup basarisiz oldu."
}

$SetupPath = Join-Path $Root "dist/FlashCapSetup-1.0.0.exe"
Write-Host ""
Write-Host "Kurulum dosyasi hazir:" -ForegroundColor Green
Write-Host $SetupPath
