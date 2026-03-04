@echo off
chcp 65001 >nul 2>&1
title 爆款复刻3s - 生成安装包

echo.
echo ╔══════════════════════════════════════════════════════════════╗
echo ║                    爆款复刻3s - 生成安装包                    ║
echo ╚══════════════════════════════════════════════════════════════╝
echo.

REM 检查 Inno Setup 是否安装
where iscc >nul 2>&1
if errorlevel 1 (
    echo [WARN] Inno Setup 未安装，正在下载...
    echo.
    powershell -Command "Invoke-WebRequest -Uri 'https://files.jrsoftware.org/is/6/innosetup-6.2.2.exe' -OutFile 'innosetup.exe'"
    echo.
    if exist "innosetup.exe" (
        echo [INFO] 下载完成，正在启动安装程序...
        echo [INFO] 请完成安装后重新运行本脚本
        innosetup.exe
        exit /b 0
    ) else (
        echo [ERROR] 下载失败，请手动下载 Inno Setup:
        echo         https://files.jrsoftware.org/is/6/innosetup-6.2.2.exe
        pause
        exit /b 1
    )
)

REM 删除旧的安装包
if exist "爆款复刻3s-安装包.exe" (
    echo [INFO] 删除旧版本安装包...
    del "爆款复刻3s-安装包.exe" /Q
)

echo [INFO] 正在生成安装包...
echo [INFO] 这可能需要几分钟时间...
echo.

REM 执行打包
iscc "installer.iss"

echo.
if exist "爆款复刻3s-安装包.exe" (
    echo ╔══════════════════════════════════════════════════════════════╗
    echo ║                    安装包生成成功！                       ║
    echo ╠══════════════════════════════════════════════════════════════╣
    echo ║  输出文件: 爆款复刻3s-安装包.exe                           ║
    echo ║  文件大小: 约 35MB                                        ║
    echo ║                                                              ║
    echo ║  分发方式:                                                   ║
    echo ║  1. 将安装包发送给用户                                     ║
    echo ║  2. 用户双击运行安装向导                                    ║
    echo ║  3. 选择安装目录                                           ║
    echo ║  4. 完成安装后可选择是否创建桌面快捷方式                    ║
    echo ║  5. 首次运行需要配置 .env 文件                             ║
    echo ╚══════════════════════════════════════════════════════════════╝
) else (
    echo [ERROR] 安装包生成失败！
)

echo.
pause
