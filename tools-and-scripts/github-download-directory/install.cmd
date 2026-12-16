@echo off
setlocal
set "ps=%SystemRoot%\System32\WindowsPowerShell\v1.0\powershell.exe"
for %%P in (pwsh.exe) do if not "%%~$PATH:P"=="" set "ps=%%~$PATH:P"
echo Installazione di GitHub Download Directory...
"%ps%" -NoProfile -ExecutionPolicy Bypass -File "%~dp0install.ps1" -Automatic %*
if errorlevel 1 (
    echo Installazione non riuscita. Controlla il messaggio precedente.
    pause
    exit /b 1
)
echo Apri una nuova finestra di PowerShell e digita github-download-directory
timeout /t 5 /nobreak >nul 2>nul
exit /b 0
