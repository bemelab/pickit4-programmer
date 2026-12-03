@echo off
rem Installs the Microchip WinUSB driver (PICkit4 / Snap / ICD4) from ipe\driver.
rem Needs administrator rights; asks for them when not elevated.
net session >nul 2>&1
if errorlevel 1 (
    powershell -NoProfile -Command "Start-Process -FilePath '%~f0' -Verb RunAs"
    exit /b
)
set INF=%~dp0ipe\driver\MCHPWinUSBDevice.inf
if not exist "%INF%" (
    echo Driver not found: %INF%
    echo First run "python -I prepare_ipe.py" on a computer that has MPLAB X.
    pause
    exit /b 1
)
pnputil /add-driver "%INF%" /install
echo.
echo Done. Unplug the PICkit4 from USB and plug it in again.
pause
