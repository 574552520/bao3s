@echo off
chcp 65001 >nul 2>&1
title Bao3s - 局域网生产模式

echo.
echo ====================================================================
echo                    Bao3s 局域网生产模式
echo               适合多人协同访问和编辑
echo ====================================================================
echo.

cd /d "%~dp0"

REM 获取本地IP
set LOCAL_IP=localhost
for /f "tokens=14" %%a in ('ipconfig ^| findstr "192.168."') do (
    set LOCAL_IP=%%a
    goto :found_ip
)
for /f "tokens=14" %%a in ('ipconfig ^| findstr "10."') do (
    set LOCAL_IP=%%a
    goto :found_ip
)
:found_ip

REM 检查 Python
echo [1/6] 检查 Python...
python --version >nul 2>&1
if errorlevel 1 (
    echo [错误] 未找到 Python，请先安装 Python 3.9+
    pause
    exit /b 1
)
python --version
echo.

REM 检查虚拟环境
echo [2/6] 检查虚拟环境...
if not exist "venv" (
    echo [信息] 创建虚拟环境...
    python -m venv venv
)
call venv\Scripts\activate.bat
echo.

REM 安装依赖
echo [3/6] 检查 Python 依赖...
pip show fastapi >nul 2>&1
if errorlevel 1 (
    echo [信息] 安装 Python 依赖...
    pip install -r requirements.txt
)
echo.

REM 构建前端
echo [4/6] 构建前端...
cd frontend
if not exist "node_modules" (
    echo [信息] 安装前端依赖...
    call npm install
)
echo [信息] 构建前端（确保最新版本）...
call npm run build
cd ..
echo [完成] 前端构建完成
echo.

REM 构建 FlowForge
echo [5/6] 构建 FlowForge 工作流编辑器...
cd "flowforge-工作流"
if not exist "node_modules" (
    echo [信息] 安装 FlowForge 依赖...
    call npm install
)
echo [信息] 构建 FlowForge（确保最新版本）...
call npm run build
cd ..
echo [完成] FlowForge 构建完成
echo.

REM 数据库迁移
echo [6/6] 运行数据库迁移...
python -m backend.migrate_add_workflow_config >nul 2>&1
python -m backend.migrate_add_user_inputs >nul 2>&1
python -m backend.migrate_add_tags >nul 2>&1
echo [完成] 数据库迁移完成
echo.

echo ====================================================================
echo   🚀 服务启动中...
echo ====================================================================
echo.
echo   本地访问:           http://localhost:8000
echo   局域网访问:         http://%LOCAL_IP%:8000
echo.
echo   管理后台:           http://%LOCAL_IP%:8000/admin
echo   工作流编辑器:       http://%LOCAL_IP%:8000/flowforge
echo   API 文档:           http://%LOCAL_IP%:8000/docs
echo.
echo   ✨ 支持局域网多人协同编辑工作流！
echo   📱 手机/平板访问: http://%LOCAL_IP%:8000
echo   📋 详见: 局域网协同编辑指南.md
echo ====================================================================
echo.
echo   [提示] 按 Ctrl+C 停止服务
echo ====================================================================
echo.

cd backend
python main.py

pause
