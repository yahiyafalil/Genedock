@echo off
title GeneDock Bioinformatics Platform
echo Starting GeneDock Web Server...
cd /d "%~dp0"
call .\.venv\Scripts\activate.bat
streamlit run app.py --server.headless=false
pause
