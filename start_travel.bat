@echo off
chcp 65001 >nul
set PYTHONIOENCODING=utf-8
cd /d "%~dp0"

echo 正在启动智能出行系统，浏览器即将自动打开..

streamlit run streamlit_app.py

pause
