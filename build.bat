@echo off
chcp 65001 >nul
echo ========================================
echo   英语学习助手 - 一键打包脚本
echo ========================================
echo.

cd /d "%~dp0"

:: 检查 Python
python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo [错误] 未找到 Python，请先安装 Python 3.10+
    pause
    exit /b 1
)

:: 安装 PyInstaller
echo [1/3] 安装 PyInstaller...
pip install pyinstaller -q

:: 清理旧构建
echo [2/3] 清理旧构建文件...
if exist "build" rmdir /s /q build
if exist "dist" rmdir /s /q dist

:: 执行打包
echo [3/3] 开始打包（首次打包约需 2-5 分钟）...
pyinstaller eng-learning.spec --noconfirm

if %errorlevel% equ 0 (
    echo.
    echo ========================================
    echo   打包成功！
    echo   输出目录: dist\英语学习助手\
    echo   启动文件: dist\英语学习助手\英语学习助手.exe
    echo ========================================
    echo.
    echo 注意: 首次运行会自动创建数据库
    echo       CET4_words.json 和 CET6_words.json 已包含在内
    echo       如需导入词汇，运行: python import_cet_words.py
) else (
    echo.
    echo [错误] 打包失败，请检查错误信息
)

pause
