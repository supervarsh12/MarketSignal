@echo off
setlocal DisableDelayedExpansion
set "APP_HOME=%~dp0."
if not exist "%APP_HOME%\backend\services\analyst.py" set "APP_HOME=%USERPROFILE%\Documents\Codex\2026-12-16\new-chat-3\MarketSignal"
if not exist "%APP_HOME%\app.py" goto missing
if not exist "%APP_HOME%\frontend\pages\settings.py" goto missing
cd /d "%APP_HOME%" || goto missing
set "LEGACY=%USERPROFILE%\OneDrive\Documents\Competitive-Intelligence-AI\Competitive-Intelligence-AI"
set "PYTHON=%CD%\venv\Scripts\python.exe"
if not exist "%PYTHON%" set "PYTHON=%CD%\.venv\Scripts\python.exe"
if not exist "%PYTHON%" set "PYTHON=%LEGACY%\venv\Scripts\python.exe"
if not exist "%PYTHON%" (
    echo Python environment not found. Follow the install steps in README.md.
    pause
    exit /b 1
)
if exist "%CD%\.env" (
    set "MARKETSIGNAL_ENV_FILE=%CD%\.env"
) else if exist "%LEGACY%\.env" (
    set "MARKETSIGNAL_ENV_FILE=%LEGACY%\.env"
    echo Using your existing MarketSignal settings from OneDrive.
)
set "PYTHONDONTWRITEBYTECODE=1"
set "MARKETSIGNAL_START_PAGE=Overview"
echo Opening MarketSignal. Keep this window open while using the app.
"%PYTHON%" -m streamlit run "%CD%\app.py" --server.address=127.0.0.1 --browser.serverAddress=127.0.0.1 --browser.gatherUsageStats=false
if errorlevel 1 pause
exit /b
:missing
echo Could not find the complete MarketSignal project. Extract the full ZIP, then run Start-MarketSignal.cmd next to app.py.
pause
exit /b 1
