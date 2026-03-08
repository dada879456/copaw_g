# CoPaw 一键安装脚本 (Windows)
# 使用方法：右键 → "用 PowerShell 运行" → 等待完成 → 输入 copaw run

$ErrorActionPreference = "Stop"

# ============================================
# 配置区域 - 修改这里指向你的源码位置
# ============================================

# 获取脚本所在目录（便携版）
$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$CopawHome = if ($env:COPAW_HOME) { $env:COPAW_HOME } else { Join-Path $HOME ".copaw" }

# ============================================
# 颜色函数
# ============================================
function Write-Step { param([string]$Message) Write-Host "[步骤] " -ForegroundColor Cyan -NoNewline; Write-Host $Message }
function Write-Info { param([string]$Message) Write-Host "[信息] " -ForegroundColor Green -NoNewline; Write-Host $Message }
function Write-Warn { param([string]$Message) Write-Host "[警告] " -ForegroundColor Yellow -NoNewline; Write-Host $Message }
function Write-Err  { param([string]$Message) Write-Host "[错误] " -ForegroundColor Red -NoNewline; Write-Host $Message }

# ============================================
# 主流程
# ============================================

Write-Host ""
Write-Host "============================================" -ForegroundColor Magenta
Write-Host "       CoPaw 一键安装脚本" -ForegroundColor Magenta
Write-Host "============================================" -ForegroundColor Magenta
Write-Host ""

# 检查 PowerShell 版本
Write-Step "检查 PowerShell 版本..."
if ($PSVersionTable.PSVersion.Major -lt 5) {
    Write-Err "需要 PowerShell 5.0 或更高版本"
    exit 1
}
Write-Info "PowerShell $($PSVersionTable.PSVersion) ✓"

# 检查执行策略
Write-Step "检查执行策略..."
$policy = Get-ExecutionPolicy
if ($policy -eq "Restricted") {
    Write-Warn "执行策略为 Restricted，正在修改..."
    try {
        Set-ExecutionPolicy RemoteSigned -Scope CurrentUser -Force
        Write-Info "已设置为 RemoteSigned"
    } catch {
        Write-Err "无法设置执行策略，请手动运行："
        Write-Err "  Set-ExecutionPolicy RemoteSigned -Scope CurrentUser"
        exit 1
    }
} else {
    Write-Info "执行策略正常 ($policy) ✓"
}

# 检查 uv
Write-Step "检查 uv (Python 环境管理)..."
if (Get-Command uv -ErrorAction SilentlyContinue) {
    $uvVersion = (uv --version) -replace '.*uv ',''
    Write-Info "uv $uvVersion 已安装 ✓"
} else {
    Write-Warn "正在安装 uv..."
    try {
        Invoke-WebRequest -Uri "https://astral.sh/uv/install.ps1" -OutFile "$env:TEMP\uv_install.ps1"
        powershell -ExecutionPolicy Bypass -File "$env:TEMP\uv_install.ps1"
        # 添加到 PATH
        $env:PATH = "$env:USERPROFILE\.local\bin;$env:PATH"
        Write-Info "uv 安装完成 ✓"
    } catch {
        Write-Err "uv 安装失败，请检查网络连接"
        exit 1
    }
}

# 安装 CoPaw
Write-Step "安装 CoPaw (从源码)..."
Write-Info "源码目录: $ScriptDir"

# 使用项目自带的安装脚本
$InstallScript = Join-Path $ScriptDir "scripts\install.ps1"
if (Test-Path $InstallScript) {
    & $InstallScript -SourceDir $ScriptDir
} else {
    Write-Err "找不到安装脚本: $InstallScript"
    exit 1
}

# 安装完成
Write-Host ""
Write-Host "============================================" -ForegroundColor Magenta
Write-Host "  安装完成！🎉" -ForegroundColor Magenta
Write-Host "============================================" -ForegroundColor Magenta
Write-Host ""
Write-Host "请运行以下命令启动 CoPaw:" -ForegroundColor Yellow
Write-Host ""
Write-Host "  copaw run" -ForegroundColor White
Write-Host ""
Write-Host "然后在浏览器打开: http://localhost:8000" -ForegroundColor White
Write-Host ""
Write-Host "提示: 以后可以直接在终端输入 'copaw run' 启动" -ForegroundColor Gray
Write-Host ""

# 提示是否立即启动
$choice = Read-Host "是否立即启动 CoPaw? (Y/N)"
if ($choice -eq "Y" -or $choice -eq "y") {
    Write-Host ""
    Write-Host "正在启动 CoPaw..." -ForegroundColor Cyan
    Start-Process powershell -ArgumentList "-NoExit", "-Command", "copaw run"
}

Write-Host ""
pause
