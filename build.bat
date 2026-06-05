@echo off
chcp 65001 >nul
REM ==========================================================
REM  在【一台】装有 Python 3 的 Windows 电脑上运行本脚本，
REM  生成带图形界面的 xml2csv.exe，之后把 exe 拷到各机台即可。
REM ==========================================================
echo [1/2] 安装打包工具 PyInstaller ...
python -m pip install --upgrade pyinstaller
if errorlevel 1 ( echo 安装失败，请确认已装 Python 并能联网。& pause & exit /b 1 )
echo [2/2] 开始打包(图形界面, 带图标, 无控制台)...
python -m PyInstaller --onefile --noconsole --name xml2csv --icon app.ico gui.py
echo.
echo ========================================================
echo  完成！程序在  dist\xml2csv.exe  (双击即可弹出窗口)
echo ========================================================
pause
