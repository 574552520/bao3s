@echo off
chcp 65001 >nul 2>&1
title Bao3s - 一键启动所有服务

echo.
echo ====================================================================
echo                    Bao3s 开发环境一键启动
echo ====================================================================
echo.

cd /d "%~dp0"

REM 先关闭可能存在的旧进程
echo [0/5] 清理旧进程...
taskkill /F /FI "WINDOWTITLE eq *Backend*" >nul 2>&1
taskkill /F /FI "WINDOWTITLE eq *FlowForge*" >nul 2>&1
taskkill /F /FI "WINDOWTITLE eq *Frontend*" >nul 2>&1
REM 关闭占用8000端口的Python进程
for /f "tokens=5" %%a in ('netstat -ano ^| findstr :8000 ^| findstr LISTENING') do (
    taskkill /F /PID %%a >nul 2>&1
)
timeout /t 2 /nobreak >nul
echo [完成] 旧进程已清理
echo.

REM 检查 Python
echo [1/5] 检查 Python...
python --version >nul 2>&1
if errorlevel 1 (
    echo [错误] 未找到 Python，请先安装 Python 3.9+
    pause
    exit /b 1
)
python --version
echo.

REM 检查虚拟环境
echo [2/5] 检查虚拟环境...
if not exist "venv" (
    echo [信息] 创建虚拟环境...
    python -m venv venv
)
call venv\Scripts\activate.bat
echo.

REM 安装依赖
echo [3/5] 检查依赖...
pip show fastapi >nul 2>&1
if errorlevel 1 (
    echo [信息] 安装 Python 依赖...
    pip install -r requirements.txt
)
echo.

REM 数据库迁移
echo [4/5] 运行数据库迁移...
python -m backend.migrate_add_workflow_config >nul 2>&1
python -m backend.migrate_add_user_inputs >nul 2>&1
python -m backend.migrate_add_tags >nul 2>&1
echo [完成] 数据库迁移完成
echo.

REM 获取局域网IP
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

REM 启动所有服务
echo [5/5] 启动服务...
echo.
echo ====================================================================
echo   本地访问:
echo   【窗口 1】 Backend API:      http://localhost:8000
echo   【窗口 2】 FlowForge Editor: http://localhost:3000  
echo   【窗口 3】 Frontend Dev:     http://localhost:5173
echo.
echo   局域网访问 (WiFi内其他设备可访问):
echo   Backend API:                 http://%LOCAL_IP%:8000
echo   Frontend:                    http://%LOCAL_IP%:5173
echo   管理后台:                    http://%LOCAL_IP%:5173/admin
echo.
echo   ✨ 支持多人协同编辑工作流模板！
echo   📋 详见: 局域网协同编辑指南.md
echo ====================================================================
echo.
echo [提示] 将打开 3 个服务窗口（最小化）
echo [提示] 按任意键停止所有服务
echo.

REM 启动后端 (新窗口)
start "【窗口 1】Backend (端口:8000)" /min cmd /k "cd /d "%~dp0" && call venv\Scripts\activate.bat && cd backend && python main.py"

REM 等待后端启动
timeout /t 3 /nobreak >nul

REM 启动 FlowForge (新窗口)
cd "%~dp0flowforge-工作流"
if not exist "node_modules" (
    echo [信息] 安装 FlowForge 依赖...
    call npm install
)
start "【窗口 2】FlowForge (端口:3000)" /min cmd /k "cd /d "%~dp0flowforge-工作流" && npm run dev"

REM 等待 FlowForge 启动
timeout /t 2 /nobreak >nul

REM 启动前端 (新窗口)
cd "%~dp0frontend"
if not exist "node_modules" (
    echo [信息] 安装 Frontend 依赖...
    call npm install
)
start "【窗口 3】Frontend (端口:5173)" /min cmd /k "cd /d "%~dp0frontend" && npm run dev"

echo.
echo ====================================================================
echo   ✅ 所有服务已启动！
echo ====================================================================
echo.
echo   请访问: http://localhost:5173
echo.
echo   提示: 3个服务窗口已最小化，可在任务栏查看
echo.

REM 等待用户按键
pause

REM 关闭所有相关进程
echo.
echo 正在关闭所有服务...
taskkill /F /FI "WINDOWTITLE eq *Backend*" >nul 2>&1
taskkill /F /FI "WINDOWTITLE eq *FlowForge*" >nul 2>&1
taskkill /F /FI "WINDOWTITLE eq *Frontend*" >nul 2>&1
echo [完成] 所有服务已停止
timeout /t 2 >nul
