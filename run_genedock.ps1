# GeneDock Runner for PowerShell / VS Code
Set-Location -Path $PSScriptRoot
& .\.venv\Scripts\streamlit.exe run app.py --server.headless=false
