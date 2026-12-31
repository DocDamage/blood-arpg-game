# Standalone Windows x64 Release Packager for Ashen Veil
$ErrorActionPreference = "Stop"

$distRoot = "dist\AshenVeil"
$zipPath  = "dist\AshenVeil-win64.zip"

Write-Host "=== 1. Running Blood check & unit tests ==="
blood check
if ($LASTEXITCODE -ne 0) { throw "blood check failed" }
blood test
if ($LASTEXITCODE -ne 0) { throw "blood test failed" }

Write-Host "=== 2. Building optimized native Windows x64 binary ==="
blood build ashen_veil.main --release -o ashen_veil.exe
if ($LASTEXITCODE -ne 0) { throw "blood build failed" }

Write-Host "=== 3. Staging standalone distribution in $distRoot ==="
if (Test-Path $distRoot) { Remove-Item $distRoot -Recurse -Force }
New-Item -ItemType Directory -Path $distRoot -Force | Out-Null

Copy-Item "ashen_veil.exe" "$distRoot\ashen_veil.exe"
Copy-Item "vendor\raylib\lib\raylib.dll" "$distRoot\raylib.dll"
Copy-Item "sprites" "$distRoot\sprites" -Recurse
Copy-Item "assets" "$distRoot\assets" -Recurse
New-Item -ItemType Directory -Path "$distRoot\saves" -Force | Out-Null

Write-Host "=== 4. Creating $zipPath ==="
if (Test-Path $zipPath) { Remove-Item $zipPath -Force }
Compress-Archive -Path "$distRoot\*" -DestinationPath $zipPath -CompressionLevel Optimal

$sizeMb = [math]::Round((Get-Item $zipPath).Length / 1MB, 2)
Write-Host "=== DONE: $zipPath ($sizeMb MB) ==="
