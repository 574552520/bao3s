@echo off
chcp 65001 >nul 2>&1
title Firewall Setup

echo.
echo ========================================
echo   Firewall Configuration Tool
echo   (Run as Administrator)
echo ========================================
echo.

REM Check admin rights
net session >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Please run as Administrator!
    echo.
    pause
    exit /b 1
)

echo [INFO] Adding firewall rule for port 8000...

REM Delete old rule if exists
netsh advfirewall firewall delete rule name="VideoReplicator" >nul 2>&1

REM Add inbound rule
netsh advfirewall firewall add rule name="VideoReplicator" dir=in action=allow protocol=TCP localport=8000 profile=private,domain

if errorlevel 1 (
    echo [ERROR] Failed to add firewall rule
    pause
    exit /b 1
)

echo.
echo ========================================
echo   Firewall rule added successfully!
echo ========================================
echo.
echo   Teammates on same LAN can now access.
echo   Port: 8000 (TCP)
echo.

pause
