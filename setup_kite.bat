@echo off
REM Installation script for Zerodha Kite Connect Integration

echo ========================================
echo ZERODHA KITE CONNECT - SETUP
echo ========================================
echo.

echo [1/3] Installing Python packages...
echo.
pip install kiteconnect pandas numpy yfinance

echo.
echo [2/3] Verifying installation...
python -c "import kiteconnect; print('✓ KiteConnect installed successfully')"
python -c "import pandas; print('✓ Pandas installed')"
python -c "import numpy; print('✓ NumPy installed')"
python -c "import yfinance; print('✓ yfinance installed')"

echo.
echo [3/3] Setup complete!
echo.
echo ========================================
echo NEXT STEPS:
echo ========================================
echo 1. Get API credentials from https://developers.kite.trade/
echo 2. Edit config.py and add your:
echo    - KITE_API_KEY
echo    - KITE_API_SECRET
echo    - KITE_USER_ID (optional)
echo 3. Set PAPER_TRADING = False for live trading
echo 4. Run: python scanner.py
echo.
echo Read KITE_INTEGRATION_GUIDE.md for detailed instructions
echo ========================================

pause
