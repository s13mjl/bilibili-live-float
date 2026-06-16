@echo off
chcp 65001 >nul
title 安装哔哩哔哩直播间悬浮窗

echo ==========================================
echo    安装哔哩哔哩直播间悬浮窗
echo ==========================================
echo.

:: 检查Python
python --version >nul 2>&1
if errorlevel 1 (
    echo [错误] 未检测到Python
    echo 请先访问 https://www.python.org/downloads/ 下载并安装Python 3.7+
    echo 安装时请勾选 "Add Python to PATH"
    start https://www.python.org/downloads/
    pause
    exit /b 1
)

echo [1/3] Python已检测到
echo.

:: 安装依赖
echo [2/3] 安装依赖...
pip install -r requirements.txt
if errorlevel 1 (
    echo [错误] 依赖安装失败
    pause
    exit /b 1
)

echo.
echo [3/3] 安装完成！
echo.
echo 现在可以运行 start.bat 启动程序
echo.
pause