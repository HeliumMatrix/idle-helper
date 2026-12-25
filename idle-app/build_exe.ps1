# 构建独立 exe：单文件、无控制台窗口。
# 用法（在 idle-app 目录或任意位置）：
#   powershell -ExecutionPolicy Bypass -File build_exe.ps1
#   可选： -Name "放置类顾问"
param([string]$Name = '配平计算器')

$ErrorActionPreference = 'Stop'
$here = Split-Path -Parent $MyInvocation.MyCommand.Path
$root = Split-Path -Parent $here      # idle-helper
Set-Location $here

Write-Host "== 检查环境 =="
python -c "import PyInstaller" 2>$null
if ($LASTEXITCODE -ne 0) { throw '缺少 PyInstaller：请先执行 python -m pip install pyinstaller' }

if (-not (Test-Path (Join-Path $here 'icon.ico'))) {
    Write-Host '未找到 icon.ico，跳过图标（可运行 make_icon.py 生成）'
}

Write-Host "== 打包（首次约 1-2 分钟）=="
$pyArgs = @(
    '--noconfirm', '--clean', '--onefile', '--windowed',
    '--name', $Name,
    '--paths', $root,
    '--add-data', "$root\data;data",
    '--distpath', (Join-Path $here 'dist'),
    '--workpath', (Join-Path $here 'build'),
    '--specpath', (Join-Path $here 'build'),
    (Join-Path $here 'main.py')
)
if (Test-Path (Join-Path $here 'icon.ico')) {
    $pyArgs = @('--icon', (Join-Path $here 'icon.ico')) + $pyArgs
}
python -m PyInstaller @pyArgs
$buildCode = $LASTEXITCODE

$exe = Join-Path $here "dist\${Name}.exe"
if (-not (Test-Path $exe)) { throw "打包失败（PyInstaller 退出码 $buildCode）" }
$size = [math]::Round((Get-Item $exe).Length / 1MB, 1)
Write-Host "== 完成 =="
Write-Host "产物：$exe  ($size MB)"

Write-Host "== 自检 =="
$log = Join-Path $env:TEMP 'idle-helper-selftest.log'
if (Test-Path $log) { Remove-Item $log -Force }
$env:IDLE_SELFTEST_LOG = $log
$p = Start-Process -FilePath $exe -ArgumentList '--selftest' -Wait -PassThru
Remove-Item Env:\IDLE_SELFTEST_LOG -ErrorAction SilentlyContinue
if (Test-Path $log) { Get-Content $log | ForEach-Object { Write-Host "  $_" } }
if ($p.ExitCode -eq 0) {
    Write-Host '自检通过（界面可构建、规划可运行）'
} else {
    Write-Warning "自检失败，退出码 $($p.ExitCode)；日志：$log"
}
