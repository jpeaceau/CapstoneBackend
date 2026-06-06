@echo off
setlocal
echo Preparing CBF Dashboard...

:: 1. Run the path-fixer silently to ensure connectivity is correct
:: Using backslashes for the batch file commands as is standard on Windows
set PYTHONPATH=%PYTHONPATH%;%~dp0src
python src\cbf_etl\pbi_manager.py >nul 2>&1

:: 2. Launch the Power BI Project
:: This uses the default Windows association for .pbip files
if exist "dashboard.pbip" (
    echo Launching Power BI Desktop...
    start "" "dashboard.pbip"
) else (
    echo [ERROR] dashboard.pbip not found in this directory.
    pause
)

exit
