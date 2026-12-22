```bat
@echo off
setlocal

title Analog Layout Optimization

set "PROJECT=D:\Si Vision Project\comparator task\comparator_optimization"
set "PYTHON=C:\Users\Admin\AppData\Local\Programs\Python\Python313\python.exe"
set "OPTIMIZER=%PROJECT%\optimization\optimizer.py"

echo ==========================================
echo       ANALOG LAYOUT OPTIMIZATION
echo ==========================================
echo.

if not exist "%PYTHON%" (
    echo ERROR: Python was not found.
    pause
    exit /b 1
)

if not exist "%OPTIMIZER%" (
    echo ERROR: optimizer.py was not found.
    pause
    exit /b 1
)

set /p TRIALS="Number of NEW optimization trials [30]: "
if "%TRIALS%"=="" set "TRIALS=30"

echo.
echo Starting %TRIALS% new optimization trials...
echo The fixed base GDS will be used for every candidate.
echo.

"%PYTHON%" "%OPTIMIZER%" %TRIALS%

if errorlevel 1 (
    echo.
    echo OPTIMIZATION FAILED. Check the error messages above.
) else (
    echo.
    echo OPTIMIZATION FINISHED.
)

echo.
pause
endlocal
``