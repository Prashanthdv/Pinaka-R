@echo off
REM Setup script for Live Data Integration
REM This script installs required dependencies and tests the configuration

echo ================================================================================
echo PINAKA BOT - LIVE DATA INTEGRATION SETUP
echo ================================================================================
echo.

REM Check if pip is available
python --version >nul 2>&1
if errorlevel 1 (
    echo ERROR: Python is not installed or not in PATH
    echo Please install Python and try again
    pause
    exit /b 1
)

echo [1/4] Installing Redis package...
pip install redis>=5.0.0
if errorlevel 1 (
    echo ERROR: Failed to install redis package
    pause
    exit /b 1
)
echo ✓ Redis package installed successfully
echo.

echo [2/4] Installing other dependencies...
pip install -r requirements.txt
if errorlevel 1 (
    echo WARNING: Some packages may have failed to install
)
echo ✓ Dependencies installation complete
echo.

echo [3/4] Verifying CSV data path...
if exist "C:\Users\prash\Copilot Bots\Data\zerodha_live" (
    echo ✓ CSV data path exists
    dir /s /b "C:\Users\prash\Copilot Bots\Data\zerodha_live\*.csv" | find /c ".csv" > nul
    if errorlevel 1 (
        echo WARNING: No CSV files found in data path
    ) else (
        echo ✓ CSV files found
    )
) else (
    echo WARNING: CSV data path does not exist
    echo Please ensure Redis stream is saving data to:
    echo C:\Users\prash\Copilot Bots\Data\zerodha_live
)
echo.

echo [4/4] Running configuration test...
python test_live_data.py
if errorlevel 1 (
    echo WARNING: Test failed - please check the output above
) else (
    echo ✓ Configuration test passed
)
echo.

echo ================================================================================
echo SETUP COMPLETE
echo ================================================================================
echo.
echo Next Steps:
echo 1. Ensure Docker container is running on port 6379 (for Redis tick data)
echo 2. Verify CSV files are being updated in C:\Users\prash\Copilot Bots\Data\zerodha_live
echo 3. Run the bot: python scanner.py
echo.
echo For more information, see: LIVE_DATA_INTEGRATION_GUIDE.md
echo ================================================================================
echo.

pause
