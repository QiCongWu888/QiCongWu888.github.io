# 一键发布到 GitHub
# 用法：.\deploy.ps1 -Repo https://github.com/你的用户名/blog.git
#      .\deploy.ps1              （只提交到本地，之后再加远程）

param(
    [string]$Repo = "",
    [string]$Message = ""
)

# 中文输出别乱码
try { [Console]::OutputEncoding = [System.Text.Encoding]::UTF8 } catch { }

Set-Location $PSScriptRoot

# 让 Python 的输出在控制台里正常显示中文
chcp.com 65001 > $null
$env:PYTHONIOENCODING = "utf-8"

# 关掉换行符转换，否则 git 每次都往 stderr 打一堆 warning
git config core.autocrlf false 2>$null

# ---------- 1. 先生成，保证 docs/ 是最新的 ----------
Write-Host "[1/4] 生成站点..." -ForegroundColor Cyan
python build.py
if ($LASTEXITCODE -ne 0) { Write-Host "生成失败，停在这里。" -ForegroundColor Red; exit 1 }

# ---------- 2. git 身份（第一次跑会提示设置） ----------
$mail = git config user.email 2>$null
if (-not $mail) {
    Write-Host "还没设置 git 身份，请输入（随便一个邮箱也行）：" -ForegroundColor Yellow
    $name = Read-Host "你的名字"
    $mail = Read-Host "你的邮箱"
    git config user.name $name 2>$null
    git config user.email $mail 2>$null
    Write-Host "已设置（只对这个仓库生效）。" -ForegroundColor Green
}

# ---------- 3. 初始化仓库并提交 ----------
if (-not (Test-Path ".git")) {
    Write-Host "[2/4] 初始化仓库..." -ForegroundColor Cyan
    git init -b main 2>$null | Out-Null
}

if (-not $Message) { $Message = "site: " + (Get-Date -Format "yyyy-MM-dd HH:mm") }

Write-Host "[3/4] 提交..." -ForegroundColor Cyan
git add -A 2>$null
git commit -m $Message 2>$null
if ($LASTEXITCODE -ne 0) { Write-Host "没有改动，跳过提交。" -ForegroundColor Yellow }

# ---------- 4. 推送 ----------
if ($Repo) {
    Write-Host "[4/4] 推送到 $Repo ..." -ForegroundColor Cyan
    $existing = git remote 2>$null
    if ($existing -contains "origin") {
        git remote set-url origin $Repo 2>$null
    } else {
        git remote add origin $Repo 2>$null
    }
    git push -u origin main
    if ($LASTEXITCODE -ne 0) {
        Write-Host "推送失败。检查：仓库地址对不对、有没有登录 GitHub、网络通不通。" -ForegroundColor Red
        exit 1
    }
    Write-Host ""
    Write-Host "推送完成。还没开 Pages 的话，去仓库 Settings -> Pages：" -ForegroundColor Green
    Write-Host "  Source = Deploy from a branch / Branch = main / 目录 = /docs" -ForegroundColor Green
} else {
    Write-Host "[4/4] 没给 -Repo，只提交到了本地。" -ForegroundColor Yellow
    Write-Host "下次带上仓库地址：.\deploy.ps1 -Repo https://github.com/用户名/仓库名.git" -ForegroundColor Yellow
}
