@echo off
chcp 65001 >nul
title 哔哩哔哩弹幕悬浮窗

echo ==========================================
echo    哔哩哔哩弹幕悬浮窗
echo ==========================================
echo.

:: 检查Python
python --version >nul 2>&1
if errorlevel 1 (
    echo [错误] 未检测到Python，请先安装Python 3.7+
    pause
    exit /b 1
)

:: 检查依赖
echo [1/2] 检查依赖...
python -c "import PyQt5, websocket" >nul 2>&1
if errorlevel 1 (
    echo [*] 正在安装依赖，请稍候...
    pip install -r requirements.txt
    if errorlevel 1 (
        echo [错误] 依赖安装失败
        pause
        exit /b 1
    )
)

:: 启动程序
echo [2/2] 启动弹幕悬浮窗...
echo.
python danmu_float.py

if errorlevel 1 (
    echo.
    echo [错误] 程序运行出错
    pause
)