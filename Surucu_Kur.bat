@echo off
rem Installs the Microchip WinUSB driver (PICkit4 / Snap / ICD4) from ipe\surucu.
rem Needs administrator rights; asks for them when not elevated.
net session >nul 2>&1
if errorlevel 1 (
    powershell -NoProfile -Command "Start-Process -FilePath '%~f0' -Verb RunAs"
    exit /b
)
set INF=%~dp0ipe\surucu\MCHPWinUSBDevice.inf
if not exist "%INF%" (
    echo Surucu bulunamadi: %INF%
    echo Once MPLAB X olan bir bilgisayarda "python -I hazirla_ipe.py" calistirin.
    pause
    exit /b 1
)
pnputil /add-driver "%INF%" /install
echo.
echo Bitti. PICkit4'u USB'den cikarip yeniden takin.
pause
